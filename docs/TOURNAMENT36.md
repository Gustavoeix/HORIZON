# Scoped strategy tournament and cut composition

`FRONTIER TOURNAMENT36` receives `{"problem": <typed MIR sequent>, "budget": 256}`. You can also supply a cursor produced by an earlier run on the same problem, tactic menu, quantum and patience. The tournament uses **actual resumable DEEP SEARCH lanes**, not guessed solution scores. It enables distinct proof tactics for deduction, a metered bidirectional Horn subsearch, and checked abductive cuts. Candidate lemma lanes work on separate goals.

Optional settings belong inside the `problem` object:

- `tournament_strategies`: a nonempty subset of `deduction`, `bidirectional`, `abduction`.
- `tournament_lemmas`: up to eight typed candidate propositions. Each needs a proof. Abduction can also propose an antecedent already expressible in the scoped problem.
- `tournament_quantum`: work allowance for one lane turn (1–256).
- `tournament_patience`: consecutive suspended turns without new typed-state identities before retiring a lane (1–8).
- Ordinary `ablate`, `search_bridges` and `search_lemmas` retain their DEEP SEARCH meanings.

The controller gives new lanes one turn, uses capped logical-state novelty per observed unit of work afterward, and gives periodic turns to the least attempted active lanes. New states are **search novelty**, not mathematical proof progress. A lane may finish locally open or retire for duplicate progress; neither means the goal or a lemma is false. Work is charged independently from certificate verification. All rounds are immediate and bounded, not scheduled jobs.

## Combining different routes

A cut can be earned from a completed lemma lane or from a closed candidate subgoal of another lane, only when its exact declarations and hypotheses match. The proof is independently replayed. A fresh generation may then work on the stronger context; old frontier cursors are not relabeled or injected into a problem with changed hypotheses. A portable certificate records the lemmas in dependency order and the residual proof, without depending on trace metrics or discovery software.

`FRONTIER TOURNAMENT36 REPLAY` takes the same `problem` and `certificate`. It separately checks each lemma under the original context plus strictly earlier checked lemmas, then checks the original goal under the resulting context. A partial certificate has no residual proof and can never be reported as a solved goal. A certificate obtained under stronger undeclared assumptions is rejected.

Limits include 256 rounds, six admitted lemmas, 3,072 distinct recorded state identities, and a bounded portable cursor. The allocator may retire memory-heavy pending lanes instead of returning an unusable cursor. These are bounded tactics, not guaranteed progress on arbitrary research mathematics.

## Controls

An exact typed logic fixture requires two successive cuts. With those candidates, distinct routes produced a checked proof in 19 work units; the same deduction/Horn lanes without candidates stayed open. A two-turn run exports a valid *partial* certificate before completing. A separate duplicate-frontier control retires an unproductive lane and correctly returns open. These are controlled demonstrations, not comparative evidence on Erdős problems.
