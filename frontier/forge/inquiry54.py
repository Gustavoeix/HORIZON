"""Open-text, host-assisted inquiry with executable, scoped discriminators.

The host authors mathematical ideas; this module schedules tests distinguishing
rival proposals and reconstructs their consequences from native certificates.
Neither a proposed bridge nor an external author's status is proof of prose.
"""
from __future__ import annotations
from collections import defaultdict
import json
import re
from .ir import digest, wire, Obligation
from . import engine
from .relevance import assess
from .strategy import profile, plan_key, prediction

FORMAT = 'forge.open_inquiry/1'
MAX_GAPS, MAX_ROUTES, MAX_ATTEMPTS = 32, 96, 128
MAX_BYTES, MAX_SPEC = 145_000, 48_000
_ID = re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,47}\Z')


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _keys(obj, needed, optional=()):
    _require(type(obj) is dict and set(needed) <= obj.keys() <= set(needed) | set(optional), 'missing or unexpected fields')


def _copy(value, limit=MAX_BYTES):
    raw = wire(value)
    _require(len(raw) <= limit, 'inquiry size bound exceeded')
    return json.loads(raw)


def _identifier(x):
    _require(type(x) is str and _ID.fullmatch(x), 'invalid identifier')


def _text(x, cap=4096):
    _require(type(x) is str and bool(x.strip()) and len(x) <= cap, 'expected bounded nonempty prose')


def _spec(raw):
    s = _copy(raw, MAX_SPEC)
    _keys(s, ('statement', 'gaps'), ('goal', 'central'))
    _text(s['statement'], 16000)
    gs = s['gaps']
    _require(type(gs) is list and 1 <= len(gs) <= MAX_GAPS, 'provide explicit open gaps')
    names = set()
    for g in gs:
        _keys(g, ('id', 'question')); _identifier(g['id']); _text(g['question'])
        _require(g['id'] not in names, 'duplicate gap id'); names.add(g['id'])
    if 'central' in s:
        _require(s['central'] in names, 'unknown central gap')
    if 'goal' in s:
        Obligation.parse(s['goal'])
    return s


def _approach(p, gaps):
    _keys(p, ('action', 'gap', 'id', 'idea', 'bridge', 'discriminator'), ('test', 'expect', 'via'))
    _require(p['action'] == 'approach' and type(p['gap']) is str and p['gap'] in gaps, 'unknown gap')
    _identifier(p['id'])
    for field in ('idea', 'bridge', 'discriminator'):
        _text(p[field])
    if 'via' in p:
        via = p['via']
        _require(type(via) is list and 1 <= len(via) <= 16 and all(type(i) is str for i in via)
                 and len(via) == len(set(via)), 'expected distinct premise routes')
    if 'test' in p:
        Obligation.parse(p['test'])
    _require('expect' not in p or ('test' in p and p['expect'] in ('proof', 'refutation')), 'invalid expected test polarity')


def _norm(s):
    return ' '.join(s.split()).casefold()


class _State:
    def __init__(self, s):
        self.s = s; self.gaps = {g['id']: g for g in s['gaps']}
        self.cp = {'format': FORMAT, 'spec_key': digest(s), 'events': []}
        self.routes = {}; self.signatures = set(); self.targets = {}; self.results = {}; self.attempts = defaultdict(int)
        self.by_target = defaultdict(list); self.certs = {}; self.bridge_keys = set(); self.evidence_events = {}
        self.byte_count = len(wire(self.cp))
        self.audits = {}; self.panels = {}; self.tried_bridges = set()
        self.questions = {}; self.plans = {}; self.theories = {}; self.features = {}
        self.central = s.get("central", next(iter(self.gaps)))
        self.goal_key = None; self.goal_source = 'not_supplied'
        if 'goal' in s:
            self.goal_source = 'declared_in_original_spec'
            self.goal_key = self.register(s['goal'])

    def register(self, t):
        k = digest(t)
        if k not in self.targets:
            self.targets[k] = t
            self.audits[k] = assess(t) or {}
            self.questions[k], self.features[k] = profile(t, self.audits[k])
        return k

    def bridge(self, keys):
        _require(self.goal_key is not None, 'supply a typed original goal to compose a return')
        _require(type(keys) is list and len(keys) <= 32 and all(type(k) is str for k in keys)
                 and len(set(keys)) == len(keys), 'select up to 32 distinct checked contracts')
        _require(keys or self.targets[self.goal_key].get('kind') in ('observable_comparison','finite_term_equivalence'),
                 'automatic quotient bridge is not available for this goal')
        _require(all(k != self.goal_key and k in self.certs and k not in self.bridge_keys
                     and self.results.get(k) in ('proof','refutation') for k in keys), 'missing independently checked input relation')
        return {'kind':'discovery_return_bridge','goal':self.targets[self.goal_key],
                'evidence':[{'problem':self.targets[k], 'certificate':self.certs[k]} for k in keys]}

    def apply(self, event):
        added = len(wire(event)) + int(bool(self.cp['events']))
        _require(len(self.cp['events']) < MAX_ROUTES + MAX_ATTEMPTS
                 and self.byte_count + added <= MAX_BYTES, 'checkpoint capacity reached')
        mode = event.get('action') if type(event) is dict else None
        if mode == 'approach':
            _approach(event, self.gaps)
            _require(event['id'] not in self.routes and len(self.routes) < MAX_ROUTES, 'route id already exists or route limit reached')
            expected = event.get('expect', 'proof'); key = None
            if 'test' in event: key = digest(event['test'])
            _require(all(i in self.routes and self.routes[i][1] is not None for i in event.get('via', [])),
                     'via requires earlier executable predictions')
            sig = (tuple(sorted(event.get('via', []))), event['gap'], _norm(event['idea']), _norm(event['bridge']), _norm(event['discriminator']), key, expected)
            _require(sig not in self.signatures, 'duplicate approach, regardless of route id')
            self.signatures.add(sig)
            if key is not None:
                self.register(event['test']); self.by_target[key].append(event['id'])
            self.routes[event['id']] = (event, key, expected)
            self.plans[event['id']] = plan_key(event, self.questions[key] if key else prediction(event), self.plans)
        elif mode == 'contrast':
            from .direction import refine
            _keys(event, ('action','gap','observables'), ('cases','outcomes'))
            gap = event['gap']
            _require(gap in self.gaps, 'unknown contrast gap')
            self.panels[gap] = refine(self.panels.get(gap), event)
        elif mode == 'formalize':
            _keys(event, ('action','goal','interpretation','unverified_assumptions'))
            _require(self.goal_key is None, 'a typed target is already bound to this inquiry')
            _text(event['interpretation'])
            assumptions = event['unverified_assumptions']
            _require(type(assumptions) is list and len(assumptions)<=24, 'provide explicit modelling assumptions; use [] if none')
            for h in assumptions: _text(h,512)
            Obligation.parse(event['goal']); self.goal_key=self.register(event['goal'])
            self.goal_source='host_proposed_interpretation_not_verified'
        elif mode == 'evidence':
            _keys(event, ('action', 'key', 'certificate')); key = event['key']
            _require(type(key) is str and key in self.targets and key not in self.results, 'unregistered or duplicate test result')
            t, c = self.targets[key], event['certificate']; v = engine.verify(t, c)
            _require(v.get('accepted') is True, 'certificate rejected on exact registered contract')
            if self.audits[key].get('control'): pol = 'control_only'
            elif v.get('finish') == 'inconsistent_premises': pol = 'inconsistent_premises'
            elif v.get('polarity') == 'refutation': pol = 'refutation'
            else:
                # Conjunction replay already checks exactness of every child.
                # Only these native scalar/bound kernels can return a positive
                # replay for a merely partial result. Their exactness predicate
                # reads the replayed bounds and never runs the search again.
                kind = t.get('kind')
                bounds = kind in engine.PACKING or kind in ('bipartite_common_neighborhood','restricted_linear_image')
                pol = 'partial' if bounds and not engine._exact_goal(t,c) else 'proof'
            if pol == "proof" and "theory" in v:
                self.theories[key] = v["theory"]
            self.results[key] = pol; self.certs[key] = c
            self.evidence_events[key] = len(self.cp['events'])
        elif mode == 'bridge_note':
            _keys(event, ('action','keys'))
            self.bridge(event['keys'])
            self.tried_bridges.add(tuple(event['keys']))
        elif mode == 'composed_goal':
            _keys(event, ('action','keys','certificate'))
            _require(self.goal_key not in self.results, 'original already checked')
            target = self.bridge(event['keys'])
            cert = event['certificate']
            _require(type(cert) is dict and cert.get('kind') == engine.EXPLORE_TAG,
                     'expected replayable native bridge certificate')
            verdict = engine.verify(target,cert)
            _require(verdict.get('accepted') is True and verdict.get('polarity') in ('proof','refutation'),
                     'invalid return bridge on original typed goal')
            self.results[self.goal_key] = verdict['polarity']
            self.bridge_keys.add(self.goal_key)
            self.evidence_events[self.goal_key] = len(self.cp['events'])
        elif mode == 'search_note':
            # Notes are scheduling hints only. Forging exhaustion never proves
            # anything; a supplied certificate can bypass such a note.
            _keys(event, ('action', 'key', 'allowance')); key, cap = event['key'], event['allowance']
            _require(type(key) is str and key in self.targets and key not in self.results and type(cap) is int
                     and self.attempts.get(key,0) < cap <= engine.MAX_BUDGET, 'invalid attempt note')
            self.attempts[key] = cap
        else: raise ValueError('unknown inquiry event')
        self.cp['events'].append(event)
        self.byte_count += added

    def state(self, key, expected):
        if self.audits.get(key, {}).get('control'): return 'control_only'
        observed = self.results.get(key)
        if key is None: return 'needs_typed_test'
        if not observed: return 'inconclusive' if key in self.attempts else 'untested'
        if observed not in ('proof','refutation'): return observed
        return 'condition_met' if expected == observed else 'blocked_on_declared_test'

    def feedback(self):
        routes = {i:{'gap':p['gap'],'status': self.state(k,e),'test_key':k,'expects':e,'evidence_event':self.evidence_events.get(k)} for i,(p,k,e) in self.routes.items()}
        # Maximize pairs of rivals with opposing predictions for one test,
        # then coverage. Unrelated gaps never contribute apparent discrimination.
        choices = []
        for k, ids in self.by_target.items():
            if k in self.results or self.audits[k].get('control'): continue
            groups = defaultdict(lambda:[0,0])
            for i in ids:
                q,_,e = self.routes[i]; groups[q['gap']][e=='refutation'] += 1
            splits = sum(a*b for a,b in groups.values())
            choices.append(((k in self.attempts,-splits,-len(ids),k),{'action':'test','route':ids[0], 'separates_pairs':splits,'affects':ids,
                'previous_allowance':self.attempts.get(k,0)}))
        agenda = [item for _,item in sorted(choices)]
        gap_rows = []
        for g,row in self.gaps.items():
            active = [i for i,v in routes.items() if v['gap']==g and v['status'] not in ('blocked_on_declared_test','control_only')]
            gap_rows.append({**row,'active_routes':active,'request': 'propose_a_rival' if len(active)<2 else 'discriminate_or_justify_bridge'})
        from .direction import direction
        for k, ids in self.by_target.items():
            if self.audits[k]:
                for i in ids:
                    routes[i]['relevance'] = self.audits[k]
        return {'direction':direction(self), 'statement':self.s['statement'], 'gaps':gap_rows,'routes':routes,'next_tests':agenda,
                'text_status':'open', 'typed_goal_source':self.goal_source,'typed_goal_status':self.results.get(self.goal_key,'open') if self.goal_key else 'not_supplied',
                'scope':'A discriminator checks a proposed condition, not its prose bridge. The original text is not certified.'}


def _restore(spec, checkpoint):
    state = _State(_spec(spec))
    if checkpoint is not None:
        cp = _copy(checkpoint); _keys(cp, ('format','spec_key','events'))
        _require(cp['format'] == FORMAT and cp['spec_key'] == state.cp['spec_key'], 'checkpoint belongs to another inquiry')
        _require(type(cp['events']) is list and len(cp['events']) <= MAX_ROUTES+MAX_ATTEMPTS, 'journal size bound')
        for e in cp['events']: state.apply(e)
    return state


_ERRORS = (ValueError, KeyError, TypeError, ArithmeticError, IndexError, RecursionError)

def replay(spec, checkpoint):
    """Replay all native certificates, never search or trust caller status fields."""
    try:
        _require(checkpoint is not None, 'missing inquiry checkpoint')
        st = _restore(spec, checkpoint)
        return {'accepted':True,'feedback':st.feedback()}
    except _ERRORS as exc:
        return {'accepted':False,'reason':str(exc)[:240]}


def _one(st, proposal, budget, *, directed=False):
    work = 0
    try:
        def done(status,reason=None):
            out={'status':status,'work':work}
            if reason: out['reason']=reason
            return out
        if proposal is None: return done('awaiting_proposal')
        if budget == 0: return done('budget_exhausted')
        p = _copy(proposal, MAX_BYTES); _require(type(p) is dict,'invalid proposal'); work=1
        _require(len(st.cp['events'])<MAX_ROUTES+MAX_ATTEMPTS,'journal full')
        mode = p.get('action')
        if mode=='approach':
            st.apply(p); return done('recorded_conjectural_approach')
        if mode=='contrast':
            st.apply(p); return done('recorded_empirical_contrast')
        if mode=='formalize':
            st.apply(p); return done('recorded_unverified_formalization')
        if mode=='test':
            _keys(p, ('action','route'), ('certificate',)); ident = p['route']; _identifier(ident)
            _require(ident in st.routes,'unknown approach'); key=st.routes[ident][1]
            _require(key is not None,'no typed discriminator supplied')
        elif mode=='compose_goal':
            _keys(p, ('action',), ('routes',))
            if st.goal_key in st.results: return done('reused_checked_test')
            ids=p.get('routes')
            if ids is None:
                keys = [k for k in st.certs if k != st.goal_key and st.results[k] in ('proof','refutation')][:32]
                if not keys:
                    return done('open','no checked relations to compose; explicitly pass routes:[] to request automatic quotient synthesis')
            else:
                _require(type(ids) is list and len(ids)<=32,'provide up to 32 route identifiers')
                for i in ids: _identifier(i)
                _require(all(i in st.routes for i in ids),'unknown route identifier')
                keys = list(dict.fromkeys(st.routes[i][1] for i in ids))
            bridge = st.bridge(keys)
            avail=budget-work
            if avail == 0: return done('open','no search allowance')
            raw=engine.research(bridge,budget=avail,evaluation=True,learn=False); used=raw['work']
            _require(type(used) is int and 0<=used<=avail,'bridge exceeded allowance')
            work+=used
            if raw.get('certificate') is None:
                if directed:
                    st.apply({'action':'bridge_note','keys':keys})
                return done('open','no return bridge found; text remains open')
            st.apply({'action':'composed_goal','keys':keys,'certificate':raw['certificate']})
            return done('composed_'+st.results[st.goal_key])
        elif mode=='check_goal':
            _keys(p, ('action',), ('certificate',)); key=st.goal_key
            _require(key is not None,'the original spec has no typed goal')
        else: raise ValueError('unknown proposal action')
        target = st.targets[key]; avail=budget-work
        if st.audits[key].get('control'):
            return done('control_only',st.audits[key]['control'])
        if key in st.results:
            _require('certificate' not in p, 'test already checked; remove redundant certificate')
            return done('reused_checked_test')
        if 'certificate' in p:
            cert=p['certificate']
        else:
            if avail<=st.attempts.get(key,0): return done('open','same or smaller search allowance, no repeated search')
            if directed and mode == 'check_goal' and target.get('kind') == 'first_order_consequence':
                from horizon.prism.bridges import investigate
                raw = investigate(target, budget=avail)
            else:
                raw = engine.research(target, budget=avail, evaluation=True, learn=False)
            used = raw['work']
            _require(type(used) is int and 0<=used<=avail,'native operator exceeded allowance')
            work+=used; cert=raw.get('certificate')
            if cert is None:
                st.apply({'action':'search_note','key':key,'allowance':avail})
                out = done('open','search found no certificate; not mathematical evidence')
                if directed and raw.get('investigation'):
                    out['investigation'] = raw['investigation']
                if directed and target.get('kind') == 'metasynthesis':
                    for field in ('residual', 'analogy'):
                        if raw.get(field):
                            out[field] = raw[field]
                return out
        st.apply({'action':'evidence','key':key,'certificate':cert}); return done('checked_'+st.results[key])
    except _ERRORS as exc:
        return {'status':'rejected','reason':str(exc)[:240],'work':work}


def _budget(n):
    _require(type(n) is int and 0 <= n <= engine.MAX_BUDGET,'invalid work allowance')


def step(spec, proposal=None, checkpoint=None, *, budget=10000):
    """One scheduling unit per proposal; native search spends the remainder.

    Mandatory bounded validation, including exact certificate replay, is not
    metered by this search counter. It is neither wall time nor model tokens.
    """
    try:
        _budget(budget); st = _restore(spec,checkpoint)
        result = _one(st,proposal,budget)
        return result | {'checkpoint':st.cp,'feedback':st.feedback(),'budget':budget,'host_calls':0}
    except _ERRORS as exc:
        return {'status':'rejected','reason':str(exc)[:240],'checkpoint':checkpoint,'work':0,'host_calls':0}


def batch(spec, proposals, checkpoint=None, *, budget=10000):
    """One shared allowance, one checkpoint restore; stop at first rejection.

    No model is run and none of its proposals are supplied implicitly.
    """
    try:
        _budget(budget); st = _restore(spec,checkpoint)
        queue=_copy(proposals, MAX_BYTES)
        _require(type(queue) is list and 1<=len(queue)<=64,'provide 1..64 proposals')
        _require(all(p is not None for p in queue), 'empty proposal')
        steps=[]; total=0
        for p in queue:
            outcome=_one(st,p,budget-total); steps.append(outcome); total+=outcome['work']
            if outcome['status'] in ('rejected','budget_exhausted'): break
        status=steps[-1]['status']
        return {'status':status if status in ('rejected','budget_exhausted') else 'batch_complete',
                'steps':steps,'checkpoint':st.cp,'feedback':st.feedback(),'work':total,'budget':budget,'host_calls':0}
    except _ERRORS as exc:
        return {'status':'rejected','reason':str(exc)[:240],'checkpoint':checkpoint,'work':0,'host_calls':0}
