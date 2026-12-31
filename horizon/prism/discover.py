"""Report invented coordinates, their intrinsic defining term and generalization."""
from frontier.forge import engine
from frontier.forge.concepts import project
from frontier.forge.logic import Fuel,need
from .bridges import investigate


def discover(target=None,budget=1000000,limit=12,text=None,lexicon=None):
    need(type(budget) is int and 0<=budget<=1000000 and type(limit) is int and 0<=limit<=32)
    if text is not None:
        from .semantic import translate
        need(target is None,"supply either a typed target or a source text")
        report = translate(text,lexicon)
        if not report["problem"]:
            return dict(status="needs_review",translation=report,certificate=None)
        target = report["problem"]
        if target["kind"] in ("infinite_avoidance","global_polynomial_sign","avoidance_density"):
            return dict(discover(target,budget,limit),translation=report)
        lines = [r for r in report["statements"] if r["role"]=="lemma"]
        audit = []
        balance = budget
        known = target["axioms"][:]
        # Check each formalized line without assuming the conclusion. The final
        # query below is always replayed against the original assumptions.
        for row in lines:
            obligation = dict(target,axioms=known[:],goal=row["formula"])
            if len(known)>24 or balance<=budget//2:
                audit.append(dict(line=row["line"],status="unchecked"))
                continue
            out = engine.research(obligation,budget=min(100000,balance-budget//2),evaluation=True)
            balance -= out["work"]
            cert = out["certificate"]
            replay = engine.verify(obligation,cert) if cert else {}
            audit.append(dict(line=row["line"],problem=obligation,status=out["status"],certificate=cert))
            if replay.get("accepted") and replay.get("polarity")=="proof":
                known.append(row["formula"])
        result = investigate(target,budget=balance,limit=limit)
        result["work"] += budget-balance
        return dict(result,translation=report,line_audit=audit)
    need(lexicon is None,"a lexicon requires a source text")
    need(type(target) is dict and type(budget) is int and 0<=budget<=1000000)
    if target.get("kind") in ("additive_density","graph_density_bound","uniform_reachability","infinite_avoidance","global_polynomial_sign","avoidance_density"):
        return engine.research(target,budget=budget,evaluation=True)
    if target.get("kind")=="first_order_consequence":
        return investigate(target,budget=budget,limit=limit)
    need(target.get("kind")=="structure_sentence","expected finite structure or quantified consequence")
    result = engine.research(target,budget=budget,evaluation=True)
    result["engine"] = "PRISM 1.1"
    cert = result.get("certificate")
    if not cert or not result.get("replay",{}).get("accepted"):
        return result
    c = cert["receipt"]
    if "coordinates" not in c:
        result["concepts"] = {k:c[k] for k in ("classes","witness","automorphism") if k in c}
        return result
    if c["coordinates"] is None:
        return result
    factors = project(target["structure"],c["coordinates"],Fuel(2000000))
    result["concepts"] = dict(factors=factors,coordinates=c["coordinates"],selector=c["selector"],
        meaning="Two elements are equivalent in coordinate i iff their projection labels agree.")
    code = c["selector"]
    if code and len({node[0] for node in code if len(node)>1})==1 and all(len(v) in (1,3) for v in code):
        problem = dict(kind="selector_family",program=code,operation=code[-1][0])
        general = engine.research(problem,budget=budget-result["work"])
        result["work"] += general["work"]
        if general.get("certificate") and engine.verify(problem,general["certificate"])["accepted"]:
            result["generalization"] = dict(problem=problem,certificate=general["certificate"],
                scope="Separate affine interpretation of the learned syntax. No affine assumption on the input table.")
    return result
