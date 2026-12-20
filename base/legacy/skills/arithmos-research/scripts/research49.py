"""Bounded multi-route research controller and verified-evidence bridge.

Search slices are executable, not model calls. Every route has a locked typed
encoding and budget; dependencies are scheduling prerequisites, not proof rules.
The mission's HERMES/AION state remains authoritative and is never changed here.
"""
import argparse
import json
from pathlib import Path
import aion
import proofsearch as S
import theorem49 as T
import abstraction49 as A
import analysis49 as N
import logos as L
import domains491 as D
import theorem491 as T2

ROOT=Path(__file__).resolve().parents[1]
VERSION=1
MAX_ROUTES=12
MAX_ACTIONS=120
MAX_WORK=3_600_000
MAX_EXPANSIONS=4000
MAX_JOURNAL=8_000_000
KINDS=('logic','theorem','invariant','reachable','summation','box','logos','advanced','theorem_chain','logic_model')
SCOPE='Typed encoded search results only; explicit original sufficient lift and HERMES review required.'

def need(v,msg):
    if not v:raise ValueError(msg)

def desc(s):return isinstance(s,str) and 0<len(s.strip())<=8000

def envelope(task):
    S.keys(task,('kind','task'),('library','work','steps','depth','query','max_rules','max_domain'))
    k=task['kind'];need(k in KINDS,'unsupported route')
    if k in ('logic','theorem','theorem_chain'):
        need(set(task)<=({'kind','task','steps'} if k=='logic' else {'kind','task','library','steps','query','max_rules'}),'wrong logic envelope')
        S.parse_problem(task['task']);S.integer(task.get('steps',300),1,MAX_EXPANSIONS,'route expansion cap')
        if k in ('theorem','theorem_chain'):T.library(task.get('library',[]));S.integer(task.get('max_rules',4),1,8,'max imports');need(isinstance(task.get('query',''),str) and len(task.get('query',''))<=8000,'invalid query')
    elif k=='logic_model':
        need(set(task)<={'kind','task','work','max_domain'},'wrong model envelope');S.parse_problem(task['task']);S.integer(task.get('work',180000),100,L.MAX_WORK,'model work');S.integer(task.get('max_domain',3),1,3,'model domain')
    else:
        need(set(task)<=({'kind','task','work','depth'} if k in ('box','reachable') else {'kind','task','work'}),'wrong exact envelope');S.integer(task.get('work',180000),100,L.MAX_WORK,'route work cap')
        if k=='box':S.integer(task.get('depth',10),0,24,'box depth')
        if k=='reachable':S.integer(task.get('depth',10),0,128,'witness depth')
    S.bounded(task,MAX_JOURNAL,'route too large');return k

def execute(task,allocation=None,snapshot=None):
    k=envelope(task);p=task['task']
    if k=='logic':return S.run(p,steps=allocation if allocation is not None else task.get('steps',300),snapshot=snapshot)
    if k in ('theorem','theorem_chain'):return (T2.search if k=='theorem_chain' else T.search)(p,task.get('library',[]),steps=allocation if allocation is not None else task.get('steps',300),query=task.get('query',''),max_rules=task.get('max_rules',4))
    work=allocation if allocation is not None else task.get('work',180000)
    if k=='logic_model':return S.search_model(p,max_domain=task.get('max_domain',3),work=work)
    if k=='advanced':return D.search(p,work)
    if k=='invariant':return A.search(p,work)
    if k=='reachable':return A.witness(p,task.get('depth',10),work)
    if k=='summation':return N.summation(p,work)
    if k=='box':return N.box_search(p,work,task.get('depth',10))
    return L.search(p,work)

def verify(task,cert,claim):
    k=envelope(task);p=task['task']
    if claim not in ('proved','refuted','invariants'):return dict(valid=False,reason='unsupported claim')
    if k=='logic' and claim=='proved':return S.verify(p,cert)
    if k=='logic_model' and claim=='refuted':return S.verify_model(p,cert)
    if k in ('theorem','theorem_chain') and claim=='proved':
        v=T.verify_application(p,cert)
        if v['valid']:
            allowed={r['id'] for r in task.get('library',[])}
            v['valid']=all(r['record']['id'] in allowed for r in cert['imports'])
        return v
    if k=='invariant' and claim in ('proved','invariants'):
        v=A.verify(p,cert);v['valid']=v['valid'] and (v['goal_proved'] if claim=='proved' else v['invariants']>0 and not v['goal_proved']);return v
    if k=='advanced' and claim in ('proved','refuted'):
        v=D.verify(p,cert);v['valid']=v['valid'] and cert.get('claim')==claim;return v
    if k=='reachable' and claim=='refuted':return A.verify_witness(p,cert)
    if k=='summation' and claim=='proved':return N.sum_verify(p,cert)
    if k=='box' and claim in ('proved','refuted'):
        v=N.box_verify(p,cert);v['valid']=v['valid'] and v.get('claim')==claim;return v
    if k=='logos' and claim in ('proved','refuted'):
        v=L.verify(p,cert);v['valid']=v['valid'] and cert.get('claim')==claim;return v
    return dict(valid=False,reason='claim not supported by this solver')

def config(raw):
    S.keys(raw,('routes',),('work','expansions','actions','slice'))
    S.bounded(raw,MAX_JOURNAL,'portfolio too large');routes=raw['routes'];need(isinstance(routes,list) and 1<=len(routes)<=MAX_ROUTES,'route cap')
    by={}
    for row in routes:
        S.keys(row,('id','engine','translation','lift','depends_on'),('priority',))
        S.name(row['id']);need(row['id'] not in by,'duplicate route ID');by[row['id']]=row
        need(desc(row['translation']) and desc(row['lift']),'translation and lift required')
        envelope(row['engine']);S.integer(row.get('priority',1),1,4,'priority')
        need(isinstance(row['depends_on'],list) and len(row['depends_on'])==len(set(row['depends_on'])),'invalid dependencies')
    def visit(x,path):
        need(x in by and x not in path,'unknown or cyclic dependency')
        for y in by[x]['depends_on']:visit(y,path|{x})
    for x in by:visit(x,set())
    caps=dict(work=raw.get('work',600000),expansions=raw.get('expansions',1000),actions=raw.get('actions',40),slice=raw.get('slice',50))
    for key,lo,hi in [('work',100,MAX_WORK),('expansions',1,MAX_EXPANSIONS),('actions',1,MAX_ACTIONS),('slice',1,100)]:S.integer(caps[key],lo,hi,key)
    return by,caps

def start(raw):
    config(raw);d=dict(version=VERSION,portfolio=raw,journal=[]);return dict(data=d,sha256=S.digest(d))

def replay(raw,state):
    """Rebuild accounting and verify checked evidence; open logical snapshots
    are replayed by the existing proof kernel. No fabricated closed flags."""
    by,caps=config(raw);S.bounded(state,MAX_JOURNAL,'portfolio snapshot too large');S.keys(state,('data','sha256'));d=state['data'];S.keys(d,('version','portfolio','journal'))
    need(d['version']==VERSION and state['sha256']==S.digest(d) and S.digest(d['portfolio'])==S.digest(raw),'portfolio lock mismatch')
    j=d['journal'];need(isinstance(j,list) and len(j)<=caps['actions'],'action cap')
    progress={x:dict(turns=0,work=0,expansions=0,status='pending',snapshot=None,certificate=None) for x in by};tot=dict(work=0,expansions=0)
    for entry in j:
        S.keys(entry,('id','status','work','expansions','snapshot','certificate','allocation'))
        x=entry['id'];need(x in by,'unknown route');r=by[x];old=progress[x];k=r['engine']['kind'];alloc=entry['allocation']
        need(old['status'] in ('pending','open') and all(progress[y]['status']=='proved' for y in r['depends_on']),'invalid route state/dependencies')
        work=S.integer(entry['work'],0,caps['work'],'recorded work');exp=S.integer(entry['expansions'],0,caps['expansions'],'recorded expansions');status=entry['status'];cert=entry['certificate'];snap=entry['snapshot']
        # Deterministic allocation is replayed; a serialized claim cannot grant
        # more work or reorder prerequisite gates.
        expected=select(by,caps,progress,tot)
        need(expected==(x,alloc),'noncanonical route allocation')
        if k=='logic':
            need(work==0 and 0<=exp<=alloc and snap is not None,'invalid logic accounting')
            sr=S.restore(r['engine']['task'],snap);rep=sr.report();prev=old['snapshot']['data']['expanded'] if old['snapshot'] else []
            need(sr.expanded[:len(prev)]==prev and len(sr.expanded)-len(prev)==exp,'snapshot history mismatch')
            done=rep['status']=='proved';limit=r['engine'].get('steps',300)
            terminal=done or len(sr.expanded)>=limit or not exp or rep['statistics']['pending']==0 or rep['statistics']['inference_attempts']>=rep['statistics']['limits']['attempts'] or rep['statistics']['expanded']>=rep['statistics']['limits']['expansions']
            need(status==('proved' if done else 'unknown' if terminal else 'open'),'logical status mismatch')
            if done:need(S.digest(rep['certificate'])==S.digest(cert),'logical certificate mismatch')
        elif k in ('theorem','theorem_chain'):
            need(work==0 and exp<=alloc and snap is None and status in ('proved','unknown'),'invalid theorem accounting')
            # One terminal bounded attempt; conservatively charge its full
            # allocation rather than trusting a claimed solver work counter.
            need(exp==alloc,'theorem allocation mismatch')
        else:
            need(exp==0 and work==alloc and snap is None and status in ('proved','refuted','invariants','unknown'),'invalid exact accounting')
        if status in ('proved','refuted','invariants'):
            need(cert is not None and verify(r['engine'],cert,status)['valid'],'invalid route certificate')
        else:need(cert is None,'unverified result contains certificate')
        old.update(turns=old['turns']+1,work=old['work']+work,expansions=old['expansions']+exp,status=status,snapshot=snap,certificate=cert)
        tot['work']+=work;tot['expansions']+=exp;need(tot['work']<=caps['work'] and tot['expansions']<=caps['expansions'],'portfolio cap exceeded')
    return by,caps,progress,tot

def select(by,caps,progress,tot):
    ready=[]
    for x,r in by.items():
        p=progress[x];k=r['engine']['kind']
        if p['status'] not in ('pending','open') or not all(progress[y]['status']=='proved' for y in r['depends_on']):continue
        if k in ('logic','theorem','theorem_chain'):
            alloc=min(caps['expansions']-tot['expansions'],r['engine'].get('steps',300)-p['expansions'],caps['slice'] if k=='logic' else r['engine'].get('steps',300))
            if alloc<=0:continue
        else:
            alloc=min(caps['work']-tot['work'],r['engine'].get('work',180000))
            if alloc<100:continue
        # Weighted fair scheduling: no starvation by always selecting the
        # currently strongest heuristic; priority affects time, not truth.
        ready.append((p['turns']/r.get('priority',1),-r.get('priority',1),x,alloc))
    if not ready:return None
    _,_,x,a=min(ready);return x,a

def advance(raw,state=None,actions=1):
    S.integer(actions,1,8,'actions per slice');state=start(raw) if state is None else state
    by,caps,p,tot=replay(raw,state);journal=list(state['data']['journal']);reports=[]
    for _ in range(actions):
        if len(journal)>=caps['actions']:break
        choice=select(by,caps,p,tot)
        if choice is None:break
        x,alloc=choice;r=by[x]['engine'];old=p[x];k=r['kind'];res=execute(r,alloc,old['snapshot']);status=res['status'];cert=res.get('certificate');snap=None;w=e=0
        if k=='logic':
            snap=res['snapshot'];e=res['statistics']['expanded']-old['expansions'];stats=res['statistics']
            if status!='proved' and stats['expanded']<r.get('steps',300) and e and stats['pending'] and stats['inference_attempts']<stats['limits']['attempts'] and stats['expanded']<stats['limits']['expansions']:status='open'
        elif k in ('theorem','theorem_chain'):e=alloc
        else:w=alloc
        if status not in ('proved','refuted','invariants'):cert=None
        entry=dict(id=x,status=status,work=w,expansions=e,snapshot=snap,certificate=cert,allocation=alloc)
        journal.append(entry);d=dict(version=VERSION,portfolio=raw,journal=journal);state=dict(data=d,sha256=S.digest(d))
        by,caps,p,tot=replay(raw,state);reports.append(dict(id=x,status=status,detail={k:v for k,v in res.items() if k not in ('certificate','snapshot','active_snapshot')}))
    return dict(snapshot=state,accounting=dict(tot,actions=len(journal),caps=caps),routes={x:{k:v for k,v in row.items() if k not in ('snapshot','certificate')} for x,row in p.items()},reports=reports,scope=SCOPE)

def active(case,original,parent,portfolio,snapshot=None,actions=1):
    def check():
        d=aion.control(case,original,'Arithmos Persistence Status')['data'];need(d['packet']['sha256']==parent,'stale AION parent')
        need(d['status']=='active' and d['packet']['state']['phase'] in ('THEORY','REVIEW'),'inactive case')
        left=min(d['limit'],d.get('checkpoint_limit',d['limit']))-d['actions'];need(left>1,'reserve final checkpoint for audit');need(d['packet']['state']['total']>sum(d['packet']['state']['spent'].values()),'HERMES action cap');return left
    remaining=check();inner=None
    if snapshot is not None:
        S.keys(snapshot,('data','sha256'));d=snapshot['data'];S.keys(d,('parent','state'));need(snapshot['sha256']==S.digest(d) and d['parent']==parent,'stale portfolio snapshot');inner=d['state']
    result=advance(portfolio,inner,actions);check();data=dict(parent=parent,state=result['snapshot']);result['active_snapshot']=dict(data=data,sha256=S.digest(data));result['remaining_checkpoints']=remaining;return result

def review_evidence(records,parent,proposal_ids):
    need(isinstance(records,list) and len(records)<=3,'at most three 4.9 certificates');S.bounded(records,MAX_JOURNAL,'evidence too large');out=[];seen=set()
    for row in records:
        S.keys(row,('parent','proposal_id','engine','claim','certificate','translation','lift'))
        need(row['parent']==parent and row['proposal_id'] in proposal_ids,'stale or unmatched evidence');need(desc(row['translation']) and desc(row['lift']),'translation and lift required')
        v=verify(row['engine'],row['certificate'],row['claim']);need(v['valid'],'4.9 certificate replay failed: '+str(v.get('reason','')))
        key=(row['proposal_id'],S.digest(row['engine']),S.digest(row['certificate']));need(key not in seen,'duplicate evidence');seen.add(key)
        out.append(dict(parent=parent,proposal_id=row['proposal_id'],kind=row['engine']['kind'],claim=row['claim'],task_hash=key[1],certificate_hash=key[2],verification=v,translation=row['translation'],lift=row['lift'],status=SCOPE))
    return out

def review_frontiers(records,parent,proposal_ids):
    need(isinstance(records,list) and len(records)<=2,'at most two portfolio frontiers');S.bounded(records,MAX_JOURNAL,'frontiers too large');out=[]
    for row in records:
        S.keys(row,('parent','proposal_id','portfolio','snapshot','translation','lift'));need(row['parent']==parent and row['proposal_id'] in proposal_ids,'stale frontier');need(desc(row['translation']) and desc(row['lift']),'translation and lift required')
        by,caps,p,tot=replay(row['portfolio'],row['snapshot']);out.append(dict(parent=parent,proposal_id=row['proposal_id'],snapshot_hash=row['snapshot']['sha256'],routes={k:v['status'] for k,v in p.items()},accounting=tot,translation=row['translation'],lift=row['lift'],status='Advisory scheduling state only; submit and replay individual certificates to claim mathematical evidence.'))
    return out

def main():
    ops={'execute':execute,'verify':verify,'advance':advance,'active':active,'knowledge':T.knowledge,'knowledge_graph':T2.knowledge_graph,'theorem_chains':T2.chains,'theorem_pack':T.pack,'theorem_extract':T.extract,'theorem_retrieve':T.candidates,'library_save':T.save,'library_load':T.load}
    p=argparse.ArgumentParser();p.add_argument('operation',choices=ops);p.add_argument('input');a=p.parse_args();print(json.dumps(ops[a.operation](**json.loads(Path(a.input).read_text())),ensure_ascii=False))
if __name__=='__main__':main()
