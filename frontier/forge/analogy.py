"""Find partial dictionaries of inference systems and test missing principles.

A matching diagram suggests a conjecture. The proposal never enters the
source theory, a proof receipt, the library, or the checkpoint.
"""
from itertools import permutations
from .logic import Limit
from .ir import wire
from .metasynthesis import Rule, _cut, _chain, _match, _priority, _replay, _var


def _vocabulary(r):
    return {t[0] for t in (*r.body, r.head)}


def _pair(a, b, symbols, local, atom=True):
    # Variables are local to a rule. Predicate and constructor arities and
    # every shared argument constrain one global injective dictionary.
    if type(a) is str or type(b) is str:
        if _var(a) and _var(b):
            if a in local:
                return local[a] == b
            if b in local.values():
                return False
            local[a] = b
            return True
        return a == b
    if len(a) != len(b):
        return False
    key, image = (atom, a[0]), (atom, b[0])
    if key in symbols:
        if symbols[key] != image:
            return False
    elif image in symbols.values():
        return False
    else:
        symbols[key] = image
    return all(_pair(x,y,symbols,local,False) for x,y in zip(a[1:], b[1:]))


def _align(a, b, mapping, fuel):
    fuel.take()
    if len(a.body) != len(b.body) or len(a.body) > 5:
        return
    for order in permutations(b.body):
        fuel.take()
        symbols, variables = mapping.copy(), {}
        if (_pair(a.head,b.head,symbols,variables) and
                all(_pair(x,y,symbols,variables) for x,y in zip(a.body,order))):
            yield symbols


def _translate(rule, mapping):
    def term(t, atom=False):
        if type(t) is str:
            return t
        return (mapping[atom,t[0]][1], *(term(v) for v in t[1:]))
    return Rule(tuple(term(t,True) for t in rule.body),term(rule.head,True))


def _candidates(donor, mapping, anchors, lang, fuel):
    unused = {k:r for k,r in donor.items() if k not in anchors}
    known = {k for (atom,k) in mapping if atom}
    # Transport a missing rule or introduce a latent relation defined by
    # the first half of a missing two-step path. No new constructor is assumed.
    for name, last in unused.items():
        fuel.take()
        missing = _vocabulary(last) - known
        if not missing:
            yield [name], mapping, None
        elif len(missing) == 1 and last.head[0] in known:
            concept, = missing
            for key, first in unused.items():
                fuel.take()
                if first.head[0] != concept or any(x[0] not in known for x in first.body):
                    continue
                fresh = next("aux"+str(i) for i in range(len(lang.signature)+1)
                             if (True,"aux"+str(i)) not in lang.signature)
                yield [key, name], mapping | {(True,concept):(True,fresh)}, fresh


def _countermodel(lang):
    """A one-element model can expose the logical independence of a guess.

    Interpret all constants/functions at that element. Predicates hold
    exactly in the least propositional closure of the original facts.
    """
    truth = {t[0] for t in lang.facts}
    def close(basis):
        while True:
            new = {r.head[0] for r in basis if all(t[0] in truth for t in r.body)}
            if new <= truth:
                return
            truth.update(new)
    close(lang.rules.values())
    if lang.goal[0] in truth:
        return
    return dict(order=1, true_predicates=sorted(truth), scope="original rules and facts only")


def _trial(lang, donor, recipient, mapping, anchors, fuel):
    for names, dictionary, fresh in _candidates(donor, mapping, anchors, lang, fuel):
        try:
            guesses = {"@guess"+str(i):_translate(donor[n], dictionary) for i,n in enumerate(names)}
        except KeyError:
            continue
        if any(not r.variables() or r in recipient.values() or r.head in r.body for r in guesses.values()):
            continue
        rules = recipient | guesses
        path = _chain(lang, _priority(lang, rules), fuel)
        if not path:
            continue
        used = {name for name,_ in path}
        if not guesses.keys() <= used or not used.intersection(recipient):
            continue
        end = _replay(lang, rules, lang.facts, lang.goal, path)
        if not _match(lang.goal, end, {}):
            continue
        proposal = dict(status="conjecture_only", aligned_rules=anchors,
                        predicates={x:y for (atom,x),(_,y) in dictionary.items() if atom},
                        constructors={x:y for (atom,x),(_,y) in dictionary.items() if not atom},
                        source=names, principles={k:r.packet() for k,r in guesses.items()},
                        conditional_path=[name for name,_ in path], would_yield=end)
        if fresh:
            first, last = guesses.values()
            positions = [i for i,t in enumerate(last.body) if t[0] == fresh]
            if len(positions) != 1:
                continue
            reduced = _cut(last, first, positions[0])
            if not reduced:
                continue
            # A new name alone is no advance. Exhibit the obligation after
            # eliminating it and reject a disguised existing inference.
            bridge = reduced[0]
            if any(any(all(k == v for k,v in m.items()) for m in _align(bridge,r,{},fuel))
                   for r in recipient.values()):
                continue
            proposal["latent_role"] = fresh
            proposal["obligation"] = bridge.packet()
        else:
            proposal["obligation"] = guesses["@guess0"].packet()
        model = _countermodel(lang)
        if model:
            proposal["countermodel_to_original_entailment"] = model
        if len(wire(proposal)) <= 8192:
            return proposal


def propose(lang, fuel):
    """Identify the goal component, then align connected fragments outside it."""
    closure = {lang.goal[0]}
    while True:
        before = len(closure)
        for r in lang.rules.values():
            if closure & _vocabulary(r):
                closure.update(_vocabulary(r))
        if len(closure) == before:
            break
    target = {k:r for k,r in lang.rules.items() if r.head[0] in closure}
    donor = {k:r for k,r in lang.rules.items() if k not in target}
    if len(target) < 2 or len(donor) < 3:
        return
    # Start with constraints involving many symbols. Require at least two
    # connected, distinct anchors before transferring any unaligned inference.
    order = sorted(donor, key=lambda n:-len(_vocabulary(donor[n])))
    seen = set()

    def grow(mapping, anchors):
        if len(anchors) >= 2:
            # Check all remaining anchors already determined by this dictionary.
            full = anchors.copy()
            for i in order:
                if i in full:
                    continue
                try:
                    image = _translate(donor[i], mapping)
                except KeyError:
                    continue
                for j,r in target.items():
                    if j not in full.values() and any(all(x == y for x,y in m.items())
                                                      for m in _align(image,r,{},fuel)):
                        full[i] = j
                        break
            result = _trial(lang, donor, target, mapping, full, fuel)
            if result:
                return result
        if len(anchors) >= 8:
            return
        for i in order:
            if i in anchors or (anchors and not any((True,x) in mapping for x in _vocabulary(donor[i]))):
                continue
            for j in target:
                if j in anchors.values():
                    continue
                for extended in _align(donor[i], target[j], mapping, fuel):
                    if len(extended) == len(mapping):
                        continue
                    pairing = anchors | {i:j}
                    state = frozenset(extended.items()), frozenset(pairing.items())
                    if state in seen:
                        continue
                    seen.add(state)
                    result = grow(extended, pairing)
                    if result:
                        return result
    try:
        return grow({}, {})
    except Limit:
        return
