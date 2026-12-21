"""Mathematical readiness probes use the same checked paths as actual requests."""
from .praxis import capabilities

_P = dict(operation="polynomial_gcd", a=[-1,0,1], b=[1,-2,1])
_L = dict(operation="bounded_linear_witness",lower=[0,0],upper=[4,4],
          rows=[["eq",[1,2],7],["le",[1,-1],0]])
_CASES = {k:_P for k in ("sympy","python-flint","sage","gp","Singular","flint","singular")}
_CASES.update({k:_L for k in ("z3-solver","cvc5","z3")})
_CASES.update(
    scipy=dict(operation="independent_set",vertices=3,edges=[[0,1],[1,2]]),
    networkx=dict(operation="graph_distance",vertices=3,edges=[[0,1],[1,2]],source=0,target=2),
    gap=dict(operation="permutation_order",permutation=[2,3,1,5,4]),
)
_CASES["PARI-GP"]=_P
_CASES["NetworkX"]=_CASES["networkx"]

def probe(name):
    if name in ("lean","Mathlib","mathlib"):
        mathlib=name.lower()=="mathlib"
        d=(dict(formal_backend="mathlib", tactic="ring", objects={"x":"Q"},
                goal=["eq",["mul","x",["add","x","x"]],
                           ["add",["mul","x","x"],["mul","x","x"]]])
           if mathlib else dict(formal_backend="lean", tactic="decide", goal=["eq",["add",2,3],5]))
        r=lean_ground(d)
        return {"certified":"ready","unavailable":"absent"}.get(r["status"],"unverified")
    if name in _CASES:
        from .optional_math import invoke_backend
        backend="gp" if name=="PARI-GP" else name
        r=invoke_backend(dict(_CASES[name],backend=backend))
        return {"verified":"ready","unavailable":"absent"}.get(r["status"],"unverified")
    if name in ("torch","cvxpy"):
        # These packages are used by components with distinct trust contracts.
        # An installation probe is not a mathematical capability proof.
        return "installed" if capabilities().get(name) else "absent"
    return "unsupported"


def lean_ground(request):
    """Translate and recheck a bounded typed MIR claim with fresh Lean."""
    from .formal import verify

    return verify(request)

