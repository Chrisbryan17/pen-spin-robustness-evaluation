import json,collections,hashlib,math
from pathlib import Path
import numpy as np
root=Path(__file__).parent
f=json.loads((root/'freeze.json').read_text())
for p,h in f['sha256'].items():assert hashlib.sha256((root/p).read_bytes()).hexdigest()==h,p
modes=['baseline',f['smooth_comparator'],f['feedback_candidate']]
banks={'official_cpu_bank':(['nominal','thick'],range(845230,845358)),'disturbance_bank':(['mass25','friction70','tap','delay40','limited'],range(902100,902164)),'replication_bank':(['nominal','thick'],range(902100,902164)), 'force_confirm_bank':(['limited'],range(910000,910064)), 'force_sweep_bank':(['limited_0.75','limited_1.25'],range(920000,920032))}
out={'freeze':f,'banks':{}}
def wilson(k,n):
 z=1.959963984540054;ph=k/n;d=1+z*z/n;c=(ph+z*z/(2*n))/d;r=z*math.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/d
 return [max(0,c-r),min(1,c+r)]
def paired_ci(delta):
 rng=np.random.default_rng(20261230);b=delta[rng.integers(0,len(delta),(20000,len(delta)))].mean(axis=1)
 return [float(x) for x in np.quantile(b,[.025,.975])]
for name,(conds,seeds) in banks.items():
 rows=[json.loads(x) for x in (root/(name+'.jsonl')).read_text().splitlines()]
 index={}
 for r in rows:
  k=(r['mode'],r['cond'],r['seed']);assert k not in index,k;index[k]=r
  assert type(r['passed'])==bool and math.isfinite(r['turns']) and r['turns']>=0
  if r['passed']:assert r['tick']==3000 and r['turns']>=10 and r['failure'] is None
 expected={(m,c,s) for m in modes for c in conds for s in seeds}
 assert index.keys()==expected,(name,len(index),len(expected))
 b={}
 for c in conds:
  b[c]={}
  ref=np.array([index['baseline',c,s]['passed'] for s in seeds],int)
  for m in modes:
   rr=[index[m,c,s] for s in seeds];v=np.array([r['passed'] for r in rr],int);delta=v-ref
   k=int(v.sum());n=len(v);win=int((delta==1).sum());loss=int((delta==-1).sum());discordant=win+loss
   p=min(1.,2*sum(math.comb(discordant,i) for i in range(min(win,loss)+1))/2**discordant) if discordant else 1.
   b[c][m]={'passes':k,'trials':n,'rate':k/n,'wilson_ci':wilson(k,n),'mean_turns':float(np.mean([r['turns'] for r in rr])),'paired_difference':float(delta.mean()),'paired_bootstrap_ci':paired_ci(delta),'paired_win':win,'paired_loss':loss,'mcnemar_exact_p':p,'failure_classes':dict(collections.Counter(r['failure'] for r in rr if not r['passed']))}
 out['banks'][name]=b
(root/'audit_result.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
