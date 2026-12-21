# Exporting supplied Horn certificates to Lean

This path certifies positive **ground** Horn implication and witnessed
non-entailment. It is not a prover for arbitrary first-order logic or an
assurance that a natural-language problem translates to the submitted atoms.

`logos.formal36.invoke({"spec": spec, "certificate": certificate})` takes the
exact `facts`, `rules` and `goal` supplied to the premise audit and a
**required existing certificate**; it will not run the solver to replace a
missing or rejected one. A `receipt` from a previous export is optional. When
supplied, all three digests (spec, certificate, and generated source) must
match, even if different premises happen to imply the same goal. A missing
receipt does not prevent a valid certificate for the submitted problem from
being checked. The analyzer compares that exact scope, not the intention of the
sender or the original history of a valid reusable mathematical certificate.

Each atom label maps to a generated numerical index. The labels do not appear
in Lean source or become commands. Rules are curried implications, their
theory is the conjunction of **all** rules, and `holds v n` says that a Boolean
valuation makes the nth atom true. No proposition is taken as a Lean axiom:
the rules and facts are local assumptions in the theorem, and witnesses
satisfy those same formulas. Valuations range over all functions
`Nat → Bool`; since the generated formulas only use finitely many atom
indices, this captures exactly all Boolean assignments to the supplied atoms.

For a positive certificate, Lean replays the supplied rule applications to
prove the goal from retained facts, then proves the claimed consequence under
the original facts. For each deleted retained fact it replays the supplied
explicit valuation to prove an existential countermodel and an accompanying
non-entailment theorem. This certifies inclusion minimality (no retained fact
can be dropped), not minimum cardinality among all sufficient subsets. For a
negative certificate, both witness and non-entailment use the complete
original premise list.

Without a trusted host Lean executable, the result is `lean_generated` and
`kernel_checked=false`; local replay does not make it E5. The host may pass an
absolute Lean 4 path in the trusted in-process `lean_binary=` argument. Mission
JSON may not choose a binary, tactic, import, or source. The runner executes
only a fresh fixed-grammar generated file in a bounded temporary directory.
Only a successful Lean run with an axiom-free audit for **each** conclusion
returns `lean_verified` and E5. A failure, unexpected audit, or exhausted
budget is not proof.

Run the tests, including real Lean verification, with a trusted official
installation (tested on Lean 4.35.0, no Mathlib):

```sh
FRONTIER_LEAN_BINARY=/absolute/path/to/bin/lean \
  python -B -m unittest tests.test_formal36 -v
```
