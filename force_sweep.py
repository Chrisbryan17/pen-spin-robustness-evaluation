import os
os.environ['OMP_NUM_THREADS']='1';os.environ['OPENBLAS_NUM_THREADS']='1'
import argparse,sys,math,json,time,itertools
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from runpy import run_path
import numpy as np, mujoco
sys.path.insert(0,str(Path(__file__).parent/'reference'))
import eval as official
ROOT=Path(__file__).parent
base=run_path(str(ROOT/'reference/365b.py'))['play']
# Reconstruct canonical pose table by querying original policy at known phase zero.
# The exact original 176-codepoint table is parsed statically, not approximated.
import ast
tree=ast.parse((ROOT/'reference/365b.py').read_text())
codebook=max((node.value for node in ast.walk(tree) if isinstance(node,ast.Constant) and isinstance(node.value,str)),key=len)
assert len(codebook)==176
poses=np.array([((ord(c)+26)%226-127)*.014 for c in codebook]).reshape(22,8).T
with np.load(ROOT/'reference/scene.npz') as s:
 models={k:s[k].tobytes() for k in ('mjb','mjb_thick')}; fr=(s['static'].copy(),s['dynamic'].copy(),s['speed'].item())
static,dynamic,speed=fr;diff=static-dynamic
def phase0(eye):
 return ((complex(eye[3],eye[4])**1e-6).imag*-15278875-139.94*eye[2]+18.299)
def target(phase,mode):
 if mode in ('baseline','clip'): return poses[int(phase%48/6)].copy()
 width=float(mode.split('_')[-1]) if mode.startswith('ramp_') else 2.
 # Center smoothstep on nominal pose transition; preserve steady phase elsewhere.
 u=phase/6.; k=math.floor(u); offset=phase-6*k
 if offset < width/2:
  x=(offset+width/2)/width;k0=k-1;k1=k
 elif offset > 6-width/2:
  x=(offset-6+width/2)/width;k0=k;k1=k+1
 else: return poses[k%8].copy()
 f=x*x*(3-2*x)
 return (1-f)*poses[k0%8]+f*poses[k1%8]
def axis(q):
 w,x,y,z=q
 return np.array([1-2*(y*y+z*z),2*(x*y+w*z),2*(x*z-w*y)])
def run(job):
 mode,seed,cond,trace=job
 thick=cond=='thick'
 m=mujoco.MjModel.from_binary_path('hand.mjb',{'hand.mjb':models['mjb_thick' if thick else 'mjb']})
 d=mujoco.MjData(m)
 pen=np.flatnonzero(m.geom_bodyid==m.nbody-1)[0];r,half=m.geom_size[pen,:2]; dt=m.opt.timestep
 if cond=='mass25':
  m.body_mass[-1]*=1.25;m.body_inertia[-1]*=1.25;mujoco.mj_setConst(m,d)
 if cond=='friction70': m.geom_friction[(m.geom_bodyid!=0)&(m.geom_bodyid!=m.nbody-1),0]*=.7
 if cond=='limited' or cond.startswith('limited_'):
  cap=1. if cond=='limited' else float(cond.split('_')[1])
  m.actuator_forcelimited[:]=True;m.actuator_forcerange[:]=[-cap,cap]
 m.dof_frictionloss[:22]=static
 eye=official.drop(m,d,seed);start=phase0(eye)
 intro,loop=base(eye)
 assert not intro and len(loop)==48
 rng=np.random.default_rng(seed+5000000)
 # Reference extraction is restricted to development trace mode.
 ref=[]
 touched=False
 prev=axis(d.qpos[25:]);turns=0.;min_margin=10.
 max_jump=0.;prev_cmd=None;settled=0.
 queue=[]
 phase=start
 if mode.startswith('feedback'):
  config=json.loads((ROOT/'reference_phase.json').read_text())
  phase_sign=config['direction'];bias=config['offset']
  g=float(mode.split('_')[-1])
 for tick in range(3000):
  # Nominal phase tracking after catch; noisy axis measurement only for feedback.
  if mode.startswith('feedback') and tick>=150:
   palm=d.xmat[1].reshape(3,3);u=axis(d.qpos[25:])@palm
   xy=complex(u[0],u[1]);observed=2*math.atan2(xy.imag,xy.real)+rng.uniform(-.03,.03)
   desired=(observed-bias)*48/(2*math.pi*phase_sign)
   err=(desired-phase+24)%48-24
   increment=np.clip(1+g*err,.5,1.5)
  else: increment=1.
  if mode=='baseline': cmd=np.asarray(loop[tick%48])
  elif mode=='clip': cmd=np.clip(loop[tick%48],m.jnt_range[:22,0],m.jnt_range[:22,1])
  elif mode.startswith('feedback'): cmd=target(phase,'ramp_2')
  else: cmd=target(start+tick,mode)
  phase+=increment
  if cond=='delay40':
   queue.append(cmd.copy())
   cmd=queue[max(0,len(queue)-3)]
  if prev_cmd is not None:max_jump=max(max_jump,float(np.max(np.abs(cmd-prev_cmd))))
  prev_cmd=cmd.copy()
  d.ctrl[::2]=cmd
  if trace and tick>=400 and tick%2==0:
   u=axis(d.qpos[25:])@d.xmat[1].reshape(3,3)
   if np.linalg.norm(u[:2])>.5:ref.append([float((start+tick)%48),float(2*math.atan2(u[1],u[0]))])
  for j in range(4):
   m.dof_frictionloss[:22]=dynamic+diff*np.exp(-((d.qvel[:22]/speed)**2))
   if cond=='tap' and tick==500 and j==0: d.xfrc_applied[-1,0]=(.004/dt)*(1 if seed%2 else -1)
   else: d.xfrc_applied[-1]=0.
   mujoco.mj_step(m,d)
   if d.warning.number.any() or not np.isfinite(d.qpos).all():
    return dict(mode=mode,seed=seed,cond=cond,passed=False,turns=0.,failure='warning',tick=tick,trace=[])
   if not touched:
    c=d.contact; hand=(m.geom_bodyid[c.geom]!=0).all(axis=1);touched=bool((hand&(c.geom==pen).any(axis=1)&(c.dist<=0)).any())
   u=axis(d.qpos[25:]);bottom=d.qpos[24]-r*math.sqrt(max(0,1-u[2]**2))-half*abs(u[2]);min_margin=min(min_margin,bottom)
   if bottom<=0:
    return dict(mode=mode,seed=seed,cond=cond,passed=False,turns=abs(turns)/(2*np.pi),failure='floor',tick=tick,max_jump=max_jump,trace=[])
   turns+=prev[0]*u[1]-prev[1]*u[0];prev=u
 result=abs(turns)/(2*np.pi)
 return dict(mode=mode,seed=seed,cond=cond,passed=bool(touched and result>=10),turns=result,failure=None if touched and result>=10 else 'score',tick=3000,min_margin=min_margin,max_jump=max_jump,trace=ref if touched and result>=10 else [])
def main():
 p=argparse.ArgumentParser();p.add_argument('--modes',nargs='+',required=True);p.add_argument('--conditions',nargs='+',default=['nominal']);p.add_argument('--seed',type=int,required=True);p.add_argument('--count',type=int,required=True);p.add_argument('--workers',type=int,default=8);p.add_argument('--out',required=True);p.add_argument('--trace',action='store_true');a=p.parse_args()
 jobs=list(itertools.product(a.modes,range(a.seed,a.seed+a.count),a.conditions,[a.trace]))
 with open(a.out,'x') as f,ProcessPoolExecutor(max_workers=a.workers) as ex:
  for r in ex.map(run,jobs,chunksize=1):
   f.write(json.dumps(r)+'\n');f.flush();print(r['mode'],r['cond'],r['seed'],r['passed'],round(r['turns'],2),flush=True)
if __name__=='__main__':main()
