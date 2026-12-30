import json,collections,hashlib,subprocess,sys,time
from pathlib import Path
root=Path(__file__).parent
def read(name):return [json.loads(x) for x in (root/name).read_text().splitlines() if x.strip()]
def chosen(mode_results,conds):
 tab={}
 for r in mode_results:
  if r['cond'] in conds:
   w,n=tab.get(r['mode'],(0,0));tab[r['mode']]=(w+int(r['passed']),n+1)
 assert len(set(n for w,n in tab.values()))==1,tab
 return tab
deadline=time.time()+1800
for file,n in [('dev_one_look.jsonl',160),('dev_feedback.jsonl',144),('dev_tap_controls.jsonl',32)]:
 while len(read(file))<n:
  if time.time()>deadline:raise TimeoutError(file)
  time.sleep(5)
 assert len(read(file))==n
one=chosen(read('dev_one_look.jsonl'),{'nominal','thick'})
feedback=chosen(read('dev_feedback.jsonl'),{'nominal','thick','tap'})
# Candidate selection on dev only. Baseline wins ties for primary claims; retain highest scoring smooth candidate for comparative report.
ranks={'baseline':0,'clip':1,'ramp_2':2,'ramp_4':3,'ramp_6':4}
best_one=max(one,key=lambda x:(one[x][0],-ranks[x]))
smooth=max((x for x in one if x.startswith('ramp')),key=lambda x:(one[x][0],-float(x.split('_')[-1])))
fb=max(feedback,key=lambda x:(feedback[x][0],-float(x.split('_')[-1])))
freeze={'one_look_dev':one,'feedback_dev':feedback,'one_look_winner':best_one,'smooth_comparator':smooth,'feedback_candidate':fb,'phase_reference':json.loads((root/'reference_phase.json').read_text()),'sha256':{x:hashlib.sha256((root/x).read_bytes()).hexdigest() for x in ['run.py','protocol.json','reference_phase.json','dev_one_look.jsonl','dev_feedback.jsonl','dev_tap_controls.jsonl','reference/scene.npz','reference/365b.py']}}
with open(root/'freeze.json','x') as f:json.dump(freeze,f,indent=2)
print('FROZEN',json.dumps(freeze),flush=True)
# Same drop seeds and conditions for all comparators. Feedback sees additional state, so report separate capability comparison, not original one-look leaderboard.
def call(args):
 subprocess.run([sys.executable,'run.py',*args],cwd=root,check=True)
call(['--modes','baseline',smooth,fb,'--conditions','nominal','thick','--seed','845230','--count','128','--out','official_cpu_bank.jsonl','--workers','8'])
call(['--modes','baseline',smooth,fb,'--conditions','mass25','friction70','tap','delay40','limited','--seed','902100','--count','64','--out','disturbance_bank.jsonl','--workers','8'])
call(['--modes','baseline',smooth,fb,'--conditions','nominal','thick','--seed','902100','--count','64','--out','replication_bank.jsonl','--workers','8'])
print('ALL BANKS COMPLETE',flush=True)
