# HEURESIS: checked multiset-rewrite synthesis

Each rule consumes and produces a fixed vector of natural numbers. The rule is
available exactly when every coordinate of the current marking dominates the
corresponding consumption. Firing subtracts consumption and adds production.
There are no implicit fairness hypotheses, priorities, zero tests or
inhibitor arcs. A marking is just a vector of counts.

```python
from frontier.harness import invoke

spec = {"dimension": 3, "rules": [
    {"consume": [1, 0, 0], "produce": [0, 2, 0]},
    {"consume": [0, 2, 0], "produce": [0, 0, 1]},
    {"consume": [1, 0, 0], "produce": [0, 0, 1]},
]}
r = invoke("FRONTIER HEURESIS", {"rewrite_spec": spec})
cert = r["certificate"]
audit = invoke("FRONTIER VERIFY", {"rewrite_spec": spec, "certificate": cert})
assert audit["valid"] and audit["termination"] == audit["confluence"] == "proved"

run = invoke("FRONTIER NORMALIZE", {
    "rewrite_spec": spec, "certificate": cert, "initial": [9, 1, 2],
})
assert run["state"] == [0, 1, 11]
```

## Discover, then replay

1. For each delta vector, a conservation equation requires its dot product
   with the proposed law to be zero. Rational elimination finds a basis;
   laws are represented by integer vectors. This is a basis over the
   rationals, not a claim of an integer-lattice basis. Replay checks every
   conservation equation, independent rows, and the dimension.
2. A search over positive integer weights proposes a ranking and adds a
   constraint when a concrete rule does not strictly decrease it. Replay
   checks all rules, not just those singled out during discovery. A
   positive integer potential proves termination for every natural
   marking (even though the callable executor itself has resource bounds).
3. For each pair of distinct rules, form the componentwise maximum of the
   two consumption vectors. This is the least marking enabling both. If
   their descendants join there, the same paths remain enabled after
   adding any nonnegative vector to their markings. Thus such finite
   witnesses establish local confluence for all markings. Combined
   with termination, this proves confluence by Newman's lemma. A fork
   ending in **different irreducible markings** is a checked
   nonconfluence counterexample, not an unsupported failure to join.
4. A checked ranking permits generation of a recursive normalizer:
   when a rule is available, fire the first and repeat. The executor
   uses an iterative trampoline and returns a trace. A suspended
   execution reports only its valid prefix. Give it the returned
   marking to continue; preserve earlier traces to see the full route.
   Without a confluence proof, different rule orders might disagree.

A law that takes different values at two given markings gives a reusable
unreachability lemma, even in a nonterminating system. The Python API
`logos.rewrite_discovery.find_conservation_obstruction` emits a certificate;
`verify_conservation_obstruction` rechecks its scope and exact values.
Matching values do not establish reachability.

## Limits

Dimension at most 8, at most 16 rules, consumption and production up to
512 per coordinate, and candidate ranking weights at most the explicit
bound (1–32). Critical-pair traces are capped at 2,048 steps each.
Search and replay have separate logical budgets; these work units are
not a time or token measurement. Lack of a rank under the configured
weight cap leaves termination open. Sample checks and aborted replays
do not confer validity. Recursion is restricted to this verified
decreasing rewrite schema, not generation of arbitrary programs.
