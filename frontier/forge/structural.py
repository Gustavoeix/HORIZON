"""Structural proof obligations over supplied typed objects and named relations.

The input is a mathematical interpretation supplied by the caller, not one
inferred from prose. An operator has a typed signature, one bound focus, and
a mathematical replay kernel. Names of user objects never select operators.
Conjunctions combine results from different fragments, sharing exact goals.
"""
from __future__ import annotations

from collections import deque
from fractions import Fraction
import importlib
import json
from time import perf_counter_ns

from .ir import digest, wire

# Module paths are a closed installation manifest, never supplied by a packet.
# A small lexical index of typed *conclusions*, not a list of solutions.
# Only matching providers are imported for a goal. The provider still checks
# the full subject/relation signature, and PROOF still replays the evidence.
# capability_catalog and the registry consistency test enumerate all targets.
PROVIDERS = {
    "creative": frozenset(("termination", "unreachable")),
    "reform51": frozenset(("first_hit_probability", "first_hit_sequence")),
    "algorithms51": frozenset(("lower_bound", "equivalent_within_cost")),
    "observations": frozenset(("unavoidable_error", "minimum_probe_cost")),
}
_ERR = (ValueError, TypeError, KeyError, IndexError, ArithmeticError, RecursionError)
_MAX_OBJECTS = 96
_SET_ARITY = {"subset": 2, "disjoint": 2, "equal_sets": 2, "nonempty": 1, "empty": 1}
# Universally sound rules of the ordinary theory of sets. Sorts are checked
# separately. No theorem schema or code can be registered by a source packet.
_RULES = {
    "subset_trans": ((("subset","a","b"),("subset","b","c")), ("subset","a","c")),
    "disjoint_sym": ((("disjoint","a","b"),), ("disjoint","b","a")),
    "disjoint_restrict": ((("subset","a","b"),("disjoint","b","c")), ("disjoint","a","c")),
    "empty_sub": ((("subset","a","b"),("empty","b")), ("empty","a")),
    "nonempty_super": ((("nonempty","a"),("subset","a","b")), ("nonempty","b")),
    "disjoint_self_empty": ((("disjoint","a","a"),), ("empty","a")),
    "inclusion_antisym": ((("subset","a","b"),("subset","b","a")), ("equal_sets","a","b")),
    "equal_inclusion_l": ((("equal_sets","a","b"),), ("subset","a","b")),
    "equal_inclusion_r": ((("equal_sets","a","b"),), ("subset","b","a")),
}


def structural_packet(p):
    return type(p) is dict and ("kind" not in p or p.get("kind") == "structural") and any(k in p for k in ("objects","target","relations"))


def _name(x):
    return type(x) is str and 0 < len(x) <= 128


def _validate(p):
    if not structural_packet(p) or set(p) - {"kind","objects","relations","target","assumptions"}:
        raise ValueError("structural packet requires objects, relations, target; unknown fields are not interpreted")
    obs, rels, target = p.get("objects"),p.get("relations"),p.get("target")
    if type(obs) is not dict or not (1 <= len(obs) <= _MAX_OBJECTS):
        raise ValueError("expected 1..96 typed objects")
    for n,v in obs.items():
        if not _name(n) or type(v) is not dict or not _name(v.get("type")):
            raise ValueError("each named object needs a mathematical type")
    if type(rels) is not list or len(rels)>256 or type(p.get("assumptions",[])) is not list or len(p.get("assumptions",[]))>256:
        raise ValueError("bounded lists of defining relations and explicit hypotheses required")
    for r in rels+p.get("assumptions",[]):
        if type(r) is not dict or not _name(r.get("type")) or not _name(r.get("on")) or r["on"] not in obs:
            raise ValueError("unbound object in defining relation or explicit hypothesis")
    todo=[target]
    n=0
    while todo:
        g=todo.pop()
        n+=1
        if n>128 or type(g) is not dict or not _name(g.get("type")):
            raise ValueError("invalid or oversized structural target")
        if g["type"]=="all_of":
            if set(g)!={"type","targets"} or type(g["targets"]) is not list or not 1<=len(g["targets"])<=64:
                raise ValueError("all_of needs 1..64 explicit targets")
            todo.extend(g["targets"])
        elif g["type"]=="compare_exact":
            if set(g)!={"type","left","right","relation"} or g["relation"] not in ("<","<=","=="):
                raise ValueError("compare_exact needs two scalar projections and <, <=, or ==")
            for op in ("left","right"):
                side=g[op]
                if type(side) is not dict or set(side)!={"query","select"} or type(side["select"]) is not dict:
                    raise ValueError("expected query with a typed scalar projection")
                todo.append(side["query"])
        elif not _name(g.get("on")) or g["on"] not in obs:
            raise ValueError("target has an unbound subject")


def _modules(target=None):
    # Bundled dependencies are optional during isolated worktree testing. A
    # broken import inside a present module is a real installation error.
    for name, targets in PROVIDERS.items():
        if target is not None and target not in targets:
            continue
        path=f"{__package__}.{name}"
        try:
            mod=importlib.import_module(path)
        except ModuleNotFoundError as exc:
            if exc.name!=path: raise
            continue
        for sig in getattr(mod,"CAPABILITIES",()):
            yield mod,sig


# Public operator contracts. Signatures are structural and the solver enforces
# the actual conditions; strings in a receipt never admit a proof.
_DESCRIPTIONS = {
    "termination":("Transitions preserve the nonnegative integer lattice under their guards.",
                   "Synthesize an affine or lexicographic rank.", "Every enabled step decreases a well-founded rank."),
    "unreachable":("Initial and final vectors lie in the declared lattice.",
                   "Construct a conserved or monotone linear separator.", "Check initial and final values and every transition."),
    "first_hit_probability":("Positive interior mass; each state reaches a stopping boundary.",
                   "Refine a partition, solve its harmonic equations, lift.", "Recheck stochastic rows and the unique harmonic extension on source states."),
    "first_hit_sequence":("Finite declared relation and valid disjoint stopping sets.",
                   "Build a finite-dimensional recurrence on source/quotient coordinates.", "Recheck initial vectors and the recurrence identity on the original kernel."),
    "lower_bound":("Explicit polynomial with rational coefficients on a bounded nondegenerate box.",
                   "Enclose coefficients, subdivide or synthesize a convex quadratic tangent.", "Replay the cover or tangent; a violating point proves only the negation."),
    "equivalent_within_cost":("Expressions use only the declared rational polynomial operations.",
                   "Compose expressions and search for a less costly representative.", "Independently normalize both polynomials and count tree operations."),
    "unavoidable_error":("Binary labels on finite observations; every supplied mass is nonnegative.",
                   "Match conflicting masses and construct an attaining decision rule.", "Check the lower bound and the exact cost of a decoder on original atoms."),
    "minimum_probe_cost":("Finite weighted sensor observations and explicit distinguishability target.",
                   "Choose observed coordinates and isolate an optimal distinguishing subset.", "Verify both achievable cost and rejection of cheaper sensor subsets."),
}


def capability_catalog():
    rows=[]
    for m,s in _modules():
        hyp,change,check=_DESCRIPTIONS.get(s["target_type"],("Provider-specific guarded contract.","Apply bound operator.","Replay original obligation."))
        rows.append(dict(s,required_hypotheses=[hyp],transformation=change,mathematical_consequence=s["target_type"],verification_obligation=check))
    for name,(body,head) in _RULES.items():
        rows.append({"id":"sets."+name,"object_type":"finite_set","target_type":head[0],
                     "required_hypotheses":[list(x) for x in body],"transformation":"typed inference by shared-variable unification",
                     "mathematical_consequence":list(head),"verification_obligation":"prior source facts with one consistent substitution","cost":1})
    return rows


def _set_atom(d,obs):
    if type(d) is not dict or d.get("type") not in _SET_ARITY:
        raise ValueError("unsupported set predicate")
    pred=d["type"]; keys=("on","other") if _SET_ARITY[pred]==2 else ("on",)
    if set(d)!={"type",*keys}:
        raise ValueError(f"{pred} expects "+",".join(keys))
    values=tuple(d[k] for k in keys)
    if any(not _name(x) or obs.get(x,{}).get("type")!="finite_set" for x in values):
        raise ValueError("set predicate argument is not a declared finite_set")
    return (pred,*values)


def _facts(p):
    out=[]
    for n,o in p["objects"].items():
        if o["type"]=="finite_set":
            if set(o)!={"type"}:
                raise ValueError("symbolic finite_set accepts only its type")
            out.append((("subset",n,n),"reflexive",n))
    for k in ("relations","assumptions"):
        for i,d in enumerate(p.get(k,[])):
            if d["type"] in _SET_ARITY:
                out.append((_set_atom(d,p["objects"]),k,i))
            elif d["on"] in p["objects"] and p["objects"][d["on"]]["type"]=="finite_set":
                raise ValueError("unknown finite_set hypothesis "+d["type"])
    return out


def _unify(pattern,fact,subst=None):
    if len(pattern)!=len(fact) or pattern[0]!=fact[0]: return None
    env=dict(subst or {})
    for var,value in zip(pattern[1:],fact[1:]):
        if var in env and env[var]!=value: return None
        env[var]=value
    return env


def _instantiate(pattern,env):
    return (pattern[0],*(env[x] for x in pattern[1:]))


def _set_discover(p,budget,ablate=()):
    """Agenda joins derived atoms; only proof ancestors are kept in a certificate."""
    target=_set_atom(p["target"],p["objects"]); rows=[]; seen={}; queue=deque(); index={}
    work=0
    def add(atom,rule,refs):
        if "lemma" in ablate and rule in _RULES and atom != target:
            return  # no introduction of intermediate proof facts
        if atom not in seen:
            seen[atom]=len(rows); rows.append([list(atom),rule,refs]); queue.append(atom)
            index.setdefault(atom[0],[]).append(atom)
    # Directed backward relevance is a closure of *predicates*, never a license
    # to assert the target. Each attempted rule join consumes a logical unit.
    active={target[0]}; limit=len(_SET_ARITY)
    for _ in range(limit):
        active.update(x[0] for body,head in _RULES.values() if head[0] in active for x in body)
    rules=[(r,b,h) for r,(b,h) in _RULES.items() if h[0] in active]
    if "theory" in ablate:
        # Only same-predicate primitive closure survives; no transfer among
        # subset, disjointness, equality, emptiness, or existential witnesses.
        rules=[(r,b,h) for r,b,h in rules if all(x[0]==h[0] for x in b)]
    for a,rule,ref in _facts(p):
        if a[0] in active:
            if work>=budget: break
            work+=1; add(a,rule,ref)
    while queue and target not in seen and work<budget:
        a=queue.popleft()
        for rule,body,head in rules:
            for hot,pat in enumerate(body):
                env=_unify(pat,a)
                if env is None: continue
                if len(body)==1:
                    if work>=budget: break
                    work+=1; add(_instantiate(head,env),rule,[seen[a]])
                else:
                    other=1-hot
                    for b in tuple(index.get(body[other][0],())):
                        if work>=budget: break
                        work+=1; full=_unify(body[other],b,env)
                        if full is None: continue
                        refs=[None,None]; refs[hot]=seen[a];refs[other]=seen[b]
                        add(_instantiate(head,full),rule,refs)
                        if target in seen: break
                if target in seen or work>=budget: break
            if target in seen or work>=budget: break
    if target not in seen:
        return dict(status="open",work_used=work,reason=("budget exhausted" if work==budget else "no derivation from the explicit set hypotheses and supported rules"))
    keep=set(); todo=[seen[target]]
    while todo:
        i=todo.pop()
        if i in keep: continue
        keep.add(i); _,rule,refs=rows[i]
        if rule in _RULES: todo.extend(refs)
    ids={k:j for j,k in enumerate(sorted(keep))}
    proof=[[rows[k][0],rows[k][1],([ids[z] for z in rows[k][2]] if rows[k][1] in _RULES else rows[k][2])] for k in sorted(keep)]
    return dict(status="verified",work_used=work,certificate={"steps":proof},result={"entailed":True,"derivation_steps":len(proof)})


def _set_replay(p,c):
    if type(c) is not dict or set(c)!={"steps"} or type(c["steps"]) is not list or not 1<=len(c["steps"])<=8192: return False
    obs=p["objects"]; target=_set_atom(p["target"],obs); givens={(rule,ref):a for a,rule,ref in _facts(p)}
    facts=[]
    for step in c["steps"]:
        if type(step) is not list or len(step)!=3: return False
        raw,rule,refs=step
        if type(raw) is not list or not all(_name(x) for x in raw) or type(rule) is not str: return False
        atom=tuple(raw)
        if rule in ("relations","assumptions","reflexive"):
            if type(refs) is not (str if rule=="reflexive" else int) or givens.get((rule,refs))!=atom:return False
        else:
            if rule not in _RULES or type(refs) is not list: return False
            body,head=_RULES[rule]
            if len(body)!=len(refs): return False
            env={}
            for pat,i in zip(body,refs):
                if type(i) is not int or not 0<=i<len(facts):return False
                env=_unify(pat,facts[i],env)
                if env is None:return False
            if _instantiate(head,env)!=atom:return False
        facts.append(atom)
    return facts[-1]==target

def _possibilities(p):
    """Unify the focus variable in the goal with the subject of a relation.

    Each provider's subject has precisely one defining dynamics/incidence
    relation. Never choose whichever of two incompatible definitions is easier.
    In contrast, set relations have open-world hypothesis semantics and compose.
    """
    g=p["target"]; focus=g["on"]; typ=p["objects"][focus]["type"]; pred=g["type"]
    matches=[]; gaps=[]; known_targets=[]
    if typ=="finite_set" and pred in _SET_ARITY:
        _set_atom(g,p["objects"])
        matches.append((1,"compose_set_hypotheses",None,{"on":focus,"relation_index":None}))
    definitions=[(i,r) for i,r in enumerate(p["relations"]) if r["on"]==focus]
    for mod,s in _modules(pred):
        if s["target_type"]!=pred: continue
        known_targets.append(s)
        if typ!=s["object_type"]:continue
        candidates=[(i,r) for i,r in definitions if r["type"]==s["relation_type"]]
        if not candidates:
            gaps.append(f"{s['id']} needs relation {s['relation_type']} on {focus}")
        elif len(definitions)!=1:
            gaps.append(f"{focus} has ambiguous/additional defining relations; {s['id']} requires one complete relation")
        elif any(a["on"]==focus for a in p.get("assumptions",[])):
            gaps.append(f"{s['id']} cannot interpret extra hypotheses about {focus}")
        else:
            matches.append((s["cost"],s["id"],mod,{"on":focus,"relation_index":candidates[0][0]}))
    if not matches and not gaps:
        allowed=sorted({s["object_type"] for s in known_targets})
        gaps.append((f"target {pred} needs one of {allowed}, received {typ}" if allowed else f"no replayable operator for target {pred} on object type {typ}"))
    return sorted(matches,key=lambda x:(x[0],x[1])),gaps


def _focus(p,b):
    n,i=b["on"],b["relation_index"]
    return {"objects":{n:p["objects"][n]},"relations":[p["relations"][i]],"target":p["target"]}


def _value(side,child):
    # Projection is by *mathematical meaning*, never caller-controlled access
    # to arbitrary witness coordinates (a floating heuristic is not a scalar).
    q,sel=side["query"],side["select"]
    if not isinstance(child,dict) or child.get("kind")!="capability_derivation":
        raise ValueError("scalar requires a positively certified computation")
    w=child["witness"]
    if q["type"]=="first_hit_probability" and set(sel)=={"state"} and _name(sel["state"]):
        return Fraction(w["values"][sel["state"]])
    if q["type"]=="unavoidable_error" and sel=={"quantity":"minimum_error_mass"}:
        # The source checker replays both a matching lower bound and an
        # achieving decoder; a lower bound alone cannot justify this value.
        if "achieving_decoder" in w:return Fraction(w["lower_bound"])
    raise ValueError("no exact scalar projection of this query for the requested quantity")


def _compare(g,a,b):
    x,y=_value(g["left"],a),_value(g["right"],b)
    holds={"<":x<y,"<=":x<=y,"==":x==y}[g["relation"]]
    return {"left":str(x),"right":str(y),"relation":g["relation"],"holds":holds}


def disproves(cert):
    return type(cert) is dict and cert.get("kind") in {"capability_refutation","structural_refuted_conjunct","structural_comparison_refuted"}


def _countercontext(p, subject_names):
    # A universal statement can be proved under stronger assumptions by
    # weakening. Refuting it is different: a failing point is not a model of
    # arbitrary extra hypotheses. Every ambient object must have been fully
    # defined and checked by the relevant constructive provider(s).
    return not p.get("assumptions") and set(subject_names)==set(p["objects"])


def _replay(p,cert):
    if type(cert) is not dict or cert.get("problem_key")!=digest(p):return False
    g=p["target"]
    if g["type"]=="compare_exact":
        if set(cert)!={"kind","problem_key","children"} or cert["kind"] not in {"structural_comparison","structural_comparison_refuted"}:return False
        keys=[digest(g[x]["query"]) for x in ("left","right")]; cs=cert["children"]
        if type(cs) is not dict or set(cs)!=set(keys):return False
        for k,x in zip(keys,("left","right")):
            if disproves(cs[k]) or not _replay(dict(p,target=g[x]["query"]),cs[k]):return False
        holds=_compare(g,cs[keys[0]],cs[keys[1]])["holds"]
        if not holds and not _countercontext(p,[g[x]["query"].get("on") for x in ("left","right")]):return False
        return holds != disproves(cert)
    if g["type"]=="all_of":
        if cert.get("kind")=="structural_refuted_conjunct":
            if set(cert)!={"kind","problem_key","target","child"} or not disproves(cert["child"]):return False
            return any(digest(x)==cert["target"] and _replay(dict(p,target=x),cert["child"]) for x in g["targets"])
        if set(cert)!={"kind","problem_key","children"} or cert["kind"]!="structural_conjunction":return False
        cs=cert["children"]; groups={digest(x):x for x in g["targets"]}
        return type(cs) is dict and set(cs)==set(groups) and all(not disproves(cs[k]) and _replay(dict(p,target=x),cs[k]) for k,x in groups.items())
    if set(cert)!={"kind","problem_key","operator","binding","witness"} or cert["kind"] not in ("capability_derivation","capability_refutation"):return False
    for _,ident,mod,b in _possibilities(p)[0]:
        if ident!=cert["operator"] or wire(b)!=wire(cert["binding"]):continue
        false_witness=(mod is not None and mod.__name__.endswith(".algorithms51") and type(cert["witness"]) is dict and cert["witness"].get("kind")=="rational_box_counterexample_v1")
        if false_witness != disproves(cert):return False
        if false_witness and not _countercontext(p,[b["on"]]):return False
        if mod is None:return _set_replay(p,cert["witness"])
        return mod.verify_candidate(_focus(p,b),cert["witness"]) is True
    return False


def replay(p,cert):
    try:
        _validate(p); return {"accepted":_replay(p,cert),"polarity":"refutation" if disproves(cert) else "proof","scope":"target under exactly the supplied structural interpretation"}
    except _ERR as e:
        return {"accepted":False,"reason":str(e)[:256]}


def _off(mod,ablate):
    if "structural" in ablate:return True
    tag=mod.__name__.rsplit(".",1)[-1] if mod is not None else "sets"
    keys={"sets":set(), "creative":{"synthesis"}, "reform51":{"reformulation"}, "observations":{"library","historical"}}
    return bool(keys.get(tag,set()) & set(ablate))


def research_structural(problem,*,budget,ablate=(),library=None,learn=False,evaluation=True):
    start=perf_counter_ns();p=json.loads(wire(problem))
    key=digest(p); work=checks=check_ns=0
    events=[]; gaps=[];memo={}; results={}; calls=set(); attempted=0
    try:
        _validate(p)
    except _ERR as e:
        gaps.append(str(e)[:256])
    def solve(g):
        nonlocal work,checks,check_ns,attempted
        k=digest(g);calls.add(k)
        if k in memo:return memo[k]
        if work>=budget:
            gaps.append("logical work budget exhausted");return None
        sub=dict(p,target=g); pk=digest(sub)
        if g["type"]=="compare_exact":
            work+=1;attempted+=1
            if "structural" in ablate:
                gaps.append("exact comparison composition disabled");return None
            left=g["left"]["query"];right=g["right"]["query"]
            a=solve(left);b=solve(right)
            if a is None or b is None:
                gaps.append("exact comparison lacks a certified operand");return None
            answer=_compare(g,a,b)
            cert={"kind":"structural_comparison" if answer["holds"] else "structural_comparison_refuted",
                  "problem_key":pk,"children":{digest(left):a,digest(right):b}}
            t=perf_counter_ns();ok=_replay(sub,cert);check_ns+=perf_counter_ns()-t;checks+=1
            if not ok:raise ValueError("exact comparison lacks a full ambient countermodel or failed independent replay")
            memo[k]=cert;results[k]=answer
            events.append({"action":"compare_replayed_scalars","obligation":pk,"premises":sorted(cert["children"]),
                           "status":"verified" if answer["holds"] else "refuted","work":1})
            return cert
        if g["type"]=="all_of":
            work+=1; attempted+=1
            cs={}
            for q in g["targets"]:
                cq=solve(q)
                if cq is not None and disproves(cq):
                    cert={"kind":"structural_refuted_conjunct","problem_key":pk,"target":digest(q),"child":cq}
                    t=perf_counter_ns();ok=_replay(sub,cert);check_ns+=perf_counter_ns()-t;checks+=1
                    if not ok:raise ValueError("conjunct refutation replay failed")
                    memo[k]=cert;results[k]={"holds":False,"refuted_conjunct":digest(q)}
                    return cert
                if cq is not None:cs[digest(q)]=cq
            if len(cs)!=len({digest(q) for q in g["targets"]}):
                gaps.append("not every requested subgoal has an independent certificate")
                return None
            cert={"kind":"structural_conjunction","problem_key":pk,"children":cs}
            t=perf_counter_ns(); ok=_replay(sub,cert);check_ns+=perf_counter_ns()-t;checks+=1
            if not ok:raise ValueError("conjunction replay failed")
            events.append({"action":"conjunction","obligation":pk,"verified_children":len(cs),"work":1})
            memo[k]=cert;results[k]={"verified_children":len(cs)}
            return cert
        routes,missing=_possibilities(sub)
        diagnostics=list(missing); tried=0
        for cost,ident,mod,b in routes:
            if _off(mod,ablate):
                diagnostics.append(f"{ident}: operator disabled by ablation")
                continue
            if work>=budget:break
            before=work;work+=1;attempted+=1;tried+=1
            event={"action":ident,"obligation":pk,"binding":b,"estimated_route_cost":cost,
                   "interpretation_origin":"caller-supplied typed structure",
                   "route_origin":"unification of installed operator signatures",
                   "witness_origin":("composed checked set-rule instances" if mod is None else "generated by bounded installed mathematics") }
            try:
                out=(_set_discover(sub,budget-work,ablate=ablate) if mod is None else
                     mod.discover(_focus(sub,b),budget=budget-work,ablate=tuple(ablate)))
                used=out.get("work_used")
                if type(used) is not int or not 0<=used<=budget-work:raise RuntimeError("provider violated logical work contract")
                work+=used
                c=out.get("certificate")
                if c is not None and out.get("status") in ("verified","proved","refuted"):
                    cert={"kind":("capability_refutation" if out["status"]=="refuted" else "capability_derivation"),"problem_key":pk,"operator":ident,"binding":b,"witness":c}
                    t=perf_counter_ns();ok=_replay(sub,cert);check_ns+=perf_counter_ns()-t;checks+=1
                    if ok:
                        memo[k]=cert;results[k]=out.get("result",out.get("local_theory"))
                        event.update(status="refuted" if disproves(cert) else "verified",work=work-before)
                        for name in ("attribution","method"):
                            if name in out:event[name]=out[name]
                        events.append(event)
                        return cert
                msg=out.get("reason","original target not certified")
                if c is not None and out.get("status")=="refuted":
                    msg="local counterexample does not establish a model of every ambient object and hypothesis"
            except _ERR as exc:
                msg=str(exc)[:256]
            diagnostics.append(f"{ident}: {msg}")
            event.update(status="open",reason=str(msg)[:256],work=work-before);events.append(event)
        if work>=budget:diagnostics.append("logical work budget exhausted")
        gaps.extend(diagnostics)
        return None
    cert=None
    if not gaps:
        try:cert=solve(p["target"])
        except _ERR as exc:gaps.append(str(exc)[:256])
    report={"engine":"FORGE 1.1","status":"refuted" if disproves(cert) else "verified" if cert else "open","problem_key":key,
            "certificate":cert,"result":results.get(digest(p.get("target"))),"trace":events,
            "work":work,"budget":budget,"token_usage":None,
            "counts":{"goals":len(calls),"routes":attempted,"verified":len(memo)},
            "limits":{"partial_not_impossible":True,"tokens_measured":False},
            "interpretation":"supplied typed mathematical structure; natural-language interpretation not performed",
            "verification_calls":checks,"outer_replay_ns":check_ns,"elapsed_ns":perf_counter_ns()-start}
    if cert is None:
        report["open_obligations"]=sorted(calls-set(memo)) or [key]
        if memo:report["verified_subgoals"]=list(sorted(memo))
        report["missing_capabilities"]=list(dict.fromkeys(gaps)) or ["no applicable mathematical capability"]
        report["reason"]=report["missing_capabilities"][0]
    return report

