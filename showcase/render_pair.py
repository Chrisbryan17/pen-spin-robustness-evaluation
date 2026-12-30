"""Visual-only replay of a frozen benchmark, identical physics and exact score checks."""
import os
os.environ.setdefault("MUJOCO_GL","egl")
os.environ.setdefault("MESA_SHADER_CACHE_DISABLE","true")
os.environ.setdefault("LP_NUM_THREADS","2")
import sys, argparse, math, json, subprocess
from pathlib import Path
import numpy as np
import mujoco
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import run

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(__file__).resolve().parent
FPS=30
W,H=1280,720
PANEL_W,PANEL_H=612,476
COLORS={"bg":"#090f19","panel":"#131923","muted":"#9aaabf","fg":"#f9fafb","amber":"#ffc15c","red":"#ff727c","green":"#55e8ad","line":"#27374b"}
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def font(size,bold=False): return ImageFont.truetype(BOLD if bold else FONT,size)
F={k:font(v,b) for k,v,b in [('tag',17,True),('headline',33,True),('panel',24,True),('small',17,False),('metric',25,True),('smallbold',17,True),('time',21,True)]}
def text(draw,xy,s,kind='small',fill=None,anchor=None):
    draw.text(xy,s,font=F[kind],fill=fill or COLORS['fg'],anchor=anchor)
def sim(seed,mode):
    m=mujoco.MjModel.from_binary_path('hand.mjb',{'hand.mjb':run.models['mjb']})
    d=mujoco.MjData(m)
    pen=np.flatnonzero(m.geom_bodyid==m.nbody-1)[0];r,half=m.geom_size[pen,:2]
    m.actuator_forcelimited[:]=True;m.actuator_forcerange[:]=[-1.,1.]
    m.dof_frictionloss[:22]=run.static
    eye=run.official.drop(m,d,seed);phase=run.phase0(eye)
    intro,loop=run.base(eye);assert not intro and len(loop)==48
    prev=run.axis(d.qpos[25:]);turns=0.;touched=False
    qp=[d.qpos.copy()]; ts=[0.]; sc=[0.]; failure=None
    for tick in range(3000):
        d.ctrl[::2]=np.asarray(loop[tick%48]) if mode=='baseline' else run.target(phase+tick,'ramp_4')
        for j in range(4):
            m.dof_frictionloss[:22]=run.dynamic+run.diff*np.exp(-((d.qvel[:22]/run.speed)**2))
            d.xfrc_applied[-1]=0.
            mujoco.mj_step(m,d)
            qp.append(d.qpos.copy());ts.append(float(d.time))
            if d.warning.number.any() or not np.isfinite(d.qpos).all():
                failure='warning';sc.append(0.);break
            if not touched:
                c=d.contact;hand=(m.geom_bodyid[c.geom]!=0).all(axis=1);touched=bool((hand&(c.geom==pen).any(axis=1)&(c.dist<=0)).any())
            u=run.axis(d.qpos[25:]);bottom=d.qpos[24]-r*math.sqrt(max(0,1-u[2]**2))-half*abs(u[2])
            if bottom<=0:
                failure='floor';sc.append(abs(turns)/(2*np.pi));break
            turns+=prev[0]*u[1]-prev[1]*u[0];prev=u;sc.append(abs(turns)/(2*np.pi))
        if failure:break
    score=abs(turns)/(2*np.pi)
    passed=bool(touched and not failure and score>=10)
    return {'qpos':np.array(qp),'times':np.array(ts),'scores':np.array(sc),'score':score,'pass':passed,'failure':failure or (None if passed else 'score'),'tick':tick if failure else 3000,'eye':np.array(eye)}

def setup_visual():
    m=mujoco.MjModel.from_binary_path('hand.mjb',{'hand.mjb':run.models['mjb']})
    d=mujoco.MjData(m)
    m.vis.global_.offwidth=PANEL_W;m.vis.global_.offheight=PANEL_H
    m.vis.headlight.ambient[:]=.5;m.vis.headlight.diffuse[:]=.8;m.vis.headlight.specular[:]=.3
    m.geom_rgba[0]=[.065,.09,.13,1];m.geom_rgba[1:-1]=[.72,.80,.88,1];m.geom_rgba[-1]=[1,.55,.04,1]
    r=mujoco.Renderer(m,height=PANEL_H,width=PANEL_W)
    return m,d,r

def camera(t,fail_time):
    # The same camera for both hands. Visual-only pullback around initial drop and baseline floor contact.
    e=lambda x: np.clip(x,0.,1.)**2*(3-2*np.clip(x,0.,1.))
    intro=1-float(e((t-.28)/.65))
    around=float(e((t-(fail_time-1.0))/.65)) if t<fail_time else 1-float(e((t-fail_time-.5)/1.5))
    wide=max(intro,around)
    c=mujoco.MjvCamera();c.lookat[:]=[-.077,0,.12+.10*intro];c.distance=.38+.39*intro+.22*around*(1-intro);c.azimuth=27;c.elevation=-40
    return c

def frame_times(case):
    # Keep actual catch and the critical failure interval at real time. Label every accelerated span.
    segments=[(0.,10.,1),(10.,60.,5)] if case=='early' else [(0.,2.,1),(2.,40.,4),(40.,49.,1),(49.,60.,4)]
    a=[]
    for x,y,s in segments:
        n=round((y-x)/s*FPS)
        a.extend((min(y,x+i*s/FPS),s) for i in range(n))
    a.extend([(60.,0)]*round(2.5*FPS))
    return a

def main():
    ap=argparse.ArgumentParser();ap.add_argument('case',choices=['early','late']);ap.add_argument('--preview',action='store_true');a=ap.parse_args()
    seed,bank=(910002,'force_confirm_bank.jsonl') if a.case=='early' else (902100,'disturbance_bank.jsonl')
    expected={r['mode']:r for r in map(json.loads,(ROOT/bank).read_text().splitlines()) if r['seed']==seed and r['cond']=='limited' and r['mode'] in ['baseline','ramp_4']}
    traces=[sim(seed,mode) for mode in ['baseline','ramp_4']]
    assert np.array_equal(traces[0]['eye'],traces[1]['eye'])
    assert np.array_equal(traces[0]['qpos'][0],traces[1]['qpos'][0])
    for mode,tr in zip(['baseline','ramp_4'],traces):
        saved=expected[mode]; assert abs(tr['score']-saved['turns'])<1e-10,(mode,tr['score'],saved);assert tr['pass']==saved['passed'] and tr['tick']==saved['tick'] and tr['failure']==saved['failure'],(mode,tr,saved)
        print('MATCH',mode,seed,tr['score'],tr['tick'],tr['failure'],flush=True)
    failure_time=traces[0]['times'][-1]
    m,d,r=setup_visual()
    name=f"PenSpin-{a.case.capitalize()}-Paired-Replay.mp4"
    dest=OUT/name
    frames=frame_times(a.case)
    if a.preview: frames=[(0,1),(3,1),(failure_time+.15,1),(60,0)]
    else:
        proc=subprocess.Popen(['ffmpeg','-y','-hide_banner','-loglevel','error','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart','-threads','2',str(dest)],stdin=subprocess.PIPE)
    cache=[None,None]
    for frame,(t,speed) in enumerate(frames):
        img=Image.new('RGB',(W,H),COLORS['bg']);draw=ImageDraw.Draw(img)
        text(draw,(24,12),'CPU MUJOCO  /  MATCHED PAIR', 'tag',COLORS['amber'])
        text(draw,(24,35),'Same drop. Same hand. Same force limit.', 'headline')
        text(draw,(1256,15),f'SEED {seed}  •  1 N·m / actuator', 'smallbold',COLORS['muted'],anchor='ra')
        cam=camera(t,failure_time)
        for side,(tr,label,c_status) in enumerate(zip(traces,['ORIGINAL 365-BYTE POLICY','FOUR-FRAME SMOOTHING'],[COLORS['red'],COLORS['green']])):
            x=16+side*636; y=117
            draw.rounded_rectangle((x,y-32,x+PANEL_W,y+PANEL_H+47),radius=13,fill=COLORS['panel'],outline=COLORS['line'],width=2)
            text(draw,(x+12,y-26),label,'panel')
            idx=min(int(np.searchsorted(tr['times'],t,'right')-1),len(tr['times'])-1);idx=max(0,idx)
            # Preserve terminal state, while displaying the same current camera for both.
            cam_key=round(cam.distance,8),tuple(np.round(cam.lookat,8))
            key=(idx,cam_key)
            if cache[side] is None or cache[side][0]!=key:
                d.qpos[:]=tr['qpos'][idx];d.qvel[:]=0.;mujoco.mj_forward(m,d)
                r.update_scene(d,camera=cam);cache[side]=(key,Image.fromarray(r.render().copy()))
            img.paste(cache[side][1],(x,y))
            draw=ImageDraw.Draw(img)
            done=t>=tr['times'][-1]-1e-8
            status=('PASS • 60 s' if tr['pass'] else f'FAIL • FLOOR AT {failure_time:.2f} s') if done else 'RUNNING'
            color=c_status if done else COLORS['muted']
            text(draw,(x+12,y+PANEL_H+10),status,'smallbold',color)
            text(draw,(x+PANEL_W-12,y+PANEL_H+8),f"{tr['scores'][idx]:.2f} turns",'metric',COLORS['fg'],anchor='ra')
        draw.line((16,654,1264,654),fill=COLORS['line'],width=1)
        text(draw,(24,664),f'SIM {t:05.2f}s / 60s  •  '+(f'{speed}× speed' if speed else 'COMPLETE'),'time')
        text(draw,(1256,664),'128 paired drops at 1 N·m:  14.8% → 89.1%', 'metric',COLORS['green'],anchor='ra')
        text(draw,(24,699),'Illustrative baseline-fail / smoothing-pass seed; original floor-contact state freezes. Visual recoloring only.', 'small',COLORS['muted'])
        if a.preview:img.save(OUT/f'{a.case}-preview-{frame}.png')
        else:
            proc.stdin.write(img.tobytes())
            if frame%120==0:print('FRAME',frame,'/',len(frames),flush=True)
    r.close()
    if not a.preview:
        proc.stdin.close(); assert proc.wait()==0
        receipt={'seed':seed,'bank':bank,'selection':'lowest seed with baseline failure and ramp_4 success in the selected frozen bank','force_cap_nm_per_actuator':1,'video':name,'frames':len(frames),'fps':FPS,'replay':[{'mode':mode,'score':tr['score'],'pass':tr['pass'],'tick':tr['tick'],'failure':tr['failure'],'terminal_sim_seconds':float(tr['times'][-1])} for mode,tr in zip(['baseline','ramp_4'],traces)],'visual_only':'render independent model state; recolor; same synchronized camera; baseline frozen at terminal; timestamps and acceleration labeled'}
        (OUT/f'{a.case}-replay-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print('COMPLETE',name,flush=True)
if __name__=='__main__':main()
