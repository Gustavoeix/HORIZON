"""Supplemental controls. Not held-out benchmark cases."""
import json,itertools as it,tempfile
from nous import discovery
from nous.harness import invoke
from nous.deep import goals
from nous.ground_rules import synthesize
from sympy import Matrix
from collections import Counter
out={}
# Check actual direction of the two contracts, separately from invalid guard equivalences.
for n,m in it.product(range(4),repeat=2):
 X,Y=range(n),range(m)
 sets=lambda X:[set(t) for j in range(len(X)+1) for t in it.combinations(X,j)]
 for f in it.product(Y,repeat=n):
  im=lambda A:{f[i] for i in A}
  pre=lambda B:{i for i in X if f[i] in B}
  for op,D,guard,name in [(im,X,len(set(f))==n,'image'),(pre,Y,set(f)==set(Y),'preimage')]:
   counts=out.setdefault(name,Counter())
   for a,b in it.product(sets(D),repeat=2):
    q=(a&pre(im(b))<=b) if name=='image' else (a-im(X)<=b)
    counts['pairs']+=1
    counts['unconditional_converse_errors']+=int(op(a)<=op(b) and not a<=b)
    counts['contract_errors']+=int((op(a)<=op(b) and q)!=(a<=b))
    counts['guarded_errors']+=int(guard and op(a)<=op(b) and not a<=b)
    counts['forward_errors']+=int(a<=b and not op(a)<=op(b))
   counts['universal_errors']+=int(guard!=all(not op(a)<=op(b) or a<=b for a,b in it.product(sets(D),repeat=2)))
  counts['adjunction_errors']+=sum((im(a)<=b)!=(a<=pre(b)) for a,b in it.product(sets(X),sets(Y)))
out['forms']={}
for op,g in [('strengthen',['nat_induction','P','a']),('descent',['forall_nat','P']),('compact_cover',['finite_subcover','X','U']),('quotient',['forall_quotient','q','P']),('set_ext',['eq','A','B']),('indicator',['eq',['indicator','A','f','x'],['app','f','x']])]:
 out['forms'][op]=goals(op,g,{})
out['derived']={}
original=discovery.instantiate
for k,r in json.load(open('science/audit.json'))['derived'].items():
 row={}
 for arm in ['full','minus','drop']:
  discovery.instantiate=(lambda *args:[]) if arm=='minus' else original
  with tempfile.TemporaryDirectory() as t:
   req=dict(goal=r['target'],context=r['premises'][int(arm=='drop'):],budget=12)
   z=invoke('NOUS DISCOVER',req,t)
   row[arm]=[z['status'],len(z['derivation']['review'])]
 out['derived'][k]=row
discovery.instantiate=original
c=Counter()
for values in it.product([-1,0,1],repeat=6):
 a=[list(values[:2]),list(values[2:4])];b=list(values[4:])
 system=dict(variables=['x','y'],actions=[dict(matrix=a,offset=b)],source='grid')
 for t in synthesize(system):
  c[t['kind']]+=1
  if t['kind']=='conservation':
   v=Matrix(t['coefficients'])
   c['invalid']+=int(Matrix(a).T*v!=v or Matrix(b).dot(v)!=0)
out['grid']=c
json.dump(out,open('science/control.json','w'),indent=1)
