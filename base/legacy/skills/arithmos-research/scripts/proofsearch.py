"""Deep proof search: bounded, certificate-producing first-order sequent search.

This module is deliberately independent of HERMES's proof-status authority.
Only checked logical inferences and replayed LOGOS leaves can close a sequent.
The interpretation of symbols and the translation to a research problem remain
host obligations. No arbitrary host-proposed rule is trusted as a theorem.
"""
from __future__ import annotations

import argparse
from collections import defaultdict, deque
from dataclasses import dataclass
import hashlib
from functools import cached_property, lru_cache
import heapq
import itertools
import json
import os
from pathlib import Path
import re
import tempfile

import logos

VERSION = 1
MAX_BYTES = 8_000_000
MAX_FORMULA = 256
MAX_DEPTH = 32
MAX_CONTEXT = 64
MAX_NODES = 4000
MAX_EDGES = 24000
MAX_TERM_POOL = 96
MAX_TERM_DEPTH = 4
MAX_EXACT_TASKS = 12
MAX_EXACT_WORK = 600_000
SCOPE = 'Checked encoded sequent only; interpretation, original hypotheses and sufficient lift require host audit.'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def bounded(value, cap, message):
    need(len(canonical(value).encode()) <= cap, message)


def keys(obj, required, optional=()):
    need(isinstance(obj, dict) and set(required) <= set(obj) <= set(required) | set(optional), 'invalid fields')


def integer(value, lo, hi, name):
    need(type(value) is int and lo <= value <= hi, 'invalid ' + name)
    return value


def name(s, internal=False):
    need(isinstance(s, str) and (re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}', s) or
         internal and re.fullmatch(r'\$(?:w|e[0-9]{1,5})', s)), 'invalid symbol')
    return s


def term(raw, bound=(), internal=False, depth=0):
    need(depth <= MAX_DEPTH and isinstance(raw, (list, tuple)) and len(raw) >= 2, 'invalid term')
    k = raw[0]
    need(k in ('v', 'c', 'f'), 'unknown term constructor')
    n = name(raw[1], internal and k == 'c')
    if k == 'v':
        need(len(raw) == 2 and n in bound, 'unbound variable')
        return (k, n)
    if k == 'c':
        need(len(raw) == 2, 'invalid constant')
        return (k, n)
    need(3 <= len(raw) <= 5, 'function arity 1–3 required')
    return (k, n, *(term(t, bound, internal, depth+1) for t in raw[2:]))


def formula(raw, bound=(), internal=False, depth=0):
    need(depth <= MAX_DEPTH and isinstance(raw, (list, tuple)) and raw, 'invalid formula')
    k = raw[0]
    if k in ('true', 'false'):
        need(len(raw) == 1, 'bad truth constant')
        return (k,)
    if k in ('and', 'or', 'imp'):
        need(len(raw) == 3, 'binary connective required')
        return (k, formula(raw[1], bound, internal, depth+1), formula(raw[2], bound, internal, depth+1))
    if k == 'not':
        need(len(raw) == 2, 'bad negation')
        return ('imp', formula(raw[1], bound, internal, depth+1), ('false',))
    if k in ('all', 'ex'):
        need(len(raw) == 3, 'bad quantifier')
        v = name(raw[1])
        return (k, v, formula(raw[2], (*bound, v), internal, depth+1))
    if k == 'eq':
        need(len(raw) == 3, 'bad equality')
        return (k, term(raw[1], bound, internal), term(raw[2], bound, internal))
    if k == 'atom':
        need(2 <= len(raw) <= 6, 'predicate arity 0–4 required')
        return (k, name(raw[1]), *(term(t, bound, internal) for t in raw[2:]))
    if k == 'exact':
        need(len(raw) == 2, 'bad exact reference')
        return (k, name(raw[1]))
    raise ValueError('unknown formula constructor')


@lru_cache(maxsize=16384)
def size(x):
    return 1 + sum(size(y) for y in x if isinstance(y, tuple))


def height(x):
    return 1+max((height(y) for y in x if isinstance(y,tuple)),default=0)


def walk_terms(t):
    yield t
    if t[0] == 'f':
        for a in t[2:]:
            yield from walk_terms(a)


def terms(f):
    if f[0] in ('and', 'or', 'imp'):
        yield from terms(f[1]); yield from terms(f[2])
    elif f[0] in ('all', 'ex'):
        yield from terms(f[2])
    elif f[0] in ('atom', 'eq'):
        for t in f[2:] if f[0] == 'atom' else f[1:]:
            yield from walk_terms(t)


def subformulas(f):
    yield f
    if f[0] in ('and', 'or', 'imp'):
        yield from subformulas(f[1]); yield from subformulas(f[2])
    elif f[0] in ('all', 'ex'):
        yield from subformulas(f[2])


def ground(t):
    return all(v[0] != 'v' for v in walk_terms(t))


def tdepth(t):
    return 1 + max((tdepth(a) for a in t[2:]), default=0) if t[0] == 'f' else 0


def substitute(f, var, value):
    """Ground substitution; cannot capture a bound variable."""
    need(ground(value), 'substitution must be ground')
    def st(t):
        if t == ('v', var):
            return value
        return (t[0], t[1], *(st(a) for a in t[2:])) if t[0] == 'f' else t
    def sf(g):
        k = g[0]
        if k in ('and', 'or', 'imp'):
            return (k, sf(g[1]), sf(g[2]))
        if k in ('all', 'ex'):
            return g if g[1] == var else (k, g[1], sf(g[2]))
        if k == 'atom':
            return (k, g[1], *(st(t) for t in g[2:]))
        if k == 'eq':
            return (k, st(g[1]), st(g[2]))
        return g
    return sf(f)


def rewrite(f, source, target):
    """Replace equal ground terms throughout a formula, including under binders."""
    need(ground(source) and ground(target), 'ground equality required')
    def st(t):
        if t == source:
            return target
        return (t[0], t[1], *(st(a) for a in t[2:])) if t[0] == 'f' else t
    def sf(g):
        k = g[0]
        if k in ('and', 'or', 'imp'):
            return (k, sf(g[1]), sf(g[2]))
        if k in ('all', 'ex'):
            return (k, g[1], sf(g[2]))
        if k == 'atom':
            return (k, g[1], *(st(t) for t in g[2:]))
        if k == 'eq':
            return (k, st(g[1]), st(g[2]))
        return g
    return sf(f)


@lru_cache(maxsize=16384)
def alpha_key(f, bound=()):
    """Alpha-equivalence only; no semantic rewriting or associativity."""
    def tk(t):
        if t[0] == 'v':
            return ('bound', bound[::-1].index(t[1]))
        return (t[0], t[1], *(tk(a) for a in t[2:])) if t[0] == 'f' else t
    k = f[0]
    if k in ('and', 'or', 'imp'):
        return (k, alpha_key(f[1], bound), alpha_key(f[2], bound))
    if k in ('all', 'ex'):
        return (k, alpha_key(f[2], (*bound, f[1])))
    if k == 'atom':
        return (k, f[1], *(tk(t) for t in f[2:]))
    if k == 'eq':
        return (k, tk(f[1]), tk(f[2]))
    return f


def context(fs):
    # Retain deterministic representatives, but ignore order and duplicate assumptions.
    by = {}
    for f in sorted(fs, key=canonical):
        by.setdefault(alpha_key(f), f)
    return tuple(sorted(by.values(), key=canonical))


@dataclass(frozen=True)
class Sequent:
    assumptions: tuple
    goal: tuple

    @cached_property
    def key(self):
        return digest([sorted((alpha_key(f) for f in self.assumptions), key=canonical), alpha_key(self.goal)])

    def data(self):
        return {'assumptions': self.assumptions, 'goal': self.goal}

    def add(self, f, goal=None):
        return Sequent(context((*self.assumptions, f)), self.goal if goal is None else goal)

    def replace_goal(self, f):
        return Sequent(self.assumptions, f)

    @cached_property
    def assumption_keys(self):
        return frozenset(alpha_key(a) for a in self.assumptions)

    def has(self, f):
        return alpha_key(f) in self.assumption_keys

    def valid_size(self):
        return len(self.assumptions) <= MAX_CONTEXT and all(size(f) <= MAX_FORMULA and height(f)<=MAX_DEPTH for f in (*self.assumptions, self.goal))


def read_sequent(raw, internal=False):
    keys(raw, ('assumptions', 'goal'))
    need(isinstance(raw['assumptions'], (list, tuple)) and len(raw['assumptions']) <= MAX_CONTEXT, 'context too large')
    s = Sequent(context(formula(a, internal=internal) for a in raw['assumptions']), formula(raw['goal'], internal=internal))
    need(s.valid_size(), 'formula too large')
    return s


def symbols(fs):
    predicates, functions, constants, exacts = {}, {}, set(), set()
    for f in fs:
        for g in subformulas(f):
            if g[0] == 'atom':
                n, arity = g[1], len(g)-2
                need(n not in predicates or predicates[n] == arity, 'inconsistent predicate arity')
                predicates[n] = arity
            elif g[0] == 'exact':
                exacts.add(g[1])
        for t in terms(f):
            if t[0] == 'c':
                constants.add(t[1])
            elif t[0] == 'f':
                n, arity = t[1], len(t)-2
                need(n not in functions or functions[n] == arity, 'inconsistent function arity')
                functions[n] = arity
    return predicates, functions, constants, exacts


DEFAULT_LIMITS = dict(nodes=1200, edges=8000, expansions=600, term_pool=24,
                      term_depth=2, exact_calls=6, exact_work=120000, model_trials=2000, attempts=24000)


# 4.9.1: only typed assertions, not unrestricted computed outputs, enter
# logical exact leaves. The original LOGOS proof rules remain unchanged.
ADVANCED_ASSERTIONS = frozenset(('linear_recurrence','nullstellensatz',
    'conditional_expectation','euler_identity','hypergeometric','energy',
    'guarded_invariant','sturm_positive','geometric_tail','clique_cover',
    'lyapunov_synthesis','guarded_discovery',
    'elliptic_regularity','parabolic_smoothing','sobolev_embedding',
    'diagonal_compactness','convolution_l2','neumann_inverse',
    'divergence_coercivity','semilinear_elliptic','semilinear_parabolic','meromorphic_identity','projective_empty',
    'projective_smooth_ci','projective_containment', 'spectral_resolvent',
    'navier_stokes_small','navier_stokes_local','navier_stokes_analytic_ball',
    'spectral_interval','projective_scheme_containment','zeta_nonzero_point','resolution_refutation','modular_identity','finite_field_irreducible'))

def check_exact_task(t):
    need(isinstance(t,dict),'invalid exact task')
    if t.get('kind')=='advanced':
        keys(t,('kind','task'))
        need(isinstance(t['task'],dict) and t['task'].get('kind') in ADVANCED_ASSERTIONS,'unsupported advanced logical assertion')
    else:need(t.get('kind') in ('algebra','linear','quadratic'),'unsupported exact leaf')

def check_exact_certificate(task,cert):
    check_exact_task(task)
    if task['kind']=='advanced':
        import domains491
        return cert.get('claim')=='proved' and domains491.verify(task['task'],cert)['valid']
    return cert.get('claim')=='proved' and logos.verify(task,cert)['valid']

def parse_problem(raw):
    keys(raw, ('assumptions', 'goal'), ('logic', 'exact_tasks', 'limits'))
    bounded(raw, 200000, 'problem too large')
    root = read_sequent({'assumptions': raw['assumptions'], 'goal': raw['goal']})
    logic = raw.get('logic', 'classical')
    need(logic in ('classical', 'intuitionistic'), 'unknown logic')
    registry = raw.get('exact_tasks', {})
    need(isinstance(registry, dict) and len(registry) <= MAX_EXACT_TASKS, 'invalid exact registry')
    for k, t in registry.items():
        name(k); check_exact_task(t)
    sig = symbols((*root.assumptions, root.goal))
    need(sig[3] <= registry.keys(), 'unknown exact task')
    caps = raw.get('limits', {})
    keys(caps, (), DEFAULT_LIMITS)
    limits = dict(DEFAULT_LIMITS, **caps)
    for k, hi in dict(nodes=MAX_NODES, edges=MAX_EDGES, expansions=MAX_NODES,
                      term_pool=MAX_TERM_POOL, term_depth=MAX_TERM_DEPTH,
                      exact_calls=MAX_EXACT_TASKS, exact_work=MAX_EXACT_WORK,
                      model_trials=20000, attempts=100000).items():
        integer(limits[k], 0 if k in ('term_depth','exact_calls','model_trials') else 100 if k=='exact_work' else 1, hi, k)
    need(limits['expansions'] <= limits['nodes'], 'expansions exceed node cap')
    return root, logic, registry, limits, sig


def fresh(s):
    used = {t[1] for f in (*s.assumptions, s.goal) for t in terms(f) if t[0] == 'c'}
    return ('c', next('$e'+str(i) for i in range(MAX_CONTEXT*MAX_FORMULA+1) if '$e'+str(i) not in used))


def eligible_term(raw, s, signature, limits):
    t = term(raw, internal=True)
    need(ground(t) and tdepth(t) <= limits['term_depth'], 'unsupported instantiation term')
    scoped = {u[1] for f in (*s.assumptions, s.goal) for u in terms(f) if u[0] == 'c'}
    for u in walk_terms(t):
        if u[0] == 'c':
            need(u[1] == '$w' or u[1] in signature[2] or u[1] in scoped, 'unscoped constant')
        elif u[0] == 'f':
            need(signature[1].get(u[1]) == len(u)-2, 'unknown function')
    return t


def term_pool(s, sig, limits):
    """Deterministic bounded Herbrand candidates; local eigenconstants first."""
    existing = {t for f in (*s.assumptions, s.goal) for t in terms(f) if ground(t) and tdepth(t) <= limits['term_depth']}
    base = sorted(existing, key=lambda t:(tdepth(t),canonical(t)))
    for t in [('c', n) for n in sorted(sig[2])] + [('c','$w')]:
        if t not in base:
            base.append(t)
    pool = base[:limits['term_pool']]
    for depth in range(1, limits['term_depth']+1):
        if len(pool) >= limits['term_pool']:
            break
        old = tuple(pool)
        if not any(tdepth(t)==depth-1 for t in old):break
        for f, arity in sorted(sig[1].items()):
            for args in itertools.product(old, repeat=arity):
                if max(map(tdepth,args)) != depth-1:
                    continue
                t = ('f', f, *args)
                if t not in pool:
                    pool.append(t)
                if len(pool) >= limits['term_pool']:
                    break
            if len(pool) >= limits['term_pool']:
                break
    return pool


def infer(s, rule, arg, logic, registry, limits, signature):
    """Small proof checker: compute exact premises of a single inference.

    This is not a call to search. Every branch, side condition and assumption
    is reconstructed; no trusted Boolean 'proved' can appear in an input.
    """
    g, ctx = s.goal, s.assumptions
    k = g[0]
    if rule == 'identity':
        need(arg is None and s.has(g), 'identity requires assumption'); return ()
    if rule == 'truth':
        need(arg is None and k == 'true', 'truth goal required'); return ()
    if rule == 'false_left':
        need(arg is None and ('false',) in ctx, 'false assumption required'); return ()
    if rule == 'reflexivity':
        need(arg is None and k == 'eq' and g[1] == g[2], 'reflexivity mismatch'); return ()
    if rule == 'exact':
        need(k == 'exact' and g[1] in registry and isinstance(arg,dict) and arg.get('claim') == 'proved', 'exact proof required')
        need(check_exact_certificate(registry[g[1]],arg), 'exact leaf certificate invalid'); return ()
    if rule == 'and_right':
        need(arg is None and k == 'and', 'conjunction goal required')
        return (s.replace_goal(g[1]),s.replace_goal(g[2]))
    if rule == 'or_right':
        need(type(arg) is int and arg in (1,2) and k == 'or', 'disjunction branch required')
        return (s.replace_goal(g[arg]),)
    if rule == 'imp_right':
        need(arg is None and k == 'imp', 'implication goal required')
        return (s.add(g[1],g[2]),)
    if rule == 'all_right':
        need(k == 'all' and arg is None, 'universal goal required')
        return (s.replace_goal(substitute(g[2],g[1],fresh(s))),)
    if rule == 'ex_right':
        need(k == 'ex', 'existential goal required')
        t = eligible_term(arg,s,signature,limits)
        return (s.replace_goal(substitute(g[2],g[1],t)),)
    if rule == 'classical':
        need(arg is None and logic == 'classical' and k != 'false', 'classical reductio unavailable')
        return (s.add(('imp',g,('false',)),('false',)),)
    if rule == 'weaken':
        a = read_sequent(arg,internal=True)
        need(alpha_key(a.goal)==alpha_key(g) and {alpha_key(f) for f in a.assumptions} <= {alpha_key(f) for f in ctx}, 'invalid weakening')
        return (a,)
    if rule == 'eq_rewrite':
        need(isinstance(arg,(list,tuple)) and len(arg)==3, 'rewrite requires equality, direction, destination')
        i,dest,j = arg
        integer(i,0,len(ctx)-1,'equality index'); integer(dest,0,1,'rewrite direction')
        f=ctx[i];need(f[0]=='eq' and ground(f[1]) and ground(f[2]), 'ground equality assumption required')
        a,b=(f[1],f[2]) if dest==0 else (f[2],f[1])
        if j == 'goal':
            return (s.replace_goal(rewrite(g,a,b)),)
        integer(j,0,len(ctx)-1,'rewrite assumption index')
        return (s.add(rewrite(ctx[j],a,b)),)
    if rule == 'congruence':
        need(arg is None and k=='eq' and g[1][0]==g[2][0]=='f' and g[1][1]==g[2][1] and len(g[1])==len(g[2]), 'congruence requires same function')
        return tuple(s.replace_goal(('eq',a,b)) for a,b in zip(g[1][2:],g[2][2:]))
    # Left rules retain assumptions (contraction is implicit); a new fact
    # must be obtained through the corresponding logical elimination rule.
    if rule == 'all_left':
        need(isinstance(arg,(list,tuple)) and len(arg)==2, 'universal instance required')
        i,t=arg;integer(i,0,len(ctx)-1,'assumption index');f=ctx[i]
        need(f[0]=='all','universal assumption required')
        return (s.add(substitute(f[2],f[1],eligible_term(t,s,signature,limits))),)
    if rule=='horn':
        need(isinstance(arg,(list,tuple)) and len(arg)==2 and isinstance(arg[1],(list,tuple)), 'Horn instance required')
        i,values=arg;integer(i,0,len(ctx)-1,'assumption index');f=ctx[i]
        for t in values:
            need(f[0]=='all','too many Horn instantiations')
            f=substitute(f[2],f[1],eligible_term(t,s,signature,limits))
        need(f[0]!='all','missing Horn instantiations')
        premises=[]
        while f[0]=='imp':
            premises.append(s.replace_goal(f[1]));f=f[2]
        need(alpha_key(f)==alpha_key(g),'Horn consequent mismatch')
        return tuple(premises)
    integer(arg,0,len(ctx)-1,'assumption index')
    f=ctx[arg]
    if rule=='and_left':
        need(f[0]=='and','conjunction assumption required');return (s.add(f[1]).add(f[2]),)
    if rule=='or_left':
        need(f[0]=='or','disjunction assumption required');return (s.add(f[1]),s.add(f[2]))
    if rule=='imp_left':
        need(f[0]=='imp','implication assumption required');return (s.replace_goal(f[1]),s.add(f[2]))
    if rule=='ex_left':
        need(f[0]=='ex','existential assumption required')
        # Remove the principal formula to avoid generating unbounded duplicate
        # witnesses. The eigenconstant is fresh for the entire conclusion.
        return (Sequent(context([a for i,a in enumerate(ctx) if i!=arg]+[substitute(f[2],f[1],fresh(s))]),g),)
    raise ValueError('unknown inference rule')


def horn_instances(f,g,pool):
    """Goal-directed matching of a universally quantified implication chain.

    This is a search heuristic only. The proof checker independently performs
    every quantifier elimination and modus ponens. Shadowed prefix binders are
    handled by the general sequent rules rather than this fast matcher.
    """
    binders=[];body=f
    while body[0]=='all':
        if body[1] in binders:return
        binders.append(body[1]);body=body[2]
    if not binders and body[0]!='imp':return
    while body[0]=='imp':body=body[2]
    if body[0] not in ('atom','eq') or g[0]!=body[0] or len(body)!=len(g):return
    if body[0]=='atom' and body[1]!=g[1]:return
    matched={}
    def match(a,b):
        if a[0]=='v' and a[1] in binders:
            if not ground(b):return False
            if a[1] not in matched:matched[a[1]]=b
            return matched[a[1]]==b
        if a[:2]!=b[:2] or len(a)!=len(b):return False
        return all(match(x,y) for x,y in zip(a[2:],b[2:]))
    if not all(match(a,b) for a,b in zip(body[2:] if body[0]=='atom' else body[1:],g[2:] if g[0]=='atom' else g[1:])):return
    # Only admissible terms (including in-scope eigenconstants) appear in pool.
    if any(t not in pool for t in matched.values()):return
    choices=[(matched[v],) if v in matched else pool for v in binders]
    yield from itertools.islice(itertools.product(*choices),64)


@dataclass(frozen=True)
class Edge:
    rule: str
    arg: object
    children: tuple


class Search:
    """Transposition DAG (AND edges, OR alternatives), fair bounded scheduler.

    The explored graph may contain cycles; proof propagation is the *least*
    fixed point starting at genuine leaves. Chosen proof edges always point
    to already closed premises. Cycles therefore cannot manufacture a proof.
    """
    def __init__(self, problem):
        self.problem=json.loads(canonical(problem))
        self.root,self.logic,self.registry,self.limits,self.signature=parse_problem(self.problem)
        self.nodes={};self.depth={};self.edges=defaultdict(list);self.parents=defaultdict(list)
        self.closed={};self.expanded=[];self.expanded_set=set();self.queue=deque();self.heap=[]
        self.serial=0;self.edge_count=0;self.attempts=0;self.exact_cache={};self.exact_calls=0;self.exact_work=0
        self.limited=set();self.reuses=0;self.closed_by_goal=defaultdict(list)
        self.root_id=self.add_node(self.root,0)

    def add_node(self,s,depth):
        key=s.key
        if key in self.nodes:
            self.reuses+=1;return key
        self.nodes[key]=s;self.depth[key]=depth;self.serial+=1
        self.queue.append(key)
        # Prefer smaller, shallower goals, but every fourth selection is FIFO.
        score=3*depth+size(s.goal)+len(s.assumptions)//3
        heapq.heappush(self.heap,(score,self.serial,key))
        return key

    def prove(self,key,edge):
        if key in self.closed:return
        self.closed[key]=edge
        self.closed_by_goal[alpha_key(self.nodes[key].goal)].append(key)
        agenda=deque([key])
        while agenda:
            child=agenda.popleft()
            for parent,idx in self.parents[child]:
                if parent in self.closed:continue
                e=self.edges[parent][idx]
                if all(c in self.closed for c in e.children):
                    self.closed[parent]=e
                    self.closed_by_goal[alpha_key(self.nodes[parent].goal)].append(parent)
                    agenda.append(parent)

    def add_edge(self,key,rule,arg):
        s=self.nodes[key]
        children=infer(s,rule,arg,self.logic,self.registry,self.limits,self.signature)
        if any(not c.valid_size() for c in children):
            self.limited.add('formula/context cap');return False
        ids=tuple(c.key for c in children)
        if key in ids:return False
        # Two routes with the same premises are equivalent for closure; keep
        # the first proof-producing rule, rather than inflate the graph.
        if any(e.children==ids for e in self.edges[key]):return False
        new={i for i in ids if i not in self.nodes}
        if len(self.nodes)+len(new)>self.limits['nodes'] or self.edge_count>=self.limits['edges']:
            self.limited.add('node/edge cap');return False
        for c in children:self.add_node(c,self.depth[key]+1)
        e=Edge(rule,arg,ids);idx=len(self.edges[key]);self.edges[key].append(e);self.edge_count+=1
        for child in set(ids):self.parents[child].append((key,idx))
        if all(c in self.closed for c in ids):self.prove(key,e)
        return True

    def exact(self,ref):
        if ref in self.exact_cache:return self.exact_cache[ref]
        if self.exact_calls>=self.limits['exact_calls'] or self.limits['exact_work']-self.exact_work<100:
            self.limited.add('LOGOS cap');return None
        # A shared total search-work budget, not a new per-leaf budget.
        available=self.limits['exact_work']-self.exact_work
        self.exact_calls+=1
        task=self.registry[ref]
        if task['kind']=='advanced':
            import domains491
            result=domains491.search(task['task'],work=available)
            self.exact_work+=result['work']['work_units']
        else:
            result=logos.search(task,work=available)
            self.exact_work+=result['work']['search_used']
        need(self.exact_work<=self.limits['exact_work'],'exact budget exceeded')
        cert=result.get('certificate') if result.get('status')=='proved' else None
        if cert is not None:need(check_exact_certificate(task,cert),'exact certificate replay failed')
        self.exact_cache[ref]=cert
        return cert

    def candidates(self,s):
        g=s.goal;k=g[0]
        if s.has(g):yield 'identity',None;return
        if k=='true':yield 'truth',None;return
        if ('false',) in s.assumptions:yield 'false_left',None;return
        if k=='eq' and g[1]==g[2]:yield 'reflexivity',None;return
        if k=='exact':
            cert=self.exact(g[1])
            if cert is not None:yield 'exact',cert;return
        # Direct logical introductions have priority.
        if k in ('and','imp','all'):
            yield k+'_right',None;return
        if k=='or':
            for i in sorted((1,2),key=lambda i:(not s.has(g[i]),size(g[i]),i)):yield 'or_right',i
        if k=='eq' and g[1][0]==g[2][0]=='f' and g[1][1]==g[2][1]:yield 'congruence',None
        pool=term_pool(s,self.signature,self.limits) if k=='ex' or any(f[0]=='all' for f in s.assumptions) else []
        if k=='ex':
            for t in sorted(pool,key=lambda t:(not s.has(substitute(g[2],g[1],t)),tdepth(t),canonical(t))):yield 'ex_right',t
        # Reuse an already grounded proof under weaker hypotheses.
        for key in self.closed_by_goal[alpha_key(g)]:
            a=self.nodes[key]
            if a.key!=s.key and {alpha_key(f) for f in a.assumptions} <= {alpha_key(f) for f in s.assumptions}:
                yield 'weaken',a.data();break
        # Forward deduction as invertible left rules, then backward implication
        # application and case splits. All generated alternatives are retained.
        ctx=s.assumptions
        # Safe invertible/forward rules: use focusing to avoid combinatorial
        # permutations of equivalent proof steps.
        for i,f in enumerate(ctx):
            if f[0]=='and' and not(s.has(f[1]) and s.has(f[2])):
                yield 'and_left',i;return
            if f[0]=='imp' and s.has(f[1]) and not s.has(f[2]):
                yield 'imp_left',i;return
        for i,f in enumerate(ctx):
            for values in horn_instances(f,g,pool):yield 'horn',(i,values)
        for i,f in enumerate(ctx):
            if f[0]=='ex':
                yield 'ex_left',i;return
            if f[0]=='or' and not(s.has(f[1]) or s.has(f[2])):
                yield 'or_left',i;return
        for i,f in enumerate(ctx):
            if f[0]=='all':
                inst=[(t,substitute(f[2],f[1],t)) for t in pool]
                for t,q in sorted(inst,key=lambda x:(alpha_key(x[1])!=alpha_key(g),not (x[1][0]=='imp' and alpha_key(x[1][2])==alpha_key(g)),tdepth(x[0]),canonical(x[0]))):
                    if not s.has(q):yield 'all_left',(i,t)
            elif f[0]=='ex':yield 'ex_left',i
        for i,f in enumerate(ctx):
            if f[0]=='imp' and not s.has(f[2]) and not s.has(f[1]):yield 'imp_left',i
            if f[0]=='or' and not(s.has(f[1]) or s.has(f[2])):yield 'or_left',i
        for i,f in enumerate(ctx):
            if f[0]=='eq' and f[1]!=f[2]:
                for direction in (0,1):
                    a,b=(f[1],f[2]) if direction==0 else (f[2],f[1])
                    if rewrite(g,a,b)!=g:yield 'eq_rewrite',(i,direction,'goal')
                    for j,h in enumerate(ctx):
                        if j!=i and not s.has(rewrite(h,a,b)):yield 'eq_rewrite',(i,direction,j)
        if self.logic=='classical' and k!='false' and not s.has(('imp',g,('false',))):yield 'classical',None

    def next_node(self):
        # The FIFO fallback prevents heuristic starvation; a node is expanded
        # at most once. Skip proven nodes and stale heap entries.
        def live(k):return k not in self.expanded_set and k not in self.closed
        if self.expanded and len(self.expanded)%8==4:
            costs,choice=self.route_analysis();leaves=self.open_route(costs,choice)
            if leaves:return min(leaves,key=lambda k:(costs[k],self.depth[k],k))
        if len(self.expanded)%4!=3:
            while self.heap:
                _,_,key=heapq.heappop(self.heap)
                if live(key):return key
        while self.queue:
            key=self.queue.popleft()
            if live(key):return key
        return None

    def advance(self,steps):
        integer(steps,0,self.limits['expansions'],'expansion slice')
        for _ in range(steps):
            if self.root_id in self.closed or len(self.expanded)>=self.limits['expansions'] or self.attempts>=self.limits['attempts']:break
            key=self.next_node()
            if key is None:break
            self.expanded.append(key);self.expanded_set.add(key)
            for rule,arg in self.candidates(self.nodes[key]):
                if self.attempts>=self.limits['attempts']:
                    self.limited.add('inference attempt cap');break
                self.attempts+=1
                self.add_edge(key,rule,arg)
                if key in self.closed:break
        return self

    def certificate(self):
        if self.root_id not in self.closed:return None
        # Postorder topological proof extraction, sharing identical sequents.
        order=[];seen=set();stack=[(self.root_id,False)]
        while stack:
            k,done=stack.pop()
            if k in seen:continue
            if done:
                seen.add(k);order.append(k);continue
            stack.append((k,True));stack.extend((c,False) for c in reversed(self.closed[k].children))
        out=[];indices={}
        for k in order:
            e=self.closed[k];indices[k]=len(out)
            out.append(dict(sequent=self.nodes[k].data(),rule=e.rule,arg=e.arg,premises=[indices[c] for c in e.children]))
        return dict(version=VERSION,problem=digest(self.problem),nodes=out,root=indices[self.root_id])

    def route_analysis(self):
        """Hypergraph shortest optimistic proof route, with explicit AND costs.

        Closed nodes cost zero; unexpanded nodes are possible open leaves.
        Expanded nodes must have an actual route whose entire premise set is
        viable. Dijkstra-style propagation computes the least grounded costs;
        unsupported cycles have infinite cost. Costs count a shared premise
        once per edge, not globally, so they are *routing heuristics* only.
        """
        costs={};choice={};queue=[];serial=0;remaining={};sums={}
        def offer(k,c,e):
            nonlocal serial
            serial+=1;heapq.heappush(queue,(c,serial,k,e))
        for k,s in self.nodes.items():
            if k in self.closed:offer(k,0,None)
            elif k not in self.expanded_set:offer(k,1+size(s.goal),None)
        for k,es in self.edges.items():
            for i,e in enumerate(es):
                remaining[k,i]=len(set(e.children));sums[k,i]=0
                if not e.children:offer(k,0,e)
        while queue:
            c,_,k,e=heapq.heappop(queue)
            if k in costs:continue
            costs[k]=c
            if e is not None:choice[k]=e
            for parent,i in self.parents[k]:
                if parent in costs:continue
                pair=(parent,i);remaining[pair]-=1;sums[pair]+=c
                if remaining[pair]==0:offer(parent,1+sums[pair],self.edges[parent][i])
        return costs,choice

    def open_route(self,costs,choice):
        if self.root_id not in costs:return []
        leaves=[];seen=set();stack=[self.root_id]
        while stack:
            k=stack.pop()
            if k in seen or k in self.closed:continue
            seen.add(k)
            if k in choice:stack.extend(reversed(choice[k].children))
            elif k not in self.expanded_set:leaves.append(k)
        return leaves

    def frontier(self,limit=8):
        costs,choice=self.route_analysis()
        preferred=self.open_route(costs,choice);seen=set(preferred)
        # Other reachable open sequents are useful alternatives, but not part
        # of the selected sufficient route. Never conflate them with proof.
        alternatives=[k for k in self.nodes if k not in seen and k not in self.closed and k not in self.expanded_set]
        alternatives.sort(key=lambda k:(self.depth[k],size(self.nodes[k].goal),k))
        return [dict(sequent=self.nodes[k].data(),expanded=False,alternatives=len(self.edges[k]),
                     route='preferred' if k in seen else 'alternative') for k in (preferred+alternatives)[:limit]]

    def report(self):
        cert=self.certificate()
        pending=sum(k not in self.expanded_set and k not in self.closed for k in self.nodes)
        costs,_=self.route_analysis()
        exhausted=sum(k in self.expanded_set and k not in costs for k in self.nodes)
        dead_edges=sum(any(c not in costs for c in e.children) for es in self.edges.values() for e in es)
        checked=verify(self.problem,cert) if cert else None
        need(checked is None or checked['valid'],'internal proof replay failed: '+str(checked))
        return dict(status='proved' if cert else 'unknown',certificate=cert,
                    verification=checked,
                    statistics=dict(nodes=len(self.nodes),edges=self.edge_count,expanded=len(self.expanded),
                                    closed=len(self.closed),pending=pending,transposition_hits=self.reuses,inference_attempts=self.attempts,
                                    exhausted_nodes=exhausted,exhausted_routes=dead_edges,root_viable_in_graph=self.root_id in costs,
                                    exact_calls=self.exact_calls,exact_search_work=self.exact_work,
                                    limits=self.limits,limited=sorted(self.limited)),
                    reason='checked proof candidate' if cert else 'expansion cap' if len(self.expanded)>=self.limits['expansions'] else 'inference attempt cap' if self.attempts>=self.limits['attempts'] else 'open frontier' if pending else 'bounded search saturated',
                    frontier=[] if cert else self.frontier(),scope=SCOPE)

    def snapshot(self):
        # Deterministic replay journal: no serialized 'closed' flags to trust.
        data=dict(version=VERSION,problem=self.problem,expanded=self.expanded)
        return dict(data=data,sha256=digest(data))


def restore(problem,snapshot):
    bounded(snapshot,MAX_BYTES,'snapshot too large');keys(snapshot,('data','sha256'))
    d=snapshot['data'];keys(d,('version','problem','expanded'))
    need(snapshot['sha256']==digest(d) and d['version']==VERSION,'snapshot integrity/version mismatch')
    need(digest(problem)==digest(d['problem']),'snapshot problem lock mismatch')
    s=Search(problem);need(isinstance(d['expanded'],list) and len(d['expanded'])<=s.limits['expansions'],'snapshot budget exceeded')
    s.advance(len(d['expanded']))
    need(s.expanded==d['expanded'],'snapshot journal replay mismatch')
    return s


def verify(problem,certificate):
    """Replay an independently supplied finite proof DAG in topological order."""
    try:
        root,logic,registry,limits,sig=parse_problem(problem)
        bounded(certificate,MAX_BYTES,'certificate too large')
        keys(certificate,('version','problem','nodes','root'))
        need(certificate['version']==VERSION and certificate['problem']==digest(problem),'certificate binding mismatch')
        nodes=certificate['nodes'];need(isinstance(nodes,list) and 1<=len(nodes)<=limits['nodes'],'invalid certificate nodes')
        need(type(certificate['root']) is int and certificate['root']==len(nodes)-1,'invalid certificate root')
        seqs=[];dependencies=[]
        for i,row in enumerate(nodes):
            keys(row,('sequent','rule','arg','premises'))
            s=read_sequent(row['sequent'],internal=True)
            children=infer(s,row['rule'],row['arg'],logic,registry,limits,sig)
            ids=row['premises'];need(isinstance(ids,list) and len(ids)==len(children) and all(type(j) is int and 0<=j<i for j in ids),'cyclic or invalid proof premise')
            need(all(c.key==seqs[j].key for c,j in zip(children,ids)),'premise mismatch')
            seqs.append(s);dependencies.append(ids)
        need(seqs[-1].key==root.key,'proof root differs from locked sequent')
        reached=set();todo=[len(nodes)-1]
        while todo:
            i=todo.pop()
            if i not in reached:reached.add(i);todo.extend(dependencies[i])
        need(len(reached)==len(nodes),'unreachable certificate steps')
        return dict(valid=True,steps=len(nodes),scope=SCOPE)
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError) as e:
        return dict(valid=False,reason=str(e),scope=SCOPE)


def run(problem,steps=None,snapshot=None):
    s=restore(problem,snapshot) if snapshot is not None else Search(problem)
    remaining=s.limits['expansions']-len(s.expanded)
    s.advance(remaining if steps is None else min(integer(steps,0,MAX_NODES,'steps'),remaining))
    result=s.report();result['snapshot']=s.snapshot()
    return result


def atomic_save(path, data, expected=None):
    """Single-writer CAS with atomic replacement. No silent state reset."""
    p=Path(path);bounded(data,MAX_BYTES,'state too large')
    if p.exists():
        need(expected is not None and json.loads(p.read_text())['sha256']==expected,'stale or missing expected snapshot')
    else:need(expected is None,'expected snapshot missing')
    p.parent.mkdir(parents=True,exist_ok=True)
    # exclusive lock prevents concurrent writers racing the CAS check
    lock=p.with_name(p.name+'.lock')
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    temp=None
    try:
        if p.exists():need(expected is not None and json.loads(p.read_text())['sha256']==expected,'stale snapshot')
        else:need(expected is None,'expected snapshot missing')
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=p.parent,delete=False) as f:
            temp=Path(f.name);f.write(canonical(data));f.flush();os.fsync(f.fileno())
        os.replace(temp,p);temp=None
    finally:
        if temp is not None:temp.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)


def advance_file(problem,path,steps,expected=None):
    p=Path(path)
    if p.exists():
        need(p.stat().st_size<=MAX_BYTES,'state too large')
        old=json.loads(p.read_text());need(expected==old['sha256'],'stale or missing expected snapshot')
    else:
        need(expected is None,'expected snapshot missing');old=None
    result=run(problem,steps,old);atomic_save(p,result['snapshot'],expected)
    return result


def review_evidence(records,parent,proposal_ids):
    """Live-parent receipts; logical validity never upgrades HERMES status."""
    need(isinstance(records,list) and len(records)<=3,'at most three proof search certificates')
    bounded(records,MAX_BYTES,'proof search evidence too large')
    out=[];seen=set()
    for row in records:
        keys(row,('parent','proposal_id','problem','certificate','translation','lift'))
        need(row['parent']==parent,'stale proof search certificate context')
        need(row['proposal_id'] in proposal_ids,'unknown proof search proposal')
        for k in ('translation','lift'):
            need(isinstance(row[k],str) and 0<len(row[k].strip())<=8000,'explicit '+k+' required')
        result=verify(row['problem'],row['certificate']);need(result['valid'],'proof search certificate did not replay: '+str(result.get('reason','')))
        identity=(row['proposal_id'],digest(row['problem']),digest(row['certificate']))
        need(identity not in seen,'duplicate proof search evidence');seen.add(identity)
        out.append(dict(parent=parent,proposal_id=identity[0],statement=identity[1],certificate_hash=identity[2],
                        assumptions=row['problem']['assumptions'],goal=row['problem']['goal'],logic=row['problem'].get('logic','classical'),
                        exact_task_hashes={k:logos.digest(v) for k,v in row['problem'].get('exact_tasks',{}).items()},
                        translation=row['translation'],lift=row['lift'],verification=result,status=SCOPE))
    return out


def review_frontiers(records,parent,proposal_ids):
    need(isinstance(records,list) and len(records)<=2,'at most two proof search frontiers')
    bounded(records,MAX_BYTES,'frontier packet too large')
    out=[]
    for row in records:
        keys(row,('parent','proposal_id','problem','snapshot','translation','lift'))
        need(row['parent']==parent and row['proposal_id'] in proposal_ids,'stale/mismatched frontier')
        need(all(isinstance(row[k],str) and 0<len(row[k].strip())<=8000 for k in ('translation','lift')),'translation/lift required')
        s=restore(row['problem'],row['snapshot']);r=s.report()
        # A proved result must go through the evidence path, not merely be
        # described as a frontier.
        need(r['status']=='unknown','submit completed proof as evidence')
        out.append(dict(parent=parent,proposal_id=row['proposal_id'],statement=digest(row['problem']),snapshot_hash=row['snapshot']['sha256'],
                        frontier=r['frontier'],statistics=r['statistics'],reason=r['reason'],translation=row['translation'],lift=row['lift'],status='open encoded obligations; not proof progress'))
    return out


# Finite model search is a separate adversarial branch. A countermodel is a
# complete interpretation of the encoded language, not a sampled assignment
# to a subset of constraints. Exact arithmetic leaves are intentionally not
# treated as freely assignable propositional symbols.
class ModelLimit(Exception):
    pass


class ModelBudget:
    def __init__(self, cap):
        self.cap=cap;self.used=0
    def tick(self):
        if self.used>=self.cap:raise ModelLimit('finite-model evaluation work cap')
        self.used+=1


def table_index(args,n):
    i=0
    for a in args:i=i*n+a
    return i


def read_model(problem,model):
    root,logic,registry,limits,sig=parse_problem(problem)
    need(not sig[3],'finite models cannot reinterpret LOGOS leaves')
    keys(model,('size','constants','functions','predicates'))
    n=integer(model['size'],1,3,'model domain size')
    constants,functions,predicates=model['constants'],model['functions'],model['predicates']
    need(isinstance(constants,dict) and set(constants)==sig[2],'model constants mismatch')
    need(isinstance(functions,dict) and set(functions)==set(sig[1]),'model functions mismatch')
    need(isinstance(predicates,dict) and set(predicates)==set(sig[0]),'model predicates mismatch')
    for v in constants.values():integer(v,0,n-1,'constant value')
    for k,a in sig[1].items():
        tab=functions[k];need(isinstance(tab,list) and len(tab)==n**a,'function table length mismatch')
        for v in tab:integer(v,0,n-1,'function value')
    for k,a in sig[0].items():
        tab=predicates[k];need(isinstance(tab,list) and len(tab)==n**a and all(type(v) is bool for v in tab),'predicate table mismatch')
    return root,n,constants,functions,predicates


def evaluate_formula(f,n,constants,functions,predicates,budget,env=None):
    env={} if env is None else env
    def evterm(t):
        budget.tick()
        if t[0]=='v':return env[t[1]]
        if t[0]=='c':return constants[t[1]]
        return functions[t[1]][table_index([evterm(a) for a in t[2:]],n)]
    def ev(g):return evaluate_formula(g,n,constants,functions,predicates,budget,env)
    budget.tick();k=f[0]
    if k=='true':return True
    if k=='false':return False
    if k=='atom':return predicates[f[1]][table_index([evterm(t) for t in f[2:]],n)]
    if k=='eq':return evterm(f[1])==evterm(f[2])
    if k=='and':return ev(f[1]) and ev(f[2])
    if k=='or':return ev(f[1]) or ev(f[2])
    if k=='imp':return not ev(f[1]) or ev(f[2])
    if k in ('all','ex'):
        values=(evaluate_formula(f[2],n,constants,functions,predicates,budget,dict(env,**{f[1]:i})) for i in range(n))
        return all(values) if k=='all' else any(values)
    raise ValueError('unsupported interpretation')


def is_countermodel(root,n,constants,functions,predicates,budget):
    def value(f):return evaluate_formula(f,n,constants,functions,predicates,budget)
    return all(value(f) for f in root.assumptions) and not value(root.goal)


def verify_model(problem,certificate):
    try:
        bounded(certificate,MAX_BYTES,'model certificate too large')
        keys(certificate,('version','problem','model'))
        need(certificate['version']==VERSION and certificate['problem']==digest(problem),'countermodel binding mismatch')
        root,n,c,f,p=read_model(problem,certificate['model'])
        b=ModelBudget(1_000_000)
        need(is_countermodel(root,n,c,f,p,b),'not a countermodel')
        return dict(valid=True,work=b.used,scope='Countermodel of encoded sequent only; original interpretation must be reviewed.')
    except (ValueError,KeyError,TypeError,IndexError,ModelLimit,RecursionError) as e:
        return dict(valid=False,reason=str(e))


def search_model(problem,max_domain=3,work=500000):
    """Enumerate bounded finite interpretations with exact quantifier semantics.

    Interleave domain sizes instead of exhausting the smallest size first.
    A classical countermodel also refutes intuitionistic validity, but lack
    of one never establishes either classical or intuitionistic validity.
    """
    root,logic,registry,limits,sig=parse_problem(problem)
    integer(max_domain,1,3,'model domain bound');integer(work,1,1_000_000,'model work')
    if sig[3]:return dict(status='unknown',certificate=None,reason='LOGOS leaves require their fixed arithmetic semantics',trials=0,work=0)
    def models(n):
        # Table cells, rather than functions-as-tuples, are the Cartesian
        # factors; avoid materializing exponentially large table families.
        layout=[('constant',k,1,n) for k in sorted(sig[2])]
        layout += [('function',k,n**a,n) for k,a in sorted(sig[1].items())]
        layout += [('predicate',k,n**a,2) for k,a in sorted(sig[0].items())]
        if sum(x[2] for x in layout)>512:return
        ranges=[range(base) for _,_,count,base in layout for _ in range(count)]
        for values in itertools.product(*ranges):
            c,f,p={},{},{};pos=0
            for kind,k,count,_ in layout:
                v=values[pos:pos+count];pos+=count
                if kind=='constant':c[k]=v[0]
                elif kind=='function':f[k]=list(v)
                else:p[k]=list(map(bool,v))
            yield dict(size=n,constants=c,functions=f,predicates=p)
    active=deque((n,iter(models(n))) for n in range(1,max_domain+1))
    trials=0;b=ModelBudget(work);counts={str(n):0 for n in range(1,max_domain+1)}
    try:
        while active and trials<limits['model_trials']:
            n,it=active.popleft()
            try:m=next(it)
            except StopIteration:continue
            active.append((n,it));trials+=1;counts[str(n)]+=1
            if is_countermodel(root,n,m['constants'],m['functions'],m['predicates'],b):
                cert=dict(version=VERSION,problem=digest(problem),model=m)
                checked=verify_model(problem,cert);need(checked['valid'],'countermodel replay failed')
                return dict(status='refuted',certificate=cert,verification=checked,trials=trials,by_domain=counts,work=b.used)
        reason='model trial cap' if active else 'bounded interpretation space exhausted or size cap'
    except ModelLimit as e:reason=str(e)
    return dict(status='unknown',certificate=None,reason=reason,trials=trials,by_domain=counts,work=b.used)


def review_models(records,parent,proposal_ids):
    need(isinstance(records,list) and len(records)<=3,'at most three countermodels')
    bounded(records,MAX_BYTES,'countermodel packet too large')
    out=[]
    for row in records:
        keys(row,('parent','proposal_id','problem','certificate','translation','lift'))
        need(row['parent']==parent and row['proposal_id'] in proposal_ids,'stale/mismatched countermodel')
        need(all(isinstance(row[k],str) and 0<len(row[k].strip())<=8000 for k in ('translation','lift')),'translation/lift required')
        checked=verify_model(row['problem'],row['certificate']);need(checked['valid'],'countermodel did not replay')
        out.append(dict(parent=parent,proposal_id=row['proposal_id'],statement=digest(row['problem']),certificate_hash=digest(row['certificate']),
                        assumptions=row['problem']['assumptions'],goal=row['problem']['goal'],model=row['certificate']['model'],
                        translation=row['translation'],lift=row['lift'],verification=checked,status='encoded refutation only; not a refutation of the research conjecture without a reviewed lift'))
    return out


def active_search(case,original,parent,problem,steps=50,snapshot=None):
    """AION-bound search slice, without granting or consuming a checkpoint."""
    import aion
    def check():
        d=aion.control(case,original,'Arithmos Persistence Status')['data']
        need(d['packet']['sha256']==parent,'stale AION frontier')
        need(d['status']=='active' and d['packet']['state']['phase'] in ('THEORY','REVIEW'),'case not active for exploration')
        remaining=min(d['limit'],d.get('checkpoint_limit',d['limit']))-d['actions']
        need(remaining>1,'reserve the last checkpoint for audit')
        need(d['packet']['state']['total']>sum(d['packet']['state']['spent'].values()),'HERMES action cap')
        return remaining
    remaining=check()
    if snapshot is not None:
        keys(snapshot,('data','sha256'));d=snapshot['data']
        keys(d,('parent','search'));need(snapshot['sha256']==digest(d) and d['parent']==parent,'stale active search snapshot')
        snapshot=d['search']
    result=run(problem,integer(steps,0,100,'active slice (max 100 expansions)'),snapshot)
    check() # discard result if paused, expired or changed while computing
    d=dict(parent=parent,search=result['snapshot'])
    result['active_snapshot']=dict(data=d,sha256=digest(d));result['parent']=parent;result['remaining_checkpoints']=remaining
    return result

def main():
    parser=argparse.ArgumentParser();parser.add_argument('operation',choices=['search','verify','advance_file','model','verify_model','active']);parser.add_argument('input');a=parser.parse_args()
    p=Path(a.input);need(p.stat().st_size<=MAX_BYTES,'input too large');data=json.loads(p.read_text())
    result={'search':run,'verify':verify,'advance_file':advance_file,'model':search_model,'verify_model':verify_model,'active':active_search}[a.operation](**data)
    print(canonical(result))


if __name__=='__main__':main()
