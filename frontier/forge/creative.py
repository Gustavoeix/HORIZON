"""Typed invention of affine potentials, intermediate lemmas and nested proof programs.

Scope: guarded affine dynamics on N^d. No bound on time or counter values.
Hypotheses are mathematical: x >= g, x' = Mx+b, M >= 0, Mg+b >= 0.
Every declared transition is quantified. Search uses a bounded grammar and
returns OPEN, not a disproof, if it fails. The proof grammar is supplied;
its linear expressions, residual obligations and program length are inferred.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from math import gcd, lcm


CAPABILITIES = tuple(
    {"id": "creative." + op + "." + tag, "object_type": "nonnegative_lattice",
     "relation_type": tag + "_steps", "target_type": goal, "cost": 2}
    for op, goal in (("rank", "termination"), ("invariant", "unreachable"))
    for tag in ("translation", "affine")
) + ({"id":"creative.rank.word","object_type":"finite_alphabet","relation_type":"substring_rewrite_rules",
      "target_type":"termination","cost":3},)

MAX_DIM, MAX_RULES, MAX_NORM = 5, 32, 9
PROOF_BOUND = 2048


def _require(condition, msg):
    if not condition:
        raise ValueError(msg)


def _vec(value, d, *, bound=32, nat=False):
    _require(type(value) in (list, tuple) and len(value) == d and all(
        type(v) is int and v.bit_length() <= bound and (not nat or v >= 0)
        for v in value), "invalid exact vector or fragment bound")
    return tuple(value)


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _parse(p):
    _require(type(p) is dict and type(p.get("target")) is dict and
             type(p.get("objects")) is dict and type(p.get("relations")) is list,
             "expected structural problem")
    _require(not (set(p)-{"kind","objects","relations","target","assumptions"})
             and p.get("kind","structural")=="structural" and p.get("assumptions",[])==[],
             "unsupported overrides or extra hypotheses")
    t = p["target"]
    k, n = t.get("type"), t.get("on")
    _require(isinstance(n, str) and n in p["objects"] and k in ("termination", "unreachable"),
             "unsupported target")
    _require(set(t) == ({"type", "on"} if k == "termination" else {"type", "on", "from", "to"}),
             "unrecognized target semantics")
    obj = p["objects"][n]
    _require(type(obj) is dict and obj.get("type") == "nonnegative_lattice" and
             set(obj) == {"type", "axes"}, "expected natural-counter space")
    axes = obj["axes"]
    _require(type(axes) is list and 1 <= len(axes) <= MAX_DIM and all(
        type(a) is str and 0 < len(a) <= 100 for a in axes) and len(set(axes)) == len(axes),
        "expected distinct counter names")
    d = len(axes)
    start = end = ()
    if k == "unreachable":
        start = _vec(t["from"], d, nat=True)
        end = _vec(t["to"], d, nat=True)
    ident = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    rules = []
    _require(1 <= len(p["relations"]) <= MAX_RULES, "relation bound")
    for r in p["relations"]:
        _require(type(r) is dict, "invalid relation")
        if r.get("on") != n:
            # Never treat unrelated/half-described dynamics as a constraint on S.
            raise ValueError("all declared relations must describe this state space")
        if r.get("type") == "translation_steps" and set(r) == {"type", "on", "deltas"}:
            ds = r["deltas"]
            _require(type(ds) is list and 1 <= len(ds) <= MAX_RULES-len(rules), "step bound")
            for delta in ds:
                b = _vec(delta, d)
                rules.append((ident, b, tuple(max(0, -v) for v in b)))
        elif r.get("type") == "affine_steps" and set(r) == {"type", "on", "rules"}:
            raw = r["rules"]
            _require(type(raw) is list and 1 <= len(raw) <= MAX_RULES-len(rules), "rule bound")
            for rule in raw:
                _require(type(rule) is dict and set(rule) == {"matrix", "offset", "guard"},
                         "explicit closed affine rule required")
                mat, b, g = rule["matrix"], _vec(rule["offset"], d), _vec(rule["guard"], d, nat=True)
                _require(type(mat) is list and len(mat) == d, "invalid affine matrix")
                M = tuple(_vec(row, d, nat=True) for row in mat)
                _require(all(_dot(row,g)+v >= 0 for row,v in zip(M,b)),
                         "affine rule leaves its declared state space at the guard")
                rules.append((M,b,g))
        else:
            raise ValueError("unsupported or incomplete transition relation")
    return tuple(axes), tuple(rules), k, start, end


def capabilities(problem):
    try:
        if _is_word(problem):
            _word_source(problem)
            return ["creative.rank.word"]
        _, _, goal, _, _ = _parse(problem)
        kinds = {r["type"] for r in problem["relations"]}
        return [c["id"] for c in CAPABILITIES if c["target_type"] == goal and c["relation_type"] in kinds]
    except (ValueError, TypeError, KeyError, IndexError):
        return []


class _Stop(Exception):
    pass


@dataclass
class Meter:
    cap: int
    used: int = 0

    def tick(self):
        if self.used >= self.cap:
            raise _Stop
        self.used += 1


def _successor(rule, x):
    M, b, _ = rule
    return tuple(_dot(a,x)+bi for a,bi in zip(M,b))


def _difference(w, rule):
    # w(x)-w(Mx+b) = c.(x-g) + delta(g). Global, not sample-based.
    M, b, g = rule
    c = tuple(w[j]-sum(w[i]*M[i][j] for i in range(len(w))) for j in range(len(w)))
    return c, _dot(c,g)-_dot(w,b)


def _witness(w, rule, c, margin):
    # An actual enabled edge where the proposal increases rather than decreases.
    x = list(rule[2])
    if margin >= 0:
        j = next(j for j in range(len(w)) if c[j] < 0)
        x[j] += margin//(-c[j])+1
    y = _successor(rule,x)
    assert _dot(w,x) < _dot(w,y)
    return tuple(x),y


def _positive_vectors(d, n):
    if d == 1:
        yield (n,)
    else:
        for a in range(n,-1,-1):
            for tail in _positive_vectors(d-1,n-a):
                yield (a,)+tail


def _directions(d, signed=False, units_only=False):
    # Enumerates compositions, not a Cartesian box. Grammar: coords, scale, plus.
    for size in range(1, 2 if units_only else MAX_NORM+1):
        for a in _positive_vectors(d, size):
            if gcd(*a) != 1:
                continue
            if not signed:
                yield a
            else:
                for signs in product(*((1,-1) if x else (1,) for x in a)):
                    yield tuple(x*s for x,s in zip(a,signs))


def _expression(w, names):
    parts = [{"op":"scale","scalar":x,"arg":{"op":"coord","name":n}}
             for x,n in zip(w,names) if x]
    return parts[0] if len(parts) == 1 else {"op":"sum","args":parts}


@dataclass(frozen=True)
class Hole:
    """Unresolved parameter to the lex_extend higher-order proof combinator."""
    pending: tuple
    depth: int

    def specialize(self, discharged):
        return Hole(tuple(i for i in self.pending if i not in discharged), self.depth+1)


def _null_vectors(d, rules, meter):
    # The invariant equations are gen(col(I-M)) and b. RREF gives a complete
    # rational basis, normalized to primitive integer forms; no search bound on
    # values in states. Called only for a conservation obligation.
    constraints = []
    for M,b,g in rules:
        for j in range(d):
            constraints.append(tuple(int(i == j)-M[i][j] for i in range(d)))
        constraints.append(b)
    A = [list(map(Fraction,v)) for v in dict.fromkeys(constraints) if any(v)]
    pivots = []
    for j in range(d):
        n = len(pivots)
        pick = next((i for i in range(n,len(A)) if A[i][j]),None)
        if pick is None:
            continue
        meter.tick()
        A[n],A[pick] = A[pick],A[n]
        a = A[n][j]
        A[n] = [v/a for v in A[n]]
        for i in range(len(A)):
            if i != n and A[i][j]:
                meter.tick()
                f = A[i][j]
                A[i] = [x-f*y for x,y in zip(A[i],A[n])]
        pivots.append(j)
    for free in range(d):
        if free in pivots:
            continue
        v = [Fraction(0)]*d
        v[free] = Fraction(1)
        for i,j in enumerate(pivots):
            v[j] = -A[i][free]
        den = lcm(*(a.denominator for a in v))
        vals = [int(a*den) for a in v]
        mag = gcd(*vals)
        yield tuple(a//mag for a in vals)


def verify_candidate(problem, certificate):
    """Replay separately from search, directly over the *original* affine maps.

    Checks all transitions at the corner of the guard orthant and all of its
    positive basis rays. Since every expression is affine these are sufficient,
    in contrast to a finite exploration of reachable states.
    """
    try:
        if _is_word(problem):
            return _word_verify(problem,certificate)
        axes, rules, goal, start, end = _parse(problem)
        d = len(axes)
        _require(type(certificate) is dict, "certificate required")
        if goal == "termination":
            _require(set(certificate) == {"kind","rows"} and certificate["kind"] == "lexicographic_ranking", "rank")
            rows = certificate["rows"]
            _require(type(rows) is list and 1 <= len(rows) <= len(rules), "rank depth")
            weights = [_vec(w, d, bound=PROOF_BOUND, nat=True) for w in rows]
            _require(all(any(w) for w in weights), "vacuous form")
        else:
            _require(set(certificate) == {"kind","row"} and certificate["kind"] in (
                "conservation_separator","monotone_separator"), "separator")
            weights = [_vec(certificate["row"], d, bound=PROOF_BOUND)]
            _require(_dot(weights[0],start) != _dot(weights[0],end), "no separation")
            if certificate["kind"] == "monotone_separator":
                _require(_dot(weights[0],start) < _dot(weights[0],end), "wrong orientation")
        active = set(range(len(rules)))
        for w in weights:
            discharged = set()
            for i in sorted(active):
                rule = rules[i]
                x = rule[2]
                corner = _dot(w,x)-_dot(w,_successor(rule,x))
                slopes = []
                for j in range(d):
                    y = tuple(v+int(k==j) for k,v in enumerate(x))
                    slopes.append(_dot(w,y)-_dot(w,_successor(rule,y))-corner)
                if certificate["kind"] == "conservation_separator":
                    _require(not any(slopes) and corner == 0, "not conserved")
                else:
                    _require(corner >= 0 and min(slopes) >= 0, "increase allowed")
                    if corner >= 1:
                        discharged.add(i)
            if goal == "termination":
                _require(bool(discharged), "unused component")
                active -= discharged
        return goal != "termination" or not active
    except (TypeError, ValueError, KeyError, IndexError, OverflowError):
        return False


def discover(problem, *, budget=512, ablate=()):
    """Bounded goal-directed synthesis: closed proof or typed unresolved holes.

    Work units are candidate or row/rule tests and row operations, not tokens,
    seconds or CPU instructions. Input and certificate sizes are hard capped.
    """
    _require(type(budget) is int and 0 <= budget <= 10**8,"invalid budget")
    if _is_word(problem):
        return _word_discover(problem,budget,ablate)
    m = Meter(budget)
    log = {"concepts":[],"lemmas":[],"strategy":[],"counterexamples":[],
           "pruned_by_reused_counterexample":0,"hypothesis_status":"explicit",
           "provenance":"built-in typed grammar; expressions, coefficients and residual branch sequence synthesized per goal"}
    def reply(cert=None, reason="", holes=None):
        checked = False
        program = None
        if cert is not None:
            expressions = [c["definition"] for c in log["concepts"]]
            if cert["kind"] == "lexicographic_ranking":
                program = make_lex_prefix(expressions,{"op":"closed"})
            else:
                program = {"op":"separate_by_conservation" if cert["kind"] == "conservation_separator"
                           else "separate_by_nonincrease","measure":expressions[0]}
            log["proof_program"] = program
            replay = run_program(problem,program)
            checked = replay.get("verified") is True and replay.get("certificate") == cert
        if cert is not None and not checked:
            reason = "independent replay failed"
        return {"status":"verified" if checked else "open","verified":checked,
                "work_used":m.used,"certificate":cert if checked else None,
                "reason":reason,"program":program,"unresolved_holes":holes or [],"local_theory":log}
    try:
        names,rules,goal,src,dst = _parse(problem)
    except (TypeError,ValueError,KeyError,IndexError) as exc:
        return reply(reason=str(exc))
    d = len(names)
    disabled = frozenset(ablate)
    h = Hole(tuple(range(len(rules))),0)
    if "synthesis" in disabled or "concepts" in disabled or "creativity" in disabled:
        return reply(reason="concept synthesis disabled",holes=[{"type":goal,"pending":list(h.pending)}])
    rows = []
    def newconcept(w,typ):
        log["concepts"].append({"definition":_expression(w,names),"type":typ,
                               "coefficients":list(w),"nontrivial":any(w)})
    try:
        if goal == "unreachable" and "elimination" not in disabled:
            for w in _null_vectors(d,rules,m):
                m.tick()
                if _dot(w,src) != _dot(w,dst):
                    newconcept(w,"State -> Int")
                    log["lemmas"].append({"claim":"conserved_on_all_steps","steps":list(h.pending)})
                    log["strategy"] = ["derive_affine_constraints","synthesize_linear_functional","compose_invariance_induction","contradict_endpoint_value"]
                    return reply({"kind":"conservation_separator","row":list(w)})
        while h.pending:
            evidence = []
            found = False
            for w in _directions(d,goal == "unreachable","coordinates_only" in disabled):
                m.tick()
                if goal == "unreachable" and _dot(w,src) >= _dot(w,dst):
                    continue
                if "cegis" not in disabled and any(_dot(w,delta) < 0 for delta in evidence):
                    log["pruned_by_reused_counterexample"] += 1
                    continue
                strict, margins = [], []
                ok = True
                for i in h.pending:
                    m.tick()
                    c,k = _difference(w,rules[i])
                    if k < 0 or min(c) < 0:
                        x,y = _witness(w,rules[i],c,k)
                        delta = tuple(a-b for a,b in zip(x,y))
                        if "cegis" not in disabled and delta not in evidence and len(evidence) < 64:
                            evidence.append(delta)
                        if len(log["counterexamples"]) < 12:
                            log["counterexamples"].append({"rejected":list(w),"rule":i,"from":list(x),"to":list(y),"hole_depth":h.depth})
                        ok = False
                        break
                    margins.append({"rule":i,"minimum_decrease":k,"orthant_slopes":list(c)})
                    if k:
                        strict.append(i)
                if not ok:
                    continue
                if goal == "unreachable":
                    newconcept(w,"State -> Int")
                    log["lemmas"].append({"claim":"nonincrease_on_all_steps","evidence":margins})
                    log["strategy"]=["invent_potential","induct_over_step_sequence","contradict_larger_endpoint"]
                    return reply({"kind":"monotone_separator","row":list(w)})
                if not strict or (disabled.intersection({"composition","theory"}) and len(strict) != len(h.pending)):
                    continue
                newconcept(w,"State -> Nat")
                log["lemmas"].append({"claim":"weak_on_residual_strict_on_subset","evidence":margins,
                                      "discharged_rules":strict})
                log["strategy"].append({"op":"lex_extend","rank":len(rows),"input_hole":list(h.pending),
                                        "residual_hole":[i for i in h.pending if i not in strict]})
                rows.append(list(w))
                h = h.specialize(set(strict))
                found = True
                break
            if not found:
                return reply(reason="no closing term in bounded grammar",holes=[{"type":goal,"pending":list(h.pending)}])
        log["strategy"].append({"op":"well_founded_lex_product","dimension":len(rows)})
        return reply({"kind":"lexicographic_ranking","rows":rows})
    except _Stop:
        return reply(reason="work budget exhausted",holes=[{"type":goal,"pending":list(h.pending)}])


def _compile_form(node, axes):
    """Compile a bounded expression over named coordinates to its exact coefficients."""
    fuel=[64]
    def visit(e, depth):
        fuel[0] -= 1
        _require(fuel[0]>=0 and depth<=12 and type(e) is dict, "expression bound/type")
        op=e.get("op")
        if op=="coord" and set(e)=={"op","name"}:
            _require(e["name"] in axes,"unbound coordinate")
            return tuple(int(e["name"]==n) for n in axes)
        if op=="sum" and set(e)=={"op","args"}:
            a=e["args"]
            _require(type(a) is list and 1<=len(a)<=16,"sum arity")
            parts=[visit(v,depth+1) for v in a]
            out=tuple(sum(col) for col in zip(*parts))
        elif op=="scale" and set(e)=={"op","scalar","arg"}:
            c=e["scalar"]
            _require(type(c) is int and c.bit_length()<=PROOF_BOUND,"invalid scalar")
            out=tuple(c*v for v in visit(e["arg"],depth+1))
        else:
            raise ValueError("untyped expression")
        _require(all(v.bit_length()<=PROOF_BOUND for v in out),"coefficient overflow")
        return out
    return visit(node,0)


def make_lex_prefix(functions, continuation=None):
    """Higher-order constructor: functions and a continuation are typed ASTs.

    A caller can pass a term with holes and use a returned residual obligation
    to synthesize or specialize the tail. No evaluated Python/source strings.
    """
    _require(type(functions) is list and len(functions)<=MAX_RULES,"too many components")
    term = {"op":"hole","type":"rank_program"} if continuation is None else continuation
    for f in reversed(functions):
        term={"op":"lex_extend","measure":f,"continuation":term}
    return term


def run_program(problem, program):
    """Interpret a typed reasoning program; open holes are *never* proof.

    Lower each mathematical function to a row, replay what it discharges, then
    call the independent original-goal verifier only for closed programs.
    """
    try:
        if _is_word(problem):
            r=run_program(_word_abstract(problem),program)
            if not r.get("verified"): return r
            c={"kind":"contextual_word_ranking","rows":r["certificate"]["rows"]}
            _require(_word_verify(problem,c),"source word replay failed")
            return {"status":"verified","verified":True,"certificate":c}
        names,rules,goal,_,_=_parse(problem)
        _require(type(program) is dict,"invalid argument")
        if goal=="termination":
            p=program
            remaining=set(range(len(rules)))
            rows=[]
            while p.get("op")=="lex_extend":
                _require(len(rows)<len(rules) and set(p)=={"op","measure","continuation"},"invalid lex constructor")
                w=_compile_form(p["measure"],names)
                _require(w and min(w)>=0 and any(w),"not a nonconstant Nat measure")
                kill=set()
                for i in remaining:
                    c,m=_difference(w,rules[i])
                    _require(min(c)>=0 and m>=0,"rank weak-decrease hypothesis fails")
                    if m>0:
                        kill.add(i)
                _require(bool(kill),"vacuous intermediate lemma")
                remaining-=kill
                rows.append(list(w))
                p=p["continuation"]
                _require(type(p) is dict,"bad continuation type")
            if p=={"op":"hole","type":"rank_program"}:
                return {"status":"open","verified":False,"pending":sorted(remaining),
                        "missing_type":"rank_program" if remaining else "well_founded_base"}
            _require(p=={"op":"closed"} and not remaining,"unclosed program")
            cert={"kind":"lexicographic_ranking","rows":rows}
        else:
            _require(set(program)=={"op","measure"} and program["op"] in (
                "separate_by_conservation","separate_by_nonincrease"), "expected invariant program")
            w=_compile_form(program["measure"],names)
            cert={"kind":"conservation_separator" if program["op"]=="separate_by_conservation" else "monotone_separator",
                  "row":list(w)}
        _require(verify_candidate(problem,cert),"replay rejected program")
        return {"status":"verified","verified":True,"certificate":cert}
    except (ValueError,TypeError,KeyError,IndexError):
        return {"status":"invalid","verified":False}


def specialize_program(program, renaming, problem):
    """Type-preserving alpha-transport, followed by replay of the new target.

    The same strategy syntax is not proof of equivalence of two problems.
    A rejected transfer is returned, never installed as knowledge.
    """
    _require(type(renaming) is dict and len(renaming)<=MAX_DIM and all(
        type(a) is str and type(b) is str for a,b in renaming.items()) and
        len(set(renaming.values()))==len(renaming),"expected injective renaming")
    fuel=[4096]
    def rename(v,depth):
        fuel[0]-=1
        _require(depth<100 and fuel[0]>=0,"program bound")
        if type(v) is dict:
            if v.get("op")=="coord" and set(v)=={"op","name"}:
                _require(v["name"] in renaming,"missing binding")
                return {"op":"coord","name":renaming[v["name"]]}
            return {k:rename(x,depth+1) for k,x in v.items()}
        if type(v) is list:
            return [rename(x,depth+1) for x in v]
        return v
    specialized=rename(program,0)
    return {"program":specialized,**run_program(problem,specialized)}


def _is_word(p):
    if type(p) is not dict or type(p.get("target")) is not dict or type(p.get("objects")) is not dict:
        return False
    n=p["target"].get("on")
    obj=p["objects"].get(n) if type(n) is str else None
    return type(obj) is dict and obj.get("type")=="finite_alphabet"


def _word_source(p):
    """A rule replaces lhs by rhs in *any* two-sided finite-word context."""
    _require(type(p) is dict and not (set(p)-{"kind","objects","relations","target","assumptions"})
             and p.get("kind","structural")=="structural" and p.get("assumptions",[])==[],
             "unknown word semantics")
    g=p["target"]; n=g["on"]
    _require(g=={"type":"termination","on":n},"only contextual termination is supported")
    obj=p["objects"][n]
    _require(set(obj)=={"type","symbols"} and obj["type"]=="finite_alphabet","bad alphabet")
    syms=obj["symbols"]
    _require(type(syms) is list and 1<=len(syms)<=MAX_DIM and all(type(x) is str and 0<len(x)<=100 for x in syms)
             and len(set(syms))==len(syms),"invalid alphabet")
    rs=p["relations"]
    _require(type(rs) is list and len(rs)==1 and type(rs[0]) is dict and
             set(rs[0])=={"on","type","pairs"} and rs[0]["on"]==n and
             rs[0]["type"]=="substring_rewrite_rules", "expected one complete rewrite system")
    pairs=rs[0]["pairs"]
    _require(type(pairs) is list and 1<=len(pairs)<=MAX_RULES,"rule bound")
    out=[]
    for q in pairs:
        _require(type(q) is dict and set(q)=={"lhs","rhs"},"explicit oriented word rule required")
        lhs,rhs=q["lhs"],q["rhs"]
        _require(type(lhs) is list and type(rhs) is list and 1<=len(lhs)<=128 and len(rhs)<=128
                 and all(s in syms for s in lhs+rhs), "invalid finite word")
        out.append((lhs,rhs))
    return n,syms,out


def _word_abstract(p):
    n,syms,rules=_word_source(p)
    ds=[[b.count(s)-a.count(s) for s in syms] for a,b in rules]
    # Counts need not characterize applicability: use an over-approximation.
    # We transfer termination in the direction abstract -> source only.
    return {"objects":{n:{"type":"nonnegative_lattice","axes":syms}},
            "relations":[{"on":n,"type":"translation_steps","deltas":ds}],"target":p["target"]}


def _word_verify(p, c):
    """Direct check on original words, not on the compiled counter system."""
    try:
        _,syms,rules=_word_source(p)
        _require(type(c) is dict and set(c)=={"kind","rows"} and c["kind"]=="contextual_word_ranking","bad certificate")
        rows=c["rows"]
        _require(type(rows) is list and 1<=len(rows)<=len(rules),"word rank depth")
        val=[dict(zip(syms,_vec(r,len(syms),bound=PROOF_BOUND,nat=True))) for r in rows]
        for a,b in rules:
            left=tuple(sum(w[s] for s in a) for w in val)
            right=tuple(sum(w[s] for s in b) for w in val)
            if not left>right:
                return False
        # Surrounding words add the same vector to both sides. >lex is
        # translation invariant and well-founded on N^depth.
        return True
    except (IndexError,ValueError,TypeError,KeyError):
        return False


def _word_discover(p,budget,ablate):
    base={"status":"open","verified":False,"work_used":0,"certificate":None,"unresolved_holes":[],"local_theory":{}}
    try:
        abstract=_word_abstract(p)
    except (TypeError,KeyError,ValueError,IndexError) as exc:
        return dict(base,reason=str(exc))
    if set(ablate)&{"reformulation","transfer"}:
        return dict(base,reason="letter-count transfer disabled")
    cost=len(abstract["relations"][0]["deltas"])
    if cost>budget:
        return dict(base,reason="budget exhausted compiling original rules",work_used=budget)
    out=discover(abstract,budget=budget-cost,ablate=ablate)
    out["work_used"]+=cost
    out["local_theory"]["transfer"]={"map":"letter-count homomorphism","direction":"abstract termination implies contextual word termination",
        "overapproximation":True,"equivalence_claimed":False,"abstract_rule_deltas":abstract["relations"][0]["deltas"]}
    if out["verified"]:
        c={"kind":"contextual_word_ranking","rows":out["certificate"]["rows"]}
        ok=_word_verify(p,c)
        out.update(status="verified" if ok else "open",verified=ok,certificate=c if ok else None)
    return out
