# Search

FRONTIER SEARCH takes a goal and context. algorithm selects astar, best, beam, iddfs or mcts. With no selection, small contexts use A* and larger ones use beam search. Other commands can route to cheaper actions first. width defaults to eight.

Each vertex stores a conjunction of sequents. Edges apply local introduction, case distinction, projection, implication elimination in either direction, binary disjunctive resolution or contradiction. Duplicate goals share a subproblem. State digests suppress cycles and dominated revisits. Success requires an empty frontier of obligations on one path and replay of every edge. The event stores costs, input and output states, remaining obligations and evidence. Internal search edges use unit cost.

A* uses h=1 on nonempty sequents and zero at the goal. It is admissible and consistent for unit costs. Optimality concerns only the first completed path within this transition graph without resource truncation. Best-first prioritizes fewer obligations. Beam drops low-ranked entries. Iterative deepening restarts depth-bounded DFS up to 64. MCTS uses UCB selection, square-root progressive widening, six-step seeded rollouts and backpropagation. Rollout rewards never close proofs. MCTS and beam have no completeness guarantee.

A finite prefix of a search with branching b and depth d can still require O(b^d) time and space. The transposition table is bounded around 2048 vertices at expansion boundaries. Beam width limits active work, not the entire table. A suspended search stores vertices, pending work, parent edges, visits and statistics. RESUME continues from the cursor. A failed process cannot recover work after its last committed cursor. A portfolio may have only one resumable route at a time.
