"""Goal-directed multi-hop theorem retrieval with checked proof composition.
Only portable replayed rules enter the encoded sequent. Bibliographic edges
are navigational hints, never mathematical dependencies or imported axioms.
"""
from collections import deque
import json
from pathlib import Path
import proofsearch as S
import theorem49 as T

ROOT=Path(__file__).resolve().parents[1]

def need(ok,msg):
    if not ok:raise ValueError(msg)

def as_json(x):return json.loads(S.canonical(x))

def prem_goals(record,mapping):
    root,*_=S.parse_problem(record['problem'])
    return [T.rename(a,mapping) for a in root.assumptions]

def group_key(group):return tuple(sorted(S.canonical(x['formula']) for x in group))

def chains(problem,records,query='',max_rules=6):
    """Backward beam expands the *missing premises* of promising imported
    rules, rather than retrieving solely from the top-level conclusion.
    Each group remains a portfolio of proven conditional rules, not a proof.
    """
    S.integer(max_rules,1,8,'maximum imports');records=T.library(records);byid={r['id']:r for r in records};root,*_=S.parse_problem(problem)
    direct=T.candidates(problem,records,query,limit=12)
    memo={};seen=set();queue=[];groups=[];retrievals=0
    def push(group):
        k=group_key(group)
        if len(k)!=len(set(k)) or k in seen or len(group)>max_rules:return
        try:T.augmented(problem,[x['formula'] for x in group])
        except ValueError:return
        seen.add(k);queue.append(group)
    for x in direct[:8]:push([x])
    def missing(group):
        available=list(root.assumptions)
        for x in group:
            # Treat a conclusion as covered for ranking only if another
            # imported rule has this shape; it is not asserted as a premise.
            available.append(T.rename(S.parse_problem(byid[x['record']]['problem'])[0].goal,x['mapping']))
        keys={S.alpha_key(x) for x in available};out=[]
        for r in group:
            for g in prem_goals(byid[r['record']],r['mapping']):
                if S.alpha_key(g) not in keys:out.append(g)
        return list({S.canonical(g):g for g in out}.values())
    def score(g):
        # Prefer groups that close more mapped hypotheses; length is a tie-breaker.
        return (len(missing(g)),len(g),-sum(x['score'] for x in g),group_key(g))
    while queue and len(groups)<24:
        queue.sort(key=score);g=queue.pop(0);groups.append(g)
        if len(g)>=max_rules:continue
        for goal in missing(g)[:3]:
            if retrievals>=12:break
            key=S.canonical(goal)
            if key not in memo:
                try:
                    p=dict(problem,goal=as_json(goal));memo[key]=T.candidates(p,records,query,limit=8)
                except ValueError:memo[key]=[]
                retrievals+=1
            for x in memo[key][:4]:push(g+[x])
        if len(queue)>48:queue=sorted(queue,key=score)[:48]
    # Diversify groups and always keep a standalone direct proof attempt.
    combined=[];used=set()
    for g in sorted(groups,key=score)+[[x] for x in direct[:max_rules]]:
        k=group_key(g)
        if k not in used:used.add(k);combined.append(g)
        if len(combined)>=12:break
    return dict(groups=combined,retrievals=retrievals,scope=T.SCOPE)

def search(problem,records,steps=300,query='',max_rules=6):
    S.integer(steps,1,4000,'expansion cap');rec=T.library(records);byid={r['id']:r for r in rec};portfolio=chains(problem,rec,query,max_rules);groups=[[]]+portfolio['groups'];remaining=steps;attempts=[]
    for j,g in enumerate(groups):
        if remaining<=0:break
        # Give the direct proof first a meaningful share, then divide the rest.
        cap=max(1,remaining//max(1,min(4,len(groups)-j)))
        try:p=T.augmented(problem,[r['formula'] for r in g])
        except ValueError:continue
        res=S.run(p,steps=cap);n=res['statistics']['expanded'];need(0<=n<=cap,'solver expansion accounting mismatch');remaining-=n
        attempts.append(dict(imports=[r['record'] for r in g],expansions=n,status=res['status']))
        if res['status']=='proved':
            cert=dict(problem=S.digest(problem),imports=[dict(record=byid[r['record']],mapping=r['mapping']) for r in g],proof=res['certificate']);v=T.verify_application(problem,cert);need(v['valid'],'composition did not replay');return dict(status='proved',certificate=cert,verification=v,attempts=attempts,expansions=steps-remaining,retrievals=portfolio['retrievals'],scope=T.SCOPE)
    return dict(status='unknown',certificate=None,attempts=attempts,expansions=steps-remaining,retrievals=portfolio['retrievals'],scope=T.SCOPE)

def knowledge_graph(query,domain='',limit=10,depth=2):
    S.integer(limit,1,20,'knowledge result cap');S.integer(depth,0,3,'knowledge traversal depth');catalog=json.loads((ROOT/'assets'/'knowledge49.json').read_text());by={r['id']:r for r in catalog};need(len(by)==len(catalog),'duplicate knowledge node');initial=T.knowledge(query,domain,limit=min(limit,8));q=deque((r['id'],0,[r['id']]) for r in initial);visited=set();out=[]
    while q and len(out)<limit:
        x,d,path=q.popleft()
        if x in visited or x not in by:continue
        visited.add(x);r=by[x];out.append(dict(r,path=path,status='bibliographic lead; not an executable theorem or a certified dependency'))
        if d==depth:continue
        linked=set(r.get('dependencies',[]))|{k for k,v in by.items() if x in v.get('dependencies',[])}
        q.extend((y,d+1,path+[y]) for y in sorted(linked) if y not in visited)
    return out
