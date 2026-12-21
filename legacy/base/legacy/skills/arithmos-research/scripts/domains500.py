"""Additional exact mathematics for the 5.0 frontier. Computed objects do
not automatically become logical assertions. Replaying an operation checks
its complete declarative input and result. Resource caps apply to both sides.
"""
from fractions import Fraction as Q
from itertools import product,combinations
from math import gcd,isqrt,prod
from collections import Counter,defaultdict
import proofsearch as S
import logos as L
import abstraction49 as A
import infinite492 as I


def need(ok,msg):
    if not ok:raise ValueError(msg)
def integer(n,a,b):return S.integer(n,a,b,'integer')
def prime(p):
    integer(p,2,1000000);need(all(p%d for d in range(2,isqrt(p)+1)),'prime required');return p
def dense(p):
    need(isinstance(p,list) and 1<=len(p)<=65,'polynomial degree cap');return [L.q(c) for c in p]
def evalp(p,x,b):
    y=Q(0)
    for c in reversed(p):b.charge();y=b.coefficient(y*x+c)
    return y

def hensel(t,b):
    S.keys(t,('kind','polynomial','prime','root','precision'));p=prime(t['prime']);a=integer(t['root'],0,p-1);n=integer(t['precision'],1,128);co=dense(t['polynomial']);need(all(x.denominator==1 for x in co),'integer polynomial');co=[int(x) for x in co];der=[i*co[i] for i in range(1,len(co))]
    need(int(evalp(co,a,b))%p==0,'not a root modulo p');u=int(evalp(der,a,b))%p
    if not u:return None
    m=p;digits=[a];checks=[a]
    for k in range(1,n):
        f=int(evalp(co,a,b));need(f%m==0,'Hensel invariant');d=(-(f//m)*pow(u,-1,p))%p;digits.append(d);a+=d*m;m*=p;checks.append(a)
    need(int(evalp(co,a,b))%m==0,'lift failed');return dict(root=a,modulus=m,digits=digits,lifts=checks,simple_derivative=u,scope='unique compatible p-adic root in original simple residue class')

def sieve(t,b):
    S.keys(t,('kind','limit'));n=integer(t['limit'],2,200000);b.charge(n);mark=bytearray(b'\x01')*(n+1);mark[:2]=b'\x00\x00'
    for p in range(2,isqrt(n)+1):
        if mark[p]:
            k=(n-p*p)//p+1;b.charge(k);mark[p*p:n+1:p]=b'\x00'*k
    ps=[i for i in range(2,n+1) if mark[i]];return dict(count=len(ps),primes=ps)

def elliptic(t,b):
    S.keys(t,('kind','prime','a','b'));p=prime(t['prime']);need(p>3,'short Weierstrass requires p>3');a=integer(t['a'],-10**9,10**9)%p;c=integer(t['b'],-10**9,10**9)%p;need((4*a**3+27*c*c)%p,'singular curve');b.charge(p);squares=Counter(y*y%p for y in range(p));b.charge(p);N=1+sum(squares[(x*x*x+a*x+c)%p] for x in range(p));return dict(points=N,frobenius_trace=p+1-N,local_factor=[1,N-p-1,p],scope='finite-field point count, not analytic rank or BSD')

def dirichlet(t,b):
    S.keys(t,('kind','character','s','cutoff','max_error'));chi=t['character'];need(isinstance(chi,list) and 2<=len(chi)<=128,'period cap');q=len(chi);need(all(type(x) is int and x in (-1,0,1) for x in chi),'real character');need(chi[1]==1 and all((chi[a]!=0)==(gcd(a,q)==1) for a in range(q)) and sum(chi)==0,'nonprincipal character required');b.charge(q*q);need(all(chi[a*c%q]==chi[a]*chi[c] for a in range(q) for c in range(q)),'not multiplicative')
    s=integer(t['s'],1,8);N=integer(t['cutoff'],1,4096);err=L.q(t['max_error']);need(err>0,'positive tolerance');partial=0;M=0
    for j in range(1,q+1):partial+=chi[(N+j)%q];M=max(M,abs(partial))
    center=Q(0)
    for n in range(1,N+1):b.charge();center=b.coefficient(center+Q(chi[n%q],n**s))
    E=Q(M,(N+1)**s)
    if E>err:return None
    return dict(center=str(center),error=str(E),period=q,tail_partial_sum_bound=M,scope='Dirichlet convergence by Abel summation at positive integer s; no general functional equation')

def additive(t,b):
    S.keys(t,('kind','set','modulus'));q=integer(t['modulus'],2,1000000);xs=t['set'];need(isinstance(xs,list) and 1<=len(xs)<=512,'set cap');xs=[integer(x,0,q-1) for x in xs];need(len(xs)==len(set(xs)),'distinct set');b.charge(len(xs)**2);r=Counter((a+c)%q for a in xs for c in xs);E=sum(v*v for v in r.values());n=len(xs);return dict(sumset=sorted(r),energy=E,cauchy_lower_bound=(n**4+E-1)//E,scope='finite cyclic additive energy and exact Cauchy-Schwarz bound')

def group_table(raw,b):
    need(isinstance(raw,list) and 1<=len(raw)<=32,'group order cap');n=len(raw);need(all(isinstance(r,list) and len(r)==n for r in raw),'square table');m=[[integer(x,0,n-1) for x in r] for r in raw];ids=[i for i in range(n) if all(m[i][j]==m[j][i]==j for j in range(n))];need(len(ids)==1,'identity');e=ids[0];inv=[]
    for i in range(n):
        j=[j for j in range(n) if m[i][j]==m[j][i]==e];need(len(j)==1,'inverse');inv.append(j[0])
    b.charge(n**3);need(all(m[m[i][j]][k]==m[i][m[j][k]] for i,j,k in product(range(n),repeat=3)),'not associative');return m,e,inv

def groups(t,b):
    S.keys(t,('kind','table'));m,e,inv=group_table(t['table'],b);n=len(m);left=set(range(n));classes=[]
    while left:
        x=min(left);cl=sorted({m[m[g][x]][inv[g]] for g in range(n)});classes.append(cl);left-=set(cl);b.charge(n)
    orders=[]
    for x in range(n):
        y=x;k=1
        while y!=e:y=m[y][x];k+=1;b.charge();need(k<=n,'group order mismatch')
        orders.append(k)
    return dict(order=n,identity=e,inverses=inv,conjugacy_classes=classes,element_orders=orders,center=sorted(c[0] for c in classes if len(c)==1),abelian=all(len(c)==1 for c in classes))

def mat(raw,rows,cols):
    need(isinstance(raw,list) and len(raw)==rows and all(isinstance(r,list) and len(r)==cols for r in raw),'matrix shape');return [[L.q(x) for x in r] for r in raw]
def mul(a,c,n,b):
    return [[b.coefficient(sum((x*y for x,y in zip(r,col)),Q(0))) for col in zip(*c)] if c else [Q(0)]*n for r in a]
def multiply(a,c,n,b):
    b.charge(len(a)*len(c)*n);return mul(a,c,n,b)
def rank(a,n,b):return len(A.rref(a,n,b)[1])
def encode(a):return [[str(x) for x in r] for r in a]

def representation(t,b):
    S.keys(t,('kind','table','dimension','matrices'));m,e,_=group_table(t['table'],b);n=len(m);d=integer(t['dimension'],1,8);need(len(t['matrices'])==n,'matrix count');rs=[mat(x,d,d) for x in t['matrices']];Id=[[Q(i==j) for j in range(d)] for i in range(d)];need(rs[e]==Id,'identity matrix')
    for i,j in product(range(n),repeat=2):need(multiply(rs[i],rs[j],d,b)==rs[m[i][j]],'not a representation')
    P=[[sum((x[i][j] for x in rs),Q(0))/n for j in range(d)] for i in range(d)];need(multiply(P,P,d,b)==P,'averaging not projection')
    return dict(projection=encode(P),invariant_dimension=rank(P,d,b),scope='finite rational representation and Reynolds projection')

def exact_sequence(t,b):
    S.keys(t,('kind','dimensions','maps'));ds=t['dimensions'];need(isinstance(ds,list) and 3<=len(ds)<=12,'complex length');ds=[integer(x,0,64) for x in ds];need(len(t['maps'])==len(ds)-1,'map count');ms=[mat(x,ds[i+1],ds[i]) for i,x in enumerate(t['maps'])];r=[rank(m,ds[i],b) for i,m in enumerate(ms)]
    for i in range(len(ms)-1):need(not any(any(x!=0 for x in row) for row in multiply(ms[i+1],ms[i],ds[i],b)),'not a complex')
    co=[ds[i]-(r[i-1] if i else 0)-(r[i] if i<len(r) else 0) for i in range(len(ds))];return dict(ranks=r,cohomology_dimensions=co,exact=all(x==0 for x in co),exact_at=[i for i,x in enumerate(co) if x==0])

def persistence(t,b):
    S.keys(t,('kind','simplices'));rows=t['simplices'];need(isinstance(rows,list) and 1<=len(rows)<=256,'simplex cap');fil={}
    for row in rows:
        need(isinstance(row,list) and len(row)==2,'simplex record');v,g=row;need(isinstance(v,list) and 1<=len(v)<=7,'simplex size');v=tuple(sorted(integer(x,0,127) for x in v));need(len(v)==len(set(v)) and v not in fil,'invalid simplex');fil[v]=integer(g,0,10**6)
    order=sorted(fil,key=lambda x:(fil[x],len(x),x));ix={x:i for i,x in enumerate(order)};reduced={};pivot={};birth=[];bars=[]
    for j,v in enumerate(order):
        col=set()
        if len(v)>1:
            for k in range(len(v)):
                f=v[:k]+v[k+1:];need(f in ix and ix[f]<j,'missing or late face');col.add(ix[f])
        while col and max(col) in pivot:
            b.charge(len(col)+len(reduced[pivot[max(col)]]));col^=reduced[pivot[max(col)]]
        reduced[j]=col
        if col:
            i=max(col);pivot[i]=j;need(i in birth,'birth/death inconsistency');bars.append([len(order[i])-1,fil[order[i]],fil[v]])
        else:birth.append(j)
    bars.extend([len(order[i])-1,fil[order[i]],None] for i in birth if i not in pivot)
    return dict(intervals=sorted(bars,key=lambda r:(r[0],r[1],r[2] is None,r[2] or 0)),field=2,scope='finite filtered simplicial homology, no arbitrary spectral sequence claim')

def markov(t,b):
    S.keys(t,('kind','transition','stationary'));n=integer(len(t['transition']),1,64);P=mat(t['transition'],n,n);pi=t['stationary'];need(len(pi)==n,'stationary size');pi=list(map(L.q,pi));need(all(x>=0 for r in P for x in r) and all(sum(r)==1 for r in P),'not stochastic');need(all(x>=0 for x in pi) and sum(pi)==1,'not distribution');b.charge(n*n);need([sum(pi[i]*P[i][j] for i in range(n)) for j in range(n)]==pi,'not stationary');return dict(stationary=[str(x) for x in pi],detailed_balance=all(pi[i]*P[i][j]==pi[j]*P[j][i] for i,j in product(range(n),repeat=2)))

def martingale(t,b):
    S.keys(t,('kind','levels'));levels=t['levels'];need(isinstance(levels,list) and 1<=len(levels)<=16,'levels');prev=[(Q(1),Q(0))];initial=None;variance=[];bounds=[]
    # Each node: value and list of [child value, conditional probability].
    for i,lev in enumerate(levels):
        need(isinstance(lev,list) and 1<=len(lev)<=256,'tree level');need(i==0 and len(lev)==1 or i>0 and len(lev)==len(prev),'tree shape');nxt=[];M=Q(0);v=Q(0)
        for j,row in enumerate(lev):
            S.keys(row,('value','children'));x=L.q(row['value']);w=Q(1) if i==0 else prev[j][0];need(i==0 or x==prev[j][1],'child mismatch')
            if i==0:initial=x
            cs=row['children'];need(isinstance(cs,list) and 1<=len(cs)<=16,'children');cs=[(L.q(y),L.q(p)) for y,p in cs];need(all(p>=0 for _,p in cs) and sum(p for _,p in cs)==1 and sum(y*p for y,p in cs)==x,'not martingale');b.charge(len(cs));nxt.extend((w*p,y) for y,p in cs);M=max(M,max(abs(y-x) for y,p in cs));v+=w*sum(p*(y-x)**2 for y,p in cs)
        need(len(nxt)<=256,'tree width');prev=nxt;variance.append(str(v));bounds.append(str(M))
    return dict(initial=str(initial),increment_variances=variance,increment_bounds=bounds,terminal_variance=str(sum(w*(y-initial)**2 for w,y in prev)),scope='finite martingale exact conditional expectation and variance decomposition')

def gauge(t,b):
    S.keys(t,('kind','table','vertices','edges','holonomy_cycles','edge_values','gauge'));m,e,inv=group_table(t['table'],b);n=len(m);v=integer(t['vertices'],1,64);edges=t['edges'];need(isinstance(edges,list) and 1<=len(edges)<=128,'edge cap');edges=[(integer(i,0,v-1),integer(j,0,v-1)) for i,j in edges];xs=t['edge_values'];gs=t['gauge'];need(len(xs)==len(edges) and len(gs)==v,'assignment shape');xs=[integer(x,0,n-1) for x in xs];gs=[integer(x,0,n-1) for x in gs];ys=[m[m[gs[i]][x]][inv[gs[j]]] for x,(i,j) in zip(xs,edges)];out=[];cycles=t['holonomy_cycles'];need(isinstance(cycles,list) and 1<=len(cycles)<=64,'cycle cap')
    for cycle in cycles:
        need(isinstance(cycle,list) and 1<=len(cycle)<=128,'cycle length');a=c=e;start=end=None
        for signed in cycle:
            need(type(signed) is int and 1<=abs(signed)<=len(edges),'signed edge index');k=abs(signed)-1;i,j=edges[k];x,y=xs[k],ys[k]
            if signed<0:i,j=j,i;x,y=inv[x],inv[y]
            if start is None:start=i;end=i
            need(end==i,'not a path');end=j;a=m[a][x];c=m[c][y];b.charge()
        need(start==end and c==m[m[gs[start]][a]][inv[gs[start]]],'not a closed gauge holonomy');out.append([a,c,start])
    return dict(transformed=ys,holonomies=out,scope='finite group lattice gauge covariance; not continuum QFT or mass gap')

def resolution(t,b):
    S.keys(t,('kind','variables','clauses','steps'));n=integer(t['variables'],1,256);cs=t['clauses'];need(isinstance(cs,list) and 1<=len(cs)<=512,'clause cap')
    def clause(r):
        need(isinstance(r,list) and len(r)<=2*n and all(type(x) is int and 1<=abs(x)<=n for x in r),'invalid clause');return frozenset(r)
    rows=list(map(clause,cs));steps=t['steps'];need(isinstance(steps,list) and len(steps)<=2048,'resolution cap')
    for step in steps:
        S.keys(step,('left','right','pivot'));a=rows[integer(step['left'],0,len(rows)-1)];c=rows[integer(step['right'],0,len(rows)-1)];p=integer(step['pivot'],1,n);b.charge(len(a)+len(c)+1)
        if p not in a or -p not in c:a,c=c,a
        need(p in a and -p in c,'invalid resolution pivot');rows.append((a-{p})|(c-{-p}))
    if rows[-1]:return None
    return dict(derived=[sorted(x) for x in rows[len(cs):]],conclusion='unsatisfiable by resolution')

def variational(t,b):
    S.keys(t,('kind','symbol','order','coercivity','dimension','forcing'));d=integer(t['dimension'],1,8);m=integer(t['order'],1,16);p=dense(t['symbol']);c=L.q(t['coercivity']);need(c>0 and len(p)-1<=m,'coercivity and exact Sobolev form domain');from math import comb
    check=I.halfline(I.add(p,[c*comb(m,j) for j in range(m+1)],b,Q(-1)),Q(0),b)
    if check is None:return None
    fs=t['forcing'];need(isinstance(fs,list) and len(fs)<=128,'forcing cap');seen=set();solution=[];minval=Q(0)
    for k,f in fs:
        need(isinstance(k,list) and len(k)==d,'frequency');k=tuple(integer(x,-1000,1000) for x in k);need(k not in seen,'duplicate frequency');seen.add(k);need(isinstance(f,list) and len(f)==2,'Gaussian rational');r,i=map(L.q,f);a=evalp(p,sum(x*x for x in k),b);need(a>0,'positive multiplier');solution.append([list(k),[str(r/a),str(i/a)]]);minval-=Q(1,2)*(r*r+i*i)/a
    return dict(minimizer=solution,minimum=str(minval),coercivity_certificate=check,scope='global quadratic Fourier variational minimizer over complex H^m torus; finite forcing, infinite admissible space')

# Full independent recomputation, not a sampled verdict. The encoded
# computation is intentionally not asserted as a universal theorem atom.
def pair(fn):
    def search(t,b):
        e=fn(t,b);return ('unknown',None) if e is None else ('proved',e)
    def verify(t,e,claim,b):need(claim=='proved' and fn(t,b)==e and e is not None,'domain certificate mismatch')
    return search,verify

ENGINES={k:pair(v) for k,v in dict(hensel_lift=hensel,prime_sieve=sieve,elliptic_point_count=elliptic,dirichlet_L_real=dirichlet,additive_energy=additive,finite_group=groups,rational_representation=representation,exact_sequence=exact_sequence,persistent_homology=persistence,stationary_markov=markov,finite_martingale=martingale,lattice_gauge=gauge,resolution_refutation=resolution,fourier_variational=variational).items()}
