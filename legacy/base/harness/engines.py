import sys, shutil, subprocess, json, hashlib, platform
from pathlib import Path
from .store import require

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "legacy/skills/arithmos-research"
SCRIPTS = BASE / "scripts"
sys.path.insert(0, str(SCRIPTS))


def verify():
    files = json.loads((ROOT / "manifest.json").read_text())
    for p, k in files.items():
        require(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == k, p)
    return len(files)


def health():
    n = verify()
    result = subprocess.run(
        [sys.executable, "-B", str(SCRIPTS / "health.py")],
        capture_output=True,
        text=True,
        timeout=450,
    )
    require(result.returncode == 0, result.stderr + result.stdout[-500:])
    report = json.loads(result.stdout)
    require(report["version"] == "5.2.0")
    return dict(
        version=(ROOT / "VERSION").read_text().strip(),
        files=n,
        legacy=report["version"],
        verified=report["verified_files"],
        python=platform.python_version(),
        tools={x: shutil.which(x) for x in ["git", "lean", "lake", "codex"]},
        native="host confirmation required",
        protocols=sorted(p.stem for p in (BASE / "references").glob("*.md")),
    )


def protocol(name):
    if name == "kairos":
        name = "heuresis"
    paths = {p.stem: p for p in (BASE / "references").glob("*.md")}
    paths["workflow"] = BASE / "research-workflow.md"
    return paths[name].read_text()


def exact(kind, task):
    import analysis49 as a, proofsearch, research49

    if kind == "portfolio":
        return research49.advance(**task)
    if kind == "logic":
        return proofsearch.run(task)
    solve, recheck = {
        "box": (a.box_search, a.box_verify),
        "sum": (a.summation, a.sum_verify),
    }[kind]
    r = solve(task)
    if r.get("certificate"):
        require(recheck(task, r["certificate"])["valid"], "certificate rejected")
    return r


def legacy(path, original):
    import aion

    return aion.load(path, original)
