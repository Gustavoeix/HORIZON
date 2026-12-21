# Verified neural proof guidance

The LOGOS neural proof policy is local and advisory. It shares a 16-unit tanh encoder between a pairwise edge-ranking head and a value head. Training invariant: first replay the complete certificate against its original typed goal. For at most 12 positions along that proof, rank the taken legal edge against at most four other legal edges, and regress to (0.92^k) for the observed (k)-step certified suffix. A rival edge might solve the goal too. It is **not** labeled false or mathematically impossible. The value estimate is not calibrated probability of a theorem being true.

- Run `FRONTIER LEARN` with `operators=["search"], train_proof_neural=true` to store versioned records and update both heads. Closed search paths, scoped induction certificates and mixed certificates can produce records. Unsuccessful, truncated and merely promising trajectories cannot.
- Run `FRONTIER SEARCH` with `algorithm="neural_astar"` or `"neural_mcts"`. A* uses the usual unit-cost lower bound from the number of unfinished obligations; network values and edge priors only break ties. The first returned proof retains the A* guarantee **within the offered transition graph**, if bounds do not truncate it. PUCT uses the learned edge distribution in exploration and the learned value at leaf expansion, not as a result verifier. Its policy probabilities retain nonzero support for every offered edge.
- On MCTS paths a legal closure of a strict subgoal can add a bounded (0.05) local shaping reward. This is a planning signal. It cannot close the whole theorem, enter the training store as a successful proof, or substitute for replay.
- Set `algorithm="mixed", proof_neural=true` to use the same heads in hierarchical search, including advisory selection among tied subgoals. The scopes, branch obligations and verifier remain those of regular mixed search.
- Use `ablate=["proof_neural"]` for the same algorithm and limits with uniform edge priors and neutral nonterminal value. The original heuristic A* and MCTS remain separate comparators. Continuation cursors bind the original goal, tactic approvals and frozen policy. `FRONTIER REPLAY` reproduces the saved learned policy from the audit trail. Neither execution nor learning changes the host model weights.

The search is bounded to 2,048 states and up to 256 generated edges per expansion; "open" and "suspended" are not refutations. Runtime depends on both expansions and Python scoring costs. `tests/test_neural_proof_search.py` covers complete replay, deterministic training, model-off controls and mixed inference.

## Small synthetic control, not a scientific benchmark

Train from 18 checked implication-chain trajectories at distractor counts 2, 4 and 6. The same rule family is then tested at held-back counts 5, 7 and 9 under an identical budget of 80 expansions. Here “open” means no completed certificate within that allowance.

| Distractors | Original A* | Neural A*, off | Neural A*, on | Original MCTS | PUCT, off | PUCT, on |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 9 | 34 | 9 | 7 | open (80) | 7 |
| 7 | 11 | 60 | 11 | 7 | open (80) | 7 |
| 9 | 13 | open (80) | 13 | 7 | open (80) | 7 |

This demonstrates that the learned scores affect both algorithms and help over neutral guidance on these fixtures. The trained search **ties the existing heuristic in expansions**, with extra CPU cost observed in this local run. No hard-conjecture, cross-family gain or speed superiority is established.

