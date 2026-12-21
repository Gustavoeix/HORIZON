"""Deterministic closure of a locked, canonical LOGOS task. Never audits prose."""
from copy import deepcopy
if __package__:
    from . import hermes as h, logos
else:
    import hermes as h
    import logos

PREFIX = "LOGOS exact v1: "
SCHEMA = "arithmos/exact-audit-1"

def statement(task):
    h.require(type(task) is dict and task.get("kind") in {"algebra", "linear", "quadratic"},
              "unsupported exact task")
    return h.text(PREFIX + h.encode(task), 16000)

def bound(packet, original):
    s = h.unpack(packet)
    h.require(type(original) is dict and h.encode(original) == h.encode(s["problem"]),
              "wrong original")
    task = original.get("task")
    h.require(original.get("original") == statement(task)
              and not original.get("assumptions"),
              "automatic closure requires the canonical full LOGOS statement and no external assumptions")
    h.require(set(s["frontier"]) == {"target"} and not s["facts"] and not s.get("graph"),
              "automatic closure does not discharge external proof obligations")
    return s, task

def verified(task, certificate):
    h.require(type(certificate) is dict, "exact certificate required")
    check = logos.verify(task, certificate)
    h.require(check["valid"], "LOGOS rejected certificate: " + str(check.get("reason", "invalid evidence")))
    return "proof" if certificate["claim"] == "proved" else "counterexample"

def label(task, certificate, kind):
    return f"LOGOS exact {kind}: statement {logos.digest(task)}, certificate {h.digest(certificate)}."

def note(method, observed_tokens):
    event = {"method": method}
    if observed_tokens is not None:
        event["observed_tokens"] = observed_tokens
    return event

def submit(packet, original, certificate, observed_tokens=None):
    s, task = bound(packet, original)
    h.require(s["phase"] == "THEORY", "resolve live review before submitting a certificate")
    kind = verified(task, certificate)
    method = s.get("required_method", "direct")
    q = h.advance(packet, dict(parent=packet["sha256"], action=kind,
                              argument=label(task, certificate, kind), **note(method, observed_tokens)))
    t = h.unpack(q)
    t["exact_certificate"] = deepcopy(certificate)
    return h.seal(t)

def solve(packet, original, observed_tokens=None):
    s, task = bound(packet, original)
    h.require(s["phase"] == "THEORY", "resolve live review before exact search")
    result = logos.search(task)
    if result.get("certificate") is None:
        method = s.get("required_method", "direct")
        return h.advance(packet, dict(parent=packet["sha256"], action="failed",
                         argument="No exact LOGOS certificate found within the bounded search.",
                         **note(method, observed_tokens)))
    return submit(packet, original, result["certificate"], observed_tokens)

def audit(packet, original):
    s, task = bound(packet, original)
    h.require(s["phase"] in {"CANDIDATE", "AUDITED"}, "exact candidate required")
    previously_audited = s["phase"] == "AUDITED"
    if previously_audited:
        h.require("exact_audit" in s, "missing deterministic audit receipt")
        del s["exact_audit"]
        s["phase"] = "CANDIDATE"
    else:
        h.require("exact_audit" not in s, "unexpected audit receipt")
    certificate = s.get("exact_certificate")
    kind = verified(task, certificate)
    h.require(s["candidate"] == dict(kind=kind, argument=label(task, certificate, kind), depends=[]),
              "exact certificate does not match the candidate")
    candidate_hash = h.seal(s)["sha256"]
    s["phase"] = "AUDITED"
    s["exact_audit"] = dict(schema=SCHEMA, candidate=candidate_hash,
                           statement=logos.digest(task), certificate=h.digest(certificate),
                           claim=certificate["claim"])
    result = h.seal(s)
    if previously_audited:
        h.require(packet == result, "deterministic audit receipt does not reconstruct")
    return result
