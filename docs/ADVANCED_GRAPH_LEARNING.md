# LOGOS offline neural experiments

`logos.graph_learning` supplies three separate CPU PyTorch mechanisms. They work on copies of the small LOGOS typed-DAG controller, not on Astra or ChatGPT weights. No method deploys itself or writes a research checkpoint. Learned scores change routing only; all mathematical claims still need independently replayable certificates.

- **Contrastive semantics:** `contrastive(seed, triplets, epochs, budget)` checks that anchor and positive have identical complete Boolean truth tables in the submitted scope, and the negative reverses the entailment verdict. Every member also must pass finite certificate replay. The trainer backpropagates a smooth triplet loss through actual embeddings and graph message gates. Currently the truth-table check supports quantifier-free Boolean goals and at most six Boolean objects; this is not a general semantic equivalence checker.
- **Episodic meta-learning:** `meta_init(seed, support_episodes, inner, budget)` uses first-order Reptile. It trains an inner model on checked support actions and moves the shared initialization toward that model. `adapt(seed, support, epochs, budget)` clones and updates it using support only. Neither API accepts query answers. A new compatible support set can adapt the initialization without altering the original.
- **Novelty-aware distillation:** `distill(teacher, rows, teacher_support, epochs, budget)` fits a compact ten-weight-per-action student. Soft teacher labels are blended with directly verified action outcomes, weighted by structural overlap with known teacher support and heuristic uncertainty. `student_scores(student, case, budget)` is pure Python. This distills LOGOS routing, not a language model, and the student cannot certify a proof.

Support observations are produced by executing a metered operator and replaying any closure. Incomplete searches, partial evidence and unchecked results never become positive labels; only bounded completed misses used by the established feedback gate can be negative routing labels. Training cases contain typed mathematical statements and declarations only, not runtime settings or certificates. Full benchmarks must isolate problem families and prevent semantic duplication, beyond these limited fixtures.

## Reproduce the fixed development control

With optional CPU PyTorch 2.6.0 installed:

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -B -m unittest tests.test_graph_advanced_learning -v
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -B benchmarks/graph_advanced_learning.py
```

The reference run used two exactly checked training triplets and two untouched triplets. Contrastive training loss fell from 0.88457 to 0.88431. On the untouched triplets, the margin improved modestly in both, but one remained incorrectly ordered; this does not demonstrate general semantic transfer. Distillation loss on eight checked training outcomes went from 0.69315 to 0.60800. All three conditional controllers (meta initialization, support-only adaptation, and student) chose the same finite action on each of six held-out queries: all six certificates validated and each controller used 31 charged work units. No advantage on solving problems, no generalization to difficult conjectures, and no causal token saving was shown. Parameters were frozen throughout final query evaluation.
