"""Locally extend a checked, named discovery into another scoped result.

A journal names *which original contract* certified an object. Sharing a shape,
a variable name or a matching observation is never evidence for a law on a
second system. On restore we replay the claimed derivation, not its search.
"""
from fractions import Fraction
from itertools import permutations
from math import prod
from .ir import digest, wire
from . import explore_routes as routes

LAW = "polynomial_first_integrals"
OBS = "polynomial_observation_model"
TERM = "finite_term_synthesis"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def keys(obj, fields):
    need(type(obj) is dict and set(obj) == set(fields.split()), "invalid live proposal fields")


def schema(problem):
    need(type(problem) is dict and type(problem.get('kind')) is str and
         problem['kind'] in routes.KINDS, 'unknown native discovery contract')
    return problem['kind']


def capability(kind):
    return {LAW: 'conserved_polynomial', OBS: 'observation_program', TERM: 'ground_term_fold'}.get(kind, 'checked_claim')


def native_out(problem, cert, work, receipt=None):
    """Compute polarity from the verifier, never from the suggested action."""
    verdict = routes.verify(problem, cert)
    need(verdict.get('accepted') is True and verdict.get('polarity') in ('refutation','proof'),
         'replay against the original native claim failed')
    kind = problem['kind']
    if verdict['polarity'] == 'refutation':
        return {'status':'refuted_proposal', 'work':work, 'reason':'the submitted native claim was refuted, not proved',
                'witness':{'kind':kind,'polarity':'refutation','certificate':cert}}
    raw = cert['receipt']
    return {'status':'admitted','work':work,'receipt':cert if receipt is None else receipt,
            'summary':{'export_type':capability(kind),'kind':kind,'scope':raw.get('claim',kind),
                       'polarity':'proof','source_digest':digest(problem)},
            'extra':{'typed_problem':problem,'typed_cert':cert}}


def investigate(p, budget, saved):
    keys(p,'action name problem')
    pb = p['problem']; schema(pb)
    if saved is not None:
        cert = saved.get('certificate') if saved.get('polarity') == 'refutation' else saved
        return native_out(pb, cert, 1)
    out = routes.solve(pb,budget)
    if out['certificate'] is None:
        return {'status':'open','work':out['work'],'reason':out.get('reason','no native certificate')}
    return native_out(pb,out['certificate'],out['work'])


def _transformed(poly, perm):
    return [[q, [e[i] for i in perm]] for q,e in poly]


def _make(pb, poly):
    c = {'kind': LAW,'source':digest(pb),'claim':'unreachable' if 'separate' in pb else 'common_first_integral',
         'invariants':[poly]}
    return {'kind':routes.TAG,'problem':digest(pb),'receipt':c}


def transfer(env, ref, target, perm, limit):
    from . import invariants53 as iv
    prior = env.get(ref, {})
    old = prior.get('typed_problem', {})
    n = len(target['variables'])
    if old.get('kind') != LAW or len(old.get('variables',[])) != n or sorted(perm) != list(range(n)):
        return None, 1
    polys = prior['typed_cert']['receipt']['invariants']
    # Constructors export one representative; alternate witnesses in a replayed
    # valid receipt are not an invitation to silently expand the branch budget.
    c = _make(target, _transformed(polys[0],perm))
    out = iv.verify_bounded(target,c['receipt'],budget=limit)
    return (c if out['accepted'] is True else None), max(1,out['work'])


def _dynamics(data, degree):
    need(type(data) is dict and set(data) in ({'maps','variables'},{'maps','variables','separate'}),
         'supply dynamics and optional separation, not a proposed law')
    v = data['variables']
    need(type(v) is list and 1<=len(v)<=4 and type(degree) is int and 1<=degree<=4,
         'supported dynamics use 1..4 variables and degree 1..4')
    return dict(data,kind=LAW,degree=degree)


def law(p, env, budget, saved, *, automatic):
    if automatic: keys(p, 'action name dynamics max_degree')
    else: keys(p,'action name source rule dynamics max_degree')
    cap = p['max_degree']; top = _dynamics(p['dynamics'],cap)
    refs = sorted(k for k,row in env.items() if row.get('typed_problem',{}).get('kind')==LAW)
    if not automatic:
        need(type(p['source']) is str and p['source'] in refs,'expected a named conserved polynomial')
        refs = [p['source']]
    if saved is not None:
        keys(saved,'method degree source permutation certificate')
        degree=saved['degree']; chosen=saved['source']; perm=saved['permutation']
        pb=_dynamics(p['dynamics'],degree); need(degree<=cap,'unrequested degree')
        cert=saved['certificate']
        if saved['method']=='coordinate_transfer':
            need(chosen in refs and type(perm) is list and all(type(i) is int for i in perm)
                 and len(perm)==len(pb['variables']),'bad transfer binding')
            c,spent=transfer(env,chosen,pb,perm,budget)
            need(c is not None and wire(c)==wire(cert),'false transfer from named source')
        else:
            need(automatic and saved['method']=='degree_search' and chosen is None and perm is None,
                 'invalid discovery derivation')
            spent=1
        ans=native_out(pb,cert,spent,saved)
        ans['summary']['derivation']=saved['method']
        return ans
    work=0; target=None; record=None
    # Reserve at least half of an autonomous budget for fresh discovery if
    # unrelated old laws are present. Deterministic order and a bounded portfolio.
    allocation = budget//2 if automatic else budget
    n=len(top['variables'])
    for ref in refs:
        if work>=allocation: break
        for perm in permutations(range(n)):
            if work>=allocation: break
            c,w=transfer(env,ref,top,list(perm),allocation-work)
            work+=w
            if c is not None:
                target=top;record=dict(method='coordinate_transfer',degree=cap,source=ref,permutation=list(perm),certificate=c)
                break
        if record:break
    if automatic and record is None:
        for degree in range(1,cap+1):
            if work>=budget:break
            pb=_dynamics(p['dynamics'],degree)
            out=routes.solve(pb,budget-work)
            work+=max(1,out['work'])
            if out['certificate'] is not None:
                target=pb;record=dict(method='degree_search',degree=degree,source=None,permutation=None,certificate=out['certificate'])
                break
    if record is None:
        return {'status':'open','work':work,'reason':'bounded portfolio found no verified law for this contract; reachability unknown'}
    ans=native_out(target,record['certificate'],work,record)
    ans['summary']['derivation']=record['method']
    return ans


def specialize(p, env, budget, saved):
    rule=p.get('rule')
    if rule=='transport_law':
        return law(p,env,budget,saved,automatic=False)
    prior=env.get(p.get('source'),{}); pb=prior.get('typed_problem',{}); kind=pb.get('kind')
    need(kind is not None,'expected a checked native discovery')
    native=prior['typed_cert']; raw=native['receipt']
    if rule=='evaluate_term':
        keys(p,'action name source rule nodes')
        need(kind==TERM,'expected a verified ground-term fold')
        from .terms53 import interpret_program
        nodes=p['nodes'];need(type(nodes) is list and len(nodes)<=576,'term DAG size')
        cost=2*len(nodes)+1
        need(cost<=budget,'term evaluation exceeds budget')
        value=interpret_program(raw['program'],nodes)
        need(value==interpret_program(pb['algebra'],nodes),'term disagrees with original algebra')
        c={'native':digest(native),'rule':rule,'observation':value}; summary={'observation':value,'scope':'this ground term'}
    elif rule=='observe_word':
        keys(p,'action name source rule initial word')
        need(kind==OBS,'expected a verified polynomial observation program')
        xv=p['initial']; word=p['word']
        need(type(xv) is list and len(xv)==len(pb['variables']) and type(word) is list and len(word)<=128,
             'invalid state or word')
        def num(q):
            need(type(q) in (int,str) and len(str(q))<=160,'expected bounded rational')
            return bound(Fraction(q))
        def bound(q):
            need(max(q.numerator.bit_length(),q.denominator.bit_length())<=512,'rational execution width exceeded')
            return q
        cost=0
        def evals(polys,vec):
            nonlocal cost
            out=[]
            for poly in polys:
                acc=Fraction(0)
                cost+=1;need(cost<=budget,'execution exceeds budget')
                for coef,powers in poly:
                    cost+=1+len(powers)+sum(powers);need(cost<=budget,'execution exceeds budget')
                    acc=bound(acc+bound(Fraction(coef)*prod(z**i for z,i in zip(vec,powers))))
                out.append(acc)
            return out
        state=list(map(num,xv)); features=evals(raw['features'],state)
        for action in word:
            need(type(action) is str and action in pb['maps'],'unknown action in word')
            state=evals(pb['maps'][action],state)
            features=evals(raw['updates'][action],features)
        need(features==evals(raw['features'],state),'reduced and source execution disagree')
        obs=[str(q) for q in features[:len(pb['observables'])]]
        c={'native':digest(native),'rule':rule,'observations':obs}
        summary={'observations':obs,'scope':'declared observables at the end of this word'}
    else:
        raise ValueError('unknown typed derivation')
    if saved is not None:need(wire(c)==wire(saved),'derived evaluation was modified')
    return {'status':'admitted','work':cost,'receipt':c,'summary':summary,'extra':{}}


def apply(p, env, budget, saved):
    if p['action']=='investigate':return investigate(p,budget,saved)
    if p['action']=='autonomous':return law(p,env,budget,saved,automatic=True)
    return specialize(p,env,budget,saved)
