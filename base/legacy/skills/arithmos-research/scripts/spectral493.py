"""Unbounded self-adjoint operators and analytic small-data Navier-Stokes.

The diagonal operator acts on the full Hilbert space ell^2(N_0), with its
maximal domain. The Toeplitz perturbation is a bounded self-adjoint sum of
unilateral shifts. The Navier-Stokes estimate uses the complete weighted
Wiener algebra, not a Galerkin truncation.
"""
from fractions import Fraction as Q
import logos as L
import proofsearch as S
import infinite492 as I


def need(ok,msg):
    if not ok: raise ValueError(msg)


def evalp(p,x,b):
    y=Q(0)
    for a in reversed(p):
        b.charge(); y=b.coefficient(y*x+a)
    return y


def spectral_data(t,b, mode):
    fields={'spectral_resolvent':('lambda','distance','cutoff'),
            'spectral_count':('threshold','cutoff'),
            'spectral_minmax':('indices',), 'spectral_schur_count':('threshold','cutoff'),
            'spectral_interval':('interval','cutoff')}[mode]
    S.keys(t,('kind','diagonal','shift_coefficients','growth','order')+fields)
    p=I.dense(t['diagonal']); m=I.integer(t['order'],1,16)
    c=L.q(t['growth']); need(c>0,'positive growth required')
    v=t['shift_coefficients'];need(isinstance(v,list) and 1<=len(v)<=32,'shift width cap')
    v=list(map(L.q,v));q=b.coefficient(abs(v[0])+2*sum(map(abs,v[1:]),Q(0)))
    # D >= c(1+n)^m ensures compact resolvent; monotonicity orders D's eigenvalues.
    from math import comb
    grow=I.add(p,[c*comb(m,j) for j in range(m+1)],b,Q(-1))
    increment=I.add(I.shift(p,Q(1),b),p,b,Q(-1))
    checks=[I.halfline(grow,Q(0),b),I.halfline(increment,Q(0),b)]
    if None in checks:return None
    return p,q,checks


def spectral_value(t,b):
    mode=t['kind'];d=spectral_data(t,b,mode)
    if d is None:return None
    p,q,checks=d
    e={'growth_and_order':checks,'perturbation_norm':str(q),'domain':'maximal diagonal domain in ell2(N0)'}
    if mode=='spectral_minmax':
        js=t['indices'];need(isinstance(js,list) and 1<=len(js)<=128,'index count cap')
        js=[I.integer(j,0,1000000) for j in js]
        e['eigenvalue_intervals']=[[j,str(v-q),str(v+q)] for j in js for v in [evalp(p,j,b)]]
        return e
    N=I.integer(t['cutoff'],1,4096)
    level=L.q(t['lambda'] if mode=='spectral_resolvent' else t['threshold'])
    vals=[evalp(p,j,b) for j in range(N+1)]
    if mode=='spectral_resolvent':
        delta=L.q(t['distance']);need(delta>0,'positive distance required')
        if delta<=q or vals[-1]-level<delta or any(abs(v-level)<delta for v in vals[:-1]):return None
        e.update(diagonal_distance=str(delta),resolvent_norm=str(1/(delta-q)),tail_start=str(vals[-1]))
    else:
        # Count only if every ordered eigenvalue bracket is separated from threshold.
        if vals[-1]-q<=level:return None
        if any(v-q<=level<=v+q for v in vals[:-1]):return None
        e.update(count_below=sum(v+q<level for v in vals[:-1]),tail_start=str(vals[-1]))
    return e


def ns_value(t,b):
    S.keys(t,('kind','dimension','viscosity','weight','initial','radius'))
    d=I.integer(t['dimension'],2,8);nu=L.q(t['viscosity']);w=L.q(t['weight']);R=L.q(t['radius'])
    need(nu>0 and w>1 and R>0,'positive viscosity/radius and analytic weight >1 required')
    rows=t['initial'];need(isinstance(rows,list) and len(rows)<=128,'Fourier mode cap')
    modes={};U=Q(0)
    for row in rows:
        need(isinstance(row,list) and len(row)==2,'Fourier vector row')
        k,v=row;need(isinstance(k,list) and len(k)==d and isinstance(v,list) and len(v)==d,'vector dimension')
        k=tuple(I.integer(j,-64,64) for j in k);need(any(k) and k not in modes,'mean-zero distinct modes required')
        need(all(isinstance(z,list) and len(z)==2 for z in v),'Gaussian rational components required')
        v=tuple(tuple(map(L.q,z)) for z in v);modes[k]=v
        b.charge(d*2+sum(map(abs,k)))
        need(all(sum(k[j]*v[j][i] for j in range(d))==0 for i in (0,1)),'divergence-free initial data required')
        U=b.coefficient(U+sum(abs(a) for z in v for a in z)*w**sum(map(abs,k)))
    for k,v in modes.items():
        need(modes.get(tuple(-j for j in k),((Q(0),Q(0)),)*d)==tuple((a,-c) for a,c in v),'real initial field required')
    # Leray is an orthogonal projection in Euclidean vector norm. The weight
    # w^|k|_1 is submultiplicative; |div tensor| <= |k| |u| |v|.
    # Integral_0^infty sup_{|k|>=1}|k| exp(-nu t |k|^2) dt <= 4/nu:
    # for t<=1/nu use (nu*t)^(-1/2); afterwards multiply by exp(-nu*t/2)
    # using the same bound <=1. This yields <=2/nu+2/nu.
    K=4/nu;image=b.coefficient(U+K*R*R);lip=b.coefficient(2*K*R)
    if image>R or lip>=1:return None
    return dict(initial_norm=str(U),bilinear_bound=str(K),image_bound=str(image),
                lipschitz=str(lip),radius=str(R),space='continuous bounded time functions in mean-zero divergence-free analytic Wiener space',
                conclusion='global unique mild solution in the specified ball; analytic in space and smooth in time')


def inertia(matrix,b):
    """Exact symmetric congruence elimination, including zero-diagonal pivots."""
    a=[list(row) for row in matrix];n=len(a)
    need(all(len(row)==n for row in a) and all(a[i][j]==a[j][i] for i in range(n) for j in range(n)),'symmetric square matrix required')
    pos=neg=zero=0
    while a:
        n=len(a);b.charge(n*n)
        k=next((i for i in range(n) if a[i][i]),None)
        if k is not None:
            ix=[i for i in range(n) if i!=k];p=a[k][k]
            pos+=p>0;neg+=p<0
            a=[[b.coefficient(a[i][j]-a[i][k]*a[k][j]/p) for j in ix] for i in ix]
            continue
        pair=next(((i,j) for i in range(n) for j in range(i) if a[i][j]),None)
        if pair is None:zero+=n;break
        i,j=pair;p=a[i][j];ix=[k for k in range(n) if k not in pair]
        # [[0,p],[p,0]] has one eigenvalue of each sign.
        pos+=1;neg+=1
        a=[[b.coefficient(a[k][l]-(a[k][i]*a[j][l]+a[k][j]*a[i][l])/p) for l in ix] for k in ix]
    return [pos,neg,zero]


def schur_count(t,b,level,p,q,checks,N):
    coeff=list(map(L.q,t['shift_coefficients']));w=len(coeff)-1
    gap=b.coefficient(evalp(p,N,b)-q-level)
    if gap<=0:return None
    def shift(i,j):return coeff[abs(i-j)] if abs(i-j)<=w else Q(0)
    b.charge(N*N*(w+1))
    upper=[[b.coefficient(shift(i,j)+(evalp(p,i,b)-level if i==j else Q(0))) for j in range(N)] for i in range(N)]
    coupling=[[shift(i,j) for j in range(N)] for i in range(N,N+w)]
    lower=[[b.coefficient(upper[i][j]-sum((row[i]*row[j] for row in coupling),Q(0))/gap) for j in range(N)] for i in range(N)]
    high=inertia(upper,b);low=inertia(lower,b)
    if high[2] or low[2] or high[1]!=low[1]:return None
    return dict(threshold=str(level),tail_gap=str(gap),upper_inertia=high,lower_inertia=low,count_below=high[1])


def schur_value(t,b):
    mode=t['kind'];data=spectral_data(t,b,mode)
    if data is None:return None
    p,q,checks=data;N=I.integer(t['cutoff'],1,64)
    if mode=='spectral_schur_count':
        levels=[L.q(t['threshold'])]
    else:
        need(isinstance(t['interval'],list) and len(t['interval'])==2,'interval endpoints required')
        levels=list(map(L.q,t['interval']));need(levels[0]<=levels[1],'ordered interval required')
    rows=[schur_count(t,b,level,p,q,checks,N) for level in levels]
    if any(r is None for r in rows) or (len(rows)==2 and rows[0]['count_below']!=rows[1]['count_below']):return None
    return dict(growth_and_order=checks,perturbation_norm=str(q),head_dimension=N,endpoints=rows,
                conclusion='closed interval disjoint from spectrum' if len(rows)==2 else 'exact eigenvalue count below threshold; threshold is in resolvent')


def ns_ball_value(t,b):
    # Quantified over the entire analytic Wiener initial-data ball. No finite
    # Fourier list or assumed numerical tail of the initial data is necessary.
    local=t['kind']=='navier_stokes_local'
    S.keys(t,('kind','dimension','viscosity','weight','initial_norm_bound','radius')+(('time','bilinear_bound') if local else ()))
    d=I.integer(t['dimension'],2,8);nu=L.q(t['viscosity']);w=L.q(t['weight']);U=L.q(t['initial_norm_bound']);R=L.q(t['radius'])
    need(nu>0 and w>1 and U>=0 and R>0,'invalid analytic ball parameters')
    if local:
        T=L.q(t['time']);K=L.q(t['bilinear_bound']);need(T>0 and K>0,'positive time and bound required')
        # Integral_0^T (nu*t)^(-1/2) = 2 sqrt(T/nu).
        if K*K*nu<4*T:return None
    else:T=None;K=4/nu
    b.charge(12);image=b.coefficient(U+K*R*R);lip=b.coefficient(2*K*R)
    if image>R or lip>=1:return None
    return dict(time=str(T) if local else 'infinite',initial_norm_bound=str(U),bilinear_bound=str(K),image_bound=str(image),lipschitz=str(lip),
                conclusion='all real mean-zero divergence-free analytic Wiener initial data of the specified norm have a unique mild solution in the ball; spatially analytic and time smooth')


def dispatch(t,b):
    kind=t['kind']
    if kind=='navier_stokes_small':return ns_value(t,b)
    if kind in ('navier_stokes_local','navier_stokes_analytic_ball'):return ns_ball_value(t,b)
    if kind in ('spectral_schur_count','spectral_interval'):return schur_value(t,b)
    return spectral_value(t,b)

def search(t,b):
    e=dispatch(t,b)
    return ('proved',e) if e is not None else ('unknown',None)


def verify(t,e,claim,b):
    need(claim=='proved','invalid claim')
    actual=dispatch(t,b)
    need(actual is not None and actual==e,'spectral or PDE certificate does not replay')


ENGINES={k:(search,verify) for k in ('spectral_resolvent','spectral_count','spectral_minmax','navier_stokes_small',
    'spectral_schur_count','spectral_interval','navier_stokes_local','navier_stokes_analytic_ball')}
