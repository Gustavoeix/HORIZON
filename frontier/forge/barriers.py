"""Competing proofs of global reachability or of an unreachable unit.

The same transitions drive an under-approximation (composable runs) and an
over-approximation (saturated boxes). A spurious path selects the next split.
"""
from collections import deque
from fractions import Fraction
from itertools import product
from math import lcm, prod
from .logic import need
from .reachability import _parse, _unit, SCOPE


def _conservation(s, d, rules):
    # The annihilator of the subgroup of possible displacements detects
    # congruences of arbitrary order, including coupled coordinates.
    from sympy import Matrix
    from sympy.matrices.normalforms import hermite_normal_form
    for _ in rules:
        yield
    steps = Matrix([delta for _,delta in rules])
    normals = steps.nullspace()
    if normals:
        row = normals[0]
        scale = lcm(*(int(x.q) for x in row))
        w = [int(scale*x) for x in row]
        return dict(rule='charge',weights=w,modulus=1+max(map(abs,w)))
    for row in hermite_normal_form(steps.T).inv().tolist():
        yield
        q = lcm(*(int(x.q) for x in row))
        if q > 1:
            return dict(rule='charge',weights=[int(x*q)%q for x in row],modulus=q)
    s.barrier('the displacements alone impose no congruence')


def _image(state, caps, guard, delta):
    for x,t,g,v in zip(state,caps,guard,delta):
        if x == t:
            yield range(min(t,max(t,g)+v),t+1)
        elif x >= g:
            y = min(t,x+v)
            yield range(y,y+1)
        else:
            yield range(0)


def _path(parents, x):
    seq = []
    while parents[x] is not None:
        z, label = parents[x]
        seq.append((label,x))
        x = z
    return seq[::-1]


def _cells(domain):
    # itertools.product materializes its factors, even with a tiny grant.
    if not domain:
        yield ()
        return
    for x in domain[0]:
        for tail in _cells(domain[1:]):
            yield (x,)+tail


def _abstract(s, d, rules, axis):
    initial, zero = _unit(d,axis), (0,)*d
    caps = [1]*d
    while True:
        parents = {initial:None}
        queue = deque([initial])
        while queue and zero not in parents:
            x = queue.popleft()
            for i,(g,v) in enumerate(rules):
                yield
                domain = list(_image(x,caps,g,v))
                if not all(domain):
                    continue
                for y in _cells(domain):
                    yield
                    if y not in parents:
                        parents[y] = (x,i)
                        queue.append(y)
                    if y == zero:
                        break
                if zero in parents:
                    break
        if zero not in parents:
            return dict(rule='separator',axis=axis,caps=caps,states=list(map(list,parents)))
        concrete = initial
        for i,target in _path(parents,zero):
            yield
            g,v = rules[i]
            after = tuple(x+y for x,y in zip(concrete,v))
            wrong = [j for j in range(d) if concrete[j] < g[j] or min(caps[j],after[j]) != target[j]]
            if wrong:
                # Distinguish this exact predecessor from its saturated tail.
                j = min(wrong,key=lambda j:caps[j])
                caps[j] = max(caps[j]+1, min(2*caps[j], concrete[j]+1))
                s.blocked['spurious_path'] += 1
                s.hints.setdefault('thresholds',set()).add((j,caps[j]))
                break
            concrete = after
        else:
            # A genuine path is a lemma for the positive search, not a
            # counterexample to some other initial state.
            s.hints.setdefault('units',{})[axis] = [[i,1] for i,_ in _path(parents,zero)]
            return


def _refine(s,d,rules):
    pending = deque(_abstract(s,d,rules,i) for i in range(d))
    while pending:
        task = pending.popleft()
        yield
        try:
            next(task)
            pending.append(task)
        except StopIteration as stop:
            if stop.value:
                return stop.value
    s.barrier('all unit paths concretized')
    return dict(rule='runs',macros=[dict(axis=i,word=s.hints['units'][i]) for i in range(d)])


def _lengths(x,g,v,guards,thresholds):
    maximum = min(((a-b)//(-y)+1 for a,b,y in zip(x,g,v) if y < 0),default=None)
    lengths = {1}
    if maximum:
        lengths.add(maximum)
    for goal in guards:
        n = max(((b-a+y-1)//y for a,b,y in zip(x,goal,v) if y > 0),default=0)
        if n > 1 and (not maximum or n <= maximum):
            lengths.add(n)
    for j,t in thresholds:
        if v[j] > 0:
            n = (t-x[j]+v[j]-1)//v[j]
            if n > 1 and (not maximum or n <= maximum):
                lengths.add(n)
    return sorted(lengths,reverse=True)


def _paths(s,d,rules):
    earlier = set()
    macros = []
    guards = [g for g,_ in rules]
    while len(earlier) < d:
        roots = [_unit(d,i) for i in range(d) if i not in earlier]
        parents = {x:None for x in roots}
        queue = deque((x.index(1),x) for x in roots)
        found = None
        while queue and found is None:
            yield
            i,x = queue.popleft()
            ready = sorted(s.hints.get('units',{}).keys() - earlier)
            if ready:
                i = ready[0]
                found = s.hints['units'][i]
                break
            for j,(g,v) in enumerate(rules):
                yield
                if any(a < b for a,b in zip(x,g)):
                    continue
                for n in _lengths(x,g,v,guards,s.hints.get('thresholds',())):
                    yield
                    y = tuple(a+n*b for a,b in zip(x,v))
                    if all(not a or k in earlier for k,a in enumerate(y)):
                        found = [step for step,_ in _path(parents,x)] + [[j,n]]
                        break
                    if y in parents:
                        s.blocked['same_state'] += 1
                        continue
                    parents[y] = (x,[j,n])
                    queue.append((i,y))
                if found:
                    break
        if found is None:
            s.barrier('remaining units have no path in the explored component')
            return
        macros.append(dict(axis=i,word=found))
        earlier.add(i)
        s.evidence('descending_units',len(earlier),'enabled runs end in previously solved coordinates')
    return dict(rule='runs',macros=macros)


def prepare(s,p):
    d,rules = _parse(p)
    if d > 1:
        s.add('modular_invariant',_conservation(s,d,rules))
        s.add('refinement',_refine(s,d,rules))
        s.add('accelerated_paths',_paths(s,d,rules))
    return Fraction(1,3)


def _check_runs(d,rules,macros):
    need(type(macros) is list and len(macros) == d)
    earlier = set()
    for macro in macros:
        need(type(macro) is dict and set(macro) == {'axis','word'})
        i,word = macro['axis'],macro['word']
        need(type(i) is int and i in range(d) and i not in earlier and type(word) is list and word)
        x = list(_unit(d,i))
        for run in word:
            need(type(run) is list and len(run) == 2)
            j,n = run
            need(type(j) is int and j in range(len(rules)) and type(n) is int and n > 0)
            g,v = rules[j]
            for k in range(d):
                need(x[k] + min(0,(n-1)*v[k]) >= g[k], 'guard fails during a run')
                x[k] += n*v[k]
        need(all(k in earlier or a == 0 for k,a in enumerate(x)), 'cyclic unit dependency')
        earlier.add(i)


def _check_separator(d,rules,c):
    need(set(c) == {'rule','axis','caps','states'})
    i,t,states = c['axis'], c['caps'], c['states']
    need(type(i) is int and i in range(d) and type(t) is list and len(t)==d)
    need(all(type(a) is int and 1 <= a <= 2**40 for a in t))
    need(type(states) is list and all(type(x) is list and len(x)==d and
         all(type(a) is int and 0 <= a <= b for a,b in zip(x,t)) for x in states))
    cells = set(map(tuple,states))
    need(len(states)==len(cells) and _unit(d,i) in cells and (0,)*d not in cells)
    for x in cells:
        for g,v in rules:
            if any(a < b and a < z for a,b,z in zip(x,t,g)):
                continue
            low = [min(b,max(a,z)+u) for a,b,z,u in zip(x,t,g,v)]
            high = [b if a == b else l for a,b,l in zip(x,t,low)]
            need(prod(h-l+1 for l,h in zip(low,high)) <= len(cells))
            for y in product(*(range(l,h+1) for l,h in zip(low,high))):
                need(y in cells,'separator is not inductive')
    return i


def verify(p,c):
    d,rules = _parse(p)
    need(type(c) is dict)
    if c['rule'] == 'runs':
        need(set(c)=={'rule','macros'})
        _check_runs(d,rules,c['macros'])
        return dict(accepted=True,polarity='proof',scope=SCOPE)
    if c['rule'] == 'charge':
        need(set(c)=={'rule','modulus','weights'})
        w,q = c['weights'], c['modulus']
        need(type(q) is int and q > 1 and type(w) is list and len(w)==d and all(type(x) is int for x in w))
        need(all(sum(x*y for x,y in zip(w,v))%q == 0 for _,v in rules))
        need(any(x%q for x in w))
        i = next(j for j,x in enumerate(w) if x%q)
    else:
        need(c['rule']=='separator')
        i = _check_separator(d,rules,c)
    return dict(accepted=True,polarity='refutation',scope=SCOPE,counterexample=list(_unit(d,i)))
