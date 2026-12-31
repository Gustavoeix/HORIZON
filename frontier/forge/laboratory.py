"""Competitive, resumable experiments over the original typed target.

A search generator advances by one instrumented operation per yield. Its only
way to close a problem is to return a candidate accepted by the normal checker.
Experiments share mathematical bounds and refutations, never assumptions.
"""
from fractions import Fraction
from collections import Counter
from .ir import digest
from .logic import need

KINDS = {"graph_density_bound", "additive_density", "avoidance_density",
         "infinite_avoidance", "uniform_reachability"}
ABLATIONS = {"laboratory", "fixed_allocation", "uniform_quanta", "native_probe", "kernel_substitution",
             "kernel_separation", "fiber_identity", "finite_attack", "local_bounds", "correlations", "strengthening", "moment", "transport",
             "period_synthesis", "refinement", "accelerated_paths", "modular_invariant"}
ERRORS = (ValueError, TypeError, ArithmeticError, KeyError, IndexError, RecursionError)


def check(p, c):
    """Route from the original language. A receipt cannot choose its semantics."""
    if p["kind"] in ("graph_density_bound", "additive_density"):
        from .kernels import verify
    elif p["kind"] in ("avoidance_density", "infinite_avoidance"):
        from .windows import verify
    elif p["kind"] == "uniform_reachability":
        from .barriers import verify
    else:
        raise ValueError("unsupported experimental receipt")
    return verify(p, c)


class Session:
    """In-memory continuations. A finite grant suspends, never assumes failure."""
    def __init__(self, problem, budget, ablate=(), transfers=()):
        need(type(budget) is int and 0 <= budget <= 1000000, 'invalid session allowance')
        self.p, self.limit, self.off = problem, budget, set(ablate)
        self.active = {}
        self.transfers = transfers
        self.used = Counter()
        self.answer = None
        self.native = None
        self.signals = {}
        self.barriers = {}
        self.events = []
        self.turn = 0
        self.credit = Counter()
        self.last = {}
        self.blocked = Counter()
        self.adaptive = "fixed_allocation" not in self.off
        self.grant = budget
        self.lower, self.upper = Fraction(0), Fraction(1)
        self.hints = {}
        try:
            self._prepare()
        except ERRORS as exc:
            self.active.clear()
            self.barriers["input"] = str(exc)[:140]
            self.grant = 0

    def add(self, name, iterator):
        if name not in self.off:
            self.active[name] = iterator

    def _prepare(self):
        kind, p = self.p["kind"], self.p
        if kind in ("graph_density_bound", "additive_density"):
            from .kernels import prepare
        elif kind in ("avoidance_density", "infinite_avoidance"):
            from .windows import prepare
        elif kind == "uniform_reachability":
            from .barriers import prepare
        else:
            raise ValueError("unsupported laboratory target")
        share = prepare(self, p)
        if not self.adaptive:
            share = Fraction(1, 2)
        if not self.active:
            share = 1
        self.grant = 0 if "native_probe" in self.off else int(self.limit * share)

    @property
    def work(self):
        return sum(self.used.values())

    @property
    def live(self):
        return not self.answer and self.work < self.limit and bool(self.grant or self.active)

    def evidence(self, key, value, detail):
        # Only a strict improvement in a defined quantity earns attention.
        if key in self.signals and self.signals[key] >= value:
            self.blocked["non_improving"] += 1
            return
        self.signals[key] = value
        self.credit[self.current] += 1
        self.events.append(dict(at=self.work, experiment=self.current, measure=key,
                                value=str(value), detail=detail))
        self.events = self.events[-8:]

    def barrier(self, message):
        self.barriers[self.current] = message

    def _candidate(self, receipt):
        from .engine import verify
        from .explore_routes import TAG
        c = dict(kind=TAG, problem=digest(self.p), receipt=dict(method="laboratory/1", derivation=receipt))
        v = verify(self.p, c)
        if v["accepted"] and v.get("polarity") in ("proof", "refutation"):
            self.answer = dict(status="verified" if v["polarity"] == "proof" else "refuted",
                               certificate=c, replay=v, engine="FORGE 1.1")
        else:
            self.blocked["replay_rejected"] += 1
            self.barrier(v.get("reason", "invalid receipt"))

    def _probe(self, allowance):
        from .explore_routes import solve
        cap, self.grant = min(allowance, self.grant), 0
        self.current = "native_probe"
        raw = solve(self.p, cap, ablate=self.off)
        self.used[self.current] = raw["work"]
        if raw["certificate"] is not None:
            self.answer = raw
        else:
            self.native = raw
            self.barrier(raw.get("reason", "no certificate on probe")[:150])

    def _choose(self):
        if not self.adaptive or "uniform_quanta" in self.off:
            return min(self.active, key=lambda k:self.used[k])
        # Benefit decays on use. Every third quantum serves the oldest route.
        if self.turn % 3 == 2:
            return min(self.active, key=lambda k:self.last.get(k,-1))
        return max(self.active, key=lambda k:(
            int(k not in self.last), self.credit[k], -self.used[k]))

    def advance(self, allowance):
        need(type(allowance) is int and allowance >= 0, 'invalid work grant')
        end = min(self.limit, self.work + allowance)
        if self.live and self.grant and end > self.work:
            self._probe(end-self.work)
        while self.live and self.work < end:
            k = self.current = self._choose()
            self.turn += 1
            self.last[k] = self.turn
            self.credit[k] = 0
            for _ in range(min(32,end-self.work)):
                self.used[k] += 1
                try:
                    next(self.active[k])
                except StopIteration as stop:
                    del self.active[k]
                    if stop.value:
                        self._candidate(stop.value)
                    break
                except ERRORS as exc:
                    self.barrier(str(exc)[:140])
                    del self.active[k]
                    break

    def report(self):
        raw = self.answer or self.native or dict(status="open", certificate=None, replay=dict(accepted=False))
        if not self.answer:
            reason = " | ".join(dict.fromkeys(self.barriers.values()))
            raw = dict(raw, reason=reason[:420] or "incomplete exploration")
        notes = dict(allocations=dict(self.used), improvements=self.events, blocked=dict(self.blocked),
                     obstacles=self.barriers, remaining=list(self.active))
        if self.answer:
            notes["decisive"] = self.current
        if self.p["kind"] == "avoidance_density" and not self.answer:
            notes["interval"] = [str(self.lower),str(self.upper)]
        return dict(raw, work=self.work, budget=self.limit, investigation=notes)


def research(p, budget, ablate):
    experiment = Session(p,budget,ablate)
    experiment.advance(budget)
    return experiment.report()


def _promise(session):
    # Comparable fractions of this particular gap closed. A decomposition
    # or an attractive name has no weight without a proved sub-obligation.
    kind = session.p['kind']
    if kind == 'avoidance_density':
        return 1-session.upper+session.lower
    if kind == 'infinite_avoidance':
        return 1-session.upper
    if kind == 'uniform_reachability':
        return Fraction(session.signals.get('descending_units',0),len(session.p['moves'][0]['guard']))
    size = len(session.p['edges']) if kind == 'graph_density_bound' else len(session.p['equations'][0])
    return Fraction(session.signals.get('proved_factors',0),size)


def scout(request):
    """Select among supplied typed questions with one shared work allowance."""
    from .engine import verify
    from .strategy import semantic_key
    from .ir import Obligation
    need(set(request) <= {'candidates','sources','budget','policy'},'unexpected selection field')
    budget = request.get('budget',10000)
    policy = request.get('policy','adaptive')
    pool = request['candidates']
    sources = request.get('sources',[])
    need(type(budget) is int and 0 <= budget <= 1000000 and policy in ('adaptive','declared','round_robin'))
    need(type(pool) is list and pool and type(sources) is list)
    for source in sources:
        need(type(source) is dict and set(source) == {'problem','certificate'})
        need(source['problem']['kind'] in KINDS)
        v = verify(source['problem'],source['certificate'])
        need(v['accepted'] and v.get('polarity') in ('proof','refutation'), 'source failed replay')
    sessions, questions, aliases = {}, {}, {}
    for item in pool:
        need(type(item) is dict and set(item) == {'id','problem'})
        i,p = item['id'],item['problem']
        need(type(i) is str and 0 < len(i) <= 100 and i not in sessions and i not in aliases)
        need(Obligation.parse(p).kind in KINDS,'select explicit supported typed questions')
        s = Session(p,budget,transfers=sources)
        need('input' not in s.barriers,'invalid mathematical input')
        key = semantic_key(p,{})
        if key in questions:
            aliases[i] = questions[key]
        else:
            questions[key] = i
            sessions[i] = s
    spent = rounds = 0
    last, trace = {}, []
    pilot = max(1,min(128,budget//(2*len(sessions))))
    while spent < budget:
        live = [i for i,s in sessions.items() if s.live]
        if not live:
            break
        unseen = [i for i in live if i not in last]
        if policy == 'declared':
            i,grant = live[0],budget-spent
        elif unseen:
            i,grant = unseen[0],pilot
        elif policy == 'round_robin' or rounds % 3 == 2:
            i,grant = min(live,key=last.get),2*pilot
        else:
            i = max(live,key=lambda j:(_promise(sessions[j])/(pilot+sessions[j].work),-last[j]))
            grant = 2*pilot
        rounds += 1
        s = sessions[i]
        before = s.work
        s.advance(min(grant,budget-spent))
        last[i] = rounds
        spent += s.work-before
        trace.append(dict(id=i,work=s.work-before,at=spent,closed=bool(s.answer),
                          progress=str(_promise(s))))
        trace = trace[-16:]
    ranking = sorted(sessions,key=lambda i:(not bool(sessions[i].answer),
                     -_promise(sessions[i]) if sessions[i].live else 0,sessions[i].work))
    return dict(policy=policy,work=spent,budget=budget,host_calls=0,text_status='open',
                ranking=ranking,aliases=aliases,rounds=rounds,recent=trace,
                results={i:s.report() for i,s in sessions.items()})
