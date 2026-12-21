"""Bounded exact specialized mathematics. All inputs declarative; no external
code, numerical proof, or automatic lifting to an original research problem.
Each supported mathematical theorem has a separate certificate replay.
"""
from fractions import Fraction as Q
from math import isqrt, comb, prod
import itertools
import logos as L
import proofsearch as S
import abstraction49 as A
import analysis49 as N

CAP=L.MAX_WORK
SCOPE='Exact encoded domain only. Original hypotheses, theorem applicability and sufficient lift require host review.'

def need(ok,msg):
    if not ok: raise ValueError(msg)

def integer(x,a,b): return S.integer(x,a,b,'integer bound')
def q(x): return L.q(x)
def enc(v): return [str(x) for x in v]
def vec(x,n):
    need(isinstance(x,list) and len(x)==n,'vector dimension')
    return [q(t) for t in x]
def matrix(x,n):
    need(isinstance(x,list) and len(x)==n,'matrix dimension')
    return [vec(t,n) for t in x]
def dot(a,c,b):
    need(len(a)==len(c),'dot dimension');b.charge(len(a))
    return b.coefficient(sum((x*y for x,y in zip(a,c)),Q(0)))
def mv(a,x,b): return [dot(r,x,b) for r in a]
def mm(a,c,b): return [mv(list(zip(*c)),r,b) for r in a]
def trans(a):return list(map(list,zip(*a)))
def addv(a,c,b,f=Q(1)):
    need(len(a)==len(c),'vector dimension');b.charge(len(a));return [b.coefficient(x+f*y) for x,y in zip(a,c)]
def result(task,claim,evidence): return dict(task=S.digest(task),claim=claim,evidence=evidence)

# 1. Krylov subspaces: exact equality along every iterate of every initial vector.
def rec_parse(t):
    S.keys(t,('kind','matrix','initial','functional'));n=integer(len(t['matrix']),1,32)
    m=matrix(t['matrix'],n);need(isinstance(t['initial'],list) and 1<=len(t['initial'])<=16,'initial count')
    return n,m,[vec(x,n) for x in t['initial']],vec(t['functional'],n)
def rec_search(t,b):
    n,m,initial,f=rec_parse(t);basis=[];queue=[(i,0,x) for i,x in enumerate(initial)]
    while queue:
        i,k,x=queue.pop(0)
        if dot(f,x,b):return 'refuted',dict(initial=i,step=k,point=enc(x))
        nxt,p=A.rref(basis+[x],n,b)
        if len(nxt)==len(basis):continue
        basis=nxt;queue.append((i,k+1,mv(m,x,b)))
    # Spanning space is closed: recheck in independent replay.
    return 'proved',dict(basis=[enc(x) for x in basis])
def rec_verify(t,e,claim,b):
    n,m,initial,f=rec_parse(t)
    if claim=='refuted':
        S.keys(e,('initial','step','point'));x=initial[integer(e['initial'],0,len(initial)-1)]
        for _ in range(integer(e['step'],0,n)):x=mv(m,x,b)
        need(x==vec(e['point'],n) and dot(f,x,b)!=0,'not reachable violation');return
    S.keys(e,('basis',));need(isinstance(e['basis'],list) and len(e['basis'])<=n,'basis cap')
    rows=[vec(x,n) for x in e['basis']];base,p=A.rref(rows,n,b)
    need(all(dot(f,x,b)==0 for x in base),'functional nonzero on basis')
    for x in initial+[mv(m,x,b) for x in base]:
        need(len(A.rref(base+[x],n,b)[0])==len(base),'span not inductive')

# 2. Combinatorial Nullstellensatz, rational or prime field grids.
def prime(p,b):
    if p<2:return False
    for i in range(2,isqrt(p)+1):
        b.charge()
        if p%i==0:return False
    return True
def cn_data(t,b):
    S.keys(t,('kind','variables','poly','sets','exponents'),('prime',))
    n=integer(len(t['variables']),1,6);L.variable_names(t);r=L.Ring(n,b);p=r.parse(t['poly']);ex=t['exponents'];need(len(ex)==n,'exponents dimension')
    ex=tuple(integer(x,0,L.MAX_INPUT_DEGREE) for x in ex);need(sum(ex)<=L.MAX_INPUT_DEGREE,'degree cap')
    field=t.get('prime');
    if field is not None:
        field=integer(field,2,1000000);need(prime(field,b),'not a prime field')
    def f(x):
        if field is None:return x
        need(x.denominator%field!=0,'noninvertible denominator')
        return x.numerator*pow(x.denominator,-1,field)%field
    need(len(t['sets'])==n,'grid dimension')
    for i,arr in enumerate(t['sets']):
        need(isinstance(arr,list) and len(arr)<=128,'grid cap')
        values=[f(q(x)) for x in arr];need(len(set(values))==len(values) and len(values)>ex[i],'not enough distinct field elements')
    coeff={e:f(c) for e,c in p.items()};degree=max((sum(e) for e,c in coeff.items() if c),default=-1)
    c=coeff.get(ex,0);return degree,c,sum(ex)
def cn_search(t,b):
    d,c,k=cn_data(t,b)
    return ('proved',{'degree':d,'coefficient':str(c)}) if d<=k and c else ('unknown',None)
def cn_verify(t,e,claim,b):
    need(claim=='proved','unsupported CN claim');S.keys(e,('degree','coefficient'));d,c,k=cn_data(t,b)
    need(d<=k and c!=0 and e=={'degree':d,'coefficient':str(c)},'CN conditions fail')

# 3. Conditional expectations: construct a Boolean assignment meeting its mean.
# Multilinearization on {0,1}^n permits arbitrary exponents without extrapolation.
def bool_parse(t,b):
    S.keys(t,('kind','variables','terms','probabilities','bound'))
    n=integer(len(t['variables']),1,64);need(len(set(t['variables']))==n,'duplicate variables')
    for x in t['variables']:S.name(x)
    probs=vec(t['probabilities'],n);need(all(0<=x<=1 for x in probs),'invalid probabilities')
    need(isinstance(t['terms'],list) and len(t['terms'])<=2048,'term cap');p={}
    for row in t['terms']:
        need(isinstance(row,list) and len(row)==2 and isinstance(row[1],list) and len(row[1])<=n,'invalid Boolean monomial')
        key=tuple(sorted(set(integer(i,0,n-1) for i in row[1])));p[key]=b.coefficient(p.get(key,Q(0))+q(row[0]));b.charge()
    return n,p,probs,q(t['bound'])
def expect(p,prob,b):
    total=Q(0)
    for e,c in p.items():
        b.charge(1+len(e));term=c
        for i in e:term=b.coefficient(term*prob[i])
        total=b.coefficient(total+term)
    return total
def bool_search(t,b):
    n,p,probs,bound=bool_parse(t,b);mean=expect(p,probs,b)
    if mean<bound:return 'unknown',None
    # Conditional mean is a convex combination of the two branches.
    for i in range(n):
        probs[i]=Q(0);v=expect(p,probs,b);probs[i]=Q(1);w=expect(p,probs,b)
        if v>=w:probs[i]=Q(0)
    return 'proved',dict(point=[int(x) for x in probs],mean=str(mean),value=str(expect(p,probs,b)))
def bool_verify(t,e,claim,b):
    need(claim=='proved','unsupported Boolean claim');S.keys(e,('point','mean','value'));n,p,probs,bound=bool_parse(t,b)
    x=e['point'];need(isinstance(x,list) and len(x)==n and all(type(v) is int and v in (0,1) for v in x),'invalid assignment')
    mean=expect(p,probs,b);v=expect(p,list(map(Q,x)),b);need(q(e['mean'])==mean and mean>=bound and q(e['value'])==v and v>=mean,'invalid expectation witness')

# 4. Rational local generating functions, multiplicative convolution.
# The identities are in Q[p][[t]]; constant denominator must be exactly 1.
def euler_data(t,b):
    S.keys(t,('kind','factors','target'));need(isinstance(t['factors'],list) and 1<=len(t['factors'])<=8,'factor cap');r=L.Ring(2,b)
    def parse(z):
        S.keys(z,('numerator','denominator'));u=r.parse(z['numerator']);v=r.parse(z['denominator'])
        for p in (u,v):need({e:c for e,c in p.items() if e[1]==0}==r.const(1),'local factors need constant term one in t')
        return u,v
    a,c=r.const(1),r.const(1)
    for fac in t['factors']:
        u,v=parse(fac);a=r.mul(a,u);c=r.mul(c,v)
    u,v=parse(t['target']);return r,r.mul(a,v),r.mul(c,u)
def euler_search(t,b):
    r,a,c=euler_data(t,b);return ('proved',dict(common=r.expand(a))) if a==c else ('unknown',None)
def euler_verify(t,e,claim,b):
    need(claim=='proved','unsupported Euler claim');S.keys(e,('common',));r,a,c=euler_data(t,b);need(a==c==r.parse(e['common'],certificate=True),'cross-product identity false')

# 5. Rouché: exact root count inside centered disk via dominant monomial.
# Coefficients in Q(i), dyadic norm enclosures (no floating point arithmetic).
def cnorm_bounds(z,b,bits=24):
    b.charge(8);s=b.coefficient(z[0]**2+z[1]**2);scale=1<<bits
    k=isqrt(s.numerator*scale*scale//s.denominator);lo=Q(k,scale)
    return lo,lo if lo*lo==s else Q(k+1,scale)
def rouche_data(t,b):
    S.keys(t,('kind','coefficients','radius'),('bits',));a=t['coefficients'];need(isinstance(a,list) and 1<=len(a)<=65,'complex polynomial degree cap');a=[vec(z,2) for z in a];need(any(any(z) for z in a),'zero polynomial');r=q(t['radius']);need(r>0,'radius positive');bits=integer(t.get('bits',24),8,128)
    bounds=[];power=Q(1)
    for z in a:
        lo,hi=cnorm_bounds(z,b,bits);bounds.append((b.coefficient(lo*power),b.coefficient(hi*power)));power=b.coefficient(power*r)
    return bounds
def rouche_search(t,b):
    bounds=rouche_data(t,b);total=sum(x[1] for x in bounds)
    for k,(lo,hi) in enumerate(bounds):
        if lo>total-hi:return 'proved',dict(zeros=k,dominant_lower=str(lo),remainder_upper=str(total-hi))
    return 'unknown',None
def rouche_verify(t,e,claim,b):
    need(claim=='proved','unsupported root count claim');S.keys(e,('zeros','dominant_lower','remainder_upper'));a=rouche_data(t,b);k=integer(e['zeros'],0,len(a)-1);lo=a[k][0];hi=sum(z[1] for i,z in enumerate(a) if i!=k)
    need(lo>hi and q(e['dominant_lower'])==lo and q(e['remainder_upper'])==hi,'strict boundary dominance not established')

# 6. Hypergeometric telescoping. Find polynomial R with A R(n+1)-B R(n)=B W.
# A/B is the supplied term ratio; the host must prove nonzero B on the range.
def tele_data(t,b):
    S.keys(t,('kind','ratio_num','ratio_den','weight','degree'));r=L.Ring(1,b);a=r.parse(t['ratio_num']);c=r.parse(t['ratio_den']);w=r.parse(t['weight']);need(c,'zero denominator polynomial');d=integer(t['degree'],0,16);return r,a,c,w,d
def tele_search(t,b):
    r,a,c,w,d=tele_data(t,b);target=r.mul(c,w);cols=[]
    for j in range(d+1):
        p={(j,):Q(1)};cols.append(r.add(r.mul(a,N.shift(r,p)),r.mul(c,p),-1))
    ex=sorted(set(target).union(*(set(p) for p in cols)));rows=[[p.get(e,Q(0)) for p in cols]+[target.get(e,Q(0))] for e in ex]
    rr,piv=A.rref(rows,d+2,b)
    if d+1 in piv:return 'unknown',None
    v=[Q(0)]*(d+1)
    for row,j in zip(rr,piv):v[j]=row[-1]
    p={(j,):x for j,x in enumerate(v) if x};return 'proved',dict(multiplier=r.expand(p))
def tele_verify(t,e,claim,b):
    need(claim=='proved','unsupported telescoping claim');S.keys(e,('multiplier',));r,a,c,w,d=tele_data(t,b);p=r.parse(e['multiplier'],certificate=True);need(all(k[0]<=d for k in p),'multiplier degree exceeded');need(r.add(r.mul(a,N.shift(r,p)),r.mul(c,p),-1)==r.mul(c,w),'telescoping identity false')

# 7. Matrix energy estimates: rational LDL certificate for E(Tx)<=rho E(x).
# Useful for discrete dynamics and finite Galerkin spaces; no continuum lift.
def energy_data(t,b):
    S.keys(t,('kind','transition','energy','factor'));n=integer(len(t['transition']),1,24);m=matrix(t['transition'],n);p=matrix(t['energy'],n);rho=q(t['factor']);need(rho>=0 and p==trans(p),'invalid energy matrix/factor')
    g=mm(mm(trans(m),p,b),m,b);h=[addv([rho*x for x in u],v,b,-1) for u,v in zip(p,g)];return n,p,h
def ldl(a,b):
    # Pivoted rank-one elimination, exact rational, with Schur complements.
    n=len(a);g=[list(r) for r in a];rows=[]
    while any(any(r) for r in g):
        if any(g[i][i]<0 for i in range(n)):return None
        j=next((i for i in range(n) if g[i][i]>0),None)
        if j is None:return None
        c=g[j][j];v=[b.coefficient(g[j][i]/c) for i in range(n)];rows.append([str(c),enc(v)])
        g=[addv(row,v,b,-c*v[i]) for i,row in enumerate(g)]
        if len(rows)>n:return None
    return rows
def psd_replay(a,rows,b):
    n=len(a);need(isinstance(rows,list) and len(rows)<=n,'Gram rank cap');out=[[Q(0)]*n for _ in range(n)]
    for row in rows:
        need(isinstance(row,list) and len(row)==2,'rank-one row');c=q(row[0]);need(c>0,'negative weight');v=vec(row[1],n);out=[addv(r,v,b,c*v[i]) for i,r in enumerate(out)]
    need(out==a,'Gram identity false')
def energy_search(t,b):
    n,p,h=energy_data(t,b);a=ldl(p,b);c=ldl(h,b);return ('proved',dict(energy=a,dissipation=c)) if a is not None and c is not None else ('unknown',None)
def energy_verify(t,e,claim,b):
    need(claim=='proved','unsupported energy claim');S.keys(e,('energy','dissipation'));n,p,h=energy_data(t,b);psd_replay(p,e['energy'],b);psd_replay(h,e['dissipation'],b)

# 8. Guarded polynomial invariant synthesis by inductive ideal certificates.
# Candidate supplied equalities are NOT assumptions: prove initialization and
# preservation under all guarded branches, then prove the target from them.
def guard_data(t,b):
    S.keys(t,('kind','variables','initial','branches','goal'),('candidates',));n=integer(len(t['variables']),1,6);L.variable_names(t);r=L.Ring(n,b);pts=t['initial'];need(isinstance(pts,list) and 1<=len(pts)<=16,'initial set cap');pts=[vec(z,n) for z in pts];bs=t['branches'];need(isinstance(bs,list) and 1<=len(bs)<=8,'branch cap');branches=[]
    for z in bs:
        S.keys(z,('map','equalities','nonzero'));need(len(z['map'])==n,'map dimension');need(len(z['equalities'])+len(z['nonzero'])<=6,'guard cap');branches.append(([r.parse(p) for p in z['map']],[r.parse(p) for p in z['equalities']],[r.parse(p) for p in z['nonzero']]))
    goal=r.parse(t['goal']);cand=t.get('candidates',[t['goal']]);need(isinstance(cand,list) and 1<=len(cand)<=6,'invariant candidate cap');cand=[r.parse(p) for p in cand];return r,pts,branches,goal,cand

def guard_obligation(t,r,eq,nz,goal):
    return dict(kind='algebra',variables=t['variables'],domain='Q',equalities=[r.expand(p) for p in eq],nonzero=[r.expand(p) for p in nz],goal=dict(relation='eq',poly=r.expand(goal)))
def guard_tasks(t,b):
    r,pts,branches,goal,cand=guard_data(t,b);need(all(not r.eval(p,x) for p in cand for x in pts),'initial invariant false');tasks=[]
    for m,eq,nz in branches:
        for p in cand:tasks.append(guard_obligation(t,r,cand+eq,nz,A.pullback(r,p,m)))
    tasks.append(guard_obligation(t,r,cand,[],goal));return tasks

def guard_search(t,b):
    tasks=guard_tasks(t,b);certs=[]
    for x in tasks:
        avail=b.maximum-b.used
        if avail<100:return 'unknown',None
        allocation=max(100,avail//(len(tasks)-len(certs)));allocation=min(avail,allocation)
        # Reserve the full allocation rather than trusting nested telemetry.
        b.charge(allocation);v=L.search(x,allocation)
        if v['status']!='proved':return 'unknown',None
        certs.append(v['certificate'])
    return 'proved',dict(obligations=certs)
def guard_verify(t,e,claim,b):
    need(claim=='proved','unsupported guarded claim');S.keys(e,('obligations',));tasks=guard_tasks(t,b);certs=e['obligations'];need(isinstance(certs,list) and len(certs)==len(tasks),'missing induction obligation')
    for x,c in zip(tasks,certs):
        need(c.get('claim')=='proved' and L.verify(x,c)['valid'],'guard preservation certificate invalid')

# 9. Exact univariate root isolation via Sturm and square-free decomposition.
# Nonnegativity iff the sign just inside the interval is positive and there
# are no interior odd-multiplicity roots (or the polynomial is identically 0).
def trim(p):
    p=list(p)
    while p and not p[-1]:p.pop()
    return p
def padd(a,c,b,f=Q(1)):
    n=max(len(a),len(c));return trim(addv(a+[Q(0)]*(n-len(a)),c+[Q(0)]*(n-len(c)),b,f))
def divrem(a,c,b):
    a=trim(a);c=trim(c);need(c,'division by zero');out=[Q(0)]*max(0,len(a)-len(c)+1)
    while a and len(a)>=len(c):
        k=len(a)-len(c);v=b.coefficient(a[-1]/c[-1]);out[k]=v;a=padd(a,[Q(0)]*k+c,b,-v)
    return trim(out),a
def divexact(a,c,b):
    q,r=divrem(a,c,b);need(not r,'inexact polynomial division');return q
def monic(p,b):return [b.coefficient(x/p[-1]) for x in p] if p else []
def gcd(a,c,b):
    while c:a,c=c,divrem(a,c,b)[1]
    return monic(a,b)
def deriv(p):return [i*p[i] for i in range(1,len(p))]
def evalp(p,x,b):
    v=Q(0)
    for c in reversed(p):b.charge();v=b.coefficient(v*x+c)
    return v
def sign(v):return (v>0)-(v<0)
def side_sign(p,x,direction,b):
    while p:
        z=evalp(p,x,b)
        if z:return sign(z)
        p=[direction*v for v in deriv(p)]
    return 0
def odd_factors(p,b):
    p=monic(p,b);c=gcd(p,deriv(p),b);w=divexact(p,c,b);i=1;out=[]
    while len(w)>1:
        y=gcd(w,c,b);z=divexact(w,y,b)
        if i%2 and len(z)>1:out.append(z)
        w=y;c=divexact(c,y,b);i+=1
        need(i<=len(p)+1,'square-free decomposition did not terminate')
    return out
def sturm(p,b):
    seq=[p,deriv(p)]
    while seq[-1]:
        r=divrem(seq[-2],seq[-1],b)[1]
        if not r:break
        seq.append([-x for x in r])
    return [x for x in seq if x]
def variations(signs):
    a=[x for x in signs if x];return sum(x!=y for x,y in zip(a,a[1:]))
def sturm_data(t,b):
    S.keys(t,('kind','poly','interval'));p=t['poly'];need(isinstance(p,list) and 1<=len(p)<=65,'univariate degree cap');p=trim([q(x) for x in p]);z=vec(t['interval'],2);a,c=z;need(a<=c,'reversed interval');return p,a,c
def sturm_count(t,b):
    p,a,c=sturm_data(t,b)
    if not p:return 0,0
    if a==c:return sign(evalp(p,a,b)),0
    count=0
    for fac in odd_factors(p,b):
        seq=sturm(fac,b);count+=variations([side_sign(z,a,1,b) for z in seq])-variations([side_sign(z,c,-1,b) for z in seq])
    return side_sign(p,a,1,b),count
def sturm_search(t,b):
    s,k=sturm_count(t,b)
    if s>=0 and k==0:return 'proved',dict(left_sign=s,odd_roots=k)
    return 'unknown',None
def sturm_verify(t,e,claim,b):
    need(claim=='proved','unsupported Sturm claim');S.keys(e,('left_sign','odd_roots'));s,k=sturm_count(t,b);need(s>=0 and k==0 and e==dict(left_sign=s,odd_roots=k),'sign criterion fails')

# 10. Uniform geometric tail for a recurrence of hypergeometric terms.
# The certificate establishes polynomial inequalities on [N,infinity) by
# nonnegative coefficients after n=N+x. This avoids a finite sample of ratios.
def tail_data(t,b):
    S.keys(t,('kind','ratio_num','ratio_den','start','initial_abs','ratio_bound'));r=L.Ring(1,b);a=r.parse(t['ratio_num']);c=r.parse(t['ratio_den']);n=q(t['start']);v=q(t['initial_abs']);rho=q(t['ratio_bound']);need(n.denominator==1 and n>=0 and v>=0 and 0<=rho<1,'invalid tail data');m=[r.add(r.var(0),r.const(n))];p=A.pullback(r,c,m);u=A.pullback(r,r.add(r.monomial(c,(0,),rho),a),m);w=A.pullback(r,r.add(r.monomial(c,(0,),rho),a,-1),m)
    valid=p.get((0,),0)>0 and all(x>=0 for f in (p,u,w) for x in f.values());return valid,v/(1-rho)
def tail_search(t,b):
    valid,upper=tail_data(t,b);return ('proved',dict(absolute_tail_upper=str(upper))) if valid else ('unknown',None)
def tail_verify(t,e,claim,b):
    need(claim=='proved','unsupported tail claim');S.keys(e,('absolute_tail_upper',));valid,upper=tail_data(t,b);need(valid and q(e['absolute_tail_upper'])==upper,'uniform tail inequality false')

# 11. Homology of finite rational chain complexes. Exact ranks, not numerical
# SVD, and a check of d_k d_{k+1}=0 before interpreting any Betti number.
def chain_data(t,b):
    S.keys(t,('kind','dimensions','boundaries'));dims=t['dimensions'];need(isinstance(dims,list) and 1<=len(dims)<=10,'chain length');dims=[integer(x,0,64) for x in dims];need(len(t['boundaries'])==len(dims)-1,'missing boundary operator');maps=[]
    for k,d in enumerate(t['boundaries']):
        need(isinstance(d,list) and len(d)==dims[k],'boundary rows');maps.append([vec(x,dims[k+1]) for x in d])
    for k in range(len(maps)-1):
        for i in range(dims[k]):
            for j in range(dims[k+2]):need(dot(maps[k][i],[r[j] for r in maps[k+1]],b)==0,'not a chain complex')
    ranks=[0]+[len(A.rref(m,dims[k+1],b)[0]) for k,m in enumerate(maps)]+[0];betti=[d-ranks[k]-ranks[k+1] for k,d in enumerate(dims)];need(all(x>=0 for x in betti),'invalid homology dimensions');return ranks,betti
def chain_search(t,b):
    ranks,betti=chain_data(t,b);return 'proved',dict(ranks=ranks,betti=betti)
def chain_verify(t,e,claim,b):
    need(claim=='proved','unsupported homology claim');S.keys(e,('ranks','betti'));ranks,betti=chain_data(t,b);need(e==dict(ranks=ranks,betti=betti),'incorrect homology dimensions')

# 12. Exact finite deterministic decision-tree complexity. Dynamic programming
# on restrictions of a truth table. No inference about asymptotic P vs NP.
def decision_data(t,b):
    S.keys(t,('kind','variables','truth_table'));n=integer(t['variables'],0,10);a=t['truth_table'];need(isinstance(a,list) and len(a)==1<<n and all(type(x) is int and x in (0,1) for x in a),'invalid truth table');memo={}
    def rec(mask,value):
        key=(mask,value)
        if key in memo:return memo[key]
        free=((1<<n)-1)^mask;sub=free;s=set()
        while True:
            b.charge();s.add(a[value|sub])
            if len(s)>1 or sub==0:break
            sub=(sub-1)&free
        if len(s)==1:memo[key]=(0,None);return memo[key]
        options=[]
        for i in range(n):
            bit=1<<i
            if mask&bit:continue
            b.charge();options.append((1+max(rec(mask|bit,value)[0],rec(mask|bit,value|bit)[0]),i))
        memo[key]=min(options);return memo[key]
    d,first=rec(0,0);return d,first,len(memo)
def decision_search(t,b):
    d,i,k=decision_data(t,b);return 'proved',dict(depth=d,first=i,restrictions=k)
def decision_verify(t,e,claim,b):
    need(claim=='proved','unsupported decision tree claim');S.keys(e,('depth','first','restrictions'));d,i,k=decision_data(t,b);need(e==dict(depth=d,first=i,restrictions=k),'decision recurrence replay mismatch')

# 13. Fractional clique covers for an upper bound on independence number.
# A finite weighted cover proves alpha(G)<=sum w. The weights are constructed
# greedily from maximal-ish cliques, or checked from host-supplied candidates.
def clique_data(t,b):
    S.keys(t,('kind','vertices','edges','bound'),('cliques',));n=integer(t['vertices'],1,64);edges=t['edges'];need(isinstance(edges,list) and len(edges)<=2016,'edge cap');adj=[set() for _ in range(n)]
    for e in edges:
        need(isinstance(e,list) and len(e)==2,'invalid edge');u,v=[integer(x,0,n-1) for x in e];need(u!=v,'loop');adj[u].add(v);adj[v].add(u);b.charge()
    bound=q(t['bound']);return n,adj,bound
def clique_replay(t,e,b):
    n,adj,bound=clique_data(t,b);need(isinstance(e,list) and len(e)<=256,'cover cap');cover=[Q(0)]*n;total=Q(0)
    for row in e:
        need(isinstance(row,list) and len(row)==2,'bad clique row');w=q(row[0]);xs=row[1];need(w>0 and isinstance(xs,list) and 1<=len(xs)<=n,'bad clique weight/size');xs=[integer(x,0,n-1) for x in xs];need(len(set(xs))==len(xs),'duplicate clique vertex')
        for i,u in enumerate(xs):
            for v in xs[i+1:]:b.charge();need(v in adj[u],'not a clique')
            cover[u]=b.coefficient(cover[u]+w)
        total=b.coefficient(total+w)
    need(all(x>=1 for x in cover) and total<=bound,'not a sufficient fractional cover');return total
def clique_search(t,b):
    n,adj,bound=clique_data(t,b);given=t.get('cliques')
    if given is not None:
        try:total=clique_replay(t,given,b);return 'proved',dict(cover=given,total=str(total))
        except ValueError:return 'unknown',None
    unused=set(range(n));cliques=[]
    while unused:
        possible=set(unused);c=[]
        while possible:
            b.charge(len(possible)**2);v=max(possible,key=lambda x:(len(adj[x]&possible),-x));c.append(v);possible&=adj[v]
        cliques.append(['1',c]);unused-=set(c)
    if len(cliques)>bound:return 'unknown',None
    return 'proved',dict(cover=cliques,total=str(len(cliques)))
def clique_verify(t,e,claim,b):
    need(claim=='proved','unsupported clique cover claim');S.keys(e,('cover','total'));need(q(e['total'])==clique_replay(t,e['cover'],b),'cover total mismatch')


# 14. Synthesize a quadratic Lyapunov function for rational linear dynamics.
# Solve P-T^t P T=I over the symmetric rational matrices. Certify P>=I and
# derive E(Tx)<=(1-1/tr(P))E(x) from P<=tr(P) I, checked explicitly.
def lyap_data(t,b):
    S.keys(t,('kind','transition'));n=integer(len(t['transition']),1,12);m=matrix(t['transition'],n);identity=[[Q(i==j) for j in range(n)] for i in range(n)];return n,m,identity

def lyap_obligations(m,p,identity,b):
    n=len(m);need(p==trans(p),'nonsymmetric Lyapunov matrix');g=mm(mm(trans(m),p,b),m,b);need([addv(u,v,b,-1) for u,v in zip(p,g)]==identity,'Lyapunov equation fails');trace=b.coefficient(sum(p[i][i] for i in range(n)));need(trace>=1,'invalid trace');low=[addv(u,v,b,-1) for u,v in zip(p,identity)];up=[addv([trace*x for x in u],v,b,-1) for u,v in zip(identity,p)];return low,up,1-1/trace

def lyap_search(t,b):
    n,m,identity=lyap_data(t,b);pairs=[(i,j) for i in range(n) for j in range(i,n)];cols=[]
    for i,j in pairs:
        p=[[Q((a,c)==(i,j) or (a,c)==(j,i)) for c in range(n)] for a in range(n)];g=mm(mm(trans(m),p,b),m,b);cols.append([p[a][c]-g[a][c] for a,c in pairs])
    rows=[list(row)+[identity[i][j]] for row,(i,j) in zip(zip(*cols),pairs)];d=len(pairs);rr,piv=A.rref(rows,d+1,b)
    if d in piv:return 'unknown',None
    x=[Q(0)]*d
    for row,j in zip(rr,piv):x[j]=row[-1]
    p=[[Q(0)]*n for _ in range(n)]
    for (i,j),v in zip(pairs,x):p[i][j]=p[j][i]=v
    try:lo,hi,rho=lyap_obligations(m,p,identity,b)
    except ValueError:return 'unknown',None
    a,c=ldl(lo,b),ldl(hi,b)
    if a is None or c is None:return 'unknown',None
    return 'proved',dict(matrix=[enc(v) for v in p],lower=a,upper=c,contraction=str(rho))

def lyap_verify(t,e,claim,b):
    need(claim=='proved','unsupported Lyapunov claim');S.keys(e,('matrix','lower','upper','contraction'));n,m,identity=lyap_data(t,b);p=matrix(e['matrix'],n);lo,hi,rho=lyap_obligations(m,p,identity,b);psd_replay(lo,e['lower'],b);psd_replay(hi,e['upper'],b);need(0<=rho<1 and q(e['contraction'])==rho,'incorrect contraction')

# 15. Guard-aware bounded-degree invariant synthesis. Reachable points are
# used ONLY for conjecture generation; the independent ideal certificates
# prove preservation for ALL states satisfying the invariant and each guard.
def discovered_task(t,b):
    S.keys(t,('kind','variables','initial','branches','goal','degree'),('depth',));base={k:v for k,v in t.items() if k not in ('degree','depth')};base['kind']='guarded_invariant';r,pts,branches,goal,_=guard_data(base,b);degree=integer(t['degree'],1,4);ms=A.monomials(r.n,degree);need(len(ms)<=100,'monomial cap');depth=integer(t.get('depth',4),0,12);seen={tuple(x) for x in pts};front=list(pts)
    for _ in range(depth):
        nxt=[]
        for x in front:
            for m,eq,nz in branches:
                if any(r.eval(p,x) for p in eq) or any(not r.eval(p,x) for p in nz):continue
                y=tuple(r.eval(p,x) for p in m)
                if y not in seen:
                    seen.add(y);nxt.append(y)
                if len(seen)>=128:break
            if len(seen)>=128:break
        front=nxt
        if not front or len(seen)>=128:break
    rows=[[r.eval({e:Q(1)},x) for e in ms] for x in sorted(seen)];ker=A.nullspace(rows,len(ms),b);polys=[A.aspoly(ms,x) for x in ker];return base,r,goal,polys

def discovery_search(t,b):
    base,r,goal,polys=discovered_task(t,b)
    # The base case is a necessary condition; do not assert unproved sample
    # relations. Try the exact goal, then a compact basis of extra relations.
    options=[[r.expand(goal)]]
    ordered=sorted(polys,key=lambda p:(max(map(sum,p),default=0),len(p),r.expand(p)))
    extra=[r.expand(p) for p in ordered if p!=goal][:5]
    for i in range(1,len(extra)+1):options.append([r.expand(goal)]+extra[:i])
    for i,candidates in enumerate(options):
        avail=b.maximum-b.used
        if avail<100:break
        allot=max(100,avail//(len(options)-i));b.charge(allot)
        task=dict(base,candidates=candidates)
        try:status,cert=guard_search(task,L.Budget(allot))
        except (ValueError,L.Exhausted):continue
        if status=='proved':return 'proved',dict(candidates=candidates,certificate=cert)
    return 'unknown',None

def discovery_verify(t,e,claim,b):
    need(claim=='proved','unsupported invariant claim');S.keys(e,('candidates','certificate'));S.keys(t,('kind','variables','initial','branches','goal','degree'),('depth',));d=integer(t['degree'],1,4);integer(t.get('depth',4),0,12);base={k:v for k,v in t.items() if k not in ('degree','depth')};base['kind']='guarded_invariant';base['candidates']=e['candidates'];r,_,_,goal,cand=guard_data(base,b);need(all(max(map(sum,p),default=0)<=max(d,max(map(sum,goal),default=0)) for p in cand),'candidate degree cap');guard_verify(base,e['certificate'],claim,b)


ENGINES={
 'linear_recurrence':(rec_search,rec_verify),
 'nullstellensatz':(cn_search,cn_verify),
 'conditional_expectation':(bool_search,bool_verify),
 'euler_identity':(euler_search,euler_verify),
 'rouche':(rouche_search,rouche_verify),
 'hypergeometric':(tele_search,tele_verify),
 'energy':(energy_search,energy_verify),
 'guarded_invariant':(guard_search,guard_verify),
 'sturm_positive':(sturm_search,sturm_verify),
 'geometric_tail':(tail_search,tail_verify),
 'homology':(chain_search,chain_verify),
 'decision_tree':(decision_search,decision_verify),
 'clique_cover':(clique_search,clique_verify),
 'lyapunov_synthesis':(lyap_search,lyap_verify),
 'guarded_discovery':(discovery_search,discovery_verify),
}
# 4.9.2: exact infinite-dimensional, analytic and geometry contracts.
import infinite492, analytic492, geometry492, spectral493, continuation493, cohomology493, domains500, algebra500
for _engines in (infinite492.ENGINES, analytic492.ENGINES, geometry492.ENGINES, spectral493.ENGINES, continuation493.ENGINES, cohomology493.ENGINES, domains500.ENGINES, algebra500.ENGINES):
    need(not (ENGINES.keys() & _engines.keys()), "duplicate advanced engine")
    ENGINES.update(_engines)

def verify(task,certificate):
    try:
        S.bounded(task,200000,'advanced task cap');S.bounded(certificate,2000000,'advanced certificate cap');S.keys(certificate,('task','claim','evidence'));need(certificate['task']==S.digest(task),'task binding mismatch');claim=certificate['claim'];need(claim in ('proved','refuted'),'invalid claim');need(task['kind'] in ENGINES,'unsupported engine');b=L.Budget(CAP);ENGINES[task['kind']][1](task,certificate['evidence'],claim,b);return dict(valid=True,claim=claim,scope=SCOPE)
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,OverflowError,L.Exhausted) as e:return dict(valid=False,reason=str(e))
def search(task,work=180000):
    integer(work,100,CAP);S.bounded(task,200000,'advanced task cap');need(task['kind'] in ENGINES,'unsupported engine');b=L.Budget(work)
    try:
        claim,e=ENGINES[task['kind']][0](task,b);cert=result(task,claim,e) if claim!='unknown' else None;v=verify(task,cert) if cert else None
        if cert and not v['valid']:return dict(status='unknown',certificate=None,reason='verification failed: '+v.get('reason',''),work=b.report(),scope=SCOPE)
        return dict(status=claim,certificate=cert,verification=v,work=b.report(),scope=SCOPE)
    except L.Exhausted as e:return dict(status='unknown',certificate=None,reason=str(e),work=b.report(),scope=SCOPE)

if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument('operation',choices=['search','verify']);p.add_argument('input');a=p.parse_args();print(json.dumps({'search':search,'verify':verify}[a.operation](**json.loads(Path(a.input).read_text()))))
