"""Native host boundary for FORGE. No model calls or background processes."""
from __future__ import annotations

import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from time import perf_counter

from .memory import Store, connect
from .praxis import ROOT
from logos.morphe import wire

_RESOURCE_MAX = 100_000
_PACKET_MAX = 256_000


def handles(command, request):
    return command in {"RESEARCH", "BENCHMARK", "FORGE CORPUS AUDIT", "FORGE LIBRARY STATUS", "FORGE LIBRARY ROLLBACK", "FORGE CAPABILITIES", "FORGE ALLOCATE", "FORGE CHECK PROGRAM",
                       "FORGE EXPLORE", "FORGE EXPLORE VERIFY", "FORGE EXPLORE UNDO", "FORGE EXPLORE BATCH",
                       "FORGE INQUIRY", "FORGE INQUIRY VERIFY", "FORGE INQUIRY BATCH", "FORGE INQUIRY PORTFOLIO",
                       "FORGE ACCELERATE", "FORGE ACCELERATE REPLAY", "FORGE ACCELERATE ASSIST"} or (
        command in {"VERIFY", "STATUS", "RESUME"} and
        ("forge" in request or request.get("engine") == "forge")
    )


def _bounded(request):
    if any(not isinstance(k, str) or k.startswith("_") for k in request):
        raise ValueError("unsupported top-level field")
    if len(wire(request).encode()) > _PACKET_MAX:
        raise ValueError("FORGE packet exceeds size limit")
    if "agents" in request and (type(request["agents"]) is not int or request["agents"] != 0):
        raise PermissionError("FORGE runs locally with zero agents; use the trusted host bridge")


def _fields(request, fields):
    if request.keys() - set(fields.split()) - {"engine", "agents"}:
        raise ValueError("unexpected FORGE request fields")


def _number(n, maximum):
    if type(n) is not int or not 1 <= n <= maximum:
        raise ValueError(f"resource bound must be 1..{maximum}")
    return n


def _flag(value):
    if type(value) is not bool:
        raise ValueError("expected boolean")
    return value


def _call(operation, payload, seconds):
    command = [sys.executable, "-I", "-B", "-c", _WORKER, str(ROOT), str(seconds), operation]
    start = perf_counter()
    try:
        done = subprocess.run(command, input=wire(payload), text=True, capture_output=True,
                              timeout=seconds + 1, cwd=ROOT)
    except subprocess.TimeoutExpired:
        return {"status": "resource_limit", "reason": "wall-time limit"}
    if done.returncode:
        return {"status": "resource_limit" if done.returncode < 0 else "unavailable",
                "reason": "FORGE worker terminated"}
    result = json.loads(done.stdout)
    if "request_error" in result:
        if operation == "verify":
            return {"status": "rejected", "accepted": False, "reason": result["request_error"]}
        raise ValueError(result["request_error"])
    if operation == "research":
        result["wall_seconds"] = round(perf_counter() - start, 6)
        result["host_tokens"] = None
        result["host_calls"] = 0
    return result


def _head(name):
    if not isinstance(name, str) or re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", name) is None:
        raise ValueError("invalid mission name")
    return "forge:head:" + name


def dispatch(command, request, root):
    _bounded(request)
    if command == "FORGE ACCELERATE ASSIST":
        _fields(request, "frontier bindings candidates budget policy candidate_limit per_candidate_budget seconds")
        payload = {k:v for k,v in request.items() if k not in {"engine","agents","seconds"}}
        return _call("accelerator_assist", payload, _number(request.get("seconds",20),120))
    if command == "FORGE ACCELERATE":
        _fields(request, "forge budget seconds detail")
        problem = request.get("forge")
        if type(problem) is not dict:
            raise ValueError("MRA needs an explicitly scoped native problem")
        detail = request.get("detail", "compact")
        if detail not in ("compact", "full"):
            raise ValueError("MRA detail must be compact or full")
        out = _call("accelerate", {"problem":problem,
                    "budget":_number(request.get("budget",10_000),1000000 if problem.get("kind")=="relational_consequence" else _RESOURCE_MAX)},
                    _number(request.get("seconds",20),120))
        if detail == "compact" and out.get("certificate") is not None:
            proof = out.pop("certificate")
            with connect(root) as db:
                receipt = db.put({"type":"forge_mra_receipt/1","problem":problem,"certificate":proof})
            out["receipt"] = receipt
            out["inline_certificate_bytes_omitted"] = len(wire(proof).encode())
        return out
    if command == "FORGE ACCELERATE REPLAY":
        _fields(request, "receipt seconds include_certificate expected_problem expected_insight")
        receipt = request.get("receipt")
        if type(receipt) is not str or re.fullmatch(r"[0-9a-f]{64}",receipt) is None:
            raise ValueError("MRA receipt needs an exact local content ID")
        include = _flag(request.get("include_certificate",False))
        path = Path(root).resolve() / "logos.sqlite"
        if not path.is_file():
            return {"accepted":False,"reason":"receipt not found in this local workspace"}
        from contextlib import closing
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as conn:
            try:
                saved = Store(conn).load(receipt)
            except (KeyError,ValueError,sqlite3.OperationalError):
                return {"accepted":False,"reason":"receipt not found or integrity check failed"}
        if (type(saved) is not dict or set(saved)!={"type","problem","certificate"}
            or saved["type"]!="forge_mra_receipt/1"):
            return {"accepted":False,"reason":"not an MRA receipt"}
        result = _call("verify",{"problem":saved["problem"],"certificate":saved["certificate"]},
                       _number(request.get("seconds",20),120)) | {"receipt":receipt}
        if result.get("accepted") is True:
            from .forge.accelerate55 import summarize
            from .forge.ir import digest
            problem_id = digest(saved["problem"])
            summary = summarize(saved["problem"],saved["certificate"],result)
            if (("expected_problem" in request and request["expected_problem"]!=problem_id)
                or ("expected_insight" in request and wire(request["expected_insight"])!=wire(summary))):
                return {"accepted":False,"reason":"displayed problem or insight does not match the checked receipt"}
            result["problem_id"],result["insight"] = problem_id,summary
            if include:
                result["problem"],result["certificate"] = saved["problem"],saved["certificate"]
        return result
    if command == "FORGE INQUIRY PORTFOLIO":
        _fields(request, "jobs budget policy seconds")
        payload = {k: v for k, v in request.items() if k not in {"engine", "agents", "seconds"}}
        return _call("inquiry_portfolio", payload, _number(request.get("seconds", 30), 120))
    if command in {"FORGE INQUIRY", "FORGE INQUIRY VERIFY", "FORGE INQUIRY BATCH"}:
        check, batch = command.endswith("VERIFY"), command.endswith("BATCH")
        _fields(request, "spec checkpoint seconds" if check else
                "spec proposals checkpoint budget seconds" if batch else "spec proposal checkpoint budget seconds")
        if type(request.get("spec")) is not dict:
            raise ValueError("research requires the original question spec")
        if check and type(request.get("checkpoint")) is not dict:
            raise ValueError("inquiry replay requires an explicit checkpoint")
        payload = {k: v for k, v in request.items() if k not in {"engine", "agents", "seconds"}}
        if "budget" in payload and (type(payload["budget"]) is not int or not 0 <= payload["budget"] <= _RESOURCE_MAX):
            raise ValueError("inquiry work budget must be 0..100000")
        return _call("inquiry_verify" if check else "inquiry_batch" if batch else "inquiry_step",
                     payload, _number(request.get("seconds", 20), 120))
    if command == "FORGE EXPLORE BATCH":
        _fields(request, "spec proposals checkpoint budget seconds")
        proposals = request.get("proposals")
        if (type(request.get("spec")) is not dict or type(proposals) is not list
            or not 1 <= len(proposals) <= 32 or any(type(p) is not dict for p in proposals)):
            raise ValueError("expected a typed spec and 1..32 explicit proposals")
        return _call("explore_batch", {"spec": request["spec"], "proposals": proposals,
                     "checkpoint": request.get("checkpoint"),
                     "budget": _number(request.get("budget", 10_000), _RESOURCE_MAX)},
                     _number(request.get("seconds", 20), 120))
    if command in {"FORGE EXPLORE", "FORGE EXPLORE VERIFY", "FORGE EXPLORE UNDO"}:
        action = {"FORGE EXPLORE":"step", "FORGE EXPLORE VERIFY":"verify",
                  "FORGE EXPLORE UNDO":"rollback"}[command]
        allowed = {"step":"proposal checkpoint", "verify":"checkpoint", "rollback":"checkpoint keep"}[action]
        _fields(request, "spec budget seconds " + allowed)
        if type(request.get("spec")) is not dict:
            raise ValueError("a typed exploration spec is required")
        if action != "step" and type(request.get("checkpoint")) is not dict:
            raise ValueError("a portable checkpoint is required")
        if action != "step" and "budget" in request:
            raise ValueError("budget applies to new proposals; replay is bounded by the worker")
        payload = {"spec": request["spec"]}
        if action == "step":
            payload["budget"] = _number(request.get("budget", 10_000), _RESOURCE_MAX)
        for k in allowed.split():
            if k in request:
                payload[k] = request[k]
        return _call("explore_" + action, payload, _number(request.get("seconds", 20), 120))
    if command == "FORGE CHECK PROGRAM":
        _fields(request, "forge program seconds")
        return _call("program", {"problem": request["forge"], "program": request["program"]},
                     _number(request.get("seconds", 10), 120))
    if command == "FORGE ALLOCATE":
        _fields(request, "jobs budget policy quantum reuse resume wall_ms cpu_ms input_bytes_limit seconds")
        payload = {k: v for k, v in request.items() if k not in {"seconds", "engine", "agents"}}
        resume = payload.pop("resume", None)
        return _call("allocate", {"request": payload, "resume": resume},
                     _number(request.get("seconds", 30), 120))
    if command == "VERIFY":
        _fields(request, "forge certificate seconds")
        if not isinstance(request.get("forge"), dict) or not isinstance(request.get("certificate"), dict):
            return {"status": "rejected", "accepted": False, "reason": "one problem and an actual certificate required"}
        return _call("verify", {"problem": request["forge"], "certificate": request["certificate"]},
                     _number(request.get("seconds", 10), 120))
    if command == "FORGE CAPABILITIES":
        _fields(request, "")
        from .forge.structural import capability_catalog
        from .forge.accelerate55 import KINDS as mra_routes
        return {"engine": "FORGE 1.1", "capabilities": capability_catalog(),
                "discovery_routes": [
                    {"kind": "research_hypergraph", "scope": "finite ground Horn", "resumable": True},
                    {"kind": "separator_marginal", "scope": "exact bounded-width finite factors"},
                    {"kind": "partition_leading_term", "scope": "minimum energy and exact leading coefficient"},
                    {"target": "termination", "scope": "checked contextual word ranks or explicit cycle"},
                ],
                "exploration": {"command": "FORGE EXPLORE", "feedback": True,
                                "batch_command": "FORGE EXPLORE BATCH",
                                "nonlinear_routes": [
                                    "polynomial_first_integrals", "polynomial_orbit", "polynomial_observation_model",
                                    "polynomial_projected_separation",
                                    "finite_term_synthesis", "finite_term_equivalence"
                                ],
                                "fixed_host_call_budget": False,
                                "structured_proposals": True, "replay_before_reuse": True},
                "inquiry": {"command": "FORGE INQUIRY", "checkpoint_replay": "FORGE INQUIRY VERIFY",
                            "portfolio": "FORGE INQUIRY PORTFOLIO", "batch": "FORGE INQUIRY BATCH",
                            "prose_is_never_a_certificate": True, "host_inference_default": False},
                "accelerator": {"command":"FORGE ACCELERATE", "native_replay":"FORGE ACCELERATE REPLAY",
                                "adaptive_assist":"FORGE ACCELERATE ASSIST",
                                "typed_routes":sorted(mra_routes),
                                "compact_receipt":True, "host_inference_default":False,
                                "cost_scope":"declared bounded mathematical model only"},
                "archive_default": False, "training_default": False}
    if command in {"BENCHMARK", "FORGE CORPUS AUDIT"}:
        _fields(request, "seconds suite")
        suite = request.get("suite", "5.0")
        if suite not in ("5.0", "5.1"):
            raise ValueError("choose suite 5.0 or 5.1")
        return _call("benchmark" if command == "BENCHMARK" else "corpus", {"suite": suite},
                     _number(request.get("seconds", 30), 120))
    if command in {"FORGE LIBRARY STATUS", "FORGE LIBRARY ROLLBACK"}:
        _fields(request, "expected" if command.endswith("ROLLBACK") else "")
        with connect(root) as db:
            pointer = db.get("forge:library:head")
            if command.endswith("ROLLBACK"):
                if not pointer or request.get("expected") != pointer:
                    raise ValueError("rollback requires the current library version from STATUS")
                node = db.load(pointer)
                db.set("forge:library:head", node["parent"])
                db.set("forge:library", node["previous_library"])
                pointer = node["parent"]
            library = db.get("forge:library") or {}
            return {"version": pointer, "rows": len(library.get("rows", [])),
                    "schemas": len(library.get("schemas", []))}
    if command in {"STATUS", "RESUME"}:
        _fields(request, "mission budget seconds" if command == "RESUME" else "mission")
        mission = request.get("mission", "default")
        with connect(Path(root)) as db:
            previous = db.get(_head(mission))
            prior = db.load(previous) if previous else None
        if prior is None:
            return {"engine": "forge", "mission": mission, "status": "not_started"}
        old = prior["result"]
        if command == "STATUS":
            return {"engine": "forge", "mission": mission, "checkpoint": previous,
                    "status": old["status"], "work": old.get("work")}
        if old["status"] in {"verified", "refuted", "inconsistent_premises"} and old.get("certificate"):
            return old | {"checkpoint": previous, "resumed": False}
        config = prior["request"].copy()
        for field in ("budget", "seconds"):
            if field in request:
                config[field] = request[field]
        # An open symbolic search is deterministically restarted with the new
        # limit unless the engine exposes an explicit resumable cursor.
        cursor = old.get("discovery_cursor")
        outcome = _research(config, root, parent=previous, cursor=cursor)
        ran = outcome.get("stop_reason") != "unchanged_search"
        return outcome | {"resumed": ran, "restart": ran and cursor is None}
    _fields(request, "forge mission budget seconds ablate evaluation learn library_version")
    return _research(request, root)


def _research(request, root, parent=None, cursor=None):
    problem = request.get("forge")
    if not isinstance(problem, dict):
        raise ValueError("RESEARCH expects a typed problem in the forge field")
    budget = _number(request.get("budget", 10_000), _RESOURCE_MAX)
    seconds = _number(request.get("seconds", 10), 120)
    mission = request.get("mission", "default")
    evaluation = _flag(request.get("evaluation", False))
    learn = _flag(request.get("learn", False))
    from .forge.engine import MECHANISMS
    ablate = request.get("ablate", [])
    if not isinstance(ablate, list) or any(not isinstance(a, str) or a not in MECHANISMS for a in ablate):
        raise ValueError("invalid FORGE ablation")
    if evaluation and learn:
        raise PermissionError("held-out research cannot update the library")
    head = _head(mission)
    # Held-out runs never touch mission state or install new library knowledge.
    payload = {"problem": problem, "budget": budget, "ablate": sorted(set(ablate)), "evaluation": evaluation}
    if cursor is not None:
        payload["cursor"] = cursor
    version = request.get("library_version")
    if "library_version" in request and (not evaluation or not isinstance(version, str)
                                         or re.fullmatch(r"[a-f0-9]{64}", version) is None):
        raise ValueError("an immutable library_version is for held-out evaluation only")
    if evaluation:
        if version is not None and "library" not in ablate:
            path = (Path(root).resolve() / "logos.sqlite").as_uri() + "?mode=ro"
            connection = sqlite3.connect(path, uri=True)
            try:
                db = Store(connection)
                entry = db.load(version)
                if set(entry) != {"parent", "library", "previous_library"}:
                    raise ValueError("not a FORGE library version")
                payload["library"] = db.load(entry["library"])
            finally:
                connection.close()
        return _call("research", payload, seconds) | {"evaluation": True, "library_version": version}
    with connect(root) as db:
        previous = db.get(head)
        history = db.get("forge:library") if "library" not in ablate else None
        prior = db.load(previous) if previous else None
    if parent is not None and previous != parent:
        raise ValueError("mission head changed; rerun STATUS")
    payload["library"] = history
    payload["learn"] = learn and "library" not in ablate
    # A deterministic restart with no changed input cannot close another gap.
    # Include the implementation and library so new knowledge invalidates a stop.
    import hashlib
    def fingerprint(state):
        base = {**payload, "cursor": state}
        return hashlib.sha256(wire(base).encode()).hexdigest()
    revision = hashlib.sha256((ROOT / "manifest.json").read_bytes()).hexdigest()
    context = fingerprint(None)
    same = prior and prior.get("revision")==revision and prior.get("context")==context
    seen = prior.get("attempted",[]) if same else []
    key = fingerprint(cursor)
    if same and prior["result"]["status"] in ("open","partial") and key in seen:
        return dict(status=prior["result"]["status"],checkpoint=previous,mission=mission,
                    evaluation=False,work=0,stop_reason="unchanged_search",
                    next_requirement="Change the representation, premises, library or work budget.",
                    obstacle=prior["result"].get("reason"),certificate=None)
    result = _call("research", payload, seconds)
    updated_library = result.pop("library", None)
    config = {"forge": problem, "mission": mission, "budget": budget, "seconds": seconds,
              "learn": learn, "ablate": payload["ablate"]}
    with connect(root) as db:
        if db.get(head) != previous:
            raise ValueError("mission head changed; rerun STATUS")
        if updated_library is not None and payload["learn"]:
            current = db.get("forge:library")
            if current != history:
                result["library_update"] = "conflict"
            elif updated_library != history:
                version = db.put({"parent": db.get("forge:library:head"),
                                  "library": db.put(updated_library),
                                  "previous_library": history})
                db.set("forge:library", updated_library)
                db.set("forge:library:head", version)
                result["library_update"] = version
        checkpoint = db.put({"parent": previous, "request": config, "result": result,
                             "context":context,"revision":revision,"attempted":seen+[key]})
        db.set(head, checkpoint)
    return result | {"checkpoint": checkpoint, "mission": mission, "evaluation": False}


_WORKER = """
import json, sys
sys.path.insert(0, sys.argv[1])
if sys.platform == "linux":
    import resource
    seconds = int(sys.argv[2])
    for flag, limit in ((resource.RLIMIT_AS, 768 << 20), (resource.RLIMIT_CPU, seconds),
                        (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(flag, (limit, limit))
data = json.load(sys.stdin)
try:
    if sys.argv[3] == "research":
        from frontier.forge.engine import research
        result = research(**data)
    elif sys.argv[3] == "pentasynthesis":
        from horizon.pentasynthesis_bridge import execute
        result = execute(**data)
    elif sys.argv[3] == "scout":
        from frontier.forge.laboratory import scout
        result = scout(data)
    elif sys.argv[3] == "semantic":
        from horizon.prism.semantic import dispatch
        result = dispatch(data)
    elif sys.argv[3] == "concept_discovery":
        from horizon.prism.discover import discover
        result = discover(**data)
    elif sys.argv[3] == "relational_theory":
        from horizon.prism.theory import investigate
        result = investigate(**data)
    elif sys.argv[3] == "atlas":
        from horizon.atlas import run
        result = run(data)
    elif sys.argv[3] == "accelerator_assist":
        from frontier.forge.select56 import run
        result = run(data)
    elif sys.argv[3] == "accelerate":
        from frontier.forge.accelerate55 import compute
        result = compute(**data)
    elif sys.argv[3] == "directed_inquiry":
        from frontier.forge.direction import run
        result = run(**data)
    elif sys.argv[3] == "inquiry_portfolio":
        from frontier.forge.schedule54 import run
        result = run(data)
    elif sys.argv[3] in {"inquiry_verify", "inquiry_step", "inquiry_batch"}:
        from frontier.forge import inquiry54
        f = {"inquiry_verify":inquiry54.replay,"inquiry_step":inquiry54.step,
             "inquiry_batch":inquiry54.batch}[sys.argv[3]]
        result = f(**data)
    elif sys.argv[3] == "explore_batch":
        from frontier.forge.dialogue52 import drive
        plan = iter(data["proposals"])
        result = drive(data["spec"], lambda feedback: next(plan, None),
                       budget=data["budget"], max_turns=len(data["proposals"]),
                       checkpoint=data["checkpoint"])
        result["proposal_dispatches"] = result.pop("host_callbacks")
        result["host_calls"] = 0
    elif sys.argv[3].startswith("explore_"):
        from frontier.forge import dialogue52
        op = sys.argv[3].removeprefix("explore_")
        result = {"step":dialogue52.step, "verify":dialogue52.check_knowledge,
                  "rollback":dialogue52.rollback}[op](**data)
    elif sys.argv[3] == "program":
        from frontier.forge.discovery51 import check_program
        result = check_program(**data)
    elif sys.argv[3] == "allocate":
        from frontier.forge.allocation51 import run
        result = run(data["request"], resume=data["resume"])
    elif sys.argv[3] == "verify":
        from frontier.forge.engine import verify
        result = verify(**data)
    elif sys.argv[3] == "corpus":
        if data["suite"] == "5.1":
            from frontier.forge.learning51 import audit_corpus51
            result = audit_corpus51()
        else:
            from frontier.forge.library import audit_corpus
            result = audit_corpus()
    else:
        if data["suite"] == "5.1":
            from frontier.forge.audit51 import benchmark51
            result = benchmark51()
        else:
            from frontier.forge.benchmark import benchmark
            result = benchmark()
    encoded = json.dumps(result, allow_nan=False)
    if len(encoded.encode()) > 4000000:
        raise ValueError("FORGE result exceeds size limit")
    print(encoded)
except (ValueError, TypeError, KeyError, OverflowError) as exc:
    print(json.dumps({"request_error": str(exc)[:180]}))
"""
