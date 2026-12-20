"""Rigorous meromorphic zeta continuation and polynomial implicit branches.
No floating-point evaluation or inference across a singularity. Bernoulli
remainders hold uniformly on the specified complex rectangle. Polynomial
branches are isolated by contraction on complex polydisks and glued by local
uniqueness, not by proximity of numerical approximations.
"""
from fractions import Fraction as Q
from math import comb, factorial
import logos as L
import proofsearch as S
import analytic492 as A
import infinite492 as I


def need(ok,msg):
    if not ok:raise ValueError(msg)


def bernoulli(n,b):
    B=[Q(1)]
    for k in range(1,n+1):
        b.charge(k);B.append(b.coefficient(-sum(comb(k+1,j)*B[j] for j in range(k))/Q(k+1)))
    return B


def zeta_value(t,b):
    S.keys(t,('kind','real_range','imaginary_bound','order','cutoff','max_error'))
    rr=t['real_range'];need(isinstance(rr,list) and len(rr)==2,'real interval required')
    a,c=[L.q(x) for x in rr];h=L.q(t['imaginary_bound']);tol=L.q(t['max_error']);need(a<=c and h>=0 and tol>0,'invalid rectangle or tolerance')
    m=I.integer(t['order'],1,24);N=I.integer(t['cutoff'],1,1000000)
    # A rational bound for x^{-Re(s)-2m} on x>=N uses floor(a).
    aa=a.numerator//a.denominator;need(-100<=aa<=100,'real lower bound cap')
    if a+2*m<=1:return None
    exponent=aa+2*m-1
    if exponent<0:return None
    B=bernoulli(2*m,b)
    # Sup |B_{2m}(x)| <= sum |binom(2m,j)B_j| on [0,1].
    bound=b.coefficient(sum(abs(comb(2*m,j)*B[j]) for j in range(2*m+1)))
    rising=Q(1)
    for j in range(2*m):
        b.charge();rising=b.coefficient(rising*(max(abs(a+j),abs(c+j))+h))
    # integral exact bound using N^{-(a+2m-1)} <= N^{-floor(a+2m-1)}.
    b.charge(exponent+1);err=b.coefficient(bound*rising/Q(factorial(2*m))/(a+2*m-1)/N**exponent)
    if err>tol:return None
    return dict(bernoulli_even=[str(B[2*k]) for k in range(1,m+1)],periodic_bernoulli_bound=str(bound),
                rising_factorial_bound=str(rising),remainder_bound=str(err),
                halfplane_lower=str(1-2*m),pole='simple pole at s=1, residue 1',
                formula='Euler-Maclaurin zeta, sum 1..N-1, integral remainder after B_2m term')


def poly_terms(raw):
    need(isinstance(raw,list) and 1<=len(raw)<=128,'term cap');p={}
    for row in raw:
        need(isinstance(row,list) and len(row)==2 and isinstance(row[1],list) and len(row[1])==2,'bivariate complex term')
        a,c=(I.integer(j,0,16) for j in row[1]);need(a+c<=16 and (a,c) not in p,'degree or duplicate term');p[a,c]=A.g(row[0])
    need(any(z!=A.Z for z in p.values()),'zero polynomial')
    return p


def shifted(p,z,w,b):
    out={}
    for (i,j),v in p.items():
        zs=[A.power(z,k,b) for k in range(i+1)];ws=[A.power(w,k,b) for k in range(j+1)]
        for a in range(i+1):
            for c in range(j+1):
                u=A.scale(A.mul(A.mul(v,zs[i-a],b),ws[j-c],b),Q(comb(i,a)*comb(j,c)),b)
                out[a,c]=A.add(out.get((a,c),A.Z),u,b)
    return out


def disk(p,z,w,r,R,b):
    q=shifted(p,z,w,b);den=q.get((0,1),A.Z)
    if den==A.Z:return None
    T={k:A.scale(A.div(v,den,b),Q(-1),b) for k,v in q.items()}
    T[0,1]=A.add(T.get((0,1),A.Z),A.ONE,b)
    image=Q(0);lip=Q(0)
    for (i,j),v in T.items():
        b.charge(1+i+j);x=A.upper(v)*r**i
        image=b.coefficient(image+x*R**j)
        if j:lip=b.coefficient(lip+j*x*R**(j-1))
    if image>=R or lip>=1:return None
    return T,image,lip


def branch_value(t,b):
    S.keys(t,('kind','polynomial','disks','endpoint','max_error'))
    p=poly_terms(t['polynomial']);rows=t['disks'];need(isinstance(rows,list) and 1<=len(rows)<=64,'disk count cap')
    tol=L.q(t['max_error']);need(tol>0,'positive endpoint tolerance')
    end=A.g(t['endpoint']);data=[];previous=None
    for row in rows:
        S.keys(row,('z','w','z_radius','w_radius'))
        z,w=A.g(row['z']),A.g(row['w']);r,R=L.q(row['z_radius']),L.q(row['w_radius']);need(r>0 and R>0,'positive radii')
        result=disk(p,z,w,r,R,b)
        if result is None:return None
        T,image,lip=result
        if previous is not None:
            pz,pw,pr,pR,pT,plip=previous
            dz=A.add(z,A.scale(pz,Q(-1),b),b)
            if A.upper(dz)>=pr:return None
            # Previous fixed point deviation at z bounded by |T_z(0)|/(1-L).
            v=A.Z
            for (i,j),c in pT.items():
                if not j:v=A.add(v,A.mul(c,A.power(dz,i,b),b),b)
            glue=b.coefficient(A.upper(v)/(1-plip)+A.upper(A.add(pw,A.scale(w,Q(-1),b),b)))
            if glue>=R:return None
        else:glue=None
        data.append(dict(image=str(image),lipschitz=str(lip),overlap_bound=None if glue is None else str(glue)))
        previous=z,w,r,R,T,lip
    z,w,r,R,T,lip=previous;dz=A.add(end,A.scale(z,Q(-1),b),b)
    if A.upper(dz)>=r:return None
    v=A.Z
    for (i,j),c in T.items():
        if not j:v=A.add(v,A.mul(c,A.power(dz,i,b),b),b)
    err=b.coefficient(A.upper(v)/(1-lip))
    if err>tol:return None
    return dict(disks=data,endpoint_center=A.enc(w),endpoint_error=str(err),initial_branch='unique root in first fiber disk')


def round_q(x,bits,b):
    b.charge();scale=1<<bits
    y=Q((x*scale).__floor__(),scale)
    return y,x-y


def round_complex(z,bits,b):
    a,ea=round_q(z[0],bits,b);c,ec=round_q(z[1],bits,b)
    return (a,c),ea+ec


def ceil_error(e,bits,b):
    need(e>=0,'negative error');b.charge();scale=1<<bits
    return b.coefficient(Q((e*scale).__ceil__(),scale))


def log_series(x,terms,b):
    # log x = 2 atanh((x-1)/(x+1)), x in [1,2].
    t=(x-1)/(x+1);need(0<=t<=Q(1,3),'log range reduction failed')
    v=Q(0);power=t
    for j in range(terms):
        b.charge(2);v=b.coefficient(v+2*power/Q(2*j+1));power=b.coefficient(power*t*t)
    return v,b.coefficient(2*power/(Q(2*terms+1)*(1-t*t)))


def log_integer(n,bits,b):
    k=n.bit_length()-1
    l2,e2=log_series(Q(2),32,b);lm,em=log_series(Q(n,1<<k),32,b)
    center,e=round_q(k*l2+lm,bits,b)
    return center,ceil_error(k*e2+em+e,bits,b)


def exp_ball(z,err,bits,b):
    # Scale to a disk of radius <= 1/2, use Taylor with a geometric bound,
    # then square with rigorous complex error propagation and dyadic rounding.
    scale=1;k=0
    while A.upper(z)+err>Q(scale,2):
        scale*=2;k+=1;b.charge()
        if k>16:raise L.Exhausted('exponential scaling cap')
    v,e=round_complex(A.scale(z,Q(1,scale),b),bits,b);delta=err/scale+e
    u=A.upper(v);need(u+delta<=1,'exponential disk exceeds unit radius')
    term=A.ONE;value=A.ONE;degree=32
    for j in range(1,degree+1):
        term=A.scale(A.mul(term,v,b),Q(1,j),b);value=A.add(value,term,b)
    tail=b.coefficient(u**(degree+1)/Q(factorial(degree+1))/(1-u/Q(degree+2)))
    value,rd=round_complex(value,bits,b)
    # exp on the unit disk has derivative modulus <= e < 3.
    err=ceil_error(tail+3*delta+rd,bits,b)
    for _ in range(k):
        new,rd=round_complex(A.mul(value,value,b),bits,b)
        err=ceil_error(2*A.upper(value)*err+err*err+rd,bits,b);value=new
    return value,err


def power_ball(n,s,bits,b):
    if n==1:return A.ONE,Q(0)
    ln,e=log_integer(n,bits,b)
    return exp_ball(A.scale(s,-ln,b),A.upper(s)*e,bits,b)


def zeta_eval_value(t,b):
    S.keys(t,('kind','s','order','cutoff','max_error'),('bits',))
    s=A.g(t['s']);need(s!=A.ONE,'zeta has a pole at 1')
    tol=L.q(t['max_error']);need(tol>0,'positive tolerance')
    N=I.integer(t['cutoff'],1,256);m=I.integer(t['order'],1,24);bits=I.integer(t.get('bits',48),16,64)
    base=dict(kind='zeta_continuation',real_range=[str(s[0]),str(s[0])],imaginary_bound=str(abs(s[1])),order=m,cutoff=N,max_error=str(tol))
    rem=zeta_value(base,b)
    if rem is None:return None
    err=L.q(rem['remainder_bound']);value=A.Z
    for n in range(1,N):
        v,e=power_ball(n,s,bits,b);value,rd=round_complex(A.add(value,v,b),bits,b);err=ceil_error(err+e+rd,bits,b)
    # sum through N-1 plus N^-s times a rational complex coefficient.
    # This formula uses the even Bernoulli integral remainder.
    c=A.add(A.div((Q(N),Q(0)),A.add(s,(-Q(1),Q(0)),b),b),(Q(1,2),Q(0)),b)
    B=bernoulli(2*m,b);rising=A.ONE
    for j in range(1,2*m):
        rising=A.mul(rising,A.add(s,(Q(j-1),Q(0)),b),b)
        if j%2:
            k=(j+1)//2
            c=A.add(c,A.scale(rising,B[2*k]/(factorial(2*k)*N**(2*k-1)),b),b)
    v,e=power_ball(N,s,bits,b)
    value,rd=round_complex(A.add(value,A.mul(c,v,b),b),bits,b)
    err=ceil_error(err+A.upper(c)*e+rd,bits,b)
    if err>tol:return None
    if t['kind']=='zeta_nonzero_point' and A.lower(value)<=err:return None
    return dict(center=A.enc(value),error=str(err),continuation=rem,
                conclusion='nonzero at this exact complex point' if t['kind']=='zeta_nonzero_point' else 'complex enclosure at this exact point')


def dispatch(t,b):
    if t['kind']=='zeta_continuation':return zeta_value(t,b)
    if t['kind'] in ('zeta_evaluation','zeta_nonzero_point'):return zeta_eval_value(t,b)
    return branch_value(t,b)

def search(t,b):
    e=dispatch(t,b)
    return ('proved',e) if e is not None else ('unknown',None)


def verify(t,e,claim,b):
    need(claim=='proved','invalid analytic claim');actual=dispatch(t,b)
    need(actual is not None and actual==e,'analytic certificate does not replay')


ENGINES={k:(search,verify) for k in ('zeta_continuation','implicit_continuation','zeta_evaluation','zeta_nonzero_point')}
