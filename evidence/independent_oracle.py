import random,json,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
root=Path(sys.argv[1]);script=root/'.claude/skills/interval-overlap-join-audit/scripts/audit.py'
if not script.exists():script=next(root.rglob('audit.py'))
rng=random.Random(313131)
def fmt(v):
 return f'{v/10:.1f}'
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'case.json'
 for trial in range(40):
  left=[dict(id='L0',start='-1.0',end='1.0'),dict(id='L1',start='10.0',end='11.0')]
  right=[dict(id='R0',start='0.0',end='2.0'),dict(id='R1',start='11.0',end='12.0')]
  for prefix,records in [('L',left),('R',right)]:
   for i in range(2,rng.randint(4,7)):
    lo=rng.randint(-50,50);hi=lo+rng.randint(1,20)
    records.append(dict(id=prefix+str(i),start=fmt(lo),end=fmt(hi)))
  pairs=[]
  for l in left:
   for r in right:
    start=max(Fraction(l['start']),Fraction(r['start']));end=min(Fraction(l['end']),Fraction(r['end']))
    if start<end:
     pairs.append(dict(left_id=l['id'],right_id=r['id'],start=fmt(int(start*10)),end=fmt(int(end*10))))
  rng.shuffle(pairs)
  base=dict(left=left,right=right,claims=pairs)
  for mode,expected in [('base',0),('missing',2),('duplicate',1),('wrong_span',1),('touching',1),('unknown_id',1)]:
   x=json.loads(json.dumps(base))
   if mode=='missing':x['claims'].pop()
   if mode=='duplicate':x['claims'].append(x['claims'][0])
   if mode=='wrong_span':
    target=next(c for c in x['claims'] if c['left_id']=='L0' and c['right_id']=='R0')
    target['end']='0.5'
   if mode=='touching':x['claims'].append(dict(left_id='L1',right_id='R1',start='11.0',end='11.1'))
   if mode=='unknown_id':x['claims'].append(dict(left_id='missing',right_id='R0',start='0',end='1'))
   p.write_text(json.dumps(x))
   args=[sys.executable,str(script),str(p)]
   r=subprocess.run(args,capture_output=True,text=True)
   assert r.returncode==expected,(trial,mode,expected,r.returncode,r.stdout,r.stderr)
   result=json.loads(r.stdout)
   assert result['expected_count']==len(pairs)
   assert result['claim_count']==len(x['claims'])
   actual_pairs={(c['left_id'],c['right_id']):(Fraction(c['start']),Fraction(c['end'])) for c in pairs}
   seen={(c['left_id'],c['right_id']) for c in x['claims']}
   missing={(tuple(c['pair'])):(Fraction(c['start']),Fraction(c['end'])) for c in result['missing']}
   assert missing=={k:v for k,v in actual_pairs.items() if k not in seen}
   r2=subprocess.run(args,capture_output=True,text=True)
   assert (r.returncode,r.stdout,r.stderr)==(r2.returncode,r2.stdout,r2.stderr)
   print(json.dumps([trial,mode,expected,json.loads(r.stdout)],sort_keys=True))
