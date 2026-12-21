"""MIR 1. Nominal sorts, lexical binders, immutable interned terms."""

import json, hashlib, re
from .exact import OPS, infer
from functools import lru_cache
from dataclasses import dataclass, replace


def wire(x):
    return json.dumps(x, sort_keys=True, allow_nan=False, separators=(",", ":"))


def key(x):
    return hashlib.sha256(wire(x).encode()).hexdigest()


@lru_cache(32768)
def intern(t):
    return t


def nominal(x):
    if type(x) is not str or not re.fullmatch("[A-Za-z_][A-Za-z_0-9]{0,63}", x):
        raise ValueError("invalid MIR identifier")
    return x


def declared_sort(s, depth=0):
    """Validate canonical first-order sort identifiers; no implicit coercions."""
    if type(s) is not str or len(s) > 256 or depth > 8:
        raise ValueError("invalid MIR sort")
    if not s.startswith("@"):
        return nominal(s)
    if s.startswith(("@set:", "@seq:")):
        declared_sort(s[5:], depth + 1)
        return s
    m = re.fullmatch(r"@vec:([1-9][0-9]{0,2}):Z", s)
    if m and int(m[1]) <= 256:
        return s
    m = re.fullmatch(r"@matrix:([1-9][0-9]{0,2}):([1-9][0-9]{0,2})", s)
    if m and int(m[1]) <= 256 and int(m[2]) <= 256:
        return s
    raise ValueError("invalid MIR compound sort")


def term(t, _depth=0):
    if _depth > 128:
        raise ValueError("MIR nesting limit")
    if isinstance(t, (tuple, list)):
        if not t or type(t[0]) != str:
            raise ValueError("operator")
        op = nominal(t[0])
        if op in ("forall", "exists"):
            if len(t) != 4:
                raise ValueError("binder arity")
            return intern((op, nominal(t[1]), declared_sort(t[2]), term(t[3], _depth + 1)))
        return intern((op, *(term(a, _depth + 1) for a in t[1:])))
    if type(t) == bool:
        return ("true",) if t else ("false",)
    if type(t) == int and t.bit_length() < 512:
        return t
    if type(t) == str:
        return nominal(t)
    raise ValueError("invalid MIR atom")


binders = ("forall", "exists")


def free(t):
    if isinstance(t, str):
        return {t}
    if not isinstance(t, tuple):
        return set()
    if t[0] in binders:
        return free(t[3]) - {t[1]}
    return set().union(*(free(a) for a in t[1:]))


def subst(t, x, v):
    if not isinstance(t, tuple):
        return v if t == x else t
    if t[0] in binders:
        op, y, s, b = t
        if x == y:
            return t
        if y in free(v):
            z = "b"
            while z in free(b) | free(v) | {x, y}:
                z += "_"
            b = subst(b, y, z)
            y = z
        return (op, y, s, subst(b, x, v))
    return (t[0], *(subst(a, x, v) for a in t[1:]))


def alpha(t, env=()):
    if not isinstance(t, tuple):
        return ("#", env.index(t)) if t in env else t
    if t[0] in binders:
        return (t[0], t[2], alpha(t[3], (t[1],) + env))
    return (t[0], *(alpha(x, env) for x in t[1:]))


def sort(t, env, sig):
    if type(t) == int:
        return "Z"
    if type(t) == str:
        return env[t]
    op, *args = t
    if op in binders:
        x, s, b = args
        nominal(x)
        declared_sort(s)
        if sort(b, {**env, x: s}, sig) != "Bool":
            raise ValueError("binder")
        return "Bool"
    a = [sort(x, env, sig) for x in args]
    if op == "if" and len(a) == 3 and a[0] == "Bool" and a[1] == a[2]:
        return a[1]
    if op in OPS:
        return infer(op, args, a)
    if len(a) == 2 and a[0] == a[1] and a[0] in ("Q", "R", "N"):
        if op in ("le", "lt"):
            return "Bool"
        if op in ("add", "mul") or op == "sub" and a[0] != "N":
            return a[0]
    if op in ("true", "false") and not a:
        return "Bool"
    if (
        op == "not"
        and a == ["Bool"]
        or op in ("and", "or", "implies")
        and a == ["Bool"] * 2
    ):
        return "Bool"
    if op == "eq" and len(a) == 2 and a[0] == a[1]:
        return "Bool"
    if a == ["Z", "Z"]:
        if op in ("add", "sub", "mul"):
            return "Z"
        if op in ("le", "lt"):
            return "Bool"
    if op in sig and a == sig[op][:-1]:
        return sig[op][-1]
    raise ValueError(("sort mismatch", op, a))


@dataclass(frozen=True)
class State:
    O: str
    gamma: tuple
    G: tuple
    K: tuple = ()
    D: tuple = ()
    B: tuple = ()
    H: tuple = ()

    def advance(self, action, established=(), obligations=(), barriers=()):
        return replace(
            self,
            K=self.K + tuple(established),
            D=tuple(obligations),
            B=self.B + tuple(barriers),
            H=self.H + (action,),
        )

    @property
    def id(self):
        return key(vars(self))


def read(d):
    env = d.get("objects", {})
    sig = d.get("signature", {})
    if not isinstance(env, dict) or not isinstance(sig, dict):
        raise ValueError("declarations")
    for name, s in env.items():
        if type(name) != str or type(s) != str:
            raise ValueError("object")
        nominal(name)
        declared_sort(s)
    for op, a in sig.items():
        if (
            op
            in "true false not and or implies forall exists eq le lt add sub mul".split()
            or op == "if"
            or op in OPS
            or not isinstance(a, list)
            or not a
            or any(type(t) != str for t in a)
        ):
            raise ValueError("signature")
        nominal(op)
        for name in a:
            declared_sort(name)
    domains = d.get("domains", {})
    if not isinstance(domains, dict):
        raise ValueError("finite carriers")
    for s, values in domains.items():
        nominal(s)
        if (
            s in ("Z", "Bool", "N", "R", "Q")
            or not isinstance(values, list)
            or not values
            or any(type(v) != str for v in values)
            or len(set(values)) != len(values)
        ):
            raise ValueError("finite carrier")
    context = d.get("context", [])
    if not isinstance(context, (list, tuple)):
        raise ValueError("context must be a sequence of propositions")
    gamma = tuple(map(term, context))
    goal = term(d["goal"])
    for x in gamma + (goal,):
        if sort(x, env, sig) != "Bool":
            raise ValueError("proposition expected")
    return State(wire([env, sig, d.get("domains", {})]), gamma, (goal,))
