"""Native Codex/ChatGPT adapter. No daemon, model API or autonomous delegation."""

import json, sys, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from logos.morphe import key, wire
from .memory import connect
from .praxis import capabilities, worker, integrity, ROOT

MODES = {
    "LIGHT": 32,
    "ADAPTIVE": 128,
    "DISCOVERY": 512,
    "DEEP RESEARCH": 4096,
    "LEARNING": 256,
    "CERTIFICATION": 4096,
}


def compact(result, full):
    if full:
        return result
    out = {k: v for k, v in result.items() if k not in ("attempts", "events")}
    if isinstance(out.get("cursor"), dict):
        out["cursor"] = dict(
            steps=out["cursor"]["steps"], pending=len(out["cursor"]["front"])
        )
    out["actions"] = [a["action"] for a in result.get("attempts", [])]
    for a in result.get("attempts", []):
        for k, v in a["evidence"].items():
            if k in ("cursor", "nodes", "spent", "size", "root"):
                continue
            out[k] = (
                v if len(wire(v)) <= 700 else dict(hash=key(v), detail="FRONTIER SHOW")
            )
    if len(wire(out.get("open", []))) > 700:
        out["open"] = dict(count=len(out["open"]))
    if out.get("status") in ("open", "suspended"):
        out["handoff"] = "review scope, missing hypotheses or budget"
    return out


def invoke(command, data=None, root=".frontier"):
    d = dict(data or {})
    cmd = command.upper().removeprefix("FRONTIER ").removeprefix("NOUS ")
    if cmd in {"RESEARCH", "RESUME", "STATUS", "VERIFY", "BENCHMARK"} or cmd.startswith("FORGE "):
        from .forge_runtime import handles, dispatch as forge_dispatch
        if handles(cmd, d):
            return forge_dispatch(cmd, d, root)
    if cmd in {"ACTION","U2","DRC","GRID","SPECIALIZE THEORY","THEORY", "CHECK THEORY", "ADMIT THEORY", "RESTORE THEORY", "LIBRARY"}:
        from .theory import dispatch
        return dispatch(cmd, d, root)
    if cmd == "MIGRATE":
        from .migration import migrate

        return migrate(target=root)
    if cmd == "SEARCH":
        d.setdefault("operators", ["search"])
        cmd = "DISCOVER"
    if cmd == "REASON":
        d.setdefault(
            "operators",
            ["deduce", "reverse", "congruence", "egraph", "search", "finite", "ideal"],
        )
        cmd = "DISCOVER"
    requested = cmd
    from . import research37
    if research37.handles(requested, d):
        return research37.dispatch(requested, d)
    from . import research36
    if research36.handles(requested, d):
        return research36.dispatch(requested, d)
    if requested in {"DEEP SEARCH", "DEEP VERIFY", "MATHEMATICAL METHODS", "WEIGHTED CUT",
                     "DISCOVERY LAB", "DISCOVERY REPAIR", "DISCOVERY REPAIR VERIFY", "INFER SEPARATOR", "INFER SEPARATOR VERIFY", "PREMISE AUDIT", "KOSMOS RESEARCH",
                     "RESEARCH LEARN", "RESEARCH EVAL", "PAIDEIA TRACE", "PAIDEIA TRACE REPLAY"} or (
                         requested == "VERIFY" and set(d) & {
                             "methods35_spec", "discovery35_spec", "premise_spec", "weighted_cut_spec"
                         }):
        from .research35 import dispatch
        return dispatch(requested, d)
    if requested in {"DISCOVER", "VERIFY"}:
        contracts = {
            "structure_spec": ("STRUCTURE", "STRUCTURE"),
            "rewrite_spec": ("HEURESIS", "VERIFY"),
            "tiling_spec": ("TILE", "VERIFY"),
            "graph_spec": ("GRAPH INVESTIGATE", "VERIFY"),
            "recursive_spec": ("SYNTHESIZE", "VERIFY"),
            "automata_spec": ("SYNTHESIZE", "VERIFY"),
            "dirichlet_spec": ("TRANSFER", "TRANSFER"),
            "projector_spec": ("TRANSFER", "TRANSFER"),
            "incidence_spec": ("TRANSFER", "TRANSFER"),
            "markov_gluing_spec": ("TRANSFER", "TRANSFER"),
            "power_cycle_spec": ("GRAPH POWER CYCLE", "VERIFY"),
            "reachability_spec": ("TRANSFER", "TRANSFER"),
            "difference_spec": ("SYNTHESIZE", "VERIFY"),
        }
        selected = set(d) & contracts.keys()
        if selected:
            if len(selected) != 1 or set(d) & {"goal", "maps", "graph", "examples", "samples"}:
                raise ValueError("one mathematical contract per request")
            k = next(iter(selected))
            called = contracts[k][requested == "VERIFY"]
            if requested == "VERIFY" and not isinstance(d.get("certificate"), dict):
                raise ValueError("verification requires an actual certificate")
            if requested == "DISCOVER" and "certificate" in d:
                raise ValueError("submit proof evidence only to VERIFY")
            if called != requested:
                return invoke(called, d, root)
    cmd = {
        "LEARN": "LEARNING",
        "ABSTRACT": "ANALOGY",
        "SYNTHESIZE": "DISCOVERY",
        "VERIFY": "CERTIFICATION",
    }.get(cmd, cmd)
    if requested == "PRAXIS VERIFY" or (requested == "PRAXIS" and d.get("backend") in ("auto","portfolio","replay")):
        if len(wire(d)) > 256000 or any(k.startswith("_") for k in d) or d.get("agents"):
            raise ValueError("portfolio payload boundary")
        from .backend_portfolio import invoke_portfolio
        if requested == "PRAXIS VERIFY":
            if not isinstance(d.get("receipt"),dict):
                raise ValueError("verification requires a portfolio receipt")
            d["backend"] = "replay"
        return invoke_portfolio(d)
    if requested == "PLAN GRAPH":
        from .proof_plan import plan
        return plan(d, root, invoke)
    if requested in {"SEMANTIC STATUS", "SEMANTIC TRAIN", "SEMANTIC ROUTE", "SEMANTIC EVALUATE"}:
        from logos.semantic_paideia import dispatch_semantic
        if len(wire(d))>220000 or any(k.startswith("_") for k in d):
            raise ValueError("semantic learning request boundary")
        return dispatch_semantic(requested,d)
    if requested in {"GRAPH POWER CYCLE","VERIFY"} and "power_cycle_spec" in d:
        from logos.power_cycle_witness import solve, verify
        if set(d)-{"power_cycle_spec","budget","certificate","evaluation"} or len(wire(d))>220000:
            raise ValueError("submit only one finite cycle witness contract")
        if requested=="VERIFY":
            if type(d.get("certificate")) is not dict:
                raise ValueError("verification requires evidence")
            return dict(status=verify(d["power_cycle_spec"],d["certificate"]))
        if "certificate" in d:
            raise ValueError("evidence belongs to VERIFY")
        return solve(d["power_cycle_spec"],d.get("budget",12000))
    if requested in {"GRAPH INVESTIGATE","VERIFY"} and "graph_spec" in d:
        from logos.investigation import investigate, replay
        if len(wire(d))>220000 or set(d)-{"graph_spec","budget","certificate","evaluation"}:
            raise ValueError("submit only the bipartite investigation contract")
        if requested=="VERIFY":
            if not isinstance(d.get("certificate"),dict):
                raise ValueError("verification requires a certificate")
            return replay(d["graph_spec"],d["certificate"]) or dict(status="rejected")
        if "certificate" in d:
            raise ValueError("evidence belongs to VERIFY")
        return investigate(d["graph_spec"],d.get("budget",4096))
    if requested in {"TILE","SYNTHESIZE","VERIFY"} and "tiling_spec" in d:
        from logos.tiling_invention import invent_tiling, verify_tiling
        if len(wire(d))>220000 or set(d)-{"tiling_spec","budget","certificate","evaluation","ablate"}:
            raise ValueError("submit only the tiling contract")
        if "synthesis" in d.get("ablate",[]):
            return dict(status="open",obligation="synthesis disabled")
        if requested=="VERIFY":
            if not isinstance(d.get("certificate"),dict):
                raise ValueError("verification requires a certificate")
            return verify_tiling(d["tiling_spec"],d["certificate"],d.get("budget",120000))
        if "certificate" in d:
            raise ValueError("evidence belongs to VERIFY")
        return invent_tiling(d["tiling_spec"],d.get("budget",120000))
    if requested in {"RESEARCH START", "RESEARCH STEP", "RESEARCH STATUS", "RESEARCH REPLAY", "RESEARCH BRANCH", "RESEARCH EXTEND"}:
        from .research_mission import dispatch
        return dispatch(requested, d, root, invoke)
    if requested == "LITERATURE":
        from logos.literature import screen
        if set(d)!={"claim"} or len(wire(d))>30000:
            raise ValueError("literature screening expects one typed scope claim")
        return screen(d["claim"])
    if requested == "TRANSFER" and "markov_gluing_spec" in d:
        from logos.markov_gluing import solve, verify
        if len(wire(d))>220000 or set(d)-{"markov_gluing_spec","budget","certificate","ablate"}:
            raise ValueError("submit only the finite Markov gluing contract")
        if "abstraction" in d.get("ablate",[]):
            return dict(status="open",obligation="abstraction disabled")
        if "certificate" in d:
            if not isinstance(d["certificate"],dict):
                raise ValueError("verification requires evidence")
            return dict(status=verify(d["markov_gluing_spec"],d["certificate"]))
        return solve(d["markov_gluing_spec"],d.get("budget",65536))
    if requested == "TRANSFER" and "incidence_spec" in d:
        from logos.incidence_transfer import solve, verify
        if len(wire(d))>220000 or set(d)-{"incidence_spec","budget","certificate","ablate"}:
            raise ValueError("submit only the incidence transfer contract")
        if "abstraction" in d.get("ablate",[]):
            return dict(status="open", obligation="abstraction disabled")
        if "certificate" in d:
            if not isinstance(d["certificate"],dict):
                raise ValueError("verification requires evidence")
            return dict(status=verify(d["incidence_spec"],d["certificate"]))
        return solve(d["incidence_spec"],d.get("budget",100000))
    if requested == "LEMMA DISCOVER":
        from .lemma_lab import discover
        return discover(d, root, invoke)
    if requested == "ADAPTIVE SESSION":
        from .adaptive_session import run
        return run(d, root, invoke)
    if requested in {"STRATEGY EVOLVE", "STRATEGY ACTIVATE", "STRATEGY ROLLBACK", "STRATEGY STATUS", "STRATEGY RUN"}:
        from .strategy_lab import dispatch
        return dispatch(requested, d, root, invoke)
    if requested in {"KG STORE", "KG QUERY", "KG REPLAY"}:
        from .knowledge_graph import dispatch
        return dispatch(requested, d, root, invoke)
    if requested == "FORMALIZE":
        from logos.formalization import formalize
        if len(wire(d))>256000 or set(d)-{"source","glossary","candidate"} or "source" not in d:
            raise ValueError("submit only text, glossary and optional candidate MIR")
        if "candidate" in d and not isinstance(d["candidate"],dict):
            raise ValueError("candidate correspondence requires a structured proposal")
        return formalize(d["source"], d.get("glossary"), d.get("candidate"))
    if requested == "TRANSFER" and "projector_spec" in d:
        from logos.projector_transfer import solve, verify
        if len(wire(d))>256000 or set(d)-{"projector_spec","budget","certificate","evaluation","ablate"}:
            raise ValueError("submit only the projection transfer contract")
        if "abstraction" in d.get("ablate",[]):
            return dict(status="open",obligation="abstraction disabled")
        if "certificate" in d:
            if not isinstance(d["certificate"],dict):
                raise ValueError("verification requires evidence")
            return dict(status=verify(d["projector_spec"],d["certificate"]))
        return solve(d["projector_spec"],d.get("budget",100000))
    if requested in {"ATTENTION TRAIN", "ATTENTION CALIBRATE", "ATTENTION PREDICT", "ATTENTION EVALUATE"}:
        from importlib.util import find_spec
        if len(wire(d))>240000 or any(k.startswith("_") for k in d):
            raise ValueError("attention request boundary")
        if find_spec("torch") is None:
            return dict(status="unavailable",reason="optional CPU PyTorch is not installed")
        from logos.attentive_policy import dispatch_attentive
        return dispatch_attentive(requested, d)
    if requested in {"CONTINUAL MISSION", "CONTINUAL COMMIT", "CONTINUAL ROLLBACK",
                     "CONTINUAL CURRENT", "CONTINUAL RECOMMEND"}:
        from importlib.util import find_spec
        if requested in {"CONTINUAL MISSION","CONTINUAL COMMIT","CONTINUAL RECOMMEND"} and find_spec("torch") is None:
            return dict(status="unavailable",reason="optional CPU PyTorch is not installed")
        from .intermission_store import dispatch
        return dispatch(requested, d, root)
    if requested in {"CONTINUAL STAGE", "CONTINUAL ACCEPT"}:
        from importlib.util import find_spec
        if len(wire(d))>240000 or any(k.startswith("_") for k in d):
            raise ValueError("continual request boundary")
        if find_spec("torch") is None:
            return dict(status="unavailable",reason="optional CPU PyTorch is not installed")
        from logos.continual import dispatch_continual
        return dispatch_continual(requested, d)
    if requested in {"LEARN METHODS", "LEARN ROUTE"}:
        from .learn_methods import learning, route
        if len(wire(d)) > 256000 or any(k.startswith("_") for k in d):
            raise ValueError("input boundary")
        if d.get("agents"):
            raise PermissionError("this learner is a local component, not an agent")
        return learning(d) if requested == "LEARN METHODS" else route(d, root, invoke)
    if requested in {"RL TRAIN", "RL EVAL"}:
        from logos.proof_reinforcement import train, evaluate
        if len(wire(d)) > 256000 or any(k.startswith("_") for k in d):
            raise ValueError("input boundary")
        if requested == "RL TRAIN":
            if d.get("evaluation"):
                raise PermissionError("held-out data")
            return train(d["cases"], d.get("epochs", 16), d.get("horizon", 16), d.get("seed", 73919),
                         d.get("credit", "terminal"))
        return evaluate(d["cases"], d["policy"], d.get("horizon", 16))
    if requested in {"HOST HANDOFF", "HOST REVIEW"}:
        from .host_protocol import prepare, review_proposal
        if len(wire(d)) > 256000 or any(k.startswith("_") for k in d):
            raise ValueError("input boundary")
        return prepare(d) if requested == "HOST HANDOFF" else review_proposal(d, invoke)
    if requested in {"PLAN", "CYCLE", "MEMORIZE", "RECALL", "COMPRESS", "META REVIEW", "DISTILL", "CONJECTURES", "STRATEGY TRIAL", "KNOWLEDGE"}:
        from . import research

        if len(wire(d)) > 256000 or any(k.startswith("_") for k in d):
            raise ValueError("input boundary")
        if d.get("agents"):
            raise PermissionError("use a trusted host bridge")
        if requested == "PLAN":
            return research.plan(d)
        if requested == "CYCLE":
            return research.cycle(d, root, invoke)
        if requested == "META REVIEW":
            return research.review(d["result"])
        if requested == "COMPRESS":
            return research.compress(d, invoke)
        if requested == "DISTILL":
            return research.distill(d, invoke)
        if requested == "CONJECTURES":
            return research.conjectures(d, invoke)
        if requested == "STRATEGY TRIAL":
            return research.compare_strategies(d, invoke)
        if requested == "KNOWLEDGE":
            return research.knowledge(d, root)
        return research.fragments(requested, d, root, invoke)
    if requested == "TRANSFER" and "dirichlet_spec" in d:
        if len(wire(d)) > 256000 or set(d) - {"dirichlet_spec", "budget", "certificate", "evaluation", "ablate"}:
            raise ValueError("submit only the Dirichlet transfer specification and its options")
        if "abstraction" in d.get("ablate", []):
            return dict(status="open", obligation="abstraction disabled")
        from logos.dirichlet_transfer import solve, verify
        if "certificate" in d:
            return dict(status=verify(d["dirichlet_spec"],d["certificate"]))
        return solve(d["dirichlet_spec"],d.get("budget",10000))
    if requested in {"STRUCTURE", "PRAXIS"} or (
        requested == "TRANSFER" and "reachability_spec" in d
    ):
        if len(wire(d)) > 256000 or any(k.startswith("_") for k in d):
            raise ValueError("input boundary")
        if d.get("agents"):
            raise PermissionError("use a trusted host bridge")
        if requested == "PRAXIS":
            from .optional_math import invoke_backend

            fields = {
                "polynomial_gcd": {"a", "b"},
                "permutation_order": {"permutation"},
                "graph_distance": {"vertices", "edges", "source", "target"},
                "independent_set": {"vertices", "edges"},
                "bounded_linear_witness": {"lower", "upper", "rows"},
            }
            op = d.get("operation")
            if not isinstance(op, str) or set(d) - (
                fields.get(op, set()) | {"operation", "backend", "seconds"}
            ):
                raise ValueError("submit only the selected backend task")
            return invoke_backend(d)
        spec_key = "structure_spec" if requested == "STRUCTURE" else "reachability_spec"
        if set(d) - {spec_key, "budget", "certificate", "full", "evaluation", "ablate"}:
            raise ValueError("submit only the typed specification and verification options")
        if requested == "STRUCTURE":
            from logos.structures import analyze

            if "certificate" in d and not isinstance(d["certificate"], dict):
                raise ValueError("verification requires an actual certificate")
            return analyze(d[spec_key], budget=d.get("budget", 10000),
                           certificate=d.get("certificate"))
        if "abstraction" in d.get("ablate", []):
            return dict(status="open", obligation="abstraction disabled")
        from logos.reachability_transfer import solve, verify

        if "certificate" in d:
            verdict = verify(d[spec_key], d["certificate"])
            return dict(status=verdict if verdict in {"proved", "refuted"} else "rejected")
        return solve(d[spec_key], d.get("budget", 10000))
    if requested in {"SYNTHESIZE", "VERIFY", "EXECUTE RECURSIVE", "PREDICT RECURSIVE"} and "recursive_spec" in d:
        if len(wire(d)) > 256000 or set(d) - {"recursive_spec", "budget", "certificate", "initial", "max_steps", "evaluation", "ablate"}:
            raise ValueError("submit only the guarded recursion specification")
        if "synthesis" in d.get("ablate", []):
            return dict(status="open", obligation="synthesis disabled")
        from logos.guarded_recursion import synthesize_recursive, verify_recursive, compile_recursive
        budget = d.get("budget",50000)
        if requested == "SYNTHESIZE":
            if set(d) & {"initial","certificate","max_steps"}:
                raise ValueError("the synthesis statement is universal over initial states")
            return synthesize_recursive(d["recursive_spec"], budget)
        if requested == "VERIFY":
            if set(d) & {"initial","max_steps"}:
                raise ValueError("single input belongs to execution, not universal verification")
            return verify_recursive(d["recursive_spec"], d["certificate"], budget)
        run, predict = compile_recursive(d["recursive_spec"], d["certificate"], budget)
        return (run(d["initial"],d.get("max_steps",10000)) if requested=="EXECUTE RECURSIVE"
                else predict(d["initial"]))
    if requested in {"SYNTHESIZE", "VERIFY", "RECOGNIZE"} and "automata_spec" in d:
        if len(wire(d)) > 256000 or set(d) - {"automata_spec", "budget", "certificate", "word", "evaluation", "ablate"}:
            raise ValueError("submit only the regular-language specification and its options")
        if requested != "RECOGNIZE" and "word" in d:
            raise ValueError("a single word belongs to RECOGNIZE, not equivalence verification")
        if "synthesis" in d.get("ablate", []):
            return dict(status="open", obligation="synthesis disabled")
        from logos.automata_invention import invent_recognizer, verify_recognizer, compile_recognizer
        b = d.get("budget", 30000)
        if requested == "SYNTHESIZE":
            return invent_recognizer(d["automata_spec"], b)
        if requested == "VERIFY":
            return verify_recognizer(d["automata_spec"], d["certificate"], b)
        run = compile_recognizer(d["automata_spec"], d["certificate"], b)
        return dict(status="computed", accepted=run(d["word"]))
    if requested == "REWRITE OBSTRUCTION":
        from logos.rewrite_discovery import find_conservation_obstruction, verify_conservation_obstruction
        if len(wire(d)) > 256000 or set(d) - {
            "rewrite_spec", "start", "target", "budget", "certificate"
        }:
            raise ValueError("submit only the rewrite specification and the two markings")
        args = (d["rewrite_spec"], d["start"], d["target"])
        if "certificate" in d:
            ok = verify_conservation_obstruction(*args, d["certificate"])
            return dict(status="unreachable" if ok else "rejected")
        return find_conservation_obstruction(*args, d.get("budget",20000))
    if (
        requested in {"HEURESIS", "SYNTHESIZE", "VERIFY", "NORMALIZE"}
        and "rewrite_spec" in d
    ):
        if len(wire(d)) > 256000 or set(d) - {
            "rewrite_spec", "budget", "certificate", "max_weight", "initial",
            "max_steps", "evaluation", "full", "ablate"
        }:
            raise ValueError("submit only the rewrite specification and its options")
        if "synthesis" in d.get("ablate", []):
            return dict(status="open", obligation="synthesis disabled")
        from logos.rewrite_discovery import analyze_rewrite, execute_normalizer, verify_rewrite

        budget = d.get("budget", 20000)
        if requested == "VERIFY":
            return verify_rewrite(d["rewrite_spec"], d["certificate"], budget)
        if requested == "NORMALIZE":
            return execute_normalizer(d["rewrite_spec"], d["certificate"], d["initial"],
                                      budget, d.get("max_steps", 512))
        return analyze_rewrite(d["rewrite_spec"], budget, d.get("max_weight", 8))
    if requested == "TRANSFER" or (
        requested in ("SYNTHESIZE", "VERIFY") and "difference_spec" in d
    ):
        if len(wire(d)) > 256000 or any(k.startswith("_") for k in d):
            raise ValueError("input boundary")
        if d.get("agents"):
            raise PermissionError("use trusted host bridge")
        if requested == "TRANSFER":
            from logos.transfer import transfer

            if "abstraction" in d.get("ablate", []):
                return dict(status="open", obligation="abstraction disabled")
            return transfer(d)
        from logos.difference_synthesis import synthesize, verify

        if set(d) - {"mission", "full", "evaluation", "ablate", "budget",
                     "difference_spec", "certificate"}:
            raise ValueError("difference synthesis expects only its explicit specification")
        if "synthesis" in d.get("ablate", []):
            return dict(status="open", obligation="synthesis disabled")
        budget = d.get("budget", 10000)
        spec = d["difference_spec"]
        scope = "unique sequence on N satisfying the submitted difference specification"
        if requested == "VERIFY":
            valid = verify(spec, d["certificate"], budget)
            return dict(status="proved" if valid else "rejected", scope=scope)
        cert = synthesize(spec, budget)
        if "procedure" not in cert:
            return dict(status="open", obligation=cert)
        if not verify(spec, cert, budget):
            raise AssertionError("difference certificate failed independent algebraic replay")
        return dict(status="proved", scope=scope, certificate=cert)
    if d.get("mode") == "FORMAL":
        cmd = "FORMAL"
    if d.get("evaluation") and cmd in ("LEARNING", "EVOLVE", "PROMOTE"):
        raise PermissionError("held-out data")
    if cmd == "FORMAL":
        from .backends import lean_ground

        if set(d) & {"maps", "graph", "samples", "examples", "structure_spec", "rewrite_spec",
                     "automata_spec", "dirichlet_spec", "projector_spec", "reachability_spec", "difference_spec", "recursive_spec",
                     "graph_spec", "tiling_spec", "incidence_spec", "markov_gluing_spec", "power_cycle_spec"}:
            raise ValueError("FORMAL accepts a single typed MIR goal")
        return lean_ground(d)
    if cmd == "BACKENDS":
        from .backends import probe

        return {k: probe(k) for k in d.get("names", ["sympy"])}
    if cmd == "CHECK":
        expected = json.loads((ROOT / "manifest.json").read_text())
        if integrity() != expected:
            raise ValueError("source digest mismatch")
        return dict(
            frontier="5.0.0-rc.1",
            forge="1.0", logos="2.0", episteme="1.0",
            default_agents=0,
            backends=capabilities(),
            sources=len(expected),
        )
    if cmd == "BATCH":
        items = d["items"]
        if d.get("evaluation"):
            items = [dict(item, evaluation=True) for item in items]
            if any(item.get("mode") == "LEARNING" for item in items):
                raise PermissionError("held-out batch")
        with ThreadPoolExecutor(2) as pool:
            return list(
                pool.map(
                    lambda x: invoke("DISCOVER", x, Path(root) / ("batch-" + key(x))),
                    items,
                )
            )
    if d.get("agents"):
        raise PermissionError("use trusted host bridge")
    if cmd in MODES or cmd == "BYPASS":
        d["mode"] = cmd
        cmd = "DISCOVER"
    if cmd == "DISCOVER" and d.get("mode") == "BYPASS":
        return dict(status="bypass")
    if cmd == "DISCOVER" and not set(d) & {
        "goal",
        "maps",
        "graph",
        "samples",
        "examples",
    }:
        return dict(
            status="bypass" if d.get("host_ready") else "clarify",
            required=["typed goal or discovery data"],
        )
    if len(wire(d)) > 256000 or any(k.startswith("_") for k in d):
        raise ValueError("input boundary")
    name = d.pop("mission", "default")
    full = d.pop("full", False)
    if not isinstance(name, str) or not name:
        raise ValueError("mission")
    if Path(root) == Path(".frontier") and not (Path(root) / "logos.sqlite").exists():
        from .migration import migrate

        migrate(target=root)
    with connect(root) as db:
        head = db.get("head:" + name)
        snap = db.load(head) if head else {}
        model = db.load(snap["policy"]) if head else {}
        library = db.load(snap["library"]) if head else []
        if cmd == "CHECKPOINT":
            if not head:
                raise ValueError("empty mission")
            db.set("snapshot:" + d.get("label", head), head)
            return dict(checkpoint=head)
        if cmd in ("INIT", "STATUS"):
            return dict(
                mission=name, checkpoint=head, policy=key(model), programs=len(library)
            )
        if cmd == "ANALOGY" and "abstraction" in d.get("ablate", []):
            return []
        if cmd in ("INDEX", "ANALOGY"):
            from .kosmos import record, retrieve

            return record(db, d) if cmd == "INDEX" else retrieve(db, d)
        if cmd == "QUERY":
            return db.query(d["kind"], d["pattern"])
        if cmd == "SHOW":
            snap = db.load(d.get("checkpoint", head))
            return dict(
                snapshot=snap,
                request=db.load(snap["request"]),
                result=db.load(snap["result"]),
            )
        if cmd == "BRANCH":
            if not head or db.get("head:" + d["name"]):
                raise ValueError("branch conflict")
            db.set("head:" + d["name"], head)
            return dict(checkpoint=head)
        if cmd == "ROLLBACK":
            if not snap.get("parent"):
                raise ValueError("no parent")
            db.set("head:" + name, snap["parent"])
            return dict(checkpoint=snap["parent"], redo=head)
        if cmd == "RESTORE":
            saved = db.load(d["checkpoint"])
            for field in ("request", "result", "policy", "library"):
                db.load(saved[field])
            db.set("head:" + name, d["checkpoint"])
            return dict(checkpoint=d["checkpoint"])
        if cmd == "REPLAY":
            from logos.paideia import replay

            events = []
            h = head
            while h:
                row = db.load(h)
                result = db.load(row["result"])
                if result.get("mode") == "LEARNING":
                    events[:0] = result["events"]
                h = row["parent"]
            return dict(
                events=len(events),
                consistent=key(replay(events))
                == key({k: v for k, v in model.items() if k != "strategies"}),
            )
        if cmd == "EVOLVE":
            from .exelixis import evolve

            return evolve(db, name, snap, model, library, d)
        if cmd == "STRATEGIES":
            return model.get("strategies", {})
        if cmd == "PROMOTE":
            from .exelixis import promote

            return promote(db, name, snap, model, library, d)
        cursor = 0
        if cmd == "RESUME":
            held_out = bool(d.get("evaluation"))
            prior = db.load(snap["request"])
            if held_out and prior.get("mode") == "LEARNING":
                raise PermissionError("held-out continuation of learning snapshot")
            last = db.load(snap["result"])
            cursor = last.get("cursor")
            if not cursor:
                return compact(dict(last, checkpoint=head), full)
            d = prior | {k: d[k] for k in ("budget", "seconds") if k in d}
            if held_out:
                d["evaluation"] = True
        elif cmd != "DISCOVER":
            raise ValueError("command")
        mode = d.get("mode", "ADAPTIVE")
        if mode not in MODES:
            raise ValueError("mode")
        budget = d.get("budget", MODES[mode])
        seconds = d.get("seconds", 10)
        if (
            type(budget) != int
            or not 1 <= budget <= 100000
            or type(seconds) != int
            or not 1 <= seconds <= 120
        ):
            raise ValueError("resources")
        if mode == "LIGHT":
            budget = min(32, budget)
        if mode == "LEARNING" and d.get("evaluation"):
            raise PermissionError("held-out")
        frozen = d.get("unlearned", False) or "learning" in d.get("ablate", [])
        if frozen and mode == "LEARNING":
            raise ValueError("conflicting options")
        policy = {} if frozen else model
        programs = [] if frozen else library
        refresh = d.pop("refresh", False)
        ck = "cache:" + key(
            [d, cursor, policy, programs, integrity(), capabilities(), name]
        )
        if not refresh and mode != "LEARNING" and not cursor:
            old = db.get(ck)
            if old:
                cached = db.load(old["result"])
                if not cached.get("cursor") or old["checkpoint"] == head:
                    return compact(
                        dict(
                            cached,
                            checkpoint=old["checkpoint"],
                            cache_hit=True,
                            tokens_reported=d.get("tokens"),
                        ),
                        full,
                    )
        try:
            out = worker(
                [dict(d, _library=programs), policy, mode, budget, cursor], seconds
            )
        except (TimeoutError, subprocess.TimeoutExpired):
            return dict(status="resource_limit", checkpoint=head)
        if mode == "LEARNING":
            from logos.paideia import learn

            for event in out["events"]:
                if event["status"] != "sample_fit":
                    learn(model, event)
        out.update(cache_hit=False, tokens_reported=d.get("tokens"), mode=mode)
        h = db.commit(name, d, out, model, library)
        if mode != "LEARNING":
            db.set(ck, dict(result=db.put(out), checkpoint=h))
        return compact(dict(out, checkpoint=h), full)


if __name__ == "__main__":
    raw = sys.argv[2] if len(sys.argv) > 2 else "{}"
    print(
        json.dumps(
            invoke(
                sys.argv[1], json.load(sys.stdin) if raw == "-" else json.loads(raw)
            ),
            ensure_ascii=False,
        )
    )
