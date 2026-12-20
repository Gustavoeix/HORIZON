"""Certified computational algebraic geometry over Q / characteristic zero.

Homogeneous ideals are handled with a degree-compatible monomial order. The
certificate contains original-generator combinations and is checked against ALL
S-pairs, not the search engine's status. Projective emptiness and smooth complete
intersection tests use a full affine-chart cover and unit-ideal certificates.
This is not a general engine for schemes over arbitrary fields or Hodge theory.
"""
from fractions import Fraction as Q
from itertools import combinations, permutations
from math import prod, comb
import heapq
import logos as L
import proofsearch as S


def need(v,msg):
    if not v:raise ValueError(msg)


def parse_ideal(t,b,extra=()):
    S.keys(t,('kind','variables','generators'),extra)
    names=L.variable_names(t);n=len(names);need(n<=6,'geometry dimension cap');raw=t['generators']
    need(isinstance(raw,list) and len(raw)<=12,'generator cap');r=L.Ring(n,b);gs=[r.parse(p) for p in raw]
    need(all(len({sum(e) for e in p})<=1 for p in gs),'homogeneous generators required')
    return r,gs


def lcm(a,c):return tuple(max(x,y) for x,y in zip(a,c))


def spoly(r,a,c):
    e,x=r.leading(a);f,y=r.leading(c);g=lcm(e,f)
    return r.add(r.monomial(a,L.quotient(g,e),1/x),r.monomial(c,L.quotient(g,f),1/y),Q(-1))


def complete(r,gs):
    """Full Buchberger completion; do not early-stop at target membership."""
    engine=L.IdealSearch(r,gs)
    for i,g in enumerate(gs):
        if g:engine.insert(g,{i:r.const(1)})
    while engine.queue:
        r.budget.charge()
        _,g,i,j=heapq.heappop(engine.queue);a,c=engine.basis[i],engine.basis[j]
        u,v=L.quotient(g,a.leading),L.quotient(g,c.leading)
        s=r.add(r.monomial(a.polynomial,u,Q(1)),r.monomial(c.polynomial,v,Q(1)),Q(-1))
        rep=L.vec_add(r,L.vec_monomial(r,a.combination,u,Q(1)),L.vec_monomial(r,c.combination,v,Q(1)),Q(-1))
        engine.insert(s,rep)
    return engine.basis


def normal_form(r,p,basis):
    # Independent division algorithm used for certificate replay. No trust in
    # the search ordering, product criterion, cached reductions or queue.
    divisors=[(r.leading(g),g) for g in basis];p=dict(p);rem={}
    while p:
        r.budget.charge(1+len(divisors));e,c=r.leading(p)
        for (f,v),g in divisors:
            if L.divides(f,e):
                p=r.add(p,r.monomial(g,L.quotient(e,f),c/v),Q(-1));break
        else:
            rem[e]=c;del p[e]
    return rem


def combination(r,gs,raw):
    need(isinstance(raw,list) and len(raw)<=len(gs),'multiplier count');seen=set();v={}
    for entry in raw:
        need(isinstance(entry,list) and len(entry)==2,'multiplier entry');i=entry[0]
        need(type(i) is int and 0<=i<len(gs) and i not in seen,'invalid multiplier index');seen.add(i)
        v=r.add(v,r.mul(r.parse(entry[1],certificate=True),gs[i]))
    return v


def replay_basis(r,gs,raw):
    need(isinstance(raw,list) and len(raw)<=L.MAX_BASIS,'basis cap');basis=[]
    for row in raw:
        S.keys(row,('poly','combination'));g=r.parse(row['poly'],certificate=True)
        need(g and r.leading(g)[1]==1,'basis must be nonzero and monic')
        need(len({sum(e) for e in g})==1,'basis is not homogeneous')
        need(combination(r,gs,row['combination'])==g,'basis element not certified in original ideal');basis.append(g)
    for g in gs:need(not normal_form(r,g,basis),'original generator does not reduce to zero')
    for i,a in enumerate(basis):
        for c in basis[:i]:
            r.budget.charge();need(not normal_form(r,spoly(r,a,c),basis),'Buchberger criterion fails')
    return basis


def minimal_monomials(exponents):
    out=[]
    for e in sorted(set(exponents),key=L.Ring.order):
        if not any(L.divides(f,e) for f in out):out.append(e)
    return out


def trim(p):
    p=list(p)
    while p and not p[-1]:p.pop()
    return p


def hilbert_data(r,basis):
    """Hilbert series H(t)=P(t)/(1-t)^n by monomial inclusion-exclusion.

    Aggregate subsets by their lcm rather than enumerating every subset. For
    each generator e, add -c_g at lcm(g,e) for all signed terms c_g. Then
    sum by total degree. The final reduced pole order gives Krull dimension;
    reduced numerator at 1 gives multiplicity (length in dimension zero).
    The eventual Hilbert polynomial is sum_j P_j binom(k-j+n-1,n-1).
    """
    b=r.budget;n=r.n;minimal=minimal_monomials([r.leading(g)[0] for g in basis])
    signed={r.zero:1}
    for e in minimal:
        new=dict(signed)
        for f,c in signed.items():
            b.charge();g=lcm(e,f);new[g]=new.get(g,0)-c
        signed={f:c for f,c in new.items() if c}
        if len(signed)>8192:raise L.Exhausted('Hilbert lcm lattice cap')
    p={}
    for e,c in signed.items():b.charge();d=sum(e);p[d]=p.get(d,0)+c
    numerator=trim([p.get(i,0) for i in range(max(p,default=0)+1)])
    if not numerator:
        return dict(initial_generators=[list(x) for x in minimal],numerator=[],denominator_power=n,reduced_numerator=[],krull_dimension=None,projective_dimension=None,multiplicity=0,hilbert_polynomial=[],valid_from=0)
    # Divide exactly by (1-t) while P(1)=0. For P=(1-t)Q, Q coefficients
    # are prefix sums of P. For a nonzero standard graded algebra pole order
    # is nonnegative, including a finite-dimensional algebra.
    red=list(numerator);d=n
    while sum(red)==0:
        need(d>0,'invalid Hilbert series pole order');z=0;out=[]
        for c in red[:-1]:b.charge();z+=c;out.append(z)
        red=trim(out);d-=1
    need(sum(red)>0,'nonpositive Hilbert multiplicity')
    # Compute eventual polynomial in k using product formula for binomial.
    # If d=0, H is polynomial, so eventual Hilbert polynomial is zero.
    hp=[Q(0)]*max(1,d)
    if d>0:
        for j,c in enumerate(red):
            if not c:continue
            term=[Q(c)]
            for h in range(1,d):
                new=[Q(0)]*(len(term)+1)
                for i,v in enumerate(term):
                    b.charge(2);new[i]=b.coefficient(new[i]+v*Q(h-j,h));new[i+1]=b.coefficient(new[i+1]+v/Q(h))
                term=new
            for i,v in enumerate(term):hp[i]=b.coefficient(hp[i]+v)
    return dict(initial_generators=[list(x) for x in minimal],numerator=numerator,denominator_power=n,
                reduced_numerator=red,krull_dimension=d,projective_dimension=(d-1 if d else None),
                multiplicity=sum(red),hilbert_polynomial=[str(x) for x in trim(hp)],valid_from=(len(red)-1 if d else len(red)))


def hilbert_search(t,b):
    r,gs=parse_ideal(t,b);basis=complete(r,gs)
    evidence=[{'poly':r.expand(g.polynomial),'combination':L.encode_combination(r,g.combination)} for g in basis]
    return 'proved',{'groebner_basis':evidence,'hilbert':hilbert_data(r,[g.polynomial for g in basis])}


def hilbert_verify(t,e,claim,b):
    need(claim=='proved','unsupported geometry claim');S.keys(e,('groebner_basis','hilbert'));r,gs=parse_ideal(t,b)
    basis=replay_basis(r,gs,e['groebner_basis']);need(hilbert_data(r,basis)==e['hilbert'],'wrong Hilbert data')


def derivative(r,p,i):
    out={}
    for e,c in p.items():
        r.budget.charge()
        if e[i]:
            f=list(e);f[i]-=1;out[tuple(f)]=c*e[i]
    return r.clean(out)


def det(r,a):
    n=len(a);p={}
    for perm in permutations(range(n)):
        term=r.const((-1)**sum(perm[i]>perm[j] for i in range(n) for j in range(i+1,n)))
        for i,j in enumerate(perm):term=r.mul(term,a[i][j])
        p=r.add(p,term)
    return p


def chart_data(t,b,smooth=False):
    r,gs=parse_ideal(t,b);n=r.n;need(n>=2,'projective space requires at least two homogeneous coordinates here')
    base=list(gs)
    if smooth:
        # Smoothness of the zero scheme of r equations follows from full row
        # rank of their differential everywhere on each affine chart. Euler's
        # identity at a common zero shows that column i is a combination of the
        # other columns on x_i=1, so full homogeneous Jacobian rank suffices.
        k=len(gs);need(1<=k<=min(3,n-1) and all(p and sum(next(iter(p)))>0 for p in gs),'positive-degree complete intersection equations required')
        jac=[[derivative(r,p,j) for j in range(n)] for p in gs]
        base.extend(det(r,[[row[j] for j in js] for row in jac]) for js in combinations(range(n),k))
    need(len(base)<=32,'chart generator cap')
    return r,base


def chart_search(t,b,smooth=False):
    r,base=chart_data(t,b,smooth);out=[]
    for i in range(r.n):
        gs=base+[r.add(r.var(i),r.const(-1))]
        engine=L.IdealSearch(r,gs);rep=engine.solve(r.const(1))
        if rep is None:return 'unknown',None
        out.append(L.encode_combination(r,rep))
    return 'proved',{'charts':out,'rank':len(t['generators']) if smooth else None}


def chart_verify(t,e,claim,b,smooth=False):
    need(claim=='proved','unsupported projective claim');S.keys(e,('charts','rank'));r,base=chart_data(t,b,smooth)
    need(e['rank']==(len(t['generators']) if smooth else None),'wrong Jacobian rank');need(isinstance(e['charts'],list) and len(e['charts'])==r.n,'incomplete projective chart cover')
    for i,cert in enumerate(e['charts']):
        gs=base+[r.add(r.var(i),r.const(-1))]
        need(combination(r,gs,cert)==r.const(1),'invalid affine-chart unit ideal certificate')


def smooth_search(t,b):return chart_search(t,b,True)
def smooth_verify(t,e,claim,b):return chart_verify(t,e,claim,b,True)


def containment_data(t,b):
    r,gs=parse_ideal(t,b,('targets',));need(r.n>=2,'projective coordinates required')
    raw=t['targets'];need(isinstance(raw,list) and 1<=len(raw)<=8,'target generator cap');targets=[r.parse(p) for p in raw]
    need(all(len({sum(e) for e in p})<=1 for p in targets),'homogeneous target generators required')
    # In each chart x_i=1, check that no point has f_j!=0, using 1-z*f_j=0.
    # This proves radical/set-theoretic inclusion over C, not equality of schemes.
    ext=L.Ring(r.n+1,b);base=[ext.lift(p) for p in gs];tasks=[]
    for j,f in enumerate(targets):
        if not f:continue
        neq=ext.add(ext.const(1),ext.mul(ext.var(r.n),ext.lift(f)),Q(-1))
        for i in range(r.n):tasks.append((j,i,base+[ext.add(ext.var(i),ext.const(-1)),neq]))
    return ext,tasks


def containment_search(t,b):
    r,tasks=containment_data(t,b);rows=[]
    for j,i,gs in tasks:
        e=L.IdealSearch(r,gs).solve(r.const(1))
        if e is None:return 'unknown',None
        rows.append({'target':j,'chart':i,'combination':L.encode_combination(r,e)})
    return 'proved',{'charts':rows}


def containment_verify(t,e,claim,b):
    need(claim=='proved','unsupported containment claim');S.keys(e,('charts',));r,tasks=containment_data(t,b)
    need(isinstance(e['charts'],list) and len(e['charts'])==len(tasks),'incomplete projective cover')
    for row,(j,i,gs) in zip(e['charts'],tasks):
        S.keys(row,('target','chart','combination'));need(row['target']==j and row['chart']==i,'chart not bound to target')
        need(combination(r,gs,row['combination'])==r.const(1),'invalid containment certificate')


ENGINES={'groebner_hilbert':(hilbert_search,hilbert_verify),
         'projective_empty':(chart_search,chart_verify),
         'projective_smooth_ci':(smooth_search,smooth_verify),
         'projective_containment':(containment_search,containment_verify)}
