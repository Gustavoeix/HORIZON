import json,tempfile,math,itertools as it,re,gzip,hashlib
from pathlib import Path
from nous.harness import invoke
from nous.discovery import artifact,substitute
from nous.semantic import execute
from nous.ground_rules import rules,infer,fill
from nous.contracts import instantiate
from nous.deep_induction import instantiate as cut,skeleton
from science.run import case
from sympy import symbols,expand
out={}
def save():Path('science/audit.json').write_text(json.dumps(out,indent=1,ensure_ascii=False))
with tempfile.TemporaryDirectory() as root:
 def cmd(k,**kw):return invoke('NOUS '+k,kw,root)
 out['check']=cmd('CHECK')
 cmd('INIT')
 d=case(16)
 z=cmd('DISCOVER',**d,degree=2,map=['f','x','y'])
 out['session']=dict(cache=cmd('DISCOVER',**d,degree=2,map=['f','x','y'])['cache_hit'],resume=list(cmd('PERSISTENCE RESUME')),status=z['status'],lemmas=z['grounding']['lemmas'],objects=z['grounding']['concepts'])
 x,y=symbols('x y')
 results=[]
 for item in z['grounding']['invariants']+z['lift']['candidates']:
  if item['kind'] not in ('conservation','quadratic'):continue
  a,b=item.get('linear',item.get('coefficients'))
  p=a*x+b*y+sum(c*(x,y)[i]*(x,y)[j] for i,j,c in item.get('products',[]))
  results.append([str(p),str(expand(p.subs({x:x+1,y:y-1})-p))])
 out['invariants']=results
 out['capture']=substitute(['forall','y','T',['P','x','y']],'x','y')
 for name,goal,ctx in [('conflict',['subset','f','A'],[['injective','f'],['subset','f','A']]),('fresh',['forall','x','T',['P','x']],[['P','x']]),('empty',['exists','x','T',['P','x']],[]),('wrong_direction',['subset','A','B'],[['subset',['image','f','A'],['image','f','B']]])]:
  w=cmd('DISCOVER',goal=goal,context=ctx,budget=12)
  out[name]=[w['status'],w['grounding']['types']]
save()
for n in (100,200):
 with tempfile.TemporaryDirectory() as root:
  invoke('NOUS INIT',dict(papers=n),root);out[str(n)]='restored'
for path in ['release/training','deep/cost','grounding/binder-model','deep/model','semantic/experimental','checkpoints/756']:
 b=artifact(path+'.json.gz')
 def floats(t):
  if isinstance(t,float):yield t
  if isinstance(t,(dict,list)):
   for v in (t.values() if isinstance(t,dict) else t):yield from floats(v)
 nums=list(floats(b));out[path]=[len(nums),sum(not math.isfinite(v) for v in nums)]
model=artifact('semantic/experimental.json.gz')
out['relations']={}
U=range(3)
orders=[]
for mask in range(512):
 le={(a,b) for a,b in it.product(U,repeat=2) if mask>>(3*a+b)&1}
 if all((a,a) in le for a in U) and all((a,d) in le for a,b in le for c,d in le if b==c):
  orders.append({'<=':le,'=':{(a,a) for a in U},'<':{(a,b) for a,b in le if (b,a) not in le}})
out['preorders']=len(orders)
for k,r in model['catalog'].items():
 rel=r['relations'];s='abcdefghi'
 parts=[s[i]+' '+op+' '+s[i+1] for i,op in enumerate(rel)]
 q=dict(chain=s[0]+''.join(x[1:] for x in parts),order='R',premises=[dict(statement=p,order='R',source='input') for p in parts])
 try:
  w=execute(q,{**model,'catalog':{k:r}})
  ok=w['residual'][1]==[r['conclusion']]
 except Exception as e:ok=str(e)
 errors=0
 for m in orders:
  reach=m[rel[0]]
  for op in rel[1:]:reach={(x,y) for x,b in reach for c,y in m[op] if b==c}
  errors+=len(reach-m[r['conclusion']])
 out['relations'][k]=[ok,errors]
save()
for mode,specs in [('manual',rules),('derived',artifact('release/contracts.json.gz')['schemas'])]:
 out[mode]={}
 for name,r in specs.items():
  env={x:x[1:] for x in re.findall(r'\?\w+',str([r['target'],r['premises']]))}
  g=fill(r['target'],env);c=fill(list(r['premises']),env)
  rows=list(infer(g,c,{})) if mode=='manual' else list(instantiate({name:r},g,c))
  out[mode][name]=dict(match=any(t['operator'] in (name,'source:'+name) and not t['open'] and t['explicit']==c for t in rows),domain=r.get('domain',r.get('guards')),target=g,premises=c)
save()
count=bad=0
for n,m in it.product(range(4),repeat=2):
 X,Y=range(n),range(m)
 sets=lambda X:[set(t) for j in range(len(X)+1) for t in it.combinations(X,j)]
 for f in it.product(Y,repeat=n):
  im=lambda A:{f[i] for i in A}
  pre=lambda B:{i for i in X if f[i] in B}
  for op,D,guard in [(im,X,len(set(f))==n),(pre,Y,set(f)==set(Y))]:
   reflect=True
   for A,B in it.product(sets(D),repeat=2):
    count+=1
    if A<=B and not op(A)<=op(B):bad+=1
    if op(A)<=op(B) and not A<=B:reflect=False
    if op==im:bad+=((im(A)<=im(B))!=(A&pre(im(B))<=B))
    else:bad+=((pre(A)<=pre(B))!=(A&im(X)<=B))
   bad+=reflect!=guard
  for A,B in it.product(sets(X),sets(Y)):bad+=((im(A)<=B)!=(A<=pre(B)))
out['maps']=[count,bad]
out['programs']={}
refs={}
for k,p in artifact('deep/programs.json.gz').items():
 steps=p['steps'];z=cut(p,dict(claims=[['P'+str(i)] for i in range(len(steps))]))
 out['programs'][k]=dict(open=len(z['obligations']),ordered=all(all(0<=j<i for j in v['dependencies']) for i,v in enumerate(z['obligations'])),matches=0,total=len(p['origins']))
 for j,i in p['origins']:refs.setdefault(j,[]).append((i,k,steps))
for path in sorted(Path('deep').glob('graph-*.json.gz')):
 for g in json.load(gzip.open(path)):
  for i,k,steps in refs.get(g['index'],[]):out['programs'][k]['matches']+=skeleton(g['nodes'],i)==steps
save()
