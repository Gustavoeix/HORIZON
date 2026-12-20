"""5.0 research supervisor and guarded capability diagnostics.
Links actual HIVE evidence into the existing discovery/MAIEUTICA receipt;
never creates a proof or changes AION/HERMES from a heuristic ranking.
"""
import argparse,json
from collections import Counter,defaultdict
from pathlib import Path
import hive500 as H
import proofsearch as S
import research49 as R
import strategy491 as ST
import domains491 as D
import knowledge500 as K
import theorem49 as T
import invention500 as I
import search500 as DS
import learn500 as ML
import aion

SCOPE='Advisory research supervisor; original mathematical lift and original AION/HERMES review required.'

def need(ok,msg):
    if not ok:raise ValueError(msg)

def capabilities():
    return dict(advanced=sorted(D.ENGINES),research_engines=list(R.KINDS),search_policies=list(DS.POLICIES),population=H.MAX_STATES,worker_limit=8,training='local small graph network; no host model training',remote='not configured; external foreground CLI only',scope=SCOPE)

def branch(path,case,original,parent,base_id,new_id,engine,strategy,translation,lift,hypotheses=None,depends_on=None,priority=1,group=0):
    old=H.inspect(path,base_id);base=old['spec'];need(old['status']!='running','finish or recover previous state before branching');fail=list(base.get('failures',[]))
    if old['status'] in ('unknown','error','refuted','interrupted'):fail.append(old['status']+': '+str((old.get('result') or {}).get('reason','previous branch did not prove its encoded target'))[:1000])
    row=dict(id=new_id,engine=engine,strategy=strategy,translation=translation,lift=lift,hypotheses=base['hypotheses'] if hypotheses is None else hypotheses,depends_on=depends_on or [],parent_state=base_id,priority=priority,group=group,failures=fail[-32:])
    return H.add(path,case,original,parent,[row])

def seed_logic(path,case,original,parent,problem,translation,lift,prefix='logic',limit=12,steps=30,model_work=10000):
    """Generate real candidate subproblems, not artificial padding. Only the
    original direct route has the supplied lift; auxiliary goals explicitly
    require additional composition. A finite countermodel refutes the encoded
    root only, not the original research problem without a witness lift."""
    S.name(prefix);S.integer(limit,1,32,'candidate cap');S.integer(steps,1,4000,'expansions');S.integer(model_work,100,600000,'model work');need(R.desc(translation) and R.desc(lift),'translation and lift required');root,*_=S.parse_problem(problem)
    hypotheses=[S.canonical(f) for f in root.assumptions];need(len(hypotheses)<=64 and all(R.desc(x) for x in hypotheses),'hypothesis cap')
    def make(i,engine,strategy,li,prio,group):return dict(id=prefix+'_'+str(i),engine=engine,hypotheses=hypotheses,strategy=strategy,translation=translation,lift=li,depends_on=[],priority=prio,group=group)
    rows=[make(0,dict(kind='logic',task=problem,steps=steps),'direct original encoded sequent',lift,100,0)]
    if not problem.get('exact_tasks') and limit>=2:rows.append(make(1,dict(kind='logic_model',task=problem,work=model_work),'countermodel of original encoding','Requires a separately audited lift of the countermodel to the original mathematical domain.',90,1))
    for i,candidate in enumerate(I.candidates(problem,limit),2):
        if len(rows)>=limit:break
        rows.append(make(i,dict(kind='logic',task=dict(problem,goal=candidate['goal']),steps=steps),candidate['mechanism'],'Auxiliary candidate only: a sufficient composition into the original encoded target and original mathematical lift remain to be proved.',20,2+i%8))
    return H.add(path,case,original,parent,rows)

def harvest(path,case,original,parent,ids,source,review):
    """Cross-pollinate with portable, checked logical theorems. No exact
    predicates, imported arbitrary facts, or transfer of domain semantics."""
    need(isinstance(ids,list) and 1<=len(ids)<=16,'harvest cap');H.live(case,original,parent);records=[];rejected=[]
    with H.connect(path) as c:H.locked(c,case,original,parent)
    for id in ids:
        row=H.inspect(path,id);e=row['spec']['engine'];r=row['result'] or {}
        if row['parent']!=parent or e['kind']!='logic' or row['status']!='proved':rejected.append(id);continue
        try:
            records.append(T.pack(e['task'],r['certificate'],source,review,tags=['hive500']));records.extend(T.extract(e['task'],r['certificate'],source,review,limit=3))
        except ValueError:rejected.append(id)
    records=list({r['id']:r for r in records}.values())[:64];return dict(records=records,rejected=rejected,scope='Portable encoded sequents; original hypotheses and applicability remain required.')

def context(path,query='',limit=12):
    """Selective external memory retrieval. Returns state summaries, not all
    10,000 contexts. Full immutable state is accessible by inspect."""
    S.integer(limit,1,32,'limit');need(isinstance(query,str) and len(query)<=8000,'query cap');q=set(K.tokens(query));rows=[]
    with H.connect(path) as c:
        for r in c.execute('SELECT id,parent,spec,status,work,expansions FROM states'):
            d=json.loads(r['spec']);text=' '.join([d['strategy'],*d['hypotheses'],d['translation'],d['lift']]);score=len(q&set(K.tokens(text)));rows.append((score+int(r['status']=='proved')*2,d.get('priority',1),r['id'],dict(id=r['id'],parent=r['parent'],status=r['status'],strategy=d['strategy'][:400],dependencies=d['depends_on'],group=d.get('group',0),work=r['work'],expansions=r['expansions'])))
    return [x[3] for x in sorted(rows,key=lambda x:(-x[0],-x[1],x[2]))[:limit]]

def diagnose(path):
    st=H.status(path);counts=Counter();groups=defaultdict(Counter);unsupported=Counter();failures=Counter();blocked=0
    with H.connect(path) as c:
        for r in c.execute('SELECT spec,status,result,parent FROM states'):
            if r['parent']!=st['parent']:continue
            s=json.loads(r['spec']);e=s['engine'];k=e['task'].get('kind',e['kind']);groups[s.get('group',0)][r['status']]+=1;counts[k]+=1
            if e['kind']=='advanced' and k not in D.ENGINES:unsupported[k]+=1
            if r['status'] in ('unknown','error','interrupted','refuted'):
                rdata=json.loads(r['result']) if r['result'] else {};failures[(k,r['status'],str(rdata.get('reason',''))[:160])]+=1
        blocked=c.execute("SELECT count(*) FROM states s WHERE s.parent=? AND s.status='pending' AND EXISTS(SELECT 1 FROM deps d JOIN states p ON p.id=d.parent WHERE d.child=s.id AND p.status!='proved')",(st['parent'],)).fetchone()[0]
    remaining={k:st['caps'][k]-st['spent'][k] for k in st['caps']};advice=[]
    if unsupported:advice.append('Capability gap in typed encoding; host must implement and audit a suitable representation, not weaken proof gates.')
    if blocked:advice.append('Investigate missing prerequisite rather than duplicate dependent routes.')
    if failures and not st['counts'].get('proved'):advice.append('No verified encoded success yet: change representation or try an exact original witness; do not infer a software defect.')
    if remaining['attempts']==0 or remaining['work']==0 and remaining['expansions']==0:advice.append('Internal budget exhausted; retain audit reserve, no automatic extension.')
    return dict(state=st,remaining=remaining,groups={str(k):dict(v) for k,v in groups.items()},mechanisms=dict(counts),missing_capabilities=dict(unsupported),failure_patterns=[dict(engine=k,status=s,reason=r,count=n) for (k,s,r),n in failures.most_common(12)],blocked=blocked,advice=advice,scope=SCOPE)

def plan(case,original,parent,request,proposals):
    """Read-only, deterministic binding to selected checkpoint and HIVE head.
    Caller supplies exactly which reviewed translation is attached to which
    candidate route. No inference from population statistics to truth."""
    S.keys(request,(),('hive','head','bindings','knowledge','query'));H.live(case,original,parent);out=dict(capabilities=capabilities(),scope=SCOPE)
    if 'hive' in request:
        need('head' in request,'expected HIVE head required');st=H.status(request['hive']);need(st['parent']==parent and st['head']==request['head'],'stale HIVE state');verified=H.audit(request['hive']);need(verified['head']==st['head'],'HIVE changed during replay');out['hive']=st;out['hive_audit']=verified;out['frontier']=context(request['hive'],request.get('query',''),8);out['diagnosis']=diagnose(request['hive'])['advice'];records=[]
        bindings=request.get('bindings',[]);need(isinstance(bindings,list) and len(bindings)<=3,'binding cap')
        for b in bindings:
            S.keys(b,('proposal_id','states'));need(b['proposal_id'] in proposals,'unknown proposal');records+=H.evidence(request['hive'],case,original,parent,b['states'],b['proposal_id'])
        out['evidence']=R.review_evidence(records,parent,set(proposals));need(H.status(request['hive'])['head']==st['head'],'HIVE changed during plan')
    else:need(not any(k in request for k in ('head','bindings')),'HIVE config incomplete')
    if 'knowledge' in request:
        db=K.load(request['knowledge']);out['knowledge']=dict(head=db['sha256'],matches=K.retrieve(db['data'],request.get('query','mathematical proof'),limit=6))
    return out

def trial_report(state_dir,mission,focus=None,hive=None):
    rows,closed=ST.reviewed(state_dir);diag=ST.diagnose(rows,mission,focus);report=dict(diagnostic=diag,learning=ST.calibration(state_dir),closed_missions=len(closed),action='Prefer a different sufficient mathematical mechanism after local-only trials. Use existing reproduced-defect staging and publication guard. No code generation is automatically executed.',scope=SCOPE)
    if hive is not None:report['hive']=diagnose(hive)
    return report

def main():
    ops=dict(capabilities=capabilities,branch=branch,seed_logic=seed_logic,harvest=harvest,context=context,diagnose=diagnose,plan=plan,trial_report=trial_report);p=argparse.ArgumentParser();p.add_argument('op',choices=ops);p.add_argument('input');a=p.parse_args();print(S.canonical(ops[a.op](**json.loads(Path(a.input).read_text()))))
if __name__=='__main__':main()
