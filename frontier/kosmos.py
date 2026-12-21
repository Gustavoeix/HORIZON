"""Typed analogies over explicit knowledge records. No automatic premise import."""

import json
from logos.morphe import read, key, wire, alpha
from logos.aphairesis import generalize, match


def record(db, d):
    s = read(d)
    kind = d.get("kind", "declarative")
    if kind not in (
        "definition",
        "theorem",
        "declarative",
        "negative",
        "strategic",
        "experimental",
        "procedure",
    ):
        raise ValueError("knowledge class")
    if not d.get("source"):
        raise ValueError("source")
    h = db.put(d)
    for k, v in [
        ("signature", key(d.get("signature", {}))),
        *(("object", v) for v in d.get("objects", {}).values()),
        *(("dependency", key(x)) for x in s.gamma),
        ("kind", kind),
        ("structure", key(s.O)),
        ("source", d["source"]),
        ("statement", key([s.O, alpha(s.G[0])])),
    ]:
        db.db.execute("insert or ignore into idx values(?,?,?)", (k, v, h))
    return h


def retrieve(db, d):
    s = read(d)
    env, sig, _ = json.loads(s.O)
    out = []
    for h in db.query("structure", key(s.O)):
        item = db.load(h)
        base = read(item)
        if d.get("evaluation") and item.get("family") == d.get("family"):
            continue
        try:
            pat = generalize(base.G[0], s.G[0], env, sig)
        except ValueError:
            continue
        if isinstance(pat, tuple) and pat[0] == "?":
            continue
        missing = [a for a in base.gamma if a not in s.gamma]
        out.append(
            dict(
                id=h,
                C=s.O,
                P=base.gamma,
                T=pat,
                Q=s.G[0],
                bindings=match(pat, s.G[0], env, sig),
                obligations=missing + [s.G[0]],
                source=item["source"],
                status="analogy",
            )
        )
    return sorted(out, key=lambda row: len(row["obligations"]))[:3]


def references(provider, identifier, authorized=False):
    """Resolve a single explicit identifier through a host-approved provider."""
    import re

    schemes = {
        "arxiv": (r"[0-9]{4}[.][0-9]{4,5}(v[0-9]+)?", "https://arxiv.org/abs/"),
        "oeis": (r"A[0-9]{6}", "https://oeis.org/"),
        "mathlib": (
            r"Mathlib(/[A-Za-z0-9_]+)+[.]lean",
            "https://raw.githubusercontent.com/leanprover-community/mathlib4/master/",
        ),
    }
    if not authorized:
        raise PermissionError("source authorization required")
    pattern, url = schemes[provider.name]
    if not re.fullmatch(pattern, identifier):
        raise ValueError("identifier")
    address = url + identifier
    data = provider.fetch(address, max_bytes=65536)
    if type(data) != str or len(data.encode()) > 65536:
        raise ValueError("response limit")
    return dict(
        source=address,
        digest=key(data),
        excerpt=data[:600],
        status="unverified reference",
    )
