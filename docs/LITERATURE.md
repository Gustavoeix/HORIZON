# Literature screening and typed proof-source provenance

`FRONTIER LITERATURE` checks a requested mathematical scope against a small
curated, versioned set of **primary-source cards**. This is evidence routing,
not automated proof checking, web search, or an exhaustive novelty search.
The local command is deterministic, read-only, and makes no external requests.

```sh
python -B -m frontier.harness 'FRONTIER LITERATURE' '{
 "claim":{"family":"c4_supersaturation",
          "scope":{"orders":"all","quantifier":"asymptotic","excess":[1,1]},
          "conclusion":"sqrt_order"}
}'
```

## Matching and trust boundaries

The command checks explicit graph families, threshold conventions, interval
coverage and direction of bounds for the two curated graph families. It
checks construction kind, source premises and conclusion for topological
maps, and the rule, logic and direction of use for the propositional card.
The typed cards were written from source statements, not inferred from titles,
and machine comparison checks the **encoded scope only**. It does not audit
the source proof. A known result may cover a more restrictive request when
the implication is explicit (for example, P8-free implies P10-free). Finding
nothing never means a result is new. The output binds scope and catalogue
with hashes for reproducible screening; these are not signed attestations.

Some relevant distinctions:

- `prior_result_covers_request`: inspect and replay the cited claim before
  using it mathematically; do not claim novelty for the covered result.
- `restricted_subfamily` or `missing_hypotheses`: expose what is missing;
  narrower results do not close broader goals.
- `threshold_mismatch`: a named edge baseline or excess interval is not
  automatically the extremal threshold being queried.
- `reported_counterexample_targets_request`: the exact statement in an
  unreviewed preprint would negate the requested universal claim **if valid**.
  This routes to proof audit, never to a locally established refutation.
- `reported_same_conclusion`: a preprint reports the conclusion in range;
  numerical reproduction or comparison is not a discovery.
- `strategy_transfer_with_explicit_obligations`: a proof step suggests an
  operator whose conditions still need to be checked on the target.

The host may separately retrieve a cited primary publication, inspect later
versions, and use a verifier on a permitted artifact. No source text is
executed. No citation or title can be passed off as an executable certificate.

## Available inputs

| Family | Scope | Conclusion examples |
|---|---|---|
| `c4_supersaturation` | `orders` (all, odd, even, even_q_plane, dyadic_plane, power_four_successor); `quantifier` (all or asymptotic); inclusive `excess` interval, null upper bound for no cap; optional `baseline` (actual_extremal or polarity) and `cycles` (noninduced or induced) | `sqrt_order`, `q_minus_one`, `at_least_two`, `o_sqrt_subsequence` |
| `power_two_cycles` | `min_degree`, `max_order`, `forbidden_induced_path_order` (null means no restriction); optional `cycles` and `max_diameter` (finite, connected scope) | `power_of_two_cycle`, `four_or_eight` |
| `rooted_forest` | `setting` (paired_state_forest or arbitrary_finite_orientation), Boolean `acyclic`, `outdegree` (zero_roots_one_nonroots or unspecified) | `one_root_per_component` |
| `topological_map` | `maps` (binary_product or composition), `space` (arbitrary or finite), and a list of explicit component hypotheses | `continuous`, `pointwise_continuous`, `homeomorphism` |
| `propositional_logic` | `calculus` (intuitionistic or classical), `form` (equivalence or forward_implication) | `and_commutativity`, `or_commutativity`, `excluded_middle` |

## Scope controls from actual sources

- The [He–Ma–Yang article](https://doi.org/10.1016/j.jctb.2021.01.007) gives
  a q−1 bound at its polarity threshold for orders q²+q+1. Its [first preprint](https://arxiv.org/pdf/1912.00986v1#page=1)
  records the extremal-number equality in the appropriate large prime-power
  regime. The actual-threshold card uses only the dyadic subfamily, not an
  equality for arbitrary n. The order q²+q+2 is distinct: the two order
  families have different parity for even q.
- A [versioned Howe–Huffman–Kohlmeyer–Kruer preprint](https://hexagonmath.org/pdf/2611.00751v1#page=1)
  claims little-o of square root at actual excess one on an unbounded
  q²+q+2 subsequence for powers of four. Its claim directly conflicts with
  the universal square-root lower bound. The checker does not verify the
  preprint’s deficiency, completion or trace arguments, and does not
  assert that Erdős #60 is resolved.
- [Hu–Shen, Theorem 1.1](https://doi.org/10.1016/j.disc.2024.114175) proves
  a 4- or 8-cycle under minimum degree at least three and exclusion of an
  induced ten-vertex path. [Garcia’s preprint](https://arxiv.org/abs/2609.04686v1)
  reports the finite threshold through 23 vertices and linked DRAT artifacts.
  [Ducoffe–Dumitru](https://arxiv.org/abs/2609.28594v1) report verification
  through 40 for the general power-of-two target. [Hegde–Sandeep–Shashank](https://arxiv.org/pdf/2410.22842v2#page=4)
  report P13-free for any power of two, but only P12-free for the 4/8-specific
  conclusion. [Uyar's external formalization report](https://www.aliuyar.dev/math/erdos-gyarfas-cycles/)
  claims P17-free power-of-two cycles and diameter-three 4/8 at minimum degree
  three. The external verifiers were not replayed here. A smaller finite
  computation is reproduction, not new or universal.
- [Mathlib `Continuous.prodMap`](https://leanprover-community.github.io/mathlib4_docs/Mathlib/Topology/Constructions/SumProd.html#Continuous.prodMap)
  uses continuity of **both** factor maps and concludes continuity of their
  binary product map. It does not imply composition or inverse continuity
  without separate reasoning. [Lean `And.comm`](https://leanprover-community.github.io/mathlib4_docs/Init/Core.html#And.comm)
  supplies the conjunction rule, rather than a theorem about another connective.

## A concrete proof-text extraction

In OpenAI/math (pinned commit `25d68c071b4859f800ddbe07a3d51f37830104d2`),
the [root-components lemma and proof](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/Paired-states-and-Hamiltonian-cycles-in-cubic-bipartite-planar-graphs-September-24-2026/build/paper.tex#L598-L614)
in the Barnette manuscript orient Q_s with partner state r. Each nonroot
contributes one outgoing edge; each root contributes zero. In a tree component
with q vertices and a roots the same count is q−a and q−1, so a=1. This
includes singleton components. It does not reestablish the existence of the
paired-state forest or prove Hamiltonicity.

The independently checked finite exercise implements only this abstraction:
```python
from logos.literature import root_balance

root_balance({
    "vertices": 6,
    "edges": [[0, 1], [1, 2], [3, 4]],
    "roots": [2, 4, 5],
})
```
It verifies the graph and the outdegree premises before computing component
edge/root counts. A cycle or wrong outdegree returns failed premises, not a
refutation of the lemma. This extraction is linked to the actual proof text
for manifest paper M432 / family 180. No individual NOUS trajectory has been
matched to the proof span, and the paper does not expose hidden model reasoning.
