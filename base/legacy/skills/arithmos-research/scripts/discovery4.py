"""ARITHMOS 4.0: advisory discovery controller, exact pilots and durable AION bridge.
No model calls, proof oracle, or execution of imported research text.
"""
import argparse
import hashlib
import itertools
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from fractions import Fraction

import aion
import hermes

MECHANISMS = {
    'arithmetic': ['valuation', 'multiplicative order', 'modular obstruction', 'descent', 'factorization'],
    'graphs': ['extremal deletion', 'distance layers', 'dual covering', 'independent sets', 'spectral representation'],
    'geometry': ['Gram matrix', 'rank constraints', 'distance polynomial', 'convexity', 'projection'],
    'algebra': ['ideal membership', 'factorization', 'normal form', 'invariant', 'specialization'],
    'analysis': ['sharp inequality', 'compactness', 'asymptotic reduction', 'monotonicity', 'integral transform'],
    'combinatorics': ['double counting', 'injection', 'extremal configuration', 'generating function', 'recurrence'],
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def words(s):
    return set(re.findall(r'\w+', s.casefold()))


def canonical(s):
    return ' '.join(re.findall(r'\w+', s.casefold()))


def nonempty(x):
    return isinstance(x, str) and bool(x.strip()) and len(x) <= 16000


def noesis(domain, obstacle, failed=(), experience=()):
    """Generate distinct mechanisms to investigate, never label a hint a proof."""
    require(domain in MECHANISMS and nonempty(obstacle), 'domain/obstacle required')
    banned = {canonical(x) for x in failed}
    hints = [dict(mechanism=m, origin='mechanism library') for m in MECHANISMS[domain] if canonical(m) not in banned]
    for e in experience:
        m = e['mechanism']
        if e['outcome'] == 'reviewed_success' and canonical(m) not in banned and all(canonical(m) != canonical(h['mechanism']) for h in hints):
            hints.append(dict(mechanism=m, origin=e['id']))
    return [dict(h, obstacle=obstacle, status='hypothesis', obligation='supply a concrete construction, falsification pilot and sufficient lift') for h in hints]


def metamorphosis(route):
    """Gate representation changes; the mathematical lifts remain subject to review."""
    keys = ('source_domain','target_domain','map','hypotheses','lift','loss','pilot')
    require(all(nonempty(route.get(k)) for k in keys), 'incomplete transformation')
    require(canonical(route['map']) != canonical(route['lift']), 'map and lifting argument must differ')
    require(route.get('relation') in ('sufficient','equivalence','refutation'), 'invalid relation')
    if route['relation'] == 'equivalence':
        require(nonempty(route.get('reverse')) and canonical(route['reverse']) != canonical(route['lift']), 'reverse implication required')
    return {'status':'proposed—not mathematically verified','route':route}


def telos(nodes, routes, established=()):
    """Minimize unresolved weighted AND/OR proof obligations; shared nodes counted once.
    Weights are declared effort heuristics, not measured probabilities or proof coverage.
    """
    require(isinstance(nodes,dict) and 1 <= len(nodes) <= 18 and 'target' in nodes, '1–18 nodes including target required')
    require(all(type(w) is int and 0 < w <= 10000 for w in nodes.values()), 'positive integer weights required')
    proven=set(established); require(proven <= nodes.keys(), 'unknown established node')
    require(isinstance(routes,list) and len(routes)<=32, 'at most 32 routes')
    by={k:[] for k in nodes}
    for r in routes:
        require(r.get('goal') in nodes and isinstance(r.get('needs'),list) and bool(r['needs']) and set(r['needs']) <= nodes.keys() and nonempty(r.get('lift')), 'invalid proof route')
        by[r['goal']].append(tuple(r['needs']))
    # Reject cycles throughout, including unused routes.
    visiting=set(); done=set()
    def visit(n):
        require(n not in visiting,'cyclic proof dependency')
        if n in done:return
        visiting.add(n)
        for branch in by[n]:
            for child in branch:visit(child)
        visiting.remove(n);done.add(n)
    for n in nodes:visit(n)
    memo={}
    def options(n):
        if n in memo:return memo[n]
        if n in proven:return [frozenset()]
        # Direct unresolved leaf; for decomposed nodes compare explicit sufficient routes.
        opts={frozenset([n])} if not by[n] else set()
        for branch in by[n]:
            combinations={frozenset([n])}
            for child in branch:
                combinations={a|b for a in combinations for b in options(child)}
                require(len(combinations)<=4096,'proof graph option cap')
            opts.update(combinations)
            require(len(opts)<=4096,'proof graph option cap')
        memo[n]=sorted(opts,key=lambda x:(sum(nodes[k] for k in x),sorted(x)))
        return memo[n]
    best=options('target')[0]
    return dict(remaining=sorted(best),residual=sum(nodes[k] for k in best),status='advisory effort estimate; not proof coverage')


def agon(proposals, remaining, blocked=()):
    """Select an attack by evidence, sufficient lift, residual effort and cost."""
    require(type(remaining) is int and remaining>=0,'invalid budget')
    require(isinstance(proposals,list) and len(proposals)<=12,'at most 12 proposals')
    eligible=[]; rejected=[]; seen=set(); ids=set(); blocked={canonical(x) for x in blocked}
    for p in proposals:
        require(all(nonempty(p.get(k)) for k in ('id','mechanism','obligation','lift','pilot','falsifier')), 'incomplete proposal')
        require(p['id'] not in ids,'duplicate proposal id');ids.add(p['id'])
        require(p.get('method') in hermes.METHODS, 'invalid HERMES method')
        require(p.get('evidence') in ('hypothesis','exact_pilot','reviewed_lemma','complete_candidate','refuted'),'invalid evidence class')
        require(all(type(p.get(k)) is int and p[k]>=0 for k in ('cost','residual')), 'invalid effort')
        require(p['cost']>=1,'positive action cost required')
        sig=canonical(p['mechanism'])
        if sig in blocked or p['method'] in blocked or p['cost']>remaining or p['evidence']=='refuted':
            rejected.append(p['id']);continue
        # Evidence classes are supplied by the caller, not automatically certified.
        rank={'hypothesis':0,'exact_pilot':1,'reviewed_lemma':2,'complete_candidate':3}[p['evidence']]
        eligible.append(((-rank,p['residual'],p['cost'],p['id']),p))
    ordered=[]
    for _,p in sorted(eligible,key=lambda t:t[0]):
        sig=canonical(p['mechanism'])
        if sig in seen:rejected.append(p['id']);continue
        seen.add(sig);ordered.append(p)
    return dict(selected=ordered[0] if ordered else None, ranking=[p['id'] for p in ordered],rejected=rejected, status='advisory ranking from declared evidence')


def remember(path, entry):
    """Store attributed case evidence; never transfer a lemma without rechecking hypotheses."""
    required=('domain','mechanism','hypotheses','argument','outcome','source','review')
    require(all(nonempty(entry.get(k)) for k in required),'incomplete experience')
    require(entry['outcome'] in ('reviewed_success','structural_failure','inconclusive'),'invalid outcome')
    require(entry['domain'] in MECHANISMS,'unknown domain')
    record={k:entry[k] for k in required}
    record['id']=hermes.digest(record)
    path=Path(path); old=json.loads(path.read_text()) if path.exists() else []
    require(isinstance(old,list) and len(old)<10000,'invalid experience store')
    if any(e['id']==record['id'] for e in old):return record
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=path.parent,delete=False) as f:
        json.dump(old+[record],f,ensure_ascii=False,indent=2); temp=Path(f.name)
    os.replace(temp,path)
    return record


def recall(path, domain, obstacle, limit=5):
    require(domain in MECHANISMS and type(limit) is int and 1<=limit<=20,'invalid query')
    path=Path(path); entries=json.loads(path.read_text()) if path.exists() else []
    for e in entries:require(e['id']==hermes.digest({k:v for k,v in e.items() if k!='id'}),'damaged experience record')
    q=words(obstacle)
    candidates=[e for e in entries if e['domain']==domain or q&words(e['argument']+' '+e['mechanism'])]
    return sorted(candidates,key=lambda e:(e['domain']!=domain,-len(q&words(e['mechanism']+' '+e['argument'])),e['id']))[:limit]


def hybrid(task):
    """Bounded exact arithmetic and optional isolated CAS/SMT adapters."""
    kind=task.get('kind')
    if kind=='modular_roots':
        c=task['coefficients'];m=task['modulus']
        require(isinstance(c,list) and 1<=len(c)<=64 and all(type(a) is int and a.bit_length()<=4096 for a in c) and type(m) is int and 2<=m<=100000,'invalid polynomial/modulus')
        def value(x):
            y=0
            for a in c:y=(y*x+a)%m
            return y
        roots=[x for x in range(m) if value(x)==0]
        return dict(status='exact',roots=roots,modulus=m,integer_root_obstruction=not roots,scope='all residue classes; integer roots excluded only if no residues')
    if kind=='linear_system':
        A=task['matrix'];b=task['rhs'];require(1<=len(A)<=24 and len(b)==len(A) and 1<=len(A[0])<=24 and all(len(r)==len(A[0]) for r in A),'invalid dimensions')
        def rational(x):
            require(type(x) is int or isinstance(x,str) and len(x)<=128,'use integers or rational strings')
            return Fraction(x)
        a=[[rational(x) for x in row]+[rational(y)] for row,y in zip(A,b)];n=len(A[0]);i=0;pivots=[]
        for j in range(n):
            k=next((k for k in range(i,len(a)) if a[k][j]),None)
            if k is None:continue
            a[i],a[k]=a[k],a[i];v=a[i][j];a[i]=[x/v for x in a[i]]
            for k in range(len(a)):
                if k!=i:
                    v=a[k][j];a[k]=[x-v*y for x,y in zip(a[k],a[i])]
            pivots.append(j);i+=1
        inconsistent=any(not any(r[:n]) and r[n] for r in a)
        return dict(status='exact',consistent=not inconsistent,rank=len(pivots),rref=[[str(x) for x in r] for r in a],scope='rational linear system')
    if kind=='positivity':
        import positivity
        cert=positivity.attack(task);return dict(status='exact certificate' if positivity.check(task,cert) else 'inconclusive',certificate=cert)
    if kind in ('groebner','sat','smt_linear_integer','logos','proofsearch','proofmodel','research49'):
        try:
            p=subprocess.run([sys.executable,str(Path(__file__).resolve()),'worker'],input=json.dumps(task),text=True,capture_output=True,timeout=12)
            return json.loads(p.stdout) if p.returncode==0 else dict(status='backend error',detail=p.stderr[-500:])
        except subprocess.TimeoutExpired:return dict(status='timeout')
    raise ValueError('unsupported pilot')


def worker(t):
    kind=t['kind']
    if kind=='research49':
        import research49 as r49
        require(set(t)=={'kind','engine'},'invalid 4.9 pilot envelope')
        return r49.execute(t['engine'])
    if kind in ('proofsearch','proofmodel'):
        import proofsearch as ps
        if kind=='proofsearch':
            require(set(t)<= {'kind','problem','steps','snapshot'} and 'problem' in t,'invalid proof search pilot')
            return ps.run(t['problem'],t.get('steps'),t.get('snapshot'))
        require(set(t)<= {'kind','problem','max_domain','work'} and 'problem' in t,'invalid model pilot')
        return ps.search_model(t['problem'],t.get('max_domain',3),t.get('work',500000))
    if kind=='logos':
        import logos
        require(set(t)<= {'kind','task','work'} and 'task' in t,'invalid LOGOS pilot envelope')
        return logos.search(t['task'],t.get('work',180_000))
    if kind=='groebner':
        try:import sympy as s
        except ImportError:return dict(status='unavailable',backend='sympy')
        n=t['variables'];polys=t['polynomials'];require(type(n) is int and 1<=n<=5 and 1<=len(polys)<=12,'invalid Groebner size')
        xs=s.symbols('x0:'+str(n));ps=[]
        for poly in polys:
            require(len(poly)<=80,'too many terms');p=0
            for c,exps in poly:
                require(type(c) is int and c.bit_length()<=256 and len(exps)==n and all(type(e) is int and 0<=e<=8 for e in exps) and sum(exps)<=10,'invalid monomial')
                p+=c*math.prod(x**e for x,e in zip(xs,exps))
            ps.append(p)
        g=s.groebner(ps,*xs,domain=s.QQ);return dict(status='exact CAS result',basis=[str(x) for x in g.polys],unit_ideal=any(p.as_expr()==1 for p in g.polys),scope='ideal over Q; independently review certificate before proof closure')
    if kind in ('sat','smt_linear_integer'):
        try:import z3
        except ImportError:return dict(status='unavailable',backend='z3-solver')
        n=t['variables'];require(type(n) is int and 1<=n<=64,'invalid variable count');solver=z3.Solver();solver.set(timeout=8000)
        if kind=='sat':
            xs=[z3.Bool('b'+str(i)) for i in range(n)];cs=t['clauses'];require(len(cs)<=256,'too many clauses')
            for c in cs:
                require(len(c)<=64 and all(type(k) is int and 1<=abs(k)<=n for k in c),'invalid literal');solver.add(z3.Or(*[xs[k-1] if k>0 else z3.Not(xs[-k-1]) for k in c]))
        else:
            xs=[z3.Int('x'+str(i)) for i in range(n)];cs=t['constraints'];require(len(cs)<=256,'too many constraints')
            for a,op,b in cs:
                require(len(a)==n and all(type(k) is int and k.bit_length()<=256 for k in a+[b]) and op in ('=','<=','>='),'invalid linear constraint');v=sum(k*x for k,x in zip(a,xs));solver.add({'=':v==b,'<=':v<=b,'>=':v>=b}[op])
        result=solver.check();return dict(status=str(result),model=str(solver.model()) if result==z3.sat else None,scope='encoded constraints only; independently review mapping and certificate')
    raise ValueError('unknown worker')


def plan_case(case, original, request):
    aion.context_limit_valid(request.get("context_limit"))
    d=aion.control(case,original,'Arithmos Persistence Status')['data'];p=d['packet']['state']
    remaining=min(d['limit'],d.get('checkpoint_limit',d['limit']))-d['actions']
    require(d['status']=='active' and remaining>0 and p['phase'] in ('THEORY','REVIEW'),'case not active for discovery')
    focus=request.get('focus','target');require(focus in p['frontier'],'unknown frontier')
    blocked=set(p.get('blocked',[]))|set(p.get('retired',{}).get(focus,[]))
    blocked |= {m for m in hermes.METHODS if p['spent'].get(m,0)>=p['per_method']}
    if p.get('required_method'):blocked|=set(hermes.METHODS)-{p['required_method']}
    proposals=request.get('proposals',[])
    for proposal in proposals:
        if 'transformation' in proposal:metamorphosis(proposal['transformation'])
    available=min(remaining,p['total']-sum(p['spent'].values()))
    obstacle=p['frontier'][focus]['obstacle']; domain=request['domain']
    import evolution as ev
    config=request.get('learning',{})
    records=ev.verify_records(ev.read(config['feedback_path'],[])) if config.get('feedback_path') else []
    policy=ev.state(config['policy_path'])['policy'] if config.get('policy_path') else ev.POLICY
    result=ev.rank(domain,obstacle,proposals,available,blocked,records,policy)
    recalled=ev.recall(config.get('memory_path'),domain,obstacle)
    combined={e['id']:e for e in recalled+request.get('experience',[])}
    result.update(parent=d['packet']['sha256'],focus=focus,remaining_checkpoints=remaining,hints=noesis(domain,obstacle,request.get('failed_mechanisms',[]),combined.values()),metanoia=ev.diagnose(records,domain,obstacle),eureka=ev.eureka(domain,obstacle),budget_advice=ev.budget([next(x for x in proposals if x['id']==k) for k in result['ranking']],available),policy=policy,feedback_count=len(records),recalled_ids=list(combined))
    if 'graph' in request:result['closure']=telos(**request['graph'])
    if request.get('adaptive45'):
        import intelligence45 as i45
        cfg=request['adaptive45']; state=Path(cfg['state_dir']) if cfg.get('state_dir') else None
        fresh=ev.verify_records(ev.read(state/'prospective.json',[])) if state else []
        active_policy=ev.read(state/'evolution45.json',{'policy':i45.policy()})['policy'] if state else i45.policy()
        hist=i45.history(); actual=hist['feedback']+fresh
        # Use historical records as prior knowledge only, never as fresh holdout.
        adaptive=i45.dialectica(proposals,available,blocked,actual,domain,active_policy,convergence=request.get("convergence"),graph=request.get("graph"))
        result.update(ranking=adaptive['ranking'], selected=adaptive['selected'], rejected=adaptive['rejected'], adaptive45=adaptive, recalled45=i45.anamnesis(domain,adaptive['selected']['mechanism'] if adaptive['selected'] else obstacle,obstacle), policy45=active_policy)
        if 'graph' in request:result['closure']=i45.oracle(**request['graph'])
    if 'logos_evidence' in request:
        import logos
        result['logos']=logos.review_evidence(request['logos_evidence'],result['parent'],{x['id'] for x in proposals})
    for field,fn in (('proof_search_evidence','review_evidence'),('proof_search_frontiers','review_frontiers'),('proof_search_models','review_models')):
        if field in request:
            import proofsearch as ps
            result[field]=getattr(ps,fn)(request[field],result['parent'],{x['id'] for x in proposals})
    for field,fn in (('research49_evidence','review_evidence'),('research49_frontiers','review_frontiers')):
        if field in request:
            import research49 as r49
            result[field]=getattr(r49,fn)(request[field],result['parent'],{x['id'] for x in proposals})
    if 'research49_knowledge' in request:
        import theorem49 as th49
        cfg=request['research49_knowledge'];require(isinstance(cfg,dict) and set(cfg)<={'query','limit'} and nonempty(cfg.get('query')),'invalid 4.9 knowledge request')
        result['research49_knowledge']=th49.knowledge(cfg['query'],domain,cfg.get('limit',6))
    if 'research500' in request:
        import supervisor500 as sv
        require(request.get('research491') is not None and request.get('maieutica'),'5.0 requires the existing 4.9.1 and MAIEUTICA gates')
        result['research500']=sv.plan(case,original,result['parent'],request['research500'],{x['id'] for x in proposals})
        if result['research500'].get('evidence'):
            result['research49_evidence']=result.get('research49_evidence',[])+result['research500']['evidence']
    if 'research491' in request:
        import strategy491
        require(request.get('maieutica') and request.get('adaptive45') and request.get('convergence'),'4.9.1 requires original adaptive and prompt gates')
        cfg=request['research491'];require(isinstance(cfg,dict) and set(cfg)<={'state_dir','mission','full_graph'},'invalid 4.9.1 config')
        refinement=strategy491.refine_ranking(request,result)
        if refinement['changed']:
            result['ranking']=refinement['ranking'];result['selected']=next(x for x in proposals if x['id']==result['ranking'][0])
            result['adaptive45']=dict(result['adaptive45'],ranking=result['ranking'],selected=result['selected'])
        result['research491']=strategy491.intervention(request,result)
        result['research491']['ranking_review']=refinement
    if request.get('maieutica'):
        import maieutica as m
        result['maieutica']=m.prepare(aion.load(case,original),request,result)
    return result


def commit(case,original,request,event,journal,prompt_id=None):
    """One explicit, selected HERMES event. AION alone writes/charges the checkpoint."""
    result=plan_case(case,original,request);winner=result['selected'];require(winner is not None,'no viable proposal')
    if request.get('maieutica'):
        require(prompt_id==result['maieutica']['selected']['id'],'stale or missing MAIEUTICA prompt receipt')
    require(event['parent']==result['parent'] and event['method']==winner['method'] and event.get('focus','target')==result['focus'],'event is stale or mismatched')
    require(event.get('action') not in ('solve','audit','review'),'use original review/verification gate')
    # Validate the original event independently of the advisory ranking.
    doc=aion.load(case,original);aion.apply_event(doc['data']['packet'],original,event)
    return aion.run(case,original,lambda brief:event if brief['parent']==result['parent'] else None,journal=journal,max_steps=1,limit=request.get('context_limit'))


def main():
    if len(sys.argv)==2 and sys.argv[1]=='worker':print(json.dumps(worker(json.load(sys.stdin))));return
    p=argparse.ArgumentParser();p.add_argument('operation',choices=['pilot','noesis','metamorphosis','telos','agon','remember','recall','plan','commit']);p.add_argument('input');args=p.parse_args();t=json.loads(Path(args.input).read_text())
    ops={'pilot':lambda:hybrid(t),'noesis':lambda:noesis(**t),'metamorphosis':lambda:metamorphosis(t),'telos':lambda:telos(**t),'agon':lambda:agon(**t),'remember':lambda:remember(**t),'recall':lambda:recall(**t),'plan':lambda:plan_case(t['case'],t['original'],t['request']),'commit':lambda:commit(t['case'],t['original'],t['request'],t['event'],t['journal'],t.get('prompt_id'))}
    print(json.dumps(ops[args.operation](),ensure_ascii=False))

if __name__=='__main__':main()
