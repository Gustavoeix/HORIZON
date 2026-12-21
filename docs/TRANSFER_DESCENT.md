# A checked structural transfer: multiset descent → term termination

`FRONTIER TRANSFER` is an opt-in mathematical operator, not unrestricted analogy. Its source and target have different syntax and semantics: unordered resource vectors versus ordered, branching terms with variables. The kind strings select exact mathematical fragments; unknown target semantics are rejected.

## Reproduce
```sh
python -B -m frontier.harness 'FRONTIER TRANSFER' '{
  "source":{"kind":"multiset_rewrite","resources":["C","B"],"weights":[3,1],
    "rules":[[[1,0],[0,2]],[[0,1],[0,0]]]},
  "target":{"kind":"term_rewrite","claim":"strong_normalization",
    "signature":{"F":1,"P":2,"B":1,"E":0},
    "rules":[[["F","?x"],["P",["B","?x"],["B",["E"]]]],[["B","?x"],"?x"]]},
  "budget":100}'
```
The first term rule **increases** node count. Exact bounded search finds the constructor map after 58 candidates: F ↦ (1,0), B ↦ (0,1), P and E ↦ (0,0). Every one-step rewrite drops `3·#F + #B` by one. This conclusion covers every finite starting term and every sequence of valid rewrite choices, not a finite sample.

## What the bridge proves
A source rule consumes vector u and produces v: for all residual x ∈ ℕᵈ, u+x → v+x. Natural weights w are supplied as the source certificate; the checker recomputes w·u > w·v on **every** source rule (not only the chosen images). Nonnegativity gives the lower bound zero.

A bridge assigns each target constructor a nonnegative resource vector. The interpretation of a finite term is the sum of its constructor images. For a target rule L → R, the checker requires:

1. Each variable occurs equally often in L and R. Variables may be repeated if balanced.
2. For some source rule u → v there is a *common nonnegative residual* b such that the constructor sums of L and R are respectively u+b and v+b. Equal vector differences alone do not prove an enabled step.
3. The induced scalar sum of constructor costs decreases strictly from L to R. The replay recomputes this directly from target syntax and source weights.

After any substitution, both sides gain the same resource vector by (1). In any surrounding one-hole term context, both gain the context's constructor vector. Thus the interpreted redex is always an enabled source step by (2), and its natural-valued rank strictly decreases by (3). An infinite target sequence would give an infinite strict descent of naturals. This justifies the universal termination conclusion for that target. Equivalently every finite prefix has length at most the rank of its initial term, assigning any unsubstituted variable weight zero.

## Replay and limits
Supply the exact same source and target and the returned `certificate` to the command, or call `logos.transfer.verify_transfer(original, certificate)`. The digest binds both statements and the constructor map but is not proof by itself: the checker re-parses arities and variable multiplicities, rechecks every transition and reconstructs the additive decrease. Open search returns no mathematical refutation. No external solver or model is called.

Automatic bridge search considers only zero/unit constructor images in lexical order and stops after at most the given budget (maximum 1,024). An explicit `bridge` permits larger nonnegative vectors. Bounded simulations, finite first-order syntax, balanced multiplicities and linear nonnegative source ranks are deliberate limits. The default is a single source step. No inference about arbitrary language semantics, confluence, arbitrary rewrite systems, learned generalization or other disciplines follows. This is an executable checked transfer schema and not an independent Lean formalization.

Tests: `python -B -m unittest discover -s tests -p test_structural_transfer.py -v`. They include semantic scope and target mutation, forged witness indices, omitted source enabling conditions, variable duplication, bad arities, and exhausted search.


## Compositional transfer (second iteration)

Set `source_depth` to allow multistep resource witnesses (default 1, maximum 8). Bounded breadth-first search explores exact enabled transitions from each interpreted left-hand side and stops at the matching right-hand side. The checker recomputes every step in the claimed order. `path_budget` counts transition probes across the entire search, not per candidate (maximum and default 262,144). Exhausting that budget leaves the result open. Every path is nonempty; any intermediate state with rank at or below the target rank cannot extend to a witness and need not be explored. Strict source descent and nonnegative resource enabling remain exact checks, not search assumptions inherited unchecked from the input.

For a control that needs composition, choose source C → B → 0 with weights (2,1), and term rules F(x) → G(x), G(x) → x, and F(E) → E (F and G unary, E nullary). Each source step decreases rank by one. Any additive interpretation using a single source step per target rule would have to make F cost two (from the first two rules) and one (from the third rule). With `source_depth:2`, the transfer finds F ↦ (1,0), G ↦ (0,1), E ↦ (0,0), and the proof records rule-index paths `[[0], [1], [0, 1]]`. The rank strictly decreases on all contexts/substitutions. The last rule consumes the same two units of rank as the two-step resource path, even when intermediate states have no counterpart in the target. This verifies composed transfer; it does not claim arbitrary analogical learning.

To see why paths preserve the universal proof, the same extra vector x from the surrounding context and substitutions can be added at **every** source intermediate state. Enabling is monotone under a common nonnegative addition. Consequently the exact path still exists after contextual rewriting on the target, and the independent scalar check applies unchanged. Old one-step certificates retain their original format and verifier contract.
