# Executable proof macros (PRISM 1.1)

A learned macro is a **conditional, hygienic proof schema**, not an axiom.
It can package repeated local derivations and guide a *new* goal by running
its learned proof structure backward. Each successful application is expanded
and checked against the new problem's original ground rules and hypotheses.
No source proposition, interpretation of an atom name, or new ground rule
carries over across problems.

## Two public contracts

1. `proof_macro_synthesis` takes `hypotheses: [atom]`, `rules: [{id, premises,
   conclusion, cost?}]`, and either `goals: [atom]` or `goal: atom`. Distinct
   string IDs identify primitive rules; costs are nonnegative integer units,
   default 1. Optionally provide `traces: [{goal,steps: [rule_id]}]` in goal
   order; the checker replays them and rejects unused steps, redundant heads,
   or a compressed expansion differing from the supplied source. If absent,
   a forward agenda discovers one trace for each goal and removes steps
   outside its dependency cone. It does not search for the most compressible
   primitive proof. `max_span` is 2–12 (default 6).
2. `proof_macro_application` takes the previous `certificate.operator`,
   *new* `hypotheses`, `rules`, and `goal`. **No target trace, binding, or
   proposed intermediate lemmas are inputs**. The solver walks from the
   requested conclusion toward the guards, unifying the abstract
   dependencies with original target rules. Its certificate contains a
   substitution, not a success flag. Independent verification expands the
   substitution to the actual ordered primitive rule IDs, rechecks the
   structural DAG, goal, guards, freshness and original costs without
   calling either search routine.

Both public functions, `discover(p, budget=...)` and `verify(p,c)`, also work
directly in `frontier.forge.macros55`. The lower-level
`instantiate(p,schema,bindings,established)` checks the **conditional**
implication on a synthesis packet without asserting that the caller proved its
entry guards. Public application replay instead takes guards only from the
target problem. The input uses the same rule shape as `minimum_horn_proof`;
a `steps` sequence can be submitted as a source trace. No macro is treated as
a cheap primitive in an optimality certificate.

### What is mined?

The miner enumerates bounded contiguous regions of verified source tapes,
abstracts atoms by first occurrence, and infers minimal **syntactic** boundary
premises. Every internal derivation must feed the final conclusion, and no
internal-only result may escape into a later primitive inference. It ranks
single templates using nonoverlapping repeated instances, encouraging savings
after charging the cost of the definition; at least two different injective
groundings are required. A call stores the binding of the abstract slots
to real atoms. Every internal atom must be fresh in that proof, and every
instantiated clause must identify exactly one original rule (ambiguous rules
with the same premises and conclusion are conservatively not folded). The
only visible result of a call is its declared final conclusion. No options
for changing the mathematical checker or promoting an assumed theorem exist.

### Reproduce the example

```sh
python -B -m examples.forge55_macro_transfer
python -B -m unittest discover -s tests -p test_macros55.py -v
```

The example mines a multiply–multiply–weaken dependency pattern from four
product-bound proofs. For a previously unseen ordered-relation problem it
finds the intermediate atoms `a≤c` and `a≤d` and reconstructs the conclusion
`not(d<a)`. Target rules have unrelated IDs, and one target rule lists its
premises in reverse order. This demonstrates **structural transfer in an
explicitly supplied ground theory**, not discovery of the order axioms or
arithmetic facts themselves.

| Scoped metric in example | Value |
| --- | ---: |
| Source primitive proof steps | 12 |
| Operator invocations displayed | 4 |
| One-time definition steps | 3 |
| Net presentation steps saved | 5 |
| Original steps actually replayed | 12 |
| Original tape JSON / macro+tapes JSON | 153 / 497 bytes |
| Fresh target: displayed / replayed steps | 1 / 3 |
| Host tokens or cost advantage | Not measured |

For source rule count `N`, template length `L` and `k` calls, the displayed
stream contains `N-k(L-1)` instructions, and the definition adds `L`
instructions once. Savings in this model **do not** imply fewer original
inferences, shorter serialized witnesses, fewer exploratory states, lower
latency, or fewer host tokens. The report measures canonical JSON bytes
separately; the short sample certificates genuinely get *larger*. Discovery
units count bounded source checks, agenda events, windows and placements;
application units count indexing, search states and matching attempts.
Parsing, validating and replaying are distinct from these search budgets.

### Limits

Only finite positive ground Horn theories, one exposed result per macro, and
injective renamings with fresh intermediates. Negation-like atom labels are
opaque symbols, not negation-as-failure. Source mining respects the supplied
proof and premise order and may miss equivalent permutations/interleavings.
Fresh target matching treats rule premise order as irrelevant; unification
is budgeted and can abstain. The miner is bounded by 4,096 rules, 64 distinct
goals, 512 steps per trace/4,096 overall, and 250,000 stored candidate slots.
No global optimum over compression grammars, completeness for arbitrary proof
languages, or general host-model speedup is claimed.
