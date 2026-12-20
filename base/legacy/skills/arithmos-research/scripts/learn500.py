"""Small trainable graph neural network and value/policy heads.
No external dependencies, model-weight changes, or production learning from
synthetic fixtures. All scores advisory. Mission split avoids temporal leakage.
"""
import argparse,hashlib,json,math,random,re
from collections import Counter
from pathlib import Path
import proofsearch as S
import strategy491 as ST
import search500 as DS

DIM=16
HIDDEN=12
ACTIONS=DS.POLICIES
VERSION=1
SCOPE='Small local trainable ranking model; not an LLM, not evidence of improved research ability.'

def need(ok,msg):
    if not ok:raise ValueError(msg)

def token_features(s):
    out=[0.0]*DIM
    for x in re.findall(r'[A-Za-z0-9_]+',s.lower())[:128]:
        h=int.from_bytes(hashlib.sha256(x.encode()).digest()[:4],'big');out[h%DIM]+=1 if h&1 else -1
    z=max(1,math.sqrt(sum(v*v for v in out)));return [v/z for v in out]

def graph_features(problem):
    root,*_=S.parse_problem(problem);fs=list(root.assumptions)+[root.goal];nodes=fs[:48] if len(fs)<=48 else fs[:47]+[root.goal]
    x=[token_features(S.canonical(f)) for f in nodes];keys=[{k for g in S.subformulas(f) if (k:=DS.alpha_sub(g)) is not None} for f in nodes];edges=[]
    for i in range(len(nodes)):
        for j in range(i):
            if keys[i]&keys[j]:edges.append([i,j])
    return dict(features=x,edges=edges)

def read_graph(g):
    S.keys(g,('features','edges'));x=g['features'];need(isinstance(x,list) and 1<=len(x)<=48,'graph nodes');need(all(isinstance(r,list) and len(r)==DIM and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=2 for v in r) for r in x),'graph features')
    adj=[set() for _ in x];need(isinstance(g['edges'],list) and len(g['edges'])<=1128,'edges')
    for i,j in g['edges']:
        S.integer(i,0,len(x)-1,'node');S.integer(j,0,len(x)-1,'node');need(i!=j and j not in adj[i],'duplicate/loop');adj[i].add(j);adj[j].add(i)
    m=[[sum(x[j][k] for j in sorted(a))/max(1,len(a)) for k in range(DIM)] for a in adj]
    return x,m

def matrix(rng,n,d):return [[rng.uniform(-.15,.15) for _ in range(d)] for _ in range(n)]
def init(seed=0):
    S.integer(seed,0,2**32-1,'seed');r=random.Random(seed)
    return dict(version=VERSION,self_w=matrix(r,HIDDEN,DIM),message_w=matrix(r,HIDDEN,DIM),bias=[0.0]*HIDDEN,value_w=matrix(r,1,HIDDEN)[0],value_bias=0.0,policy_w=matrix(r,len(ACTIONS),HIDDEN),policy_bias=[0.0]*len(ACTIONS))

def validate(m):
    S.keys(m,('version','self_w','message_w','bias','value_w','value_bias','policy_w','policy_bias'));need(m['version']==VERSION,'model version')
    def v(x,n):need(isinstance(x,list) and len(x)==n and all(type(y) in (int,float) and math.isfinite(y) and abs(y)<=100 for y in x),'invalid weights')
    for k in ('self_w','message_w'):
        need(len(m[k])==HIDDEN,'hidden width');[v(r,DIM) for r in m[k]]
    v(m['bias'],HIDDEN);v(m['value_w'],HIDDEN);v([m['value_bias']],1);need(len(m['policy_w'])==len(ACTIONS),'policy width');[v(r,HIDDEN) for r in m['policy_w']];v(m['policy_bias'],len(ACTIONS))
    return m

def dot(x,y):return sum(a*b for a,b in zip(x,y))
def sigmoid(x):return 1/(1+math.exp(-max(-50,min(50,x))))
def forward(m,g):
    x,a=read_graph(g);hs=[[math.tanh(dot(w,u)+dot(v,z)+b) for w,v,b in zip(m['self_w'],m['message_w'],m['bias'])] for u,z in zip(x,a)]
    h=[sum(row[j] for row in hs)/len(hs) for j in range(HIDDEN)]
    val=sigmoid(dot(m['value_w'],h)+m['value_bias']);logits=[dot(w,h)+b for w,b in zip(m['policy_w'],m['policy_bias'])];ex=[math.exp(l-max(logits)) for l in logits];probs=[e/sum(ex) for e in ex]
    return val,probs,h,hs,x,a

def predict(model,graph):
    m=validate(model);val,p,*_=forward(m,graph);return dict(value=val,policy=dict(zip(ACTIONS,p)),scope=SCOPE)

def train_step(m,g,reward,action,lr,advantage=None):
    val,p,h,hs,x,a=forward(m,g);dv=val-reward;dp=[0.0]*len(ACTIONS)
    if action is not None:
        j=ACTIONS.index(action);dp=[(v-(i==j))*(1 if advantage is None else advantage) for i,v in enumerate(p)]
    dh=[dv*m['value_w'][k]+sum(dp[j]*m['policy_w'][j][k] for j in range(len(ACTIONS))) for k in range(HIDDEN)]
    m['value_bias']-=lr*dv
    for k in range(HIDDEN):m['value_w'][k]-=lr*dv*h[k]
    for j,d in enumerate(dp):
        m['policy_bias'][j]-=lr*d
        for k in range(HIDDEN):m['policy_w'][j][k]-=lr*d*h[k]
    for hrow,u,z in zip(hs,x,a):
        for k in range(HIDDEN):
            d=dh[k]*(1-hrow[k]**2)/len(x);m['bias'][k]-=lr*d
            for l in range(DIM):m['self_w'][k][l]-=lr*d*u[l];m['message_w'][k][l]-=lr*d*z[l]
    return (val-reward)**2

def synthetic_rows(problems,steps=60):
    """Self-generated policy labels only from actually checked encoded proofs.
    Unknown is a failed bounded episode, not a refutation. No production write."""
    S.integer(steps,5,400,'steps');need(isinstance(problems,list) and 1<=len(problems)<=128,'fixture cap');out=[]
    for i,p in enumerate(problems):
        g=graph_features(p);r=DS.run(p,steps);ok=r['status']=='proved' and S.verify(p,r['certificate'])['valid'];trace=r['deep_snapshot']['data']['trace'];action=None
        if ok and trace:action=trace[-1]['policy']
        out.append(dict(mission='synthetic_'+str(i),graph=g,reward=int(ok),action=action,source='synthetic_checked_episode',task_hash=S.digest(p)))
    return out

def curriculum(count=20,seed=0):
    S.integer(count,1,128,'curriculum count');S.integer(seed,0,2**32-1,'seed');rng=random.Random(seed);ps=[]
    for i in range(count):
        n=2+i%10;ats=[['atom',f'p{i}_{j}'] for j in range(n+1)];assumptions=[ats[0]]+[['imp',a,b] for a,b in zip(ats,ats[1:])]
        if i%4==3:assumptions.pop(rng.randrange(1,len(assumptions)))
        ps.append(dict(assumptions=assumptions,goal=ats[-1]))
    return ps

def reviewed_rows(state_dir):
    rows,closed=ST.reviewed(state_dir);out=[]
    for r in rows:
        if r['mission'] not in closed:continue
        # The historical reviewed outcome contains no verified action-level
        # trajectory, so train value only, not fabricated policy labels.
        texts=[r['domain'],r['mechanism'],r['obstacle'],r['kind'],r['track']];g=dict(features=[token_features(t) for t in texts],edges=[[0,i] for i in range(1,len(texts))]);out.append(dict(mission=r['mission'],graph=g,reward=1 if r['effect']=='closed' else .5 if r['effect']=='reduced' else 0,action=None,source='reviewed_closed_mission',task_hash=r['trial']))
    order={x:i for i,x in enumerate(closed)};return sorted(out,key=lambda r:order[r['mission']])

def train(rows,epochs=12,seed=0,holdout=4,learning_rate=.04,initial=None):
    """Explicit offline training, grouped chronological split. No deployment.
    Source-specific models: no mixing synthetic and observed research rows."""
    S.integer(epochs,1,80,'epochs');S.integer(holdout,1,64,'holdout');need(type(learning_rate) in (int,float) and 0<learning_rate<=.1,'learning rate');need(isinstance(rows,list) and 2<=len(rows)<=2048,'rows');sources={r['source'] for r in rows};need(len(sources)==1 and sources<= {'synthetic_checked_episode','reviewed_closed_mission'},'mixed or unknown provenance')
    for r in rows:
        S.keys(r,('mission','graph','reward','action','source','task_hash'));read_graph(r['graph']);need(type(r['reward']) in (int,float) and 0<=r['reward']<=1 and (r['action'] is None or r['action'] in ACTIONS),'bad label');need(r['source']!='reviewed_closed_mission' or r['action'] is None,'no policy labels in reviewed corpus')
    missions=list(dict.fromkeys(r['mission'] for r in rows));need(len(missions)>holdout,'not enough disjoint missions');test=set(missions[-holdout:]);tr=[r for r in rows if r['mission'] not in test];va=[r for r in rows if r['mission'] in test];need(not ({r['task_hash'] for r in tr}&{r['task_hash'] for r in va}),'duplicate encoded task across holdout');rng=random.Random(seed);m=init(seed) if initial is None else validate(json.loads(S.canonical(initial)))
    counts=Counter(r['mission'] for r in tr);losses=[]
    for _ in range(epochs):
        order=list(range(len(tr)));rng.shuffle(order);loss=0
        for i in order:
            r=tr[i];loss+=train_step(m,r['graph'],r['reward'],r['action'],learning_rate/counts[r['mission']])
        losses.append(loss/len(tr))
    validate(m)
    def loss(fn):
        vals={}
        for r in va:vals.setdefault(r['mission'],[]).append((fn(r)-r['reward'])**2)
        return sum(sum(v)/len(v) for v in vals.values())/len(vals)
    base=sum(sum(r['reward'] for r in tr if r['mission']==i)/counts[i] for i in counts)/len(counts);brier=loss(lambda r:forward(m,r['graph'])[0]);baseline=loss(lambda r:base)
    payload=dict(model=m,source=next(iter(sources)),train_missions=[x for x in missions if x not in test],heldout_missions=missions[-holdout:],train_rows=len(tr),heldout_rows=len(va),loss=losses,brier=brier,baseline=baseline,improvement=baseline-brier,eligible=False,scope=SCOPE)
    # Existing 4.9.1 policy-validation gate is authoritative. Never activate a
    # network just because a synthetic or observational metric improved.
    return dict(data=payload,sha256=S.digest(payload))

def train_reviewed(state_dir,epochs=12,holdout=4,seed=0):
    rows=reviewed_rows(state_dir)
    if len({r['mission'] for r in rows})<=holdout:return dict(status='insufficient closed missions',rows=len(rows),eligible=False)
    return train(rows,epochs,seed,holdout)

def active_learning(model,problems,limit=8):
    S.integer(limit,1,32,'limit');need(len(problems)<=128,'candidate cap');rows=[]
    for p in problems:
        v=predict(model,graph_features(p));q=v['value'];rows.append(dict(problem=p,uncertainty=1-abs(2*q-1),predicted_value=q))
    return sorted(rows,key=lambda r:(-r['uncertainty'],S.digest(r['problem'])))[:limit]

def reinforce(problems,epochs=3,steps=50,holdout=2,seed=0):
    """On-policy REINFORCE on synthetic checked proof episodes. Reward is
    actual certificate replay, with a bounded cost penalty. No deployment."""
    S.integer(epochs,1,8,'epochs');S.integer(steps,1,100,'steps');need(isinstance(problems,list) and 3<=len(problems)<=32,'episode cap');S.integer(holdout,1,len(problems)-1,'heldout');need(len({S.digest(p) for p in problems})==len(problems),'duplicate problem across split')
    for p in problems:S.parse_problem(p);need(not p.get('exact_tasks'),'RL fixtures use pure logical tasks only')
    rng=random.Random(seed);m=init(seed);training=[];training_ps=problems[:-holdout];validation=problems[-holdout:]
    for _ in range(epochs):
        for p in training_ps:
            g=graph_features(p);v,ps,*_=forward(m,g);a=rng.choices(ACTIONS,weights=ps,k=1)[0];r=DS.run(p,steps,seed=seed,policy=a);ok=r['status']=='proved' and S.verify(p,r['certificate'])['valid'];reward=(1-.1*r['statistics']['expanded']/steps) if ok else 0.;train_step(m,g,reward,a,.04,advantage=reward-v);training.append(dict(task=S.digest(p),policy=a,verified=bool(ok),reward=reward,expansions=r['statistics']['expanded']))
    test=[]
    for p in validation:
        g=graph_features(p);pr=predict(m,g);a=max(ACTIONS,key=lambda a:pr['policy'][a]);r=DS.run(p,steps,seed=seed,policy=a);base=S.run(p,steps=steps);ok=r['status']=='proved' and S.verify(p,r['certificate'])['valid'];b=base['status']=='proved' and S.verify(p,base['certificate'])['valid'];test.append(dict(task=S.digest(p),policy=a,verified=bool(ok),baseline_verified=bool(b),expansions=r['statistics']['expanded'],baseline_expansions=base['statistics']['expanded']))
    payload=dict(model=validate(m),training=training,heldout=test,eligible=False,scope='Synthetic policy-gradient experiment only; not production research learning or a demonstrated solve-rate gain.')
    return dict(data=payload,sha256=S.digest(payload))

def replay_buffer(path,rows,expected=None,capacity=2048):
    """Explicit source-separated replay memory with CAS. No automatic labels
    or deployment; provenance is checked again when training from real logs."""
    S.integer(capacity,1,2048,'capacity');p=Path(path).resolve();need(not p.is_relative_to(Path(__file__).resolve().parents[1]),'external state required');old=json.loads(p.read_text()) if p.exists() else None
    if old:need(old['sha256']==S.digest(old['data'])==expected,'replay buffer conflict')
    else:need(expected is None,'missing replay buffer')
    incoming=(old['data']['rows'] if old else [])+rows;need(len(incoming)<=4096,'batch cap');sources={r['source'] for r in incoming};need(len(sources)<=1,'separate synthetic and research replay')
    by={}
    for r in incoming:
        read_graph(r['graph']);key=(r['mission'],r['task_hash']);need(key not in by or by[key]==r,'conflicting replay label');by[key]=r
    data=dict(rows=list(by.values())[-capacity:]);out=dict(data=data,sha256=S.digest(data));S.atomic_save(p,out,expected=expected);return out

def main():
    ops=dict(init=init,predict=predict,graph_features=graph_features,curriculum=curriculum,synthetic_rows=synthetic_rows,train=train,train_reviewed=train_reviewed,active_learning=active_learning,reinforce=reinforce,replay_buffer=replay_buffer);p=argparse.ArgumentParser();p.add_argument('op',choices=ops);p.add_argument('input');a=p.parse_args();print(S.canonical(ops[a.op](**json.loads(Path(a.input).read_text()))))
if __name__=='__main__':main()
