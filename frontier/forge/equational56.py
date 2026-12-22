"""Conditional sorted equational proof discovery in caller-supplied signatures.

Search proposes; replay verifies explicit universal instantiation, equality in a
context and transitivity from the original statement. No executable callbacks,
interpretation of operator names, learned equations, or closed-world negation.
"""
from collections import defaultdict
from .ir import digest

KIND = 'equational_shortcut'
TAG = 'sorted_equational_path.v1'
SCOPE = 'All interpretations of the declared sorts and operations satisfying the supplied universal equations.'
MAX_NODES = 96
MAX_DEPTH = 18
MAX_STEPS = 48
MAX_STATES = 2048


class Bound(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise ValueError(why)


class _Meter:
    def __init__(self, n):
        require(type(n) is int and 0 <= n <= 2_000_000, 'invalid work limit')
        self.limit, self.used = n, 0

    def tick(self):
        if self.used == self.limit:
            raise Bound('work limit')
        self.used += 1


def _name(s):
    return type(s) is str and 0 < len(s) <= 80


def _encode(t):
    return t if type(t) is str else [t[0], *(_encode(c) for c in t[1:])]


def _parse_term(t, sig, variables, want=None):
    n = 0

    def go(x, need, d):
        nonlocal n
        n += 1
        require(d <= MAX_DEPTH and n <= MAX_NODES, 'term size or depth limit')
        if type(x) is str:
            require(x in variables, 'undeclared term variable')
            sort, tree = variables[x], x
        else:
            require(type(x) is list and len(x) and _name(x[0]) and x[0] in sig,
                    'undeclared operation')
            inputs, sort = sig[x[0]]
            require(len(x) == len(inputs)+1, 'wrong operation arity')
            tree = (x[0], *(go(c, s, d+1)[0] for c, s in zip(x[1:], inputs)))
        require(need is None or need == sort, 'sort mismatch')
        return tree, sort

    return go(t, want, 0)


def _vars(t):
    if type(t) is str:
        return {t}
    return set().union(*(_vars(c) for c in t[1:]))


def _variables(x, sorts):
    require(type(x) is dict and len(x) <= 32 and
            all(_name(v) and _name(s) and s in sorts for v, s in x.items()),
            'invalid variable declaration')


def _parse(p):
    require(type(p) is dict and set(p) == {'kind','sorts','signature','variables','laws','left','right'}
            and p['kind'] == KIND, 'expected closed equational_shortcut contract')
    names = p['sorts']
    require(type(names) is list and 1 <= len(names) <= 16 and all(map(_name, names))
            and len(set(names)) == len(names), 'invalid sort declaration')
    sorts = set(names)
    declarations = p['signature']
    require(type(declarations) is dict and len(declarations) <= 48, 'invalid signature')
    sig = {}
    for op, ty in declarations.items():
        require(_name(op) and type(ty) is dict and set(ty) == {'inputs','output'}
                and type(ty['inputs']) is list and len(ty['inputs']) <= 6
                and all(_name(s) and s in sorts for s in [ty['output'], *ty['inputs']]),
                'invalid operation declaration')
        sig[op] = (tuple(ty['inputs']), ty['output'])
    variables = p['variables']
    _variables(variables, sorts)
    left, sort = _parse_term(p['left'], sig, variables)
    right, _ = _parse_term(p['right'], sig, variables, sort)
    require(type(p['laws']) is list and len(p['laws']) <= 40, 'invalid laws')
    laws = {}
    for law in p['laws']:
        require(type(law) is dict and set(law) == {'name','variables','left','right'} and
                _name(law['name']) and law['name'] not in laws, 'invalid or duplicate law name')
        local = law['variables']
        _variables(local, sorts)
        a, s = _parse_term(law['left'], sig, local)
        b, _ = _parse_term(law['right'], sig, local, s)
        require(_vars(a) | _vars(b) == set(local), 'law declares unused variables')
        laws[law['name']] = (local, a, b, s)
    return sig, variables, laws, left, right


def _instantiate(pattern, bindings):
    return bindings[pattern] if type(pattern) is str else (pattern[0], *(
        _instantiate(c, bindings) for c in pattern[1:]))


def _match(pattern, tree, bindings):
    if type(pattern) is str:
        if pattern in bindings:
            return bindings[pattern] == tree
        bindings[pattern] = tree
        return True
    return type(tree) is tuple and tree[0] == pattern[0] and all(
        _match(a, b, bindings) for a, b in zip(pattern[1:], tree[1:]))


def _bounded(t):
    stack, n = [(t, 0)], 0
    while stack:
        node, d = stack.pop()
        n += 1
        if n > MAX_NODES or d > MAX_DEPTH:
            return False
        if type(node) is tuple:
            stack.extend((c, d+1) for c in node[1:])
    return True


def _replace(t, path, sub):
    if not path:
        return sub
    i = path[0]+1
    return (*t[:i], _replace(t[i], path[1:], sub), *t[i+1:])


def verify(problem, certificate, *, budget=2_000_000):
    """Search-independent checker. In particular inverse steps cannot invent a witness."""
    m = None
    try:
        m = _Meter(budget)
        sig, vs, laws, cur, end = _parse(problem)
        m.tick()
        c = certificate
        require(type(c) is dict and set(c) == {'kind','contract','steps'} and c['kind'] == TAG
                and c['contract'] == digest(problem) and type(c['steps']) is list
                and len(c['steps']) <= MAX_STEPS, 'contract binding or certificate schema mismatch')
        for st in c['steps']:
            m.tick()
            require(type(st) is dict and set(st) == {'law','direction','path','substitution'} and
                    _name(st['law']) and st['law'] in laws and st['direction'] in ('lr','rl'),
                    'invalid proof step')
            local, a, b, _ = laws[st['law']]
            path, subst = st['path'], st['substitution']
            require(type(path) is list and len(path) <= MAX_DEPTH and type(subst) is dict and
                    set(subst) == set(local), 'invalid context path or incomplete substitution')
            env = {v: _parse_term(t, sig, vs, local[v])[0] for v,t in subst.items()}
            if st['direction'] == 'rl':
                a, b = b, a
            # Traverse the explicit original context; all siblings are preserved.
            focus, frames = cur, []
            for i in path:
                require(type(focus) is tuple and type(i) is int and
                        0 <= i < len(focus)-1, 'invalid position')
                frames.append((focus, i+1))
                focus = focus[i+1]
            require(focus == _instantiate(a, env), 'left instance does not match at position')
            rebuilt = _instantiate(b, env)
            for parent, index in reversed(frames):
                rebuilt = parent[:index] + (rebuilt,) + parent[index+1:]
            require(_bounded(rebuilt), 'intermediate exceeds term bounds')
            cur = rebuilt
        require(cur == end, 'terminal expression differs from the requested target')
        return {'accepted': True, 'polarity':'proof', 'scope':SCOPE, 'work':m.used}
    except (ValueError, TypeError, KeyError, IndexError, RecursionError) as exc:
        return {'accepted':False, 'reason':str(exc), 'work':m.used if m else 0}


def _occurrences(t):
    stack = [((), t)]
    while stack:
        addr, u = stack.pop()
        yield addr, u
        if type(u) is tuple:
            for i in range(len(u)-2, -1, -1):
                stack.append((addr+(i,), u[i+1]))


def _invert(st):
    return dict(st, direction='rl' if st['direction'] == 'lr' else 'lr')


def discover(problem, *, budget=10000):
    """Two indexed breadth-first fronts; true path length, not a global optimum.

    Work counts visited term positions, attempted pattern matches and independent
    replay units (statement + steps). These are logical units, not host tokens.
    """
    m = None
    try:
        m = _Meter(budget)
        sig, vs, laws, left, right = _parse(problem)
        idx = defaultdict(list)
        for key,(local,a,b,s) in laws.items():
            for d,u,v in [('lr',a,b),('rl',b,a)]:
                # Variables absent from the matched side are never guessed.
                if u != v and _vars(v) <= _vars(u):
                    idx[s, None if type(u) is str else u[0]].append((key,d,u,v))
        front = [[left], [right]]
        parents = [{left:None}, {right:None}]
        previous = 1

        def emit(join):
            paths = []
            for side in (0,1):
                node, steps = join, []
                while parents[side][node] is not None:
                    node, step = parents[side][node]
                    steps.append(step)
                paths.append(steps)
            steps = paths[0][::-1] + [_invert(step) for step in paths[1]]
            if len(steps) > MAX_STEPS:
                raise Bound('certificate length bound')
            c = {'kind':TAG,'contract':digest(problem),'steps':steps}
            replay = verify(problem, c, budget=m.limit - m.used)
            sw = m.used
            m.used += replay['work']
            if not replay['accepted']:
                raise Bound(replay['reason'])
            return {'status':'verified','polarity':'proof','scope':SCOPE,'certificate':c,
                    'insight':{'decisive_step':'Connect the two typed expressions through this common intermediate.',
                               'intermediate':_encode(join),'law_sequence':[s['law'] for s in steps],
                               'checked_steps':len(steps),'assumptions_used':sorted({s['law'] for s in steps}),
                               'optimality':'not asserted'},
                    'work':m.used,'search_work':sw,'replay_work':replay['work']}
        if left == right:
            return emit(left)
        while any(front):
            if front[0] and front[1]:
                if len(front[0]) == len(front[1]):
                    side = 1 - previous
                else:
                    side = int(len(front[0]) > len(front[1]))
            else:
                side = int(not front[0])
            previous = side
            upcoming = []
            for cur in front[side]:
                for addr,sub in _occurrences(cur):
                    m.tick()
                    op = sub[0] if type(sub) is tuple else None
                    s = sig[op][1] if op is not None else vs[sub]
                    slots = [idx.get((s,None),())]
                    if op is not None:
                        slots.insert(0,idx.get((s,op),()))
                    for rules in slots:
                        for key,d,u,v in rules:
                            m.tick()
                            env = {}
                            if not _match(u,sub,env):
                                continue
                            nxt = _replace(cur,addr,_instantiate(v,env))
                            if not _bounded(nxt) or nxt in parents[side]:
                                continue
                            if len(parents[0]) + len(parents[1]) >= MAX_STATES:
                                raise Bound('distinct state bound')
                            st = {'law':key,'direction':d,'path':list(addr),
                                  'substitution':{var:_encode(t) for var,t in env.items()}}
                            upcoming.append(nxt)
                            parents[side][nxt] = (cur,st)
                            if nxt in parents[1-side]:
                                return emit(nxt)
            front[side] = upcoming
        raise Bound('no joining derivation within the supported bounded search')
    except (ValueError,TypeError,KeyError,IndexError,RecursionError) as exc:
        return {'status':'open','reason':str(exc),'work':m.used if m else 0,
                'certificate':None,'scope':SCOPE}
