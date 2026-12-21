# Mathematical Reasoning Accelerator (MRA) — inside FORGE 1.1

MRA is a checked route in FRONTIER 5.1, not a second engine or a model.
Its contract is to return the decisive mathematical transformation, the
condition under which it is valid, and a replayable proof, rather than
giving the host a wider tree of unverified options. The host's hidden
reasoning, weights and token consumption are outside this interface.

## Implemented contract matrix

| Requested mechanism | Executable result | Precise limit |
|---|---|---|
| Reasoning compression | Compact handoff with one content-addressed local receipt; exact proof bytes can be retrieved after replay. Conditional subproofs can also be presented as macros. | Presentation compression does not remove primitive proof steps or prove host token savings. |
| Shortcut discovery | Construct an exact rational shift filter from the recurrence and requested formula. | Constant rational coefficients, 1–8 lags, at most 6 nonzero rational exponential bases with polynomial degree at most 4. |
| Goal-directed synthesis | Chooses a recurrence mode relevant to the target, discovers hidden shared proof motifs, or eliminates interior variables not queried at network terminals. | The available exact constructors determine the search space. No promise to produce a shortcut for every valid result. |
| Backward reasoning | Reverse dependency cone in the weighted proof selector, backward binding of macros on fresh names, and reconstruction from projected recurrence conditions. | Supplied ground rules are conditional assumptions, not externally discovered or certified theorems. |
| Proof graph optimization | Minimizes the sum of the costs of **distinct rules actually fired**, not the sum of independently selected proof trees. A checked lower bound must meet a feasible upper bound before the result is called optimal. | 256 atoms, 512 rules; finite state and replay limits. Otherwise open, optionally with an independently checkable incumbent interval. |
| Structural reduction | Exact terminal network and lift preserving every boundary response and its minimum energy. | Finite undirected positive rational conductances, explicit terminals, no unsupported floating-point or arbitrary operator reduction. |
| Pruning | Eliminates rules outside the goal cone, redundant exact states and graph routes that cannot connect; uses a certified incumbent cutoff. | Heuristics order exploration. Neither low predicted value nor budget exhaustion can prove impossibility or optimality. |
| Insight delivery | Renders the mathematical card from checked certificate fields; the verifier can reject a changed displayed insight or wrong original problem ID. | The card is not itself a proof, and reconstructing it never approves unverified prose. |
| Dynamic macros | [Invents repeated subproofs](MRA_MACROS.md), abstracts their bindings, and verifies an expansion on a fresh rule set and goal. | Bounded verified grammar extension, not arbitrary new axioms, arbitrary executable Python or unrestricted program synthesis. |
| Inference cost optimization | Exact scope-local work counters plus separate recorded elapsed times and handoff bytes. | No equality between abstract work, elapsed time and inference cost; no measured provider tokens or blanket efficiency claim. |

## Decisive example

Running the user's exact example without a supplied substitution gives:

```text
b[n] = a[n+1] - a[n]
b[n+1] = 2*b[n],  b[0] = 2
```

The checker uses the rational factor identity
`E² - 3E + 2 = (E - 2)(E - 1)` for the shift operator `E`. The target
formula has the same first difference; it agrees at `a[0] = 1`, which
recovers the entire sequence. The native constructor counted 34 work
units, including its first replay, against 36 for direct substitution.
The outer engine independently rechecked the exported result; including
that recorded check gives 51 versus 56 before fixed overhead. The larger
value is the interpretable step, not a large established speed advantage
on this tiny case.

## Measured controls

- A proof with shared premises costs **8**, whereas separately choosing
  cheapest premise proofs and then taking their union costs **9** on the
  same graph. On a 70-rule chain the exact optimum is certified without
  exploring proof states. [Proof method](MRA-MINIMUM-PROOF.md)
- In the 70-rule [public delivery control](../benchmarks/mra55_public_delivery_results.json),
  serialized JSON median fell **2,358 → 1,106 bytes** with the same proof
  and the same mathematical insight, retrievable by receipt. A small
  proof need not benefit and local receipt persistence has a cost.
- In the [matched return-bridge control](MRA55-BRIDGE-COST.md), identical
  receipts took **2,430 → 1,409 logical units**. Alternating latency
  controls did not show a reliable general wall-clock win.
- In the [network-ordering control](MRA-BOUNDARY-REDUCTION.md), the same
  verified terminal model took **1 vs 220 pair updates** and **122 vs 448**
  constructor/replay units, for guided versus input order. This does not
  establish globally optimal elimination order.
- On the [macro transfer example](../examples/forge55_macro_transfer.py),
  12 primitive steps can be presented as four calls plus a three-step
  definition. All 12 still replay. Its compressed representation actually
  occupies more JSON bytes in this small example (497 vs 153).
- The [independent audit](MRA55-INDEPENDENT-AUDIT.md) covers exact positive
  and negative proofs, budget stops, altered hypotheses, independent subset
  enumeration and mismatched handoffs.

## Use

```sh
python -B -m frontier.harness 'FRONTIER CHECK'
python -B -m frontier.harness 'FORGE ACCELERATE' - < examples/forge55-difference-shortcut.json
python -B -m benchmarks.mra55_public_delivery
python -B -m unittest discover -s tests
```

The example asks for full details; omit `detail` (or use `"compact"`) to obtain
a saved content hash and omit the inline proof. Query
`FORGE ACCELERATE REPLAY` with `receipt`, optionally `expected_problem`,
`expected_insight`, or `include_certificate: true`, in the same local
workspace. Full mode writes no local receipt. The archive and training
stay off the discovery path and no additional service call is implicit.

Uniform synthesis over unknown mathematical structures and guarantees about
all possible proofs are not established. This implementation enlarges checked
operations in declared fragments. It does not solve an open conjecture or
establish an advantage over a live Astra-only baseline.
