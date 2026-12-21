# Exact finite Markov gluing

`FRONTIER TRANSFER` with `markov_gluing_spec` carries out a finite binary instance of the running-intersection gluing pattern. It does not infer that an arbitrary set of consistent pairwise observations has a global joint or certify entropy inequalities.

```sh
python -B -m frontier.harness 'FRONTIER TRANSFER' '{"markov_gluing_spec":{
  "kind":"finite_binary_markov_gluing","vertices":3,
  "bags":[{"variables":[0,1],"mass":[[1,4],[1,4],[1,4],[1,4]]},
          {"variables":[2,1],"mass":[[1,2],[1,4],0,[1,4]]}],
  "tree":[[0,1]]}}'
```

The ordered variables in each table are read left to right as binary digits (first variable is most significant); the global order is 0, 1, … . Rational pairs are `[numerator, positive_denominator]`. The output joint here is (1/4, 0, 1/8, 1/8, 1/4, 0, 1/8, 1/8). Send the same specification and its certificate to `FRONTIER VERIFY` for replay.

The checker requires a connected tree, total vertex coverage, connected bag support for each variable, and equal adjacent distributions on each separator. For a leaf B, the running-intersection condition identifies its intersection with all other bags with its parent separator S. Attach B by the conditional of its new variables given S. On every positive-mass separator state this sums to one when summing over the new variables, preserving the old joint; and the new bag marginal is recovered by multiplying by the separator law. Zero separator states have zero joint mass, so no conditional value is needed. Iterating over the tree proves the local marginals extend. An explicitly connected tree edge with empty separator glues independent pieces; an accidentally disconnected bag graph is rejected as outside the scope.

Generation uses conditional expansion. Replay uses cross multiplication against the product of all bag masses divided by the product of all separator masses, with an explicit zero-denominator mass check, and independently sums the full returned joint against each submitted original marginal. The certificate proves existence of this tree-factorized joint, not uniqueness among all joint laws with the same marginals. Bounds: at most 10 binary variables and 8 bags of width at most 5. No floating point, external solvers, or unbounded enumerations.
