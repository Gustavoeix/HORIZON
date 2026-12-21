# Exact residual concepts and executable recognition

This module learns a new symbolic representation of a language presented as
a Boolean formula over up to four deterministic recognizers. It does not
copy their Cartesian product into the output, nor does it claim that
agreement on a finite set of observations specifies a unique language.

```python
from logos.automata_invention import (
    invent_recognizer, verify_recognizer, compile_recognizer,
)

spec = {
    "alphabet": ["a", "b"],
    "components": [
        {"initial": 0, "transitions": [[1, 0], [1, 1]], "accepting": [1]},
        {"initial": 0, "transitions": [[0, 1], [0, 2], [2, 2]], "accepting": [0, 1]},
    ],
    "accept": ["and", 0, 1],  # At least one a and no consecutive bb.
}
result = invent_recognizer(spec)
certificate = result["certificate"]
assert verify_recognizer(spec, certificate)["equivalence"] == "proved"
recognizes = compile_recognizer(spec, certificate)
assert recognizes(iter("bababab"))
assert not recognizes(iter("babbab"))
```

The transition-table columns follow the explicit alphabet order. Formula
leaves index component acceptances, or combine them by `and`, `or`, `xor`
and `not`. The resulting procedure is a left fold over the stream of symbols.

* **Concept discovery:** A prefix's row records which suffix experiments
  lead to acceptance. Equal rows suggest a common residual language.
  Inconsistent rows demand a new suffix. If the current abstraction
  differs from the supplied language, breadth-first search of its product
  with the specification supplies a shortest distinguishing word and
  the learner adds all its prefixes (Angluin-style observation tables).
* **All-word proof:** A separate replay checks that the submitted relation
  contains the initial pair, that every related pair gives the same
  output, and that the relation is closed under every symbol. Induction
  then proves equivalence on every finite word, independently of any
  training horizon. Replay is bound to the original specification.
* **Minimality lemma:** If every proposed state is reachable and every
  pair has an exact suffix producing different outputs, no smaller
  deterministic table can recognize that language: mapping both
  corresponding prefixes to the same state would force identical
  suffix outputs. The verifier checks this evidence independently. It
  can accept equivalence without a minimality claim when witnesses are
  omitted.
* **Executable result:** The compiled state transition fold has no
  fixed input-length ceiling. The certification and discovery budgets
  do impose bounds on dimensions and exploration. The operation
  remains open if it cannot complete exact proof; sample-only guessing
  and arbitrary user-defined code are not part of the fragment.

Run `python -B -m benchmarks.concept_generalization` from the project root
for seed-fixed comparisons with an independently written product minimizer,
short-word oracle controls, and input words longer than the search
horizon. These tests establish regression coverage for this fragment, not
general mathematical ability or improvement over a model.
