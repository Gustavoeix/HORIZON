"""Compile a pinned theorem into open obligations, never imported truth."""
import re
from urllib.parse import urlsplit

from ..store import require, sha
from .schema import fields, ids, statement, text


def compile_transfer(d, goal):
    fields(d, ("source", "map", "hypotheses", "input", "output"))
    source = fields(d["source"], ("url", "revision", "locator", "statement", "status"))
    u = urlsplit(text(source["url"], 1000))
    require(u.scheme == "https" and u.hostname and not u.username and not u.password, "source must be an HTTPS reference")
    require(isinstance(source["revision"], str) and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64}|v[1-9][0-9]*)", source["revision"]),
            "supply immutable revision, content digest or pinned edition version")
    text(source["locator"], 350)
    text(source["statement"], 5000)
    require(source["status"] in ("unreviewed", "audited", "disputed"), "invalid source review status")
    m = fields(d["map"], ("from_domain", "to_domain", "construction", "preserved", "lost"))
    for v in m.values():
        text(v)
    inputs = statement(d["input"])
    lift = statement(d["output"])
    require(lift["scope"] == goal["scope"], "lift must return to the exact target scope")
    require(lift["claim"] != goal["claim"], "specify the implication back, not a copy of the goal")
    h = d["hypotheses"]
    require(isinstance(h, list) and len(h) <= 12, "too many theorem hypotheses")
    names = ids([fields(row, ("id", "original", "mapped"))["id"] for row in h], 12)
    mapped = [{"source_hypothesis": name, "original": text(row["original"]), "obligation": statement(row["mapped"])}
              for name, row in zip(names, h)]
    return {"source": source, "source_digest": sha(source), "mapping": m,
            "open": [{"kind": "domain-map", "obligation": inputs},
                     *[{"kind": "source-hypothesis", **row} for row in mapped],
                     {"kind": "lift-back", "target_digest": goal["digest"], "obligation": lift}],
            "imports_truth": False}
