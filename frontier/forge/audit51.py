"""Independent exact outcome oracles for a bounded, held-out FORGE 1.1 audit.

These checks never call providers, the proof searcher, or their verifiers. They
only accept the explicitly specified fragments; failure to audit is not a
disproof. A raw provider witness must separately pass the engine's bound replay.
"""
from fractions import Fraction as F
from itertools import product
from math import comb, prod
import re


def need(ok):
    if not ok:
        raise ValueError("out of independent audit fragment or certificate mismatch")


def Q(x):
    need(type(x) is int or (type(x) is str and len(x) <= 200 and
         re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", x) is not None))
    f = F(x)
    need(f.numerator.bit_length() < 1024 and f.denominator.bit_length() < 1024)
    return f


def vec(v, n, *, pos=False):
    need(type(v) is list and len(v) == n and
         all(type(x) is int and abs(x) <= 10**9 and (not pos or x >= 0) for x in v))
    return tuple(v)


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def unique(xs):
    return isinstance(xs,list) and all(isinstance(s,str) and s for s in xs) and len(xs)==len(set(xs))


def problem_parts(p, typ):
    need(p.get('assumptions',[]) == [])
    t=p['target']; ref=t['on']; o=p['objects'][ref]; need(o['type']==typ)
    rs=[r for r in p['relations'] if r['on']==ref]; need(len(rs)==1)
    return o,rs[0],t


def _dynamic(p,c):
    o,r,t=problem_parts(p,'nonnegative_lattice')
    axes=o['axes']; need(unique(axes) and 1<=len(axes)<=12); n=len(axes)
    eye=tuple(tuple(int(i==j) for j in range(n)) for i in range(n))
    rules=[]
    if r['type']=='translation_steps':
        for d in r['deltas']:
            d=vec(d,n); rules.append((eye,d,tuple(max(0,-x) for x in d)))
    else:
        need(r['type']=='affine_steps')
        for rule in r['rules']:
            g=vec(rule['guard'],n,pos=True); b=vec(rule['offset'],n)
            A=tuple(vec(row,n,pos=True) for row in rule['matrix']); need(len(A)==n)
            rules.append((A,b,g))
    need(0 < len(rules) <=128)
    for A,b,g in rules: need(all(dot(a,g)+k>=0 for a,k in zip(A,b)))
    if t['type']=='unreachable':
        need(c['kind'] in ('conservation_separator','monotone_separator'))
        w=vec(c['row'],n); x=vec(t['from'],n,pos=True); y=vec(t['to'],n,pos=True)
        for A,b,g in rules:
            if c['kind']=='conservation_separator':
                need(dot(w,b)==0 and tuple(dot(w,col) for col in zip(*A))==w)
            else:
                slope=tuple(a-dot(w,col) for a,col in zip(w,zip(*A)))
                need(min(slope)>=0 and dot(slope,g)>=dot(w,b))
        need(dot(w,x)!=dot(w,y) if c['kind']=='conservation_separator' else dot(w,x)<dot(w,y))
        return True
    need(t['type']=='termination' and c['kind']=='lexicographic_ranking')
    rows=[vec(w,n,pos=True) for w in c['rows']]; need(1<=len(rows)<=64)
    # On each orthant guard check the row drop at its vertex and all
    # extreme rays. A row need only be weak before this rule's strict row.
    for A,b,g in rules:
        after=tuple(dot(row,g)+k for row,k in zip(A,b))
        for w in rows:
            slopes=[wi-dot(w,col) for wi,col in zip(w,zip(*A))]
            need(min(slopes)>=0); drop=dot(w,g)-dot(w,after); need(drop>=0)
            if drop>=1: break
        else: raise ValueError("no strict row for a rule")
    return True


def _word(p,c):
    """Each letter has a nonnegative ordinal-coefficient tuple; concatenation
    adds coordinates. A rule's first nonzero drop is unaffected by either
    surrounding word, so strict lexicographic descent implies termination."""
    o,r,t=problem_parts(p,'finite_alphabet'); names=o['symbols']
    need(unique(names) and 1<=len(names)<=8 and r['type']=='substring_rewrite_rules')
    need(c['kind']=='contextual_word_ranking' and 1<=len(c['rows'])<=32)
    rows=[vec(w,len(names),pos=True) for w in c['rows']]
    for q in r['pairs']:
        u=q['lhs'];v=q['rhs'];need(u and all(x in names for x in u+v))
        counts=[u.count(x)-v.count(x) for x in names]
        signed=[dot(w,counts) for w in rows];need(next((x for x in signed if x!=0),0)>0)
    need(bool(r['pairs']));return True


def _stopped_rows(p):
    o,r,t=problem_parts(p,'finite_carrier'); states=o['states']
    need(unique(states) and 1<=len(states)<=128 and t['type'] in ('first_hit_probability','first_hit_sequence'))
    success=t['success']; failure=t['failure']
    need(unique(success) and unique(failure) and bool(success) and bool(failure))
    s,f=set(success),set(failure); universe=set(states); boundary=s|f
    need(not(s&f) and boundary<=universe)
    rows={i:{} for i in states}
    def add(i,j,w):
        need(i in universe and j in universe and w>0)
        rows[i][j]=rows[i].get(j,F(0))+w
    if r['type']=='weighted_arcs':
        for i,j,w in r['arcs']: add(i,j,Q(w))
    else:
        need(r['type']=='incidence_blocks')
        for block in r['blocks']:
            need(unique(block) and len(block)>0)
            for i in block:
                for j in block: add(i,j,F(1,len(block)))
    for v in boundary: rows[v]={v:F(1)}
    return universe,s,f,rows


def _sequence(p,c):
    # Validate a rational generating function by its original-system resolvent
    # identity. D(0)=1 implies a unique formal-power-series expansion.
    S,good,bad,rows=_stopped_rows(p); cs=list(map(Q,c['coefficients'])); k=len(cs)
    need(1<=k<=len(S) and set(c['initial'])==S)
    D=[F(1),*(-v for v in cs[::-1])]
    N={}
    for st in S:
        first=list(map(Q,c['initial'][st]));need(len(first)==k)
        N[st]=[sum(D[i]*first[j-i] for i in range(j+1)) for j in range(k)]
    for st in S:
        wsum=sum(rows[st].values());need(wsum>0)
        for j in range(k+1):
            left=(N[st][j] if j<k else 0)*wsum
            if j: left-=sum(w*N[q][j-1] for q,w in rows[st].items())
            need(left==int(st in good)*D[j]*wsum)
    return True


def _hit(p,c):
    universe,s,f,rows=_stopped_rows(p); boundary=s|f
    h={i:Q(v) for i,v in c['values'].items()}; need(set(h)==universe)
    need(all(h[x]==1 for x in s) and all(h[x]==0 for x in f))
    # Boundary is absorbing for this hitting event, even when an outgoing
    # edge appears. Positive transition support gives a uniqueness theorem.
    reached=set(boundary)
    while True:
        enlarged=reached|{i for i in universe if set(rows[i])&reached}
        if enlarged==reached: break
        reached=enlarged
    need(reached==universe)
    for i in universe-boundary:
        row=rows[i]; need(row and sum(w*(h[i]-h[j]) for j,w in row.items())==0)
    return True


def solve(M,y):
    """Exact dense interpolation of one small Bernstein control polygon."""
    a=[list(row)+[v] for row,v in zip(M,y)]; n=len(a)
    for j in range(n):
        k=next(k for k in range(j,n) if a[k][j])
        a[j],a[k]=a[k],a[j]; v=a[j][j]; a[j]=[x/v for x in a[j]]
        for k in range(n):
            if k!=j:
                z=a[k][j]; a[k]=[x-z*y for x,y in zip(a[k],a[j])]
    return [row[-1] for row in a]


def _polynomial(p,c):
    o,r,t=problem_parts(p,'polynomial')
    vs=o['variables']; need(unique(vs) and 1<=len(vs)<=4 and
                           r['type']=='rational_box' and t['type']=='lower_bound')
    n=len(vs); bounds=tuple((Q(v[0]),Q(v[1])) for v in r['bounds'] if len(v)==2)
    need(len(bounds)==n and all(x<y for x,y in bounds))
    terms={}
    for term in o['terms']:
        e=vec(term['powers'],n,pos=True); need(max(e)<=8)
        terms[e]=terms.get(e,F(0))+Q(term['coefficient'])
    terms={e:v for e,v in terms.items() if v}; lo=Q(t['value'])
    def evalp(x):
        return sum(coef*prod(a**b for a,b in zip(x,e)) for e,coef in terms.items())
    if c['kind']=='rational_box_counterexample_v1':
        x=tuple(map(Q,c['point'])); need(len(x)==n and all(l<=z<=h for (l,h),z in zip(bounds,x)))
        need(evalp(x)==Q(c['value']) and evalp(x)<lo); return True
    if c['kind']=='quadratic_tangent_box_v1':
        x=tuple(map(Q,c['point'])); need(len(x)==n and all(l<=z<=h for (l,h),z in zip(bounds,x)))
        need(all(sum(e)<=2 for e in terms) and evalp(x)==Q(c['value']) and evalp(x)>=lo)
        def ex(i,j=None):
            return tuple(int(k==i)+int(k==j) for k in range(n))
        grad=[terms.get(ex(i),0) for i in range(n)]
        for i in range(n):
            for j in range(n):
                grad[i]+=(1+(i==j))*terms.get(ex(i,j),0)*x[j]
        for g,(l,h),z in zip(grad,bounds,x):
            need((g>=0 or z==h) and (g<=0 or z==l))
        ls=[(Q(v['weight']),tuple(map(Q,v['linear']))) for v in c['squares']]
        need(len(ls)<=64 and all(w>0 and len(rs)==n for w,rs in ls))
        for i in range(n):
            for j in range(i+1):
                need(sum(w*a[i]*a[j] for w,a in ls)*(1+(j!=i))==terms.get(ex(i,j),0))
        return True
    need(c['kind']=='bernstein_box_v1')
    degrees=[max((e[i] for e in terms),default=0) for i in range(n)]
    ids=list(product(*(range(d+1) for d in degrees))); need(len(ids)<=128)
    B=[]; grids=[]
    for d in degrees:
        points=[F(i,d) for i in range(d+1)] if d else [F(0)]
        grids.append(points)
        B.append([[comb(d,j)*x**j*(1-x)**(d-j) for j in range(d+1)] for x in points])
    stack=[(bounds,c['tree'])]; visited=0
    while stack:
        box,node=stack.pop(); visited+=1; need(visited<=63)
        if set(node)=={'axis','left','right'}:
            i=node['axis']; need(type(i) is int and 0<=i<n)
            l,h=box[i]; m=(l+h)/2
            stack.extend([(box[:i]+((l,m),)+box[i+1:],node['left']),
                          (box[:i]+((m,h),)+box[i+1:],node['right'])]); continue
        need(set(node)=={'lower'})
        coeff={u:evalp([l+(h-l)*grids[i][j] for i,(j,(l,h)) in enumerate(zip(u,box))]) for u in ids}
        # Evaluate on the tensor grid; invert each independent collocation
        # transform rather than sharing the provider's basis conversion.
        for i,d in enumerate(degrees):
            for u in ids:
                if u[i]!=0: continue
                keys=[u[:i]+(j,)+u[i+1:] for j in range(d+1)]
                vals=solve(B[i],[coeff[key] for key in keys])
                coeff.update(zip(keys,vals))
        need(min(coeff.values())==Q(node['lower']) and Q(node['lower'])>=lo)
    return True


def independently_accepts(problem, witness):
    """Certifies the stated outcome only (not metadata or provider attribution).

    Finite stochastic outcomes use the original-system residuals and uniqueness,
    not the quotient, which is separately checked by structural route replay.
    """
    try:
        t=problem['target']['type']
        if t=='termination' and problem['objects'][problem['target']['on']]['type']=='finite_alphabet':
            return _word(problem,witness)
        if t in ('unreachable','termination'): return _dynamic(problem,witness)
        if t=='first_hit_probability': return _hit(problem,witness)
        if t=='first_hit_sequence': return _sequence(problem,witness)
        if t=='lower_bound': return _polynomial(problem,witness)
        if t=='equivalent_within_cost': return _circuit(problem,witness)
        if t=='minimum_probe_cost': return _sensors(problem,witness)
        if t in ('subset','nonempty','empty','disjoint','equal_sets'):
            return _sets(problem)
        if t=='unavoidable_error':
            o,r,g=problem_parts(problem,'observation_space')
            need(r['type']=='weighted_labeled_observations')
            return independently_audit_ambiguity({'atoms':r['atoms']},witness)['exact']
    except (ArithmeticError, KeyError, TypeError, ValueError, StopIteration, RecursionError, IndexError):
        return False
    return False


def independently_audit_ambiguity(instance, cert):
    """Brute force all deterministic label predictors for a small finite support.

    This strengthens a lower bound into a checked optimum only when its value
    equals the brute-force optimum. Raw atom masses are on the probability
    scale (must sum to one); each atom can be charged only up to its mass.
    """
    try:
        atoms=instance['atoms']; need(1<=len(atoms)<=128)
        xs=[]; ys=[]; ws=[]
        for s,y,v in atoms:
            need(type(s) is str and type(y) is int and y in (0,1))
            w=Q(v); need(w>=0); xs.append(s); ys.append(y); ws.append(w)
        need(sum(ws)==1)
        claims=[F(0)]*len(atoms); total=F(0)
        for i,j,mass in cert['pairs']:
            w=Q(mass); need(type(i) is int and type(j) is int and 0<=i<len(ws) and 0<=j<len(ws))
            need(i!=j and ys[i]!=ys[j] and xs[i]==xs[j] and w>0)
            total+=w; claims[i]+=w; claims[j]+=w
        need(all(a<=b for a,b in zip(claims,ws)) and total==Q(cert['lower_bound']))
        features=sorted(set(xs)); need(len(features)<=12)
        optimum=min(sum(w for s,y,w in zip(xs,ys,ws) if assign[s]!=y)
                    for bits in product((0,1),repeat=len(features))
                    for assign in [dict(zip(features,bits))])
        if 'achieving_decoder' in cert:
            decoder=cert['achieving_decoder']
            need(set(decoder)==set(xs) and all(type(v) is int and v in (0,1) for v in decoder.values()))
            need(sum(w for x,y,w in zip(xs,ys,ws) if decoder[x]!=y)==total)
        return {'accepted': total<=optimum, 'exact': total==optimum, 'optimum':str(optimum)}
    except (ArithmeticError, IndexError, KeyError, TypeError, ValueError):
        return {'accepted':False,'exact':False}


def _circuit(p,c):
    """Exact sparse coefficient arithmetic; independent of provider interpolation."""
    o,r,t=problem_parts(p,'polynomial_expression'); vs=o['variables']; n=len(vs)
    need(1<=n<=5 and unique(vs) and r['type']=='rational_ring' and c['kind']=='rational_circuit_identity_v1')
    def poly(e,depth=0):
        need(depth<=20)
        if not isinstance(e,list):
            if e in vs: return 0,{tuple(int(e==v) for v in vs):F(1)}
            q=Q(e);return 0,({(0,)*n:q} if q else {})
        need(len(e)==3 and e[0] in ('add','mul','sub'))
        op=e[0]; a,f=poly(e[1],depth+1); b,g=poly(e[2],depth+1)
        h={}
        if op=='mul':
            need(len(f)*len(g)<=2048)
            for u,x in f.items():
                for v,y in g.items():
                    z=tuple(i+j for i,j in zip(u,v));h[z]=h.get(z,0)+x*y
        else:
            h=dict(f)
            for v,y in g.items(): h[v]=h.get(v,0)+(y if op=='add' else -y)
        need(len(h)<=256)
        return 1+a+b,{v:z for v,z in h.items() if z}
    _, f=poly(o['expression']); cost,g=poly(c['expression'])
    need(type(c['operations']) is int and c['operations']==cost and type(t['max_ops']) is int and cost<=t['max_ops'])
    need(f==g)
    return True


def _sensors(p,c):
    """Exhaust every sensor mask and every induced deterministic label rule."""
    o,r,t=problem_parts(p,'sensor_design');need(r['type']=='weighted_sensor_worlds')
    cost=list(map(Q,r['costs'])); bits=len(cost); eps=Q(r['max_error']);worlds=r['worlds']
    need(1<=bits<=4 and 1<=len(worlds)<=12 and all(w>=0 for w in cost) and eps>=0)
    for a,b,w in worlds:need(len(a)==bits and set(a)<=set('01') and type(b) is int and b in (0,1) and Q(w)>=0)
    def risk(mask):
        rs=[(''.join(v for k,v in enumerate(obs) if mask&(1<<k)),label,Q(w)) for obs,label,w in worlds]
        keys=sorted({x for x,_,_ in rs});need(len(keys)<=10)
        return min(sum(w for obs,lab,w in rs if dec[obs]!=lab)
                   for d in product((0,1),repeat=len(keys)) for dec in [dict(zip(keys,d))])
    price=lambda m:sum(q for i,q in enumerate(cost) if m&(1<<i))
    feasible=[m for m in range(1<<bits) if risk(m)<=eps]
    if not feasible:return c['mask'] is None and c['cost'] is None
    opt=min(price(m) for m in feasible); mask=c['mask']
    return type(mask) is int and mask in feasible and price(mask)==Q(c['cost'])==opt



def _sets(p):
    """Model-check inclusions/existentials over element membership types.

    Completeness here: any compatible type can be realized as one point;
    existential premises can use distinct points since there is no size cap.
    We check for a model of premises AND NOT target, not a neural score.
    """
    names=sorted(p['objects']); need(1<=len(names)<=10 and all(
        p['objects'][n]=={'type':'finite_set'} for n in names))
    t=p['target']; rules=[*p['relations'],*p.get('assumptions',[])]
    types=[set(o for ix,o in enumerate(names) if m & (1<<ix)) for m in range(1<<len(names))]
    def sat(r,x):
        op=r['type']; a=r['on'] in x
        if op=='empty': return not a
        if op=='nonempty': return a
        b=r['other'] in x
        if op=='subset': return (not a) or b
        if op=='disjoint': return not (a and b)
        if op=='equal_sets': return a==b
        raise ValueError("unsupported set predicate")
    allowed=[x for x in types if all(sat(r,x) for r in rules if r['type']!='nonempty')]
    if t['type']=='nonempty':
        allowed=[x for x in allowed if not sat(t,x)]
    if any(not any(sat(r,x) for x in allowed) for r in rules if r['type']=='nonempty'):
        return True
    return False if t['type']=='nonempty' else all(sat(t,x) for x in allowed)


def heldout51():
    """Frozen independent task specifications. Instances unseen by providers,
    selected structurally, NOT a random sample of open problems."""
    def native(name, obj, relation, target):
        return {"objects":{name:obj},"relations":[{"on":name,**relation}],"target":{"on":name,**target}}
    def dynamics(name, axes, rules, target):
        return native(name, {"type":"nonnegative_lattice","axes":axes},
                      {"type":"affine_steps","rules":[{"matrix":m,"offset":b,"guard":g} for m,b,g in rules]},target)
    def walk(name, states, relation):
        return native(name, {"type":"finite_carrier","states":states},relation,
                      {"type":"first_hit_probability","success":["wet"],"failure":["dry"]})
    def box(name, axes, terms, intervals, value):
        return native(name, {"type":"polynomial","variables":axes,
                             "terms":[{"powers":p,"coefficient":c} for p,c in terms]},
                      {"type":"rational_box","bounds":intervals},{"type":"lower_bound","value":value})
    I=[[1,0,0],[0,1,0],[0,0,1]]
    dname="calendar"; states=["wet","dry","fog","cloud","wind"]
    r=[('three_stage_normalizer','proved',dynamics(dname,['pages','lines','glyphs'],[
          ([[1,0,0],[2,1,0],[0,0,1]],[-1,0,0],[1,0,0]),
          ([[1,0,0],[0,1,0],[0,2,1]],[0,-1,0],[0,1,0]),
          (I,[0,0,-1],[0,0,1])],{"type":"termination"})),
       ('conservation_mixing','proved',native('paint',{"type":"nonnegative_lattice","axes":["red","blue","yellow"]},
           {"type":"translation_steps","deltas":[[-1,2,0],[0,-1,1]]},
           {"type":"unreachable","from":[3,0,0],"to":[0,1,1]})),
       ('duplicated_weather','proved',walk('station',states,{'type':'weighted_arcs','arcs':[
          ['fog','wind','3/2'],['fog','dry',1],['cloud','wind',3],['cloud','dry',2],
          ['wind','fog',1],['wind','cloud',1],['wind','wet',1],['wet','dry',7]]})),
       ('shared_sensor_blocks','proved',walk('readings',states,{'type':'incidence_blocks','blocks':[
          ['wet','wind'],['wind','fog','cloud'],['dry','fog'],['dry','cloud']]})),
       ('mixed_convex_box','proved',box('loss',['u','v'],[
          ([2,0],2),([1,1],2),([0,2],2),([1,0],-2),([0,1],-2),([0,0],'2/3')],
          [[0,1],[0,1]],0)),
       ('quartic_margin','proved',box('curvature',['s'],[
          ([4],1),([3],-2),([2],'3/2'),([1],'-1/2'),([0],'1/16')], [[0,1]],0)),
       ('false_box_bound','refuted',box('slope',['z'],[([2],1),([1],-2),([0],1)],
           [[0,2]],'1/5')),
       ('cyclic_clock','no_positive_proof',dynamics('clock',['a','b'],[
          ([[0,1],[1,0]],[0,0],[0,0])],{"type":"termination"})),
       ('closed_weather','no_positive_proof',walk('weather',['wet','dry','fog'],{
          'type':'weighted_arcs','arcs':[['fog','fog',3]]}))]
    def a(ty,x,y=None):
        return {'type':ty,'on':x,**({'other':y} if y else {})}
    r.extend([
        ('forbidden_shared_residue','proved',{'objects':{x:{'type':'finite_set'} for x in ['seed','left','right','bound']},
           'relations':[a('subset','seed','left'),a('subset','seed','right'),a('subset','left','bound')],
           'assumptions':[a('disjoint','bound','right')],'target':a('empty','seed')}),
        ('indistinguishable_labels','proved',native('observers',{'type':'observation_space'},{
           'type':'weighted_labeled_observations','atoms':[
           ['low',0,'1/8'],['low',1,'1/4'],['high',0,'1/4'],['high',1,'1/8'],['quiet',0,'1/4']]},
           {'type':'unavoidable_error'}))])
    return r


def benchmark51():
    """Native held-out ablations; no network, host inference, or training."""
    from copy import deepcopy
    from time import perf_counter_ns
    from .engine import research, verify, MECHANISMS
    from .ir import digest
    packets=heldout51(); arms=[]; budget=2048
    dimensions={'structural_matching':'structural','lemma_invention':'lemma',
                'program_synthesis':'synthesis','library_reuse':'library','reformulation':'reformulation',
                'theory_formation':'theory','historical_learning':'historical'}
    for label, mech in [('full',None),*dimensions.items()]:
        if mech and mech not in MECHANISMS:
            arms.append({'arm':label,'disabled':mech,'status':'switch_unavailable','rows':None}); continue
        rows=[]; start=perf_counter_ns()
        for tag,expect,p in packets:
            try:
                res=research(deepcopy(p),budget=budget,ablate=[mech] if mech else [],evaluation=True)
                certificate=res.get('certificate') or {}
                wit=certificate.get('witness') or {}
                first=bool(certificate) and verify(p,certificate).get('accepted') is True
                oracle=bool(wit) and independently_accepts(p,wit)
                outcome=('refuted' if wit.get('kind')=='rational_box_counterexample_v1' else 'proved') if oracle and first else 'no_positive_proof'
                source='none'; inputs='host-specified typed mathematical goal and hypotheses'
                if oracle and first:
                    if 'rows' in wit: source='bounded composition of inferred linear lexicographic ranks inside a supplied grammar'
                    elif 'row' in wit: source='synthesized linear functional inside a supplied invariant grammar'
                    elif 'steps' in wit: source='composition of supplied set-theoretic inference schemas'
                    elif 'quotient' in wit: source='partition refinement and equation transfer within a supplied stochastic schema'
                    elif 'pairs' in wit: source='re-use of finite collision bound from two manually annotated proof spans of one manuscript'
                    elif 'tree' in wit: source='search over exact subdivisions inside the supplied Bernstein schema'
                    else: source='specialized mathematical template; exact coefficient or point witness'
                rows.append({'id':tag,'expected':expect,'outcome':outcome,'engine_status':res['status'],
                             'operator':certificate.get('operator'),'attribution':source,'formalization':inputs,
                             'ranking_length':len(wit['rows']) if 'rows' in wit else None,
                             'work':res['work'],'elapsed_ns':res.get('elapsed_ns'),
                             'independent_replay':bool(oracle),'engine_replay':first,
                             'unexpected_accept': (first and (not oracle or outcome!=expect))})
            except (ValueError,KeyError,TypeError) as err:
                rows.append({'id':tag,'expected':expect,'outcome':'error','error':str(err)[:160]})
        arms.append({'arm':label,'disabled':mech,'rows':rows,'status':'measured','elapsed_ns':perf_counter_ns()-start,
                     'proved':sum(r['outcome']=='proved' and r['expected']=='proved' for r in rows),
                     'refuted':sum(r['outcome']=='refuted' and r['expected']=='refuted' for r in rows),
                     'errors':sum(r['outcome']=='error' for r in rows),
                     'unsafe_or_unreplayed':sum(r.get('unexpected_accept',False) for r in rows),
                     'work':sum(r.get('work',0) for r in rows)})
    return {'protocol':'forge.5.1.independent.fixed.v1','packet_sha256':digest(packets),
            'positives':8,'negative_counterexample_target':1,'abstention_controls':2,
            'budget_per_instance':budget,'arms':arms,'host_only':None,'token_usage':None,
            'scope':'Unseen parameterizations and combination of existing finite fragments, not unseen general disciplines or an open-problem study. No host efficiency comparison. A dormant switch is not evidence that the mechanism is unnecessary.'}
