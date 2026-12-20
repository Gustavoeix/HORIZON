"""Offline self-test of a trusted, extracted ARITHMOS distribution."""

import hashlib
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path, PurePosixPath

NAME = "arithmos-research"
VERSION = "5.2.0"
ROLES = "analysis aporia axioma computatio elegchos episteme genesis hermes heuresis mnemosyne oikonomia polymath strategos synthesis theoria noesis agon metamorphosis telos mnemosyne2 hybrid discovery4 evolution41 autogenesis mnemosyne3 metanoia eureka discovery45 autogenesis45 maieutica logos proofsearch research49 research491 research492 research493 research500".split()
SCRIPTS = "aion hermes heuresis positivity health discovery4 discovery4_test evolution evolution_test intelligence45 intelligence45_test autogenesis45 maieutica maieutica_test logos logos_test proofsearch proofsearch_test theorem49 abstraction49 analysis49 research49 research49_test domains491 theorem491 strategy491 maintenance491 research491_test infinite492 analytic492 geometry492 research492_test spectral493 continuation493 cohomology493 research493_test hive500 search500 invention500 learn500 knowledge500 domains500 algebra500 supervisor500 experiment500 research500_test oikonomia oikonomia_test discovery discovery_test".split()
ENTRY = "SKILL.md"
INDEX = "assets/integrity.json"
AGENT_METADATA = "agents/openai.yaml"


def require(value, message):
    if not value:
        raise ValueError(message)


def validate(files, manifest=None):
    expected = {
        ENTRY,
        "research-workflow.md",
        "assets/experience-seed.json",
        "assets/historical-experience.json",
        "assets/adaptive-policy.json",
        "assets/repair-regressions.json",
        "assets/knowledge49.json",
        "assets/repair491.json",
        "assets/capabilities500.json",
        *("references/" + n + ".md" for n in ROLES),
        *("scripts/" + n + ".py" for n in SCRIPTS),
    }
    require(
        set(files) == expected | {AGENT_METADATA},
        f"missing or unexpected paths: {sorted((expected | {AGENT_METADATA}).symmetric_difference(files))}",
    )
    if manifest is not None:
        require(
            manifest["name"] == "arithmos-research"
            and re.fullmatch(r"5\.[012]\.\d+", manifest["version"])
            and manifest["description"].strip()
            and manifest["$schema"]
            == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
            "invalid plugin identity",
        )
    links = {}
    for path, data in files.items():
        body = data.decode("utf-8")
        require(
            body.strip() and not body.startswith("\ufeff") and "\0" not in body,
            "bad text " + path,
        )
        if path == AGENT_METADATA:
            require(body.startswith("interface:\n") and "allow_implicit_invocation: true" in body, "invalid agent metadata")
            continue
        if path.endswith(".json"):
            json.loads(body)
            continue
        if path.endswith(".py"):
            compile(body, path, "exec")
            continue
        if path == ENTRY:
            # Deliberately strict subset for this project's two-field front matter.
            require(
                re.match(
                    r"\A---\nname: arithmos-research\ndescription: [A-Za-z][A-Za-z0-9 .,()_-]{1,1023}\n---\n",
                    body,
                ),
                "invalid SKILL.md front matter",
            )
            require(re.search(r"ARITHMOS 5\.[012]\.\d+ Research", body) and (manifest is None or "ARITHMOS " + manifest["version"] + " Research" in body), "entry version mismatch")
        links[path] = set()
        for ref in re.findall(r"\]\(([^)]+)\)", body):
            if ref.startswith(("https://", "#")):
                continue
            import posixpath
            rel = posixpath.normpath(str(PurePosixPath(path).parent / ref.split("#")[0]))
            require(rel in files, "unresolved reference " + rel)
            links[path].add(rel)
    visited = set()

    def visit(key, parents):
        require(key not in parents, "circular reference " + key)
        if key in visited:
            return
        visited.add(key)
        for child in links.get(key, ()):
            visit(child, parents | {key})

    visit(ENTRY, set())
    require(
        visited == expected, "unreachable resources " + str(sorted(expected - visited))
    )
    return {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}


def check(root, case=None, original=None):
    root = Path(root)
    require(root.name == NAME, "wrong Skill folder")
    files = {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    index = json.loads(files.pop(INDEX))
    plugin = root.parent.name == "skills" and root.parent.parent.name not in (
        ".agents",
        ".codex",
    )
    meta = (
        json.loads((root.parent.parent / "plugin.json").read_bytes())
        if plugin
        else None
    )
    require(validate(files, meta) == index, "package checksum mismatch")

    # These smoke calls use only temporary state, never research data or network.
    def module(name):
        return runpy.run_path(str(root / "scripts" / (name + ".py")))

    h, a, k, p = map(module, ("hermes", "aion", "heuresis", "positivity"))
    task = dict(kind="positivity", coefficients=[1, -4, 4, 0], depth=1)
    require(p["check"](task, p["attack"](task)), "exact certificate failed")
    require(k["rank"]([])["candidates"] == [], "triage failed")
    problem = dict(
        original=p["statement"](task),
        obstacle="mixed signs",
        sufficient="nonnegative expansion",
    )
    packet = h["start"](problem)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "test"
        a["control"](path, problem, packet=packet, checkpoints=1)
        saved = a["run"](
            path,
            problem,
            lambda b: dict(
                parent=b["parent"],
                method="direct",
                action="necessary",
                argument="endpoint constraint",
            ),
        )
        require(
            saved == a["load"](path, problem)
            and saved["data"]["reason"] == "checkpoint limit",
            "AION round trip failed",
        )
    import subprocess
    test = subprocess.run([sys.executable, str(root / "scripts" / "discovery4_test.py")], capture_output=True, text=True, timeout=45)
    require(test.returncode == 0, "4.0 regression failed: " + test.stderr[-3000:])
    regression = json.loads(test.stdout)
    test41 = subprocess.run([sys.executable, str(root / "scripts" / "evolution_test.py")], capture_output=True, text=True, timeout=45)
    require(test41.returncode == 0, "4.1 regression failed: " + test41.stderr[-3000:])
    test45 = subprocess.run([sys.executable, str(root / "scripts" / "intelligence45_test.py")], capture_output=True, text=True, timeout=45)
    require(test45.returncode == 0, "4.5 regression failed: " + test45.stdout[-3000:] + test45.stderr[-3000:])
    test46 = subprocess.run([sys.executable, str(root / 'scripts' / 'maieutica_test.py')], capture_output=True, text=True, timeout=45)
    require(test46.returncode == 0, '4.6 MAIEUTICA regression failed: ' + test46.stdout[-3000:] + test46.stderr[-3000:])
    test47 = subprocess.run([sys.executable, str(root / 'scripts' / 'logos_test.py')], capture_output=True, text=True, timeout=45)
    require(test47.returncode == 0, '4.7 LOGOS regression failed: ' + test47.stdout[-3000:] + test47.stderr[-3000:])
    test48 = subprocess.run([sys.executable, str(root / "scripts" / "proofsearch_test.py")], capture_output=True, text=True, timeout=45)
    require(test48.returncode == 0, "4.8 Deep Proof Search regression failed: " + test48.stdout[-3000:] + test48.stderr[-3000:])
    test49 = subprocess.run([sys.executable, str(root / "scripts" / "research49_test.py")], capture_output=True, text=True, timeout=60)
    require(test49.returncode == 0, "4.9 integrated research regression failed: " + test49.stdout[-3000:] + test49.stderr[-3000:])
    test491 = subprocess.run([sys.executable, str(root / "scripts" / "research491_test.py")], capture_output=True, text=True, timeout=90)
    require(test491.returncode == 0, "4.9.1 deep research regression failed: " + test491.stdout[-3000:] + test491.stderr[-3000:])
    test492 = subprocess.run([sys.executable, str(root / "scripts" / "research492_test.py")], capture_output=True, text=True, timeout=90)
    require(test492.returncode == 0, "4.9.2 infinite mathematics regression failed: " + test492.stdout[-3000:] + test492.stderr[-3000:])
    test493 = subprocess.run([sys.executable, str(root / "scripts" / "research493_test.py")], capture_output=True, text=True, timeout=90)
    require(test493.returncode == 0, "4.9.3 spectral and cohomological regression failed: " + test493.stdout[-3000:] + test493.stderr[-3000:])
    test500 = subprocess.run([sys.executable, str(root / "scripts" / "research500_test.py")], capture_output=True, text=True, timeout=120)
    require(test500.returncode == 0, "5.0 HIVE and invention regression failed: " + test500.stdout[-3000:] + test500.stderr[-3000:])
    test51 = subprocess.run([sys.executable, str(root / "scripts/oikonomia_test.py")], capture_output=True, text=True, timeout=45)
    require(test51.returncode == 0, "5.1 regression failed: " + test51.stderr)
    test511 = subprocess.run([sys.executable, str(root / "scripts/discovery_test.py")], capture_output=True, text=True, timeout=45)
    require(test511.returncode == 0, "5.1.1 exact closure failed: " + test511.stdout[-3000:] + test511.stderr[-3000:])
    from maintenance491 import run_regression
    repairs491=json.loads(files['assets/repair491.json'])
    require(isinstance(repairs491,list) and len(repairs491)<=128 and all(run_regression(c,root).get('matches') for c in repairs491),'4.9.1 persistent repair regression failure')
    import intelligence45 as i45
    from autogenesis45 import check_repair_case
    repairs=json.loads(files['assets/repair-regressions.json'])
    require(isinstance(repairs,list) and len(repairs)<=128 and all(check_repair_case(c,root) for c in repairs),'repair regression failure')
    result = dict(
        version=meta["version"] if meta else re.search(r"ARITHMOS (5\.[012]\.\d+) Research", files[ENTRY].decode()).group(1),
        intelligence45=json.loads(test45.stdout),
        maieutica=json.loads(test46.stdout),
        logos=json.loads(test47.stdout),
        proofsearch=json.loads(test48.stdout),
        research49=json.loads(test49.stdout),
        research491=json.loads(test491.stdout),
        research492=json.loads(test492.stdout),
        research493=json.loads(test493.stdout),
        research500=json.loads(test500.stdout),
        oikonomia=json.loads(test51.stdout),
        exact_closure=json.loads(test511.stdout),
        repair491_regressions=len(repairs491),
        repair_regressions=len(repairs),
        historical_feedback=len(i45.history()["feedback"]), historical_experience=len(i45.history()["experience"]), adaptive_policy=i45.policy(),
        entry=ENTRY,
        distribution="plugin" if plugin else "skill",
        protocols=ROLES,
        executed=[
            "HERMES event",
            "AION checkpoint",
            "HEURESIS empty triage",
            "positivity certificate",
        ],
        dependencies=dict(python=sys.version.split()[0], portable="standard library"),
        discovery4=regression,
        evolution41=json.loads(test41.stdout),
        host_execution="unconfirmed",
        case="not supplied",
        verified_files=len(index),
    )
    if case is not None:
        require(original, "trusted original required")
        state = a["control"](
            case, json.loads(Path(original).read_bytes()), "Arithmos Persistence Status"
        )["data"]
        result["case"] = dict(
            intent=state["status"],
            phase=state["packet"]["state"]["phase"],
            checkpoints=state["actions"],
            limit=state.get("checkpoint_limit"),
            reason=state["reason"],
        )
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(check(Path(__file__).resolve().parents[1], *sys.argv[1:])))
    except Exception as exc:
        print(json.dumps(dict(error=str(exc), type=type(exc).__name__, ready=False)))
        sys.exit(1)
