"""Validated analytic continuation of rational-coefficient linear ODEs.

All centers and coefficients are Gaussian rationals, represented by pairs.
On each disk, the denominator is separated from zero by a strict polynomial
majorant. The homogeneous first-order system has a unique analytic solution
there, with fundamental solution bounded by an explicit power of two. Exact
Taylor recurrence and a Cauchy tail bound transport a rigorous enclosure, even
along non-real polygonal paths. No analytic continuation across a singularity.
"""
from fractions import Fraction as Q
from math import comb
import logos as L
import proofsearch as S

Z=(Q(0),Q(0));ONE=(Q(1),Q(0))


def need(v,msg):
    if not v:raise ValueError(msg)


def integer(x,a,c):return S.integer(x,a,c,'analytic bound')


def g(x):
    need(isinstance(x,list) and len(x)==2,'complex rational pair required')
    return L.q(x[0]),L.q(x[1])


def enc(x):return [str(x[0]),str(x[1])]


def gc(x,b):return (b.coefficient(x[0]),b.coefficient(x[1]))


def add(x,y,b):
    b.charge();return gc((x[0]+y[0],x[1]+y[1]),b)


def scale(x,c,b):
    b.charge();return gc((x[0]*c,x[1]*c),b)


def mul(x,y,b):
    b.charge(4);return gc((x[0]*y[0]-x[1]*y[1],x[0]*y[1]+x[1]*y[0]),b)


def div(x,y,b):
    b.charge(4);d=b.coefficient(y[0]**2+y[1]**2);need(d>0,'singular Taylor center')
    return scale(mul(x,(y[0],-y[1]),b),1/d,b)


def upper(x):return abs(x[0])+abs(x[1])


def lower(x):return max(abs(x[0]),abs(x[1]))


def norm(x):return max(map(upper,x),default=Q(0))


def gp(p):
    need(isinstance(p,list) and 1<=len(p)<=17,'complex polynomial degree cap');return [g(x) for x in p]


def power(x,k,b):
    z=ONE
    for _ in range(k):z=mul(z,x,b)
    return z


def shift(p,c,b):
    # Coefficients of p(c+w), all evaluated exactly.
    out=[Z]*len(p);powers=[ONE]
    for _ in range(1,len(p)):powers.append(mul(powers[-1],c,b))
    for i,v in enumerate(p):
        if v==Z:continue
        for j in range(i+1):out[j]=add(out[j],scale(mul(v,powers[i-j],b),Q(comb(i,j)),b),b)
    return out


def parse(t):
    S.keys(t,('kind','numerator_matrix','denominator','initial','centers','radii','degree','max_error'))
    a=t['numerator_matrix'];need(isinstance(a,list) and 1<=len(a)<=4,'ODE dimension cap');d=len(a)
    need(all(isinstance(row,list) and len(row)==d for row in a),'matrix not square');a=[[gp(p) for p in row] for row in a]
    den=gp(t['denominator']);need(any(x!=Z for x in den),'zero denominator')
    initial=t['initial'];need(isinstance(initial,list) and len(initial)==d,'initial dimension');initial=[g(x) for x in initial]
    centers=t['centers'];need(isinstance(centers,list) and 2<=len(centers)<=65,'path length cap');centers=[g(x) for x in centers]
    radii=t['radii'];need(isinstance(radii,list) and len(radii)==len(centers)-1,'one disk radius per step');radii=[L.q(r) for r in radii];need(all(r>0 for r in radii),'positive radii required')
    degree=integer(t['degree'],1,96);tol=L.q(t['max_error']);need(tol>0,'positive error tolerance')
    return a,den,initial,centers,radii,degree,tol


def disk_data(a,den,c,R,b):
    B=shift(den,c,b);A=[[shift(p,c,b) for p in row] for row in a]
    # Lower bound Euclidean |B| by |B(c)| - sum |b_j| R^j.
    # lower(b0) <= modulus, upper(b_j) >= modulus.
    delta=b.coefficient(lower(B[0])-sum((upper(x)*R**j for j,x in enumerate(B) if j),Q(0)))
    b.charge(len(B));
    if delta<=0:return None
    M=Q(0)
    for row in A:
        s=Q(0)
        for p in row:
            b.charge(len(p));s=b.coefficient(s+sum((upper(x)*R**j for j,x in enumerate(p)),Q(0)))
        M=max(M,s)
    # sup ||A/B||_(infinity induced) <= M/delta.
    # F(c)=I -> ||F(z)|| <= exp(M*R/delta). e^u <= 2^(ceil(2u))
    # since log 2 > 1/2. Bound is on complex sup norm, not L1 components.
    exponent=(2*M*R/delta).__ceil__()
    if exponent>256:raise L.Exhausted('analytic exponential majorant cap')
    return A,B,delta,M,Q(2**exponent)


def series(A,B,y,n,b):
    """B(w)u'(w)=A(w)u(w); solve triangular recurrence for coefficients."""
    d=len(y);v=[list(y)]
    for k in range(n):
        row=[]
        for i in range(d):
            z=Z
            for j in range(d):
                for h,coef in enumerate(A[i][j][:k+1]):
                    if coef!=Z:z=add(z,mul(coef,v[k-h][j],b),b)
            for h,coef in enumerate(B[1:k+1],1):
                if coef!=Z:z=add(z,scale(mul(coef,v[k-h+1][i],b),Q(-(k-h+1)),b),b)
            row.append(div(z,scale(B[0],Q(k+1),b),b))
        v.append(row)
    return v


def evaluate(v,w,b):
    y=[Z]*len(v[0])
    for row in reversed(v):y=[add(mul(x,w,b),a,b) for x,a in zip(y,row)]
    return y


def transfer(A,B,y,err,w,R,Mbound,n,b):
    r=b.coefficient(upper(w)/R)
    if not 0<=r<1:return None
    # If approximate initial y has max Euclidean error <=err, its exact
    # continuation differs at the next center by <=Mbound*err.
    # For the exact solution starting at approximate y, Cauchy estimates on
    # radius R give the Taylor remainder <= Mbound*||y|| * r^(n+1)/(1-r).
    v=series(A,B,y,n,b);yn=evaluate(v,w,b)
    trunc=b.coefficient(Mbound*norm(y)*r**(n+1)/(1-r));en=b.coefficient(Mbound*err+trunc)
    return yn,en,trunc,r


def continuation_data(t,b):
    a,den,y,centers,radii,n,tol=parse(t);err=Q(0);steps=[]
    for i,R in enumerate(radii):
        c=centers[i];w=add(centers[i+1],scale(c,Q(-1),b),b)
        data=disk_data(a,den,c,R,b)
        if data is None:return None
        A,B,delta,M,K=data;u=transfer(A,B,y,err,w,R,K,n,b)
        if u is None:return None
        y,err,trunc,r=u
        steps.append({'denominator_lower':str(delta),'numerator_norm_upper':str(M),'fundamental_norm_bound':str(K),'step_ratio':str(r),'local_error':str(trunc),'center_value':[enc(x) for x in y],'accumulated_error':str(err)})
    if err>tol:return None
    return {'steps':steps,'endpoint':[enc(x) for x in y],'error':str(err)}


def continuation_search(t,b):
    e=continuation_data(t,b);return ('proved',e) if e is not None else ('unknown',None)


def continuation_verify(t,e,claim,b):
    # Independently rebuild the disk majorants, Taylor coefficients and error
    # propagation from the original ODE and path. A forged enclosure cannot
    # pass just by matching a hash or satisfying a local numeric residual.
    need(claim=='proved' and e is not None and continuation_data(t,b)==e,'analytic continuation certificate false')


def rational_identity(t,b):
    """Meromorphic continuation by cross-products on overlapping rational charts.

    This is distinct from continuation of an ODE branch. Each nonzero rational
    denominator is a meromorphic function on C. Cross-product identities certify
    equality of meromorphic germs on overlaps; no claim of holomorphy at poles.
    """
    S.keys(t,('kind','charts'));charts=t['charts'];need(isinstance(charts,list) and 2<=len(charts)<=16,'chart count')
    r=L.Ring(1,b);data=[]
    for c in charts:
        S.keys(c,('numerator','denominator'));a=r.parse(c['numerator']);d=r.parse(c['denominator']);need(d,'identically zero chart denominator');data.append((a,d))
    a,d=data[0]
    for x,y in data[1:]:
        if r.mul(a,y)!=r.mul(x,d):return None
    return {'identical_meromorphic_functions':len(charts)}


def meromorphic_search(t,b):
    e=rational_identity(t,b);return ('proved',e) if e is not None else ('unknown',None)


def meromorphic_verify(t,e,claim,b):
    need(claim=='proved' and e is not None and rational_identity(t,b)==e,'meromorphic identity false')


def automatic_data(t,b):
    """Find a disk cover for the prescribed polygonal path by bisection.

    A successful cover is a real continuation path, not sampling of points.
    Every straight subsegment lies within its certified disk. Failure at the
    bound cannot distinguish a singularity from an insufficient disk test.
    """
    S.keys(t,('kind','numerator_matrix','denominator','initial','waypoints','degree','max_error','max_depth'))
    points=t['waypoints'];need(isinstance(points,list) and 2<=len(points)<=17,'waypoint cap');pts=[g(x) for x in points];need(all(x!=y for x,y in zip(pts,pts[1:])),'consecutive duplicate waypoint')
    depth=integer(t['max_depth'],0,12)
    base={k:v for k,v in t.items() if k not in ('waypoints','max_depth')};base['kind']='analytic_continuation'
    base.update(centers=[enc(pts[0]),enc(pts[1])],radii=[1]);a,den,_,_,_,_,_=parse(base)
    centers=[pts[0]];radii=[]
    def cover(x,y,d):
        b.charge();w=add(y,scale(x,Q(-1),b),b);radius=b.coefficient(2*upper(w))
        try:disk=disk_data(a,den,x,radius,b)
        except L.Exhausted as exc:
            # An exponential majorant may improve on a shorter segment; other
            # resource limits must be propagated, not masked by subdivision.
            if str(exc)!='analytic exponential majorant cap':raise
            disk=None
        if disk is not None:
            if len(radii)>=64:raise L.Exhausted('automatic continuation disk cap')
            radii.append(radius);centers.append(y);return True
        if d==depth:return False
        mid=scale(add(x,y,b),Q(1,2),b)
        return cover(x,mid,d+1) and cover(mid,y,d+1)
    for x,y in zip(pts,pts[1:]):
        if not cover(x,y,0):return None
    base.update(centers=[enc(x) for x in centers],radii=[str(r) for r in radii])
    result=continuation_data(base,b)
    if result is None:return None
    return {'cover':{'centers':base['centers'],'radii':base['radii']},'continuation':result}


def auto_search(t,b):
    e=automatic_data(t,b);return ('proved',e) if e is not None else ('unknown',None)


def auto_verify(t,e,claim,b):
    need(claim=='proved' and e is not None and automatic_data(t,b)==e,'automatic continuation certificate false')


ENGINES={'analytic_continuation':(continuation_search,continuation_verify),
         'meromorphic_identity':(meromorphic_search,meromorphic_verify),
         'analytic_auto_path':(auto_search,auto_verify)}
