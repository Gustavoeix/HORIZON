"""Optional deterministic capability probes. Never evaluate mission-supplied code."""

from .praxis import capabilities
import subprocess, tempfile, sys, os

PROBES = {
    "sage": (["-c", "print(ZZ(2)+3)"], "", "5"),
    "gp": (["-fq"], "print(2+3)\nquit\n", "5"),
    "gap": (["-q"], "Print(2+3); QUIT;", "5"),
    "Singular": (["-q"], "2+3;quit;", "5"),
    "lean": (["--stdin"], "example : (2:Nat)+3=5 := by decide", ""),
    "Mathlib": (
        ["env", "lean", "--stdin"],
        "import Mathlib\nexample : (2:ℤ)+3=5 := by norm_num",
        "",
    ),
}
PYPROBES = {
    "sympy": "from sympy import Integer; print(Integer(2)+3)",
    "python-flint": "from flint import fmpz; print(fmpz(2)+3)",
    "z3-solver": "import z3; print(z3.simplify(z3.IntVal(2)+3))",
    "cvc5": "import cvc5; s=cvc5.Solver(); print(s.simplify(s.mkTerm(cvc5.Kind.ADD,s.mkInteger(2),s.mkInteger(3))))",
    "scipy": "from scipy.optimize import milp,Bounds; print(int(milp([1],integrality=[1],bounds=Bounds([4.5],[6])).fun))",
    "cvxpy": "import cvxpy as c; x=c.Variable((1,1),PSD=True); print(round(c.Problem(c.Minimize(c.trace(x)),[x[0,0]>=5]).solve()))",
}


def probe(name):
    from .praxis import ROOT

    available = capabilities()
    if not available.get(name):
        return "absent"
    if name in PYPROBES:
        argv = [sys.executable, "-I", "-c", PYPROBES[name]]
        text = ""
        expected = "5"
    else:
        args, text, expected = PROBES[name]
        binary = available["lake" if name == "Mathlib" else name]
        if not binary:
            return "absent"
        argv = [binary, *args]
    with tempfile.TemporaryDirectory() as tmp:
        try:
            r = subprocess.run(
                argv,
                input=text,
                capture_output=True,
                timeout=8,
                text=True,
                cwd=ROOT if name == "Mathlib" else tmp,
                env=dict(PATH=os.defpath, OPENBLAS_NUM_THREADS="1"),
            )
            return (
                "ready"
                if not r.returncode and r.stdout.strip() == expected
                else "unverified"
            )
        except (OSError, subprocess.TimeoutExpired):
            return "unavailable"


def lean_ground(request):
    """Emit a closed, literal-only proposition. No arbitrary Lean source accepted."""
    from logos.morphe import read, sort

    s = read(request)
    symbols = {
        "add": "+",
        "sub": "-",
        "mul": "*",
        "lt": "<",
        "le": "≤",
        "eq": "=",
        "and": "∧",
        "or": "∨",
        "implies": "→",
    }

    def render(t):
        if type(t) == int:
            return f"({t} : Int)"
        if not isinstance(t, tuple):
            raise ValueError("ground terms only")
        if t[0] == "true":
            return "True"
        if t[0] == "false":
            return "False"
        if t[0] == "not":
            return "(¬ " + render(t[1]) + ")"
        if t[0] not in symbols or t[0] == "eq" and sort(t[1], {}, {}) != "Z":
            raise ValueError("unsupported formal fragment")
        return "(" + render(t[1]) + " " + symbols[t[0]] + " " + render(t[2]) + ")"

    if s.gamma or request.get("signature"):
        raise ValueError("closed arithmetic only")
    src = "example : " + render(s.G[0]) + " := by decide\n"
    binary = capabilities()["lean"]
    if not binary:
        return dict(status="unavailable", source=src)
    with tempfile.TemporaryDirectory() as tmp:
        p = subprocess.run(
            [binary, "--stdin"],
            input=src,
            text=True,
            capture_output=True,
            cwd=tmp,
            timeout=10,
        )
        if p.returncode or p.stdout.strip() or p.stderr.strip():
            return dict(status="unverified", source=src)
        return dict(status="certified", level="E5", source=src)
