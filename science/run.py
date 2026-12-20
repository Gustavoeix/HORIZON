import time,sys,tempfile,subprocess,json,os
from concurrent.futures import ThreadPoolExecutor
arms='D C policy induced memory analogy lemma invariant adapt'.split()
def case(i):
 k,n=divmod(i,4)
 a,b='A','B'
 c=[['subset',a,b]]
 for j in range(n+1):
  f='f'+str(j)
  if k<2:
   op=['image','preimage'][k]
   a,b=[op,f,a],[op,f,b]
   g=['subset',a,b]
  if k==2:
   if not j:c=[['P']];g=c[0]
   c.append([f]);g=['and',g,[f]]
  if k==3:
   if not j:c=[['compact',a]]
   c.append(['continuous_on',f,a]);a=['image',f,a];g=['compact',a]
  if k==4:
   if not j:c=[['le','A','B']]
   c.append(['le',b,f]);b=f;g=['le','A',b]
  if k==5:
   c.append(['subset',a,f]);b=['intersection',b,f];g=['subset',a,b]
 return dict(goal=g,context=c,budget=12,action=dict(variables=['x','y'],actions=[dict(matrix=[[1,0],[0,1]],offset=[1,-1])],initial=[0,0],source='probe'))
def worker(arm,i):
 from nous import discovery as d,grounding as h,representation as r
 from nous.harness import invoke
 if arm in ('C','policy'):
  d.artifact('release/training.json.gz').update(coarse={},fine={})
  d.artifact('deep/cost.json.gz').update(support={},values={})
  h.artifact('binder-model.json.gz')['weights']={}
 if arm in ('C','induced'):d.instantiate=lambda *a:[]
 if arm in ('C','memory'):
  original=h.artifact
  h.artifact=lambda f: [] if f.startswith('associations') else original(f)
 if arm in ('C','analogy'):r.analogy=lambda *a:[]
 if arm=='lemma':
  d.bridges=h.bridges=lambda *a:[]
  propose=d.propose
  d.propose=lambda x:dict(propose(x),lemmas=[])
 if arm=='invariant':h.synthesize=lambda *a:[]
 with tempfile.TemporaryDirectory() as root:
  invoke('NOUS INIT',dict(checkpoint=arm not in ('C','memory')),root)
  req=dict(case(i),adapt=arm!='adapt')
  t=time.perf_counter();u=time.process_time()
  z=invoke('NOUS DISCOVER',req,root)
  p=z['derivation'];a=z['grounding']
  print(json.dumps(dict(wall=time.perf_counter()-t,cpu=time.process_time()-u,status=z['status'],expanded=p['expanded'],obstacles=len(p['obstacles']),lemmas=len(a.get('lemmas',[])),inv=len(a.get('invariants',[])),routes=[[y['operator'] for y in x['routes']] for x in p['nodes']],review=p['review'])))
def run(pair):
 a,i=pair
 try:
  z=subprocess.run([sys.executable,'-B','-m','science.run',a,str(i)],capture_output=True,text=True,timeout=60,env=dict(os.environ,PYTHONHASHSEED='756'))
  v=json.loads(z.stdout) if not z.returncode else dict(error=z.stderr[-600:])
 except subprocess.TimeoutExpired:v=dict(error='timeout')
 return json.dumps(dict(arm=a,i=i,**v))
if __name__=='__main__':
 if len(sys.argv)>1:worker(sys.argv[1],int(sys.argv[2]))
 else:
  with ThreadPoolExecutor(3) as pool,open('science/local.jsonl','x') as out:
   for line in pool.map(run,[(a,i) for i in range(24) for a in arms]):print(line,file=out,flush=True)
