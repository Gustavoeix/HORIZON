"""Data-only contracts used by the discovery lab."""
import re

from ..store import require, sha


def ident(x):
    require(isinstance(x, str) and re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,79}", x), "expected short lowercase identifier")
    return x


def text(x, n=1800):
    require(isinstance(x, str) and 0 < len(x.strip()) <= n, "expected bounded text")
    return x.strip()


def fields(o, required, optional=()):
    require(isinstance(o, dict) and set(required) <= o.keys() <= set(required) | set(optional), "invalid fields")
    return o


def ids(xs, cap=16):
    require(isinstance(xs, list) and len(xs) <= cap, "too many identifiers")
    out = [ident(x) for x in xs]
    require(len(set(out)) == len(out), "duplicate identifier")
    return out


def finite_scope(x):
    require(isinstance(x, dict) and x.get("coverage") == "finite", "finite scope required")
    text(x.get("universe"), 500)
    text(x.get("bounds"), 500)


def scope(x):
    fields(x, ("coverage", "universe", "bounds"))
    require(x["coverage"] in ("point", "finite", "general"), "invalid coverage")
    text(x["universe"], 500)
    text(x["bounds"], 500)
    return x


def normalize(x):
    # Conservative textual deduplication, not mathematical equivalence.
    return " ".join(x.split())


def statement(x):
    fields(x, ("claim", "quantifiers", "hypotheses", "scope"))
    out = {"claim": text(x["claim"]), "quantifiers": text(x["quantifiers"], 800), "scope": scope(x["scope"])}
    h = x["hypotheses"]
    require(isinstance(h, list) and len(h) <= 12, "invalid hypotheses")
    out["hypotheses"] = [text(z, 500) for z in h]
    return out


def statement_key(x):
    return sha({**x, "claim": normalize(x["claim"]), "quantifiers": normalize(x["quantifiers"]),
                "hypotheses": sorted(normalize(z) for z in x["hypotheses"])})


def seal_fields(x):
    return {**x, "digest": sha(x)}
