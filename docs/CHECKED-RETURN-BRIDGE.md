# Returning from discoveries to the original goal

A useful lemma search is not yet a proof of the target. The native
`discovery_return_bridge` accepts an explicit relation goal and either
constructs a new intermediate representation or composes replayed premises.
Both `FRONTIER RESEARCH` and `FRONTIER VERIFY` accept this FORGE packet:

```
{"kind":"discovery_return_bridge",
 "goal": <the original supported relation contract>,
 "evidence":[{"problem": <typed premise>, "certificate": <full native receipt>}, ...]}
```

**Automatic model synthesis.** With empty evidence, two families have a
constructive reduction. For `observable_comparison` on rational time-step
systems it computes the invariant spans of the selected observation rows,
synthesizes smaller evolution laws, and compares the resulting observations.
The checker reconstructs each reduced model from its source quotient and
replays both quotient certificates and the final comparison. In particular,
from $PT=UP$, $H=CP$, and $y_0=Px_0$, induction gives
$HT^t x_0=CU^t y_0$ at every nonnegative integer time. Different coordinate
systems and state dimensions are allowed. The comparison need not form the
direct sum of the *original* systems. A zero-dimensional observation space is
represented by a single constantly zero state when calling the comparison
checker.

For `finite_term_equivalence` the corresponding intermediate objects are
synthesized minimal observable algebras on all ground terms. Both source
reductions independently replay; positive and negative answers on the small
models lift to the source terms. These are two mathematical interpretations
of a common checked scheme, not a user-supplied intermediary, statistical
training, an arbitrary translation between formal languages, or unrestricted
theorem synthesis.

**Premise-driven synthesis.** With supplied evidence, four goal kinds are
supported: `finite_term_equivalence`, `observable_comparison`,
`universal_path_identity`, and `universal_path_inclusion`. A chosen path
is composed by endpoint matching of complete typed objects. Equalities may
be traversed in either direction. Inclusions may be used only forward.
Relational equality follows from two directed paths; a single path suffices
for containment. Universal path premises must share the same supplied type
space. A chain of matrix equalities cannot prove a relation containment.
Given $U\not\subseteq V$, $U\subseteq A$, and $B\subseteq V$, the
checker can refute $A\subseteq B$. An analogous argument uses checked
observational or term equalities on the sides of a checked disequality.
For equality goals either direction of a counterinclusion suffices. Two
negative premises are never composed into a conclusion. A proof certifies
only the submitted typed goal, not the user's prose interpretation.

**Work and replay.** In the evidence-pool route (at most 96 entries), full
native receipts are replayed only for selected premises, not for every graph
edge. If a candidate fails, the engine considers an alternative; a disconnected
or exhausted search is OPEN. Forward and reverse predecessor trees are reused
for at most four traversals per candidate graph, even with many obstructions.
The proof receipt references indices in the original pool, which is bound
in full, and its replay never performs path search. The logged bridge work
counts index, graph and native replay operations; a native replay is one
outer operation, **not** one arithmetic instruction or one token.
In automatic mode the work is the sum of the logical work reported by
the three native constructors. Neither count includes physical time for
certificate checking; benchmark end-to-end time separately. Replaying an
automatic certificate does not rerun quotient discovery.

**Reproducible controls.** Run `python -B -m unittest tests.test_compose54`.
The test constructs distinct dense systems of dimensions 17 and 18, with
hidden coordinates and different output bases. A direct comparison exceeds
the old combined limit of 32; the algorithm discovers one observable
coordinate on each side, proves equality for all times at matching growth
rates and distinguishes a pair with equal outputs at time zero but unequal
growth. Other controls cover recursion trees with binary branching, malformed
premises, reversed containments, zero observations, disconnected paths,
changed semantics, and an independently generated equality/inequality oracle.

**Boundary.** Seeds, observations and term signatures are part of the
contract. Native type, rational-width, time and packet limits remain. A
fresh free-form problem is not translated by this rule. Failure to construct
a quotient, absent premises, or failing to find a path establishes neither
truth nor falsity. This is evidence of a reusable construction in the named
fragments, not a score for creativity on all mathematics.
