"""PHYLAX: only fixed Python modules and JSON cross the worker boundary."""

import json, sys, subprocess, os, tempfile, shutil
from functools import lru_cache
from pathlib import Path
from logos.morphe import key, wire

ROOT = Path(__file__).resolve().parents[1]


@lru_cache
def capabilities():
    import importlib.metadata as metadata
    out = {"python": sys.version}
    for name in [
        "sympy",
        "python-flint",
        "z3-solver",
        "cvc5",
        "scipy",
        "cvxpy",
        "numpy",
        "networkx",
        "torch",
    ]:
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            out[name] = None
    for name in ["sage", "gp", "gap", "Singular", "lean", "lake"]:
        out[name] = shutil.which(name)
    paths = os.environ.get("FRONTIER_MATHLIB_LEAN_PATH", "").split(os.pathsep)
    out["Mathlib"] = bool(out["lean"] and all(Path(p).is_absolute() and Path(p).is_dir() for p in paths)
        and any((Path(p) / "Mathlib/Basic/Real/Basic.olean").is_file() for p in paths))
    return out


def integrity(root=ROOT):
    import hashlib

    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for folder in ("logos", "frontier", "frontier/forge", "horizon", "horizon/prism")
        for p in sorted((root / folder).glob("*.py"))
    }


def worker(payload, seconds):
    if sys.platform != "linux":
        raise RuntimeError("requires Linux resource isolation")
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(
            [sys.executable, "-I", "-B", "-c", WORKER, str(ROOT), str(seconds)],
            input=wire(payload),
            text=True,
            timeout=seconds + 2,
            capture_output=True,
            cwd=tmp,
            env={"PATH": os.defpath, "HOME": tmp, "OPENBLAS_NUM_THREADS": "1"},
        )
    if r.returncode < 0:
        raise TimeoutError("worker resource limit")
    if r.returncode:
        raise RuntimeError("worker unavailable")
    result = json.loads(r.stdout)
    if "error" in result:
        raise ValueError(result["error"])
    return result


WORKER = """
import sys,json,resource
for k,n in [(resource.RLIMIT_AS,768<<20),(resource.RLIMIT_CPU,int(sys.argv[2])),(resource.RLIMIT_FSIZE,0),(resource.RLIMIT_CORE,0)]:
 resource.setrlimit(k,(n,n))
sys.path.insert(0,sys.argv[1])
from logos.zetesis import run
try:
 a=json.load(sys.stdin)
 import time
 start=time.perf_counter()
 result=run(*a)
 usage=resource.getrusage(resource.RUSAGE_SELF)
 result['telemetry']=dict(cpu=usage.ru_utime+usage.ru_stime,wall=time.perf_counter()-start,peak_kib=usage.ru_maxrss)
 out=json.dumps(result,allow_nan=False)
 if len(out)>4000000:raise ValueError('result limit')
 print(out)
except Exception as e:print(json.dumps({'error':type(e).__name__+': '+str(e)[:200]}))
"""
