"""Exact candidate invention and theory construction, with no invented axioms.
Supported objects: rational polynomial transitions, first-order sequents,
finite Boolean specifications, and structural term abstractions.
"""
from collections import Counter,defaultdict
from itertools import product,combinations
import argparse,json
from pathlib import Path
import proofsearch as S
import research49 as R
import search500 as DS
import theorem49 as T
import logos as L
import abstraction49 as A


def generalize(terms):
    """Least general first-order anti-unifier of ground terms. Shared
    discrepancies get the same hole. Holes are not logical assertions."""
    S.need(isinstance(terms,list) and 2<=len(terms)<=32,'term count')
    ts=[S.term(t) for t in terms];holes={};subs=[{} for _ in ts]
    def rec(xs):
        if all(x==xs[0] for x in xs):return xs[0]
        if all(x[0]=='f' and x[:2]==xs[0][:2] and len(x)==len(xs[0]) for x in xs):
            return (*xs[0][:2],*(rec([x[i] for x in xs]) for i in range(2,len(xs[0]))))
        key=tuple(xs)
        if key not in holes:holes[key]='h'+str(len(holes))
        h=holes[key]
        for m,x in zip(subs,xs):m[h]=x
        return ('hole',h)
    pattern=rec(ts)
    def instantiate(p,m):
        if p[0]=='hole':return m[p[1]]
        if p[0]=='f':return (*p[:2],*(instantiate(x,m) for x in p[2:]))
        return p
    S.need(all(instantiate(pattern,m)==t for t,m in zip(ts,subs)),'abstraction replay failed')
    return dict(pattern=pattern,substitutions=subs,scope='Syntactic generalization, not a universally valid theorem.')


def equivalence(assumptions,left,right,steps=300):
    S.integer(steps,2,4000,'steps');a=dict(assumptions=assumptions,goal=['imp',left,right]);b=dict(assumptions=assumptions,goal=['imp',right,left]);rs=[]
    for p,n in ((a,steps//2),(b,steps-steps//2)):
        r=DS.run(p,n);rs.append(dict(problem=p,status=r['status'],certificate=r['certificate']))
    return dict(status='proved' if all(r['status']=='proved' and S.verify(r['problem'],r['certificate'])['valid'] for r in rs) else 'unknown',directions=rs)


def candidates(problem,limit=24):
    """Generate subformula, implication-chain and conjunction candidates.
    Reject open-variable/ill-scoped goals; never add them as assumptions."""
    S.integer(limit,1,64,'candidate cap');root,*_=S.parse_problem(problem);fs=list(root.assumptions)+[root.goal];pool={};ground=[]
    def offer(f,kind):
        try:q=S.formula(f)
        except ValueError:return
        if q[0] in ('true','false','exact') or root.has(q) or S.alpha_key(q)==S.alpha_key(root.goal):return
        pool.setdefault(S.alpha_key(q),dict(goal=q,mechanism=kind))
    for f in fs:
        for g in S.subformulas(f):
            offer(g,'structural decomposition')
            try:
                g=S.formula(g)
                if g[0]=='imp':ground.append(g)
            except ValueError:pass
    for a,b in product(ground,repeat=2):
        if S.alpha_key(a[2])==S.alpha_key(b[1]):offer(('imp',a[1],b[2]),'implication composition')
        if len(pool)>=4*limit:break
    return sorted(pool.values(),key=lambda r:(S.size(r['goal']),S.canonical(r['goal'])))[:limit]


def theory(problem,steps=400,limit=12):
    """Bounded recursive lemma search. Only individually proved sequents are
    retained. Final composition uses imported conditional theorem proofs."""
    S.integer(steps,10,4000,'expansions');S.integer(limit,1,32,'lemmas');S.parse_problem(problem);S.need(not problem.get('exact_tasks'),'multi-attempt theory search requires logic-only sublemmas; schedule exact tasks separately');spent=0;library=[];trials=[]
    # Direct proof before inventing an auxiliary theory.
    first=max(1,steps//4);r=DS.run(problem,first);spent+=first
    if r['status']=='proved':return dict(status='proved',certificate=r['certificate'],engine={'kind':'logic','task':problem,'steps':steps},lemmas=[],trials=[],reserved_expansions=spent)
    remain=steps-spent;per=max(1,remain//(2*limit));pending=candidates(problem,limit)
    for row in pending:
        if spent+per>=steps:break
        # No extra axioms: same hypotheses and exact registry as locked root.
        p=dict(problem,goal=row['goal']);r=DS.run(p,per);spent+=per
        trials.append(dict(goal=row['goal'],mechanism=row['mechanism'],status=r['status']))
        if r['status']=='proved':
            try:
                rec=T.pack(p,r['certificate'],'Local checked sublemma','Original encoded sequent replay; no independent review.',tags=['theory500']);library.append(rec)
            except ValueError:pass # nonportable scoped symbols/exact leaves
    left=steps-spent;engine={'kind':'theorem_chain','task':problem,'library':library,'steps':left,'max_rules':min(8,max(1,len(library)))}
    r=R.execute(engine,left);spent+=left
    return dict(status=r['status'],certificate=r.get('certificate'),engine=engine,lemmas=library,trials=trials,reserved_expansions=spent,scope='Encoded theorem composition; original sufficient lift requires review.')


def abduction(problem,steps=300,limit=16):
    """Suggest explicit additional sufficient hypotheses, then try to prove
    each from the original assumptions. Never report a conditional proof as
    closure unless the missing hypothesis is independently discharged."""
    S.integer(steps,4,4000,'steps');S.integer(limit,1,32,'hypotheses');S.need(not problem.get('exact_tasks'),'multi-attempt abduction requires logic-only sublemmas');rows=candidates(problem,limit);results=[];slice=max(1,steps//max(2,2*len(rows)));spent=0
    for row in rows:
        if spent+2*slice>steps:break
        h=row['goal'];conditional=dict(problem,assumptions=problem['assumptions']+[h]);a=DS.run(conditional,slice);spent+=slice
        if a['status']!='proved':continue
        b=dict(problem,goal=h);r=DS.run(b,slice);spent+=slice
        results.append(dict(hypothesis=h,conditional_problem=conditional,conditional_certificate=a['certificate'],premise_problem=b,premise_certificate=r['certificate'],premise_status=r['status'],scope='Sufficient conditional route; original root requires composition and review.'))
    return dict(routes=results,reserved_expansions=spent)


def synthesize_boolean(variables,truth_table,max_nodes=4096):
    """Exact decision-DAG algorithm synthesis by dynamic programming over
    restrictions, optimizing number of tree queries. Full finite spec replay."""
    S.integer(variables,1,10,'variables');S.integer(max_nodes,1,60000,'state cap');n=variables;S.need(isinstance(truth_table,list) and len(truth_table)==2**n and all(type(v) is int and v in (0,1) for v in truth_table),'complete Boolean specification required')
    cache={}
    def rec(mask,bits):
        key=(mask,bits)
        if key in cache:return cache[key]
        S.need(len(cache)<max_nodes,'synthesis cap');vals={truth_table[i] for i in range(2**n) if i&mask==bits}
        if len(vals)==1:out=(0,['leaf',next(iter(vals))])
        else:
            opts=[]
            for j in range(n):
                bit=1<<j
                if not mask&bit:
                    a=rec(mask|bit,bits);b=rec(mask|bit,bits|bit);opts.append((1+max(a[0],b[0]),j,a[1],b[1]))
            d,j,a,b=min(opts,key=lambda x:(x[0],x[1]));out=(d,['if',j,a,b])
        cache[key]=out;return out
    try:d,tree=rec(0,0)
    except ValueError:return dict(status='unknown',states=len(cache))
    S.need(verify_boolean(variables,truth_table,tree),'synthesis verification failed');return dict(status='proved',tree=tree,worst_case_queries=d,states=len(cache),scope='Finite Boolean algorithm only; no asymptotic claim.')


def verify_boolean(variables,truth_table,tree):
    S.integer(variables,1,10,'variables');S.need(len(truth_table)==2**variables,'truth table size')
    def ev(t,x,seen):
        if t[0]=='leaf':S.need(len(t)==2 and t[1] in (0,1),'bad leaf');return t[1]
        S.need(t[0]=='if' and len(t)==4,'bad node');j=S.integer(t[1],0,variables-1,'query');S.need(j not in seen,'repeated query');return ev(t[2+((x>>j)&1)],x,seen|{j})
    return all(ev(tree,x,set())==v for x,v in enumerate(truth_table))


def invariant_hierarchy(task,work=600000,max_degree=4):
    S.integer(work,100,600000,'work');S.integer(max_degree,1,6,'degree');levels=[];per=work//max_degree;S.need(per>=100,'insufficient work')
    for d in range(1,max_degree+1):
        t=dict(task,degree=d)
        try:r=A.search(t,per)
        except ValueError as exc:levels.append(dict(degree=d,status='unsupported',reason=str(exc)));continue
        cert=r.get('certificate');status=r['status'];levels.append(dict(degree=d,status=status))
        if cert and status=='proved' and A.verify(t,cert)['valid']:
            return dict(status='proved',engine=dict(kind='invariant',task=t,work=per),certificate=cert,levels=levels)
    return dict(status='unknown',levels=levels)


def cegis_boolean(variables,truth_table,iterations=128):
    """Counterexample-guided synthesis of a DNF with generalized cubes.
    Each iteration greedily removes coordinates consistent with the current
    negative examples, then checks every assignment. A finite spec only."""
    n=S.integer(variables,1,10,'variables');S.integer(iterations,1,1024,'iterations');S.need(len(truth_table)==2**n and all(type(x) is int and x in (0,1) for x in truth_table),'Boolean spec')
    positive=set();negative=set();trace=[]
    for _ in range(iterations):
        cubes=[]
        for p in sorted(positive):
            mask=(1<<n)-1;bits=p
            for j in range(n):
                m=mask&~(1<<j);v=bits&m
                if all(x&m!=v for x in negative):mask,bits=m,v
            if not any(p&m==v for m,v in cubes):cubes.append((mask,bits))
        bad=next((i for i,v in enumerate(truth_table) if int(any(i&m==x for m,x in cubes))!=v),None)
        if bad is None:return dict(status='proved',cubes=cubes,trace=trace,checked_assignments=2**n,scope='Exact DNF over the complete finite specification.')
        trace.append(dict(counterexample=bad,expected=truth_table[bad],cubes=len(cubes)))
        (positive if truth_table[bad] else negative).add(bad)
    return dict(status='unknown',trace=trace)

def main():
    ops=dict(generalize=generalize,equivalence=equivalence,candidates=candidates,theory=theory,abduction=abduction,synthesize_boolean=synthesize_boolean,cegis_boolean=cegis_boolean,invariant_hierarchy=invariant_hierarchy)
    p=argparse.ArgumentParser();p.add_argument('op',choices=ops);p.add_argument('input');a=p.parse_args();print(S.canonical(ops[a.op](**json.loads(Path(a.input).read_text()))))
if __name__=='__main__':main()
