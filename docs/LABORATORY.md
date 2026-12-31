# Discovery under a fixed mathematical goal

[Results and ablations](LABORATORY-RESULTS.md) · [Four-cycle argument](ERDOS60-ENVELOPE.md) · [Source](../frontier/forge/laboratory.py)

Run the public examples from the repository root.

```sh
python -B -m horizon.harness 'HORIZON SCOUT' - < examples/scout.json
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/inquiry54_erdos60.json
python -B -m benchmarks.replay_laboratory
```

The first command divides a shared work allowance among explicit mathematical questions. The second starts from a text question, derives a counting identity and investigates a restricted family through a separate inequality. Its original text stays open. The last command checks the archived decisions and recomputes independent small arithmetic controls.

## Operational model

A session holds the **original target**, a one-shot native probe and suspended experiments. An experiment can create a new object, change the representation or seek a counterexample. A result crosses the public boundary only with a receipt on the original input. An experiment with a smaller subproblem must reconstruct its return map. An improved interval or completed unit reduction is a scheduling signal. It does not close the question.

The probe allocation depends on the representation and span. Later grants rotate between continuations. Strict improvements earn temporary priority and every third grant goes to the least recently served experiment. A grant counts instrumented search actions, including composite operations such as a symbolic matrix step. Different actions have different costs. A session resumes in memory within one worker. A mission checkpoint stores evidence and scheduling notes. It cannot serialize suspended Python generators.

The investigation summary retains the last eight improvements, blockers, work allocation and any unresolved density interval. Scores, intervals and traces are diagnostic. Only a full certificate is an input to VERIFY. Set `ablate: ["laboratory"]` on a standalone RESEARCH request to use the earlier route on these five contracts. Give VERIFY the same `prism` packet and the returned `certificate`.

SCOUT accepts a list of `{id, problem}` candidates and optional `sources` with an original problem and certificate each. It verifies every source. No prior mission or persistent library is consulted. Source preparation has a separate cost. For a cold evaluation leave the list empty. Transfer replays a source graph proof with a fresh integral change of variables, or checks a finite-window argument again on the target shapes.

SCOUT spends a pilot on each distinct question it reaches, then prioritizes estimated gap closure per unit of work with periodic rotation. The measures are density interval contraction, a coloring obstruction, discharged coordinates and the number of factors in a proved strict subproblem. These are heuristics with different scales. The modes `declared` and `round_robin` provide controls. Equivalent questions share a probe. An alias has no certified answer of its own. Ranking is relative to the available solvers and the supplied packets. A bare informal conjecture needs a directed RESEARCH inquiry.

For translated shapes, common dilation splits the problem into independent residue classes. Reflection preserves legal finite words by reversal, hence also existence by compactness and the optimal periodic density by the finite automaton. Only simultaneous reflection of all shapes is used. Within a chain of proposed reductions, returning to the same semantic question as an ancestor blocks the circular step. Two independent chains reaching a common test still have separate premises. Canonicalization falls back conservatively when resources run out.

## Moment proof language

An ordered edge list E denotes a product of one nonnegative kernel W evaluated at tuples of independent uniform vertex labels. We prove

\[
 t_E(W)=\mathbb{E}\prod_{e\in E} W(X_e)\ \ge\ p^{|E|},\qquad p=\mathbb{E}W.
\]

It suffices to work on finite probability spaces. A single edge is exact. All recursive children have fewer factors. Graph instances start with the symmetric adjacency indicator. Arithmetic instances start with the indicator that the sum of the labels is in S. The order of slots can change only for a symmetric kernel. The following steps operate on arbitrary ordered kernels.

* **Clone.** If all values of one vertex slot have identical lists of other arguments and those vertices never occur elsewhere, conditioning on the other labels yields a power of one conditional expectation. Jensen reduces to one layer.
* **Integration.** In a binary pattern group the edges by one shore. When each center has r distinct satellites and no center is a satellite, integrate a center out. This invents a symmetric r-argument kernel Q. Its mean is the r-th moment of a one-coordinate average of W, at least \(p^r\). A proof for the new incidence pattern applied to Q finishes the argument.
* **Dominating neighborhood.** In a simple binary pattern suppose one center is adjacent to every satellite. Normalize \(0\le W\le1\), with \(p>0\). Write \(d(x)=\mathbb E_y W(x,y)\) and \(C_j(y)=\mathbb E_x\prod_{i\in N(j)}W(x,y_i)\) for each other center j of degree r. Sample x with weight \(d(x)\), and satellites independently with conditional density \(W(x,y)/d(x)\). Use the unnormalized measure of mass p. At least \(p/2\) remains on \(d\ge p/2\). There the mass of \(C_j<\epsilon p^r\) is at most \((2/p)^{r-1}\epsilon p^r\), by integrating x first. Choose a constant depending only on the pattern so the union of these bad events costs at most \(p/4\). On the remainder restore the other powers of d and multiply the common-neighborhood factors. This gives a fixed positive constant times \(p^{|E|}\). Tensor powers remove the constant.
* **Join.** Two strict children cover the parent. Their common labels must occur together in aligned slots of a distinguished edge on each side. They may share exactly one edge when that edge consists of the common labels. Write j for the number of shared edges. With no common labels, use independence. Otherwise let F be the conditional expectation of the second child's product given the common labels, omitting a shared edge. Mark as bad the roots with \(F<(p/2)^{m_2-j}\), where \(m_i\) counts factors in child i. Restrict W to bad tuples via the distinguished slots, obtaining B. The second child's inequality gives \((\mathbb EB)^{m_2}\le t_2(B)\le(p/2)^{m_2-j}(\mathbb EB)^j\). Thus the good part has mass at least \(p/2\). Restrict the first child's factors to the good part and restore F. Nonnegativity gives \(t_E(W)\ge(p/2)^{m_1+m_2-j}\). Apply this to \(W^{\otimes n}\) and take n-th roots.

For an arithmetic lift with incidence matrix B and original equations M, the checker requires \(MB=0\) and \(BC+DM=I\) over the integers. Therefore the image of B is exactly the solution subgroup for **every** finite abelian group, with uniform fibers. A graph proof for simple targets also applies to a symmetric zero-one sum kernel with possible diagonal entries by replacing each label with many clones, deleting loops and taking a limit.

The alternative fiber construction groups coordinates so that copies of the same statistic have equal value. Opposite columns or a checked integral inverse of the difference equations justify this step even with torsion. Given the common value, copies are independent and uniform within their fibers. Jensen gives the desired lower bound, with unused coordinates contributing independent density factors. A counterexample instead supplies a cyclic group and a subset. Replay counts solutions independently by enumerating the two halves and compares exact integers.

## Translation inequalities and reachability

For avoidance, a periodic word checks every phase, including the seam. Sparse windows use every translate of each forbidden shape contained in the window. A legal color class must miss a transversal. An incidence bound or a tree branching on all possible missed points proves the required minimum number of holes. Averaging the translated bound on long intervals costs only a bounded endpoint error. A coloring is impossible if all the color classes together fall short of the window size. A density optimum needs a period attaining the same upper bound.

For a stronger bound write h for the hole indicator. Multiply the slack \(\sum_{j\in e}h_{i+t+j}-1\) by \(h_i\) or \(1-h_i\). Along a subsequence approaching the upper occupied density, take joint limits for the finitely many pair averages involved. Translation symmetry identifies lags of opposite signs, and \(h_i^2=h_i\). The optional SciPy search proposes a nonnegative rational combination eliminating all unknown pair averages. Replay uses positive integer weights and checks exact cancellation, including the resulting bound on hole density. Install the project's `graphs` extra to enable this proposer. Other routes still run without it.

For guarded translations on the nonnegative orthant, a sequence draining a unit into already discharged coordinates lifts by any nonnegative residual. Finite run lengths and the strict dependency order prove termination of the chosen policy. A modular linear statistic can instead separate a unit from zero. A second negative route caps each coordinate at a learned threshold. A spurious path to zero is replayed concretely and the first failing coordinate is refined. A negative certificate must include the initial unit, exclude zero, and be closed under every possible successor of every represented cell. Exceeding a search limit leaves the goal open.

## Scope

The new search constructs transformations within these proof languages. New inference rules still require mathematical justification and implementation. The four-cycle application uses an explicit graph lemma and a reusable scalar contraction search. Results on generated questions measure these particular abilities. They cannot establish autonomous discovery in arbitrary mathematics or improvement in a host model.
