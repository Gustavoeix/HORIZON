"""Exact certificates for infinite-dimensional Fourier and sequence operators.

The theorem contracts are deliberately restricted to explicitly described spaces.
No finite grid or Galerkin truncation is used as a universal estimate. All bounds
are symbolic on a full half-line or use an analytic estimate for the entire tail.
"""
from fractions import Fraction as Q
from math import comb, factorial
import logos as L
import proofsearch as S


def need(v, message):
    if not v:
        raise ValueError(message)


def integer(v, lo, hi):
    return S.integer(v, lo, hi, 'integer bound')


def dense(v):
    need(isinstance(v, list) and 1 <= len(v) <= 33, 'polynomial degree cap')
    return trim([L.q(x) for x in v])


def trim(p):
    p = list(p)
    while p and not p[-1]:
        p.pop()
    return p


def add(a, c, b, scale=Q(1)):
    n = max(len(a), len(c))
    b.charge(n)
    return trim([b.coefficient((a[i] if i < len(a) else Q(0)) + scale*(c[i] if i < len(c) else Q(0))) for i in range(n)])


def mul(a, c, b):
    if not a or not c:
        return []
    need(len(a)+len(c)-1 <= 65, 'product degree cap')
    p = [Q(0)]*(len(a)+len(c)-1)
    b.charge(len(a)*len(c))
    for i,x in enumerate(a):
        for j,y in enumerate(c):
            p[i+j] = b.coefficient(p[i+j]+x*y)
    return trim(p)


def shift(p, a, b):
    z = [Q(0)]*len(p)
    for i,v in enumerate(p):
        for j in range(i+1):
            b.charge(1+i-j)
            z[j] = b.coefficient(z[j]+v*comb(i,j)*a**(i-j))
    return trim(z)


def encode(p):
    return [str(x) for x in p]


def halfline(p, start, b):
    """P>=0 for every real x>=start, not just sampled integers.

    First try shifted coefficients. Otherwise homogenize P(start+t/(1-t))
    by (1-t)^degree and use exact sign/Sturm replay on the closed unit interval.
    At t=1 the limiting polynomial value is well-defined. For 0<=t<1 the
    multiplier is strictly positive, so no behavior at infinity is assumed.
    """
    z = shift(p, start, b)
    if all(x >= 0 for x in z):
        return {'method':'shift','coefficients':encode(z)}
    d = len(z)-1
    out = [Q(0)]*(d+1)
    for i,v in enumerate(z):
        for j in range(d-i+1):
            b.charge()
            out[i+j] = b.coefficient(out[i+j]+v*comb(d-i,j)*(-1)**j)
    import domains491 as D
    task = {'kind':'sturm_positive','poly':encode(out),'interval':[0,1]}
    claim, e = D.sturm_search(task,b)
    if claim == 'proved':
        return {'method':'compactification','polynomial':encode(out),'sign':e}
    return None


def check_halfline(p,start,cert,b):
    actual = halfline(p,start,b)
    need(actual is not None and actual == cert, 'half-line positivity certificate false')


def parse_symbol(t, heat=False):
    S.keys(t, ('kind','symbol','order','coercivity','zero_mean') + (('time','gain') if heat else ()), ())
    p = dense(t['symbol'])
    order = integer(t['order'],1,16)
    c = L.q(t['coercivity'])
    need(c > 0 and type(t['zero_mean']) is bool,'positive coercivity and explicit zero-mode policy required')
    return p, order, c, t['zero_mean']


def elliptic_obligation(t,b):
    p,m,c,zero = parse_symbol(t)
    # (1+|k|^2)^m <= symbol/c. For mean-zero data all |k|^2>=1.
    return add(p,[Q(comb(m,i))*c for i in range(m+1)],b,Q(-1)),Q(int(zero)),c,m


def elliptic_search(t,b):
    p,start,c,m = elliptic_obligation(t,b)
    cert = halfline(p,start,b)
    if cert is None:return 'unknown',None
    return 'proved',{'positivity':cert,'sobolev_gain':2*m,'norm_bound':str(1/c)}


def elliptic_verify(t,e,claim,b):
    need(claim=='proved','unsupported elliptic claim')
    S.keys(e,('positivity','sobolev_gain','norm_bound'))
    p,start,c,m = elliptic_obligation(t,b)
    check_halfline(p,start,e['positivity'],b)
    need(e['sobolev_gain']==2*m and L.q(e['norm_bound'])==1/c,'wrong elliptic estimate')


def heat_obligation(t,b):
    p,m,c,zero = parse_symbol(t,True)
    time = L.q(t['time']);gain=integer(t['gain'],0,32)
    need(time>0,'positive time required')
    if not zero and (p[0] if p else 0)<0:
        return None
    diff=add(p,[Q(0)]*m+[c],b,Q(-1))
    k=(gain+m-1)//m
    # e^x>=x^k/k!, all x>=0. For s>=1, (1+s)^gain<=2^gain*s^gain.
    # Thus squared H^{sigma+gain}/H^sigma norm <= expression below.
    factor=b.coefficient(Q(2**gain*factorial(k))/(2*time*c)**k)
    if not zero:factor=max(Q(1),factor)
    return diff,k,factor


def heat_search(t,b):
    data=heat_obligation(t,b)
    if data is None:return 'unknown',None
    p,k,factor=data;cert=halfline(p,Q(1),b)
    return ('proved',{'positivity':cert,'exponential_power':k,'squared_norm_bound':str(factor)}) if cert is not None else ('unknown',None)


def heat_verify(t,e,claim,b):
    need(claim=='proved','unsupported heat claim');S.keys(e,('positivity','exponential_power','squared_norm_bound'))
    data=heat_obligation(t,b);need(data is not None,'zero mode grows')
    p,k,factor=data;check_halfline(p,Q(1),e['positivity'],b)
    need(e['exponential_power']==k and L.q(e['squared_norm_bound'])==factor,'wrong smoothing bound')


def sobolev_data(t,b):
    S.keys(t,('kind','dimension','sobolev_order','derivative_order','squared_bound'))
    d=integer(t['dimension'],1,16);s=integer(t['sobolev_order'],0,128);r=integer(t['derivative_order'],0,128)
    gap=2*(s-r)-d;bound=L.q(t['squared_bound']);need(bound>=0,'invalid norm bound')
    if gap<=0:return None
    # max-norm shell size (2n+1)^d-(2n-1)^d <=2d*(3n)^(d-1).
    # Sum_{n>=1} n^(-1-gap) <=1+1/gap. Cauchy-Schwarz applies
    # to each derivative separately; uniform absolute convergence gives C^r.
    b.charge(d+2)
    exact=b.coefficient(1+Q(2*d*3**(d-1))*(1+Q(1,gap)))
    return {'shell_constant':2*d*3**(d-1),'summability_gap':gap,'squared_norm_bound':str(exact)} if exact<=bound else None


def sobolev_search(t,b):
    e=sobolev_data(t,b);return ('proved',e) if e is not None else ('unknown',None)


def sobolev_verify(t,e,claim,b):
    need(claim=='proved' and sobolev_data(t,b)==e and e is not None,'Sobolev embedding bound not certified')


def compact_obligation(t,b):
    S.keys(t,('kind','numerator','denominator','decay_power','constant','cutoff'))
    p=dense(t['numerator']);q=dense(t['denominator']);m=integer(t['decay_power'],1,16);c=L.q(t['constant']);n=integer(t['cutoff'],0,10**9)
    need(c>=0 and q and q[0]>0,'positive denominator at zero required')
    # Strict denominator bound q(x)>=q(0)>0; |p/q|<=c/(1+x)^m.
    w=mul(p,[Q(comb(m,i)) for i in range(m+1)],b)
    return [add(q,[q[0]],b,Q(-1)),add([c*x for x in q],w,b,Q(-1)),add([c*x for x in q],w,b)],b.coefficient(c/Q(n+1)**m)


def compact_search(t,b):
    obligations,tail=compact_obligation(t,b);certs=[]
    for p in obligations:
        c=halfline(p,Q(0),b)
        if c is None:return 'unknown',None
        certs.append(c)
    return 'proved',{'positivity':certs,'operator_tail_bound':str(tail)}


def compact_verify(t,e,claim,b):
    need(claim=='proved','unsupported compactness claim');S.keys(e,('positivity','operator_tail_bound'))
    obligations,tail=compact_obligation(t,b)
    need(len(e['positivity'])==len(obligations),'missing infinite tail inequality')
    for p,c in zip(obligations,e['positivity']):check_halfline(p,Q(0),c,b)
    need(L.q(e['operator_tail_bound'])==tail,'wrong tail bound')


def convolution_data(t,b):
    S.keys(t,('kind','finite_kernel','left_tail','right_tail','bound'))
    k=t['finite_kernel'];need(isinstance(k,list) and 1<=len(k)<=256,'finite kernel cap')
    values=[L.q(x) for x in k];s=sum(map(abs,values),Q(0));b.charge(len(values))
    for key in ('left_tail','right_tail'):
        tail=t[key];S.keys(tail,('amplitude','ratio'));a=L.q(tail['amplitude']);r=L.q(tail['ratio']);need(a>=0 and 0<=r<1,'invalid geometric tail envelope')
        b.charge(4);s=b.coefficient(s+a/(1-r))
    bound=L.q(t['bound']);need(bound>=0,'invalid norm bound')
    return s if s<=bound else None


def conv_search(t,b):
    x=convolution_data(t,b);return ('proved',{'l1_bound':str(x)}) if x is not None else ('unknown',None)


def conv_verify(t,e,claim,b):
    x=convolution_data(t,b);need(claim=='proved' and x is not None and e=={'l1_bound':str(x)},'convolution bound false')


def neumann_data(t,b):
    # On a Banach space any bounded T with norm<=r<1 has I-T invertible.
    # Here T is concretely convolution with the supplied infinite tail envelopes.
    S.keys(t,('kind','finite_kernel','left_tail','right_tail','bound','terms'))
    n=integer(t['terms'],0,256);base={k:v for k,v in t.items() if k!='terms'};base['kind']='convolution_l2'
    rho=convolution_data(base,b)
    if rho is None or rho>=1:return None
    b.charge(n+2)
    return {'contraction_bound':str(rho),'inverse_norm_bound':str(b.coefficient(1/(1-rho))),
            'operator_series_tail_bound':str(b.coefficient(rho**(n+1)/(1-rho)))}


def neumann_search(t,b):
    e=neumann_data(t,b);return ('proved',e) if e is not None else ('unknown',None)


def neumann_verify(t,e,claim,b):
    need(claim=='proved' and e is not None and neumann_data(t,b)==e,'Neumann inverse estimate false')


def divergence_tasks(t,b):
    """Symmetric polynomial coefficients on a box. Gershgorin + Bernstein.

    Uniform positive definiteness implies Lax-Milgram on H^1_0 of the unit
    cube with gradient norm, for any H^-1 force. This is weak existence and an
    energy estimate, not H^2 or nonlinear regularity.
    """
    S.keys(t,('kind','variables','matrix','coercivity'))
    names=L.variable_names(t);n=integer(len(names),1,4);r=L.Ring(n,b)
    raw=t['matrix'];need(isinstance(raw,list) and len(raw)==n and all(isinstance(row,list) and len(row)==n for row in raw),'coefficient matrix dimension')
    a=[[r.parse(p) for p in row] for row in raw];need(all(a[i][j]==a[j][i] for i in range(n) for j in range(n)),'matrix not symmetric')
    c=L.q(t['coercivity']);need(c>0,'positive coercivity required')
    tasks=[]
    for i in range(n):
        bound=sum((abs(v) for j in range(n) if j!=i for v in a[i][j].values()),Q(0))
        b.charge(1+sum(len(a[i][j]) for j in range(n)))
        diag=r.add(a[i][i],r.const(-c-bound))
        tasks.append({'variables':names,'poly':r.expand(diag),'box':[[0,1] for _ in names]})
    return tasks,c


def divergence_search(t,b):
    import analysis49 as N
    tasks,c=divergence_tasks(t,b);certs=[]
    for i,p in enumerate(tasks):
        cap=(b.maximum-b.used)//(len(tasks)-i)
        if cap<100:return 'unknown',None
        b.charge(cap);out=N.box_search(p,cap,depth=12)
        if out['status']!='proved':return 'unknown',None
        certs.append(out['certificate'])
    return 'proved',{'diagonal_certificates':certs,'gradient_norm_bound':str(1/c)}


def divergence_verify(t,e,claim,b):
    import analysis49 as N
    need(claim=='proved','unsupported divergence claim');S.keys(e,('diagonal_certificates','gradient_norm_bound'));tasks,c=divergence_tasks(t,b)
    need(len(e['diagonal_certificates'])==len(tasks),'missing coercivity inequality')
    for p,cert in zip(tasks,e['diagonal_certificates']):
        b.charge(100);v=N.box_verify(p,cert);need(v.get('valid') and v.get('claim')=='proved','diagonal coercivity proof false')
    need(L.q(e['gradient_norm_bound'])==1/c,'wrong energy estimate')


def fourier_bound(raw,d,b):
    need(isinstance(raw,list) and len(raw)<=256,'Fourier term cap');seen=set();F=Q(0)
    for row in raw:
        need(isinstance(row,list) and len(row)==2,'bad Fourier term');k,z=row;need(isinstance(k,list) and len(k)==d and all(type(v) is int and abs(v)<=10**6 for v in k),'frequency dimension or bound');k=tuple(k);need(k not in seen,'duplicate Fourier frequency');seen.add(k)
        need(isinstance(z,list) and len(z)==2,'Gaussian rational Fourier coefficient');F=b.coefficient(F+abs(L.q(z[0]))+abs(L.q(z[1])));b.charge(d+3)
    return F


def semilinear_data(t,b):
    """Contraction on the Wiener algebra A(T^d), then Sobolev-free bootstrap.

    P(-Delta)u=f+lambda*u^power. The forcing is an actual finite Fourier
    polynomial, not an asserted norm of unknown validity. Coercivity covers
    every integer frequency including zero. A(T^d) is a Banach algebra;
    weights (1+|k|_1)^s are submultiplicative and the inverse gains 2m weights.
    Smooth forcing and positive m therefore imply C-infinity by iteration.
    Uniqueness is only in the declared closed ball, not among all solutions.
    """
    S.keys(t,('kind','dimension','symbol','order','coercivity','forcing','coefficient','power','radius'))
    d=integer(t['dimension'],1,8);m=integer(t['order'],1,16);p=dense(t['symbol']);c=L.q(t['coercivity']);a=abs(L.q(t['coefficient']));r=L.q(t['radius']);power=integer(t['power'],2,16)
    need(c>0 and r>0,'positive coercivity and ball radius required')
    F=fourier_bound(t['forcing'],d,b)
    mapping=b.coefficient((F+a*r**power)/c);lip=b.coefficient(a*power*r**(power-1)/c)
    if mapping>r or lip>=1:return None
    diff=add(p,[Q(comb(m,i))*c for i in range(m+1)],b,Q(-1));cert=halfline(diff,Q(0),b)
    if cert is None:return None
    return {'positivity':cert,'forcing_wiener_bound':str(F),'mapping_radius':str(mapping),'lipschitz':str(lip),'weight_gain':2*m,'inverse_weighted_bound':str(Q((2*d)**m)/c),'smooth_solution':True}


def semilinear_search(t,b):
    e=semilinear_data(t,b);return ('proved',e) if e is not None else ('unknown',None)


def semilinear_verify(t,e,claim,b):
    need(claim=='proved' and e is not None and semilinear_data(t,b)==e,'semilinear fixed-point certificate false')


def reaction_data(t,b):
    """Global small-data semilinear parabolic evolution on the torus.

    u_t + P(-Delta)u = f + lambda*u^power, with time-independent finite Fourier
    forcing and finite Fourier initial data. In C_b([0,infty), A(T^d)), the
    Duhamel map is contractive on the declared ball when the exact inequalities
    below hold. The semigroup has norm <= exp(-c*t). With P(s)>=c*(1+s)^m,
    smoothing by m Wiener weights has an integrable kernel, so a bootstrap
    from the uniform A norm gives all spatial weights (initial data smooth).
    The equation then gives time derivatives; no Navier-Stokes claim.
    """
    S.keys(t,('kind','dimension','symbol','order','coercivity','initial','forcing','coefficient','power','radius'))
    d=integer(t['dimension'],1,8);m=integer(t['order'],1,16);p=dense(t['symbol']);c=L.q(t['coercivity']);a=abs(L.q(t['coefficient']));r=L.q(t['radius']);power=integer(t['power'],2,16)
    need(c>0 and r>0,'positive coercivity and ball radius required')
    F=fourier_bound(t['forcing'],d,b);U=fourier_bound(t['initial'],d,b)
    # Retain the original bound for replay of existing certificates.
    source=(F+a*r**power)/c
    mapping=U+source
    if mapping>r:
        # Duhamel gives exp(-ct)*U + (1-exp(-ct))*source.
        mapping=max(U,source)
    mapping=b.coefficient(mapping)
    lip=b.coefficient(a*power*r**(power-1)/c)
    if mapping>r or lip>=1:return None
    diff=add(p,[Q(comb(m,i))*c for i in range(m+1)],b,Q(-1));cert=halfline(diff,Q(0),b)
    if cert is None:return None
    # ||S(t)||_{A_s->A_(s+m)} <= sqrt((2d)^m/c) t^(-1/2) exp(-ct/2).
    # Bound sqrt by max(1,x) and split the integral at 1.
    kernel=b.coefficient(max(Q(1),Q((2*d)**m)/c)*(2+2/c))
    return {'positivity':cert,'initial_bound':str(U),'forcing_bound':str(F),'mapping_radius':str(mapping),'lipschitz':str(lip),'bootstrap_gain':m,'integrated_smoothing_bound':str(kernel),'global_smooth_solution':True}


def reaction_search(t,b):
    e=reaction_data(t,b);return ('proved',e) if e is not None else ('unknown',None)


def reaction_verify(t,e,claim,b):
    need(claim=='proved' and e is not None and reaction_data(t,b)==e,'semilinear evolution certificate false')


ENGINES={
    'elliptic_regularity':(elliptic_search,elliptic_verify),
    'parabolic_smoothing':(heat_search,heat_verify),
    'sobolev_embedding':(sobolev_search,sobolev_verify),
    'diagonal_compactness':(compact_search,compact_verify),
    'convolution_l2':(conv_search,conv_verify),
    'neumann_inverse':(neumann_search,neumann_verify),
    'divergence_coercivity':(divergence_search,divergence_verify),
    'semilinear_elliptic':(semilinear_search,semilinear_verify),
    'semilinear_parabolic':(reaction_search,reaction_verify),
}
