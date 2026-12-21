"""Invent vocabulary-constrained rewrites and reusable existential concepts.

Positive certificates have unrestricted set semantics (not just sampled
databases). Inputs are finite, positive, function-free conjunctive queries.
The search and the independent witness replay have different implementations.
"""
from collections import defaultdict
from itertools import combinations, permutations
import re
from .ir import digest

KIND = 'relational_view_invention'
TAG = 'conjunctive_reformulation.1'
AUX = '_invented'
NAME = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,39}\Z')


def need(cond, why):
    if not cond:
        raise ValueError(why)


def ident(x):
    return type(x) is str and NAME.fullmatch(x) is not None


class Limit(Exception):
    pass


class Meter:
    def __init__(self, bound):
        need(type(bound) is int and 0 <= bound <= 1000000, 'budget must be 0..1000000')
        self.cap, self.n = bound, 0

    def pay(self):
        if self.n >= self.cap:
            raise Limit
        self.n += 1


def query(q, sig, *, maxbody=24):
    need(type(q) is dict and set(q) == {'head','body'}, 'query must contain only head and body')
    head, body = q['head'], q['body']
    need(type(head) is list and len(head) <= 8 and all(ident(x) for x in head)
         and len(set(head)) == len(head), 'distinct head variables required')
    need(type(body) is list and 1 <= len(body) <= maxbody, 'body outside finite syntax bounds')
    for a in body:
        need(type(a) is list and 2 <= len(a) <= 9 and type(a[0]) is str
             and a[0] in sig and len(a)-1 == sig[a[0]] and all(ident(x) for x in a[1:]),
             'invalid atom or arity')
    need(set(head) <= {x for a in body for x in a[1:]}, 'unbound head')
    return tuple(head), tuple(tuple(a) for a in body)


def parse(p):
    need(type(p) is dict and {'kind','signature','target','views'} <= set(p)
         <= {'kind','signature','target','views','max_atoms'} and p['kind']==KIND, 'wrong contract')
    sig, views, cap = p['signature'], p['views'], p.get('max_atoms',8)
    need(type(sig) is dict and 1 <= len(sig) <= 24 and all(ident(k) and type(v) is int
         and 1 <= v <= 4 for k,v in sig.items()), 'bad relation signature')
    need(type(views) is dict and len(views) <= 16 and not set(views).intersection(sig)
         and all(ident(k) for k in views), 'bad view vocabulary')
    need(type(cap) is int and 1 <= cap <= 24,'max_atoms must be 1..24')
    vt = {k:query(v,sig,maxbody=12) for k,v in sorted(views.items())}
    need(all(h for h,_ in vt.values()), 'zero-arity views unsupported')
    return sig, query(p['target'],sig), vt, cap


def doc(q):
    return {'head':list(q[0]), 'body':[list(a) for a in q[1]]}


def vars_(atoms):
    return {x for a in atoms for x in a[1:]}


def expand(plan, views):
    """Capture-avoiding inlining, including distinct copies of one view."""
    hh, atoms = plan
    out = []
    for i, a in enumerate(atoms):
        if a[0] not in views:
            out.append(a)
            continue
        head, body = views[a[0]]
        env = dict(zip(head,a[1:]))
        for b in body:
            out.append((b[0],*(env.get(x, f'#{i}:{x}') for x in b[1:])))
    return hh, tuple(out)


def witnesses(source, target, fixed, m):
    """Homomorphisms from source atoms into target facts; indexed join."""
    by_symbol, by_pos = defaultdict(list), defaultdict(list)
    for b in sorted(set(target)):
        by_symbol[b[0]].append(b)
        for j,y in enumerate(b[1:]):
            by_pos[b[0],j,y].append(b)
    todo = tuple(sorted(set(source)))

    def options(a,env):
        pools = [by_symbol[a[0]]]
        for j,x in enumerate(a[1:]):
            if x in env:
                pools.append(by_pos[a[0],j,env[x]])
        return min(pools,key=len)

    def visit(rest, env):
        if not rest:
            yield env
            return
        # Dynamic join order uses the bindings already made at this node.
        _,idx,pool = min((len(pool),i,pool) for i,a in enumerate(rest)
                         for pool in (options(a,env),))
        a = rest[idx]
        nxt = rest[:idx]+rest[idx+1:]
        for b in pool:
            m.pay()
            new = env.copy()
            for x,y in zip(a[1:],b[1:]):
                if x in new and new[x] != y:
                    break
                new[x] = y
            else:
                yield from visit(nxt,new)
    yield from visit(todo,fixed)


def check_map(left,right,assignment):
    # Verify the supplied witness without running any search.
    lh, atoms = left
    rh, facts = right
    if type(assignment) is not dict or set(assignment) != vars_(atoms):
        return False
    if any(type(x) is not str for x in assignment.values()):
        return False
    if tuple(assignment[x] for x in lh) != rh:
        return False
    facts = set(facts)
    return all((a[0],*(assignment[x] for x in a[1:])) in facts for a in atoms)


def verify(problem, certificate):
    try:
        sig,t,vs,cap = parse(problem)
        c = certificate
        need(type(c) is dict and set(c)=={'kind','source','plan','concept','forward','reverse'}
             and c['kind']==TAG and c['source']==digest(problem), 'wrong receipt')
        plan_sig = {k:len(v[0]) for k,v in vs.items()}
        if vs:
            need(c['concept'] is None, 'unexpected definition')
        else:
            concept = query(c['concept'],sig,maxbody=3)
            need(1 <= len(concept[0]) <= 8 and 2 <= len(set(concept[1])) <= 3
                 and len(concept[1])==len(set(concept[1])), 'trivial auxiliary definition')
            vs = {AUX:concept}
            plan_sig.update(sig)
            plan_sig[AUX] = len(concept[0])
        q = query(c['plan'],plan_sig,maxbody=cap)
        need(q[0] == t[0], 'wrong distinguished variables')
        if c['concept'] is not None:
            need(len({a for a in q[1] if a[0]==AUX})>=2 and len(q[1])<len(t[1]),
                 'no useful repeated use')
        e = expand(q,vs)
        return check_map(t,e,c['forward']) and check_map(e,t,c['reverse'])
    except (ValueError,KeyError,TypeError,IndexError,RecursionError):
        return False


def certification(problem,t,plan,vs,concept,m):
    e = expand(plan,vs)
    fixed = dict(zip(t[0],t[0]))
    f = next(witnesses(t[1],e[1],fixed,m),None)
    if f is None:
        return
    r = next(witnesses(e[1],t[1],fixed,m),None)
    if r is None:
        return
    c = {'kind':TAG,'source':digest(problem),'plan':doc(plan),
         'concept':None if concept is None else doc(concept),'forward':f,'reverse':r}
    if not verify(problem,c):
        raise AssertionError('internal invalid homomorphism certificate')
    return c


def view_plans(t,vs,cap,m,stats):
    calls, coverage = set(), {}
    for sym,(hh,bb) in vs.items():
        for w in witnesses(bb,t[1],{},m):
            call = sym,*(w[x] for x in hh)
            calls.add(call)
            # Only the first representative embedding is used in this proposal
            # heuristic. Replay never assumes it is the unique embedding.
            if call not in coverage:
                coverage[call] = {(a[0],*(w[x] for x in a[1:])) for a in bb}
    stats['canonical_calls'] = len(calls)
    items = sorted(calls)
    required = set(t[0])
    preds = {a[0] for a in t[1]}
    footprints = {k:{a[0] for a in b} for k,(_,b) in vs.items()}
    # Seed with a bounded cover of original facts before breadth enumeration.
    # Missing a cover (or projecting away an essential join) proves nothing.
    known = set()
    by_fact = defaultdict(list)
    for call in items:
        for fact in coverage[call]:
            by_fact[fact].append(call)
    rest, picked = set(t[1]), []
    while rest and len(picked)<cap:
        m.pay()
        fact = min(rest,key=lambda a:(len(by_fact[a]),a))
        if not by_fact[fact]:
            break
        options = by_fact[fact]
        # Charge inspected candidates; do not hide broad scans in one node.
        for _ in options:
            m.pay()
        add = min(options,key=lambda x:(-len(coverage[x]&rest),x))
        picked.append(add)
        rest -= coverage[add]
    if not rest and required <= vars_(picked):
        trial = tuple(sorted(picked))
        known.add(trial)
        yield (t[0],trial),vs,None
    for size in range(1,min(cap,len(items))+1):
        for sub in combinations(items,size):
            m.pay()
            if sub in known:
                continue
            if not required <= vars_(sub) or not preds <= set.union(*(footprints[a[0]] for a in sub)):
                stats['prefiltered'] += 1
                continue
            yield (t[0],sub),vs,None


def concept_plans(t,cap,m,stats):
    """Anti-unify recurring connected two/three-atom motifs with their interfaces.

    Canonical variable names depend only on the ordered pattern. Boundary
    arguments are precisely variables distinguished or used outside the copy.
    """
    hh, bb = t
    for size in (3,2):
        if 2*size > len(bb):
            continue
        groups = defaultdict(list)
        for ix in combinations(range(len(bb)),size):
            m.pay()
            scope = set(ix)
            atoms = tuple(bb[i] for i in ix)
            if len(set(atoms)) != size:
                continue
            boundary = vars_(atoms) & (set(hh) | vars_(b for i,b in enumerate(bb) if i not in scope))
            if not 1 <= len(boundary) <= 8:
                continue
            vsets = [set(a[1:]) for a in atoms]
            if not all(any(v & u for j,u in enumerate(vsets) if j!=i) for i,v in enumerate(vsets)):
                continue
            best = None
            for pp in permutations(atoms):
                m.pay()
                used, renamed = {}, []
                for a in pp:
                    renamed.append((a[0],*(used.setdefault(x,'v'+str(len(used))) for x in a[1:])))
                args = tuple(sorted(boundary,key=used.__getitem__))
                key = (tuple(renamed),tuple(used[x] for x in args))
                if best is None or (key,args)<best:
                    best=(key,args)
            if best:
                groups[best[0]].append((scope,best[1]))
        stats['candidate_concepts'] += len(groups)
        for (body,head),occ in sorted(groups.items(),key=lambda row:(-len(row[1]),row[0])):
            if len(occ)<2:
                continue
            taken, uses = set(), []
            # Greedy disjoint packing is only a proposal heuristic.
            for scope,args in occ:
                m.pay()
                if not scope & taken:
                    taken.update(scope)
                    uses.append((AUX,*args))
            if len(set(uses))<2:
                continue
            result = tuple(uses)+tuple(a for i,a in enumerate(bb) if i not in taken)
            if len(result)<=cap and len(result)<len(bb):
                concept = head,body
                yield (hh,result),{AUX:concept},concept


def discover(problem, *, budget=10000):
    m = Meter(budget)
    _,t,vs,cap = parse(problem)
    stats={'canonical_calls':0,'candidate_concepts':0,'prefiltered':0,'proposals_replayed':0}
    proposals = view_plans(t,vs,cap,m,stats) if vs else concept_plans(t,cap,m,stats)
    why = 'bounded vocabulary/atom search found no certified proposal'
    try:
        for plan,defs,concept in proposals:
            stats['proposals_replayed']+=1
            c = certification(problem,t,plan,defs,concept,m)
            if c is not None:
                return {'status':'verified','certificate':c,'work':m.n,'stats':stats,
                        'scope':'equivalence over all relational structures under set semantics',
                        'method':'view_rewriting' if vs else 'repeated_concept_invention'}
    except Limit:
        why = 'work budget exhausted'
    return {'status':'open','certificate':None,'work':m.n,'stats':stats,'reason':why}
