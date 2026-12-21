"""Adaptive logical search on the existing checked sequent hypergraph.
All expansions use the 4.9.3 inference kernel, never a proposed axiom.
Search priorities, rollouts and evolution affect selection, not validity.
"""
from collections import Counter,defaultdict
import argparse,json,math,random
from pathlib import Path
import proofsearch as S
import theorem49 as T
import aion

POLICIES=('beam','bidirectional','uct','diversity','fair')
SCOPE='Bounded first-order proof search; all proof certificates replay in original checker.'

def alpha_sub(f):
    try:return S.alpha_key(f)
    except ValueError:return None # subformula may contain a scoped variable

class Search(S.Search):
    def __init__(self,problem,seed=0,beam=16,rollouts=16):
        super().__init__(problem);S.integer(seed,0,2**32-1,'seed');S.integer(beam,1,64,'beam');S.integer(rollouts,1,64,'rollouts')
        self.seed=seed;self.rng=random.Random(seed);self.beam=beam;self.rollouts=rollouts;self.visits=Counter();self.values=defaultdict(float);self.used=Counter();self.reward=defaultdict(float);self.trace=[];self.policy='fair';self.genome=[3,2,1,2];self.mutations=0
    def live(self,k):return k not in self.expanded_set and k not in self.closed
    def available(self):return [k for k in self.nodes if self.live(k)]
    def novelty(self,k):return sum(self.nodes[a].goal[0]==self.nodes[k].goal[0] for a in self.expanded[-32:])
    def score(self,k):
        s=self.nodes[k];a,b,c,d=self.genome
        return a*self.depth[k]+b*S.size(s.goal)+c*len(s.assumptions)-d*len(self.parents[k])
    def bidirectional(self,k):
        s=self.nodes[k];g=S.alpha_key(s.goal);overlap=sum(g==S.alpha_key(f) or any(g==alpha_sub(q) for q in S.subformulas(f)) for f in s.assumptions)
        return (not s.has(s.goal),-overlap,-len(self.closed_by_goal[g]),self.score(k),k)
    def rollout(self,costs):
        # Traverse existing AND/OR alternatives. At each OR node explore by
        # UCB; an AND edge requires every child. Cycles have no reward.
        remaining=[256]
        def explore(k,seen,depth):
            remaining[0]-=1
            if remaining[0]<0:return 0.0,[],[]
            if k in self.closed:return 1.0,[],[]
            if k in seen or depth>24:return 0.0,[],[]
            if self.live(k):return 1/(2+S.size(self.nodes[k].goal)+self.depth[k]),[k],[]
            es=[(i,e) for i,e in enumerate(self.edges[k]) if all(c in costs for c in e.children)]
            if not es:return 0.0,[],[]
            def ucb(pair):
                key=(k,pair[0]);n=self.visits[key]
                return self.values[key]/max(1,n)+math.sqrt(2*math.log(2+sum(self.visits[(k,i)] for i,_ in es))/(1+n))
            i,e=max(es,key=lambda p:(ucb(p),-p[0]));rs=[explore(c,seen|{k},depth+1) for c in e.children]
            val=min((r[0] for r in rs),default=1.0);leaves=[x for r in rs for x in r[1]];edges=[(k,i)]+[x for r in rs for x in r[2]]
            return val,leaves,edges
        return explore(self.root_id,set(),0)
    def next_node(self):
        live=self.available()
        if not live:return None
        n=len(self.expanded)
        # Fair fallback ensures bounded exploration is not trapped in the beam.
        if n%5==4 or self.policy=='fair':return live[0]
        if self.policy=='bidirectional':return min(live,key=self.bidirectional)
        if self.policy=='diversity':return min(live,key=lambda k:(self.novelty(k),self.score(k),k))
        if self.policy=='uct':
            costs,_=self.route_analysis();weights=defaultdict(float)
            for _ in range(self.rollouts):
                val,leaves,edges=self.rollout(costs)
                for e in edges:self.visits[e]+=1;self.values[e]+=val
                for k in leaves:weights[k]+=val
            if weights:return max(weights,key=lambda k:(weights[k],-self.score(k),k))
        top=sorted(live,key=lambda k:(self.score(k),k))[:self.beam]
        return min(top,key=self.bidirectional)
    def choose(self):
        n=len(self.trace)
        if n<len(POLICIES):return POLICIES[n]
        return max(POLICIES,key=lambda k:(self.reward[k]/max(1,self.used[k])+math.sqrt(2*math.log(n+1)/(self.used[k]+1)),k))
    def step(self,policy=None):
        if self.root_id in self.closed:return False
        self.policy=policy or self.choose();S.need(self.policy in POLICIES,'unknown policy')
        before=len(self.expanded);closed=len(self.closed);costs,_=self.route_analysis();old=costs.get(self.root_id,100000)
        self.advance(1)
        if len(self.expanded)==before:return False
        costs,_=self.route_analysis();new=costs.get(self.root_id,100000)
        reward=(2 if self.root_id in self.closed else min(1,(len(self.closed)-closed)/4))+max(-0.5,min(.5,(old-new)/max(old,1)))
        self.used[self.policy]+=1;self.reward[self.policy]+=reward;self.trace.append(dict(policy=self.policy,node=self.expanded[-1],reward=round(reward,8),genome=list(self.genome)))
        # Mutate ranking features only; never mutate valid inference rules.
        if len(self.trace)%12==0 and self.root_id not in self.closed:
            j=self.rng.randrange(4);self.genome[j]=max(0,min(8,self.genome[j]+self.rng.choice((-1,1))));self.mutations+=1
        return True

def run(problem,steps=300,seed=0,beam=16,rollouts=16,policy=None,snapshot=None):
    S.integer(steps,0,4000,'steps');cfg=dict(seed=seed,beam=beam,rollouts=rollouts,policy=policy)
    s=Search(problem,seed,beam,rollouts)
    if snapshot:
        S.keys(snapshot,('data','sha256'));d=snapshot['data'];S.keys(d,('problem','config','trace'));S.need(snapshot['sha256']==S.digest(d) and d['problem']==S.digest(problem) and d['config']==cfg,'stale search snapshot')
        S.need(isinstance(d['trace'],list) and len(d['trace'])<=s.limits['expansions'],'trace cap')
        for _ in d['trace']:S.need(s.step(policy),'invalid replay trace')
        S.need(s.trace==d['trace'],'deterministic replay mismatch')
    for _ in range(min(steps,s.limits['expansions']-len(s.expanded))):
        if not s.step(policy):break
    r=s.report();data=dict(problem=S.digest(problem),config=cfg,trace=s.trace);r['deep_snapshot']=dict(data=data,sha256=S.digest(data));r['strategies']=dict(uses=dict(s.used),observed_rewards=dict(s.reward),mutations=s.mutations);r['scope']=SCOPE;return r

def active(case,original,parent,problem,steps=50,seed=0,beam=16,rollouts=16,policy=None,snapshot=None):
    from hive500 import live
    live(case,original,parent);inner=None
    if snapshot is not None:
        S.need(snapshot.get('parent')==parent,'stale HERMES parent');inner=snapshot['snapshot']
    r=run(problem,steps,seed,beam,rollouts,policy,inner);live(case,original,parent);r['active_snapshot']=dict(parent=parent,snapshot=r['deep_snapshot']);return r

def compress(problem,certificate):
    S.need(S.verify(problem,certificate)['valid'],'invalid original certificate')
    # Rebuild a minimal reachable DAG under direct, verified identity/truth
    # replacements, hash-consing identical proof nodes. Original replay is final.
    root,logic,reg,limits,sig=S.parse_problem(problem);nodes=[];memo={};mapping={}
    for i,r in enumerate(certificate['nodes']):
        s=S.read_sequent(r['sequent'],internal=True);rule,arg,ids=r['rule'],r['arg'],r['premises']
        for direct in ('identity','truth','reflexivity','false_left'):
            try:
                if not S.infer(s,direct,None,logic,reg,limits,sig):rule,arg,ids=direct,None,[];break
            except (ValueError,TypeError,KeyError,IndexError):pass
        out=dict(sequent=r['sequent'],rule=rule,arg=arg,premises=[mapping[j] for j in ids]);key=S.digest(out)
        if key not in memo:memo[key]=len(nodes);nodes.append(out)
        mapping[i]=memo[key]
    end=mapping[certificate['root']];reach=set();todo=[end]
    while todo:
        i=todo.pop()
        if i not in reach:reach.add(i);todo+=nodes[i]['premises']
    indices={i:j for j,i in enumerate(sorted(reach))};new=[dict(nodes[i],premises=[indices[j] for j in nodes[i]['premises']]) for i in sorted(reach)]
    cert=dict(version=certificate['version'],problem=certificate['problem'],nodes=new,root=indices[end]);S.need(S.verify(problem,cert)['valid'],'compression replay failed');return dict(certificate=cert,before=len(certificate['nodes']),after=len(new))

def repair(problem,certificate,steps=300):
    v=S.verify(problem,certificate)
    if v['valid']:return dict(status='proved',**compress(problem,certificate))
    # Do not assume any fragment of a malformed proof. Re-search locked root.
    r=run(problem,steps);return dict(status=r['status'],certificate=r['certificate'],original_error=v.get('reason'),frontier=r['frontier'])

def main():
    ops=dict(run=run,active=active,compress=compress,repair=repair);p=argparse.ArgumentParser();p.add_argument('operation',choices=ops);p.add_argument('input');a=p.parse_args();print(S.canonical(ops[a.operation](**json.loads(Path(a.input).read_text()))))
if __name__=='__main__':main()
