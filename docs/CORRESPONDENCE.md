# Discovering correspondences and auxiliary principles

Two questions drive these experiments. Which concepts play the same role in different theories? Can a new representation expose a quantity that controls the original target?

```sh
python -B -m horizon.harness 'HORIZON CHECK'
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/research-analogy.json
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/prism-correspondence.json
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/inquiry54_erdos60.json
python -B -m benchmarks.correspondence
```

## A missing implication in a different vocabulary

The [analogy example](../examples/research-analogy.json) asks whether a connected graph with one fewer edge than vertices must be acyclic. It provides separate collections of implications about finite graphs and vector families. It supplies no dictionary. After the ordinary proof search stalls, the [analogy search](../frontier/forge/analogy.py) separates the component of the goal and looks outside it for a connected diagram of inferences. It matches variables locally and predicates and constructors globally. Reordering a conjunction is allowed. The same argument occurring twice must remain the same.

In this example the system aligns three inferences and recovers these proposed correspondences.

| Vector family in a finite dimensional space | Finite graph |
| --- | --- |
| basis | tree |
| spans | connected |
| independent | acyclic |
| size equals dimension | edge count equals vertex count minus one |

Two further inferences pass through a minimal spanning family. The system introduces an intermediate relation in the receiving language and tests the two transported steps in isolation. It then eliminates the new symbol. The remaining obligation says that connectivity and the size condition imply treehood. Its proof would suffice, since treehood already implies acyclicity. Calling the intermediate relation by a new name supplies no justification.

The result stays **open**. A one-element interpretation in which only the two input predicates hold satisfies the formal premises and falsifies the goal. This is a countermodel to the proposed formal entailment. It says nothing against the graph theorem. To fill the gap mathematically, grow a spanning tree by repeatedly adding an edge to a new vertex. Connectivity prevents an early stop. This uses exactly n−1 edges, so no extra edges remain to form a cycle. That argument is an external explanation of the missing inference.

A candidate needs at least two connected alignments. The provisional proof must use every guessed step and an existing target inference. The output includes the conditional path, the rule dictionary, the remaining obligation and a countermodel when found. A trusted host receives the proposal through `direction.analogy`. Only an attempt note survives in the checkpoint. The search tries up to eight expanding anchors, permutes at most five premises per match and transports one rule or a pair with one new predicate. Its first useful alignment may be nonunique. Host-supplied principles and their interpretations need independent scrutiny.

## From equations to latent objects

An `additive_density` packet supplies only an integer matrix M with m columns. For every finite abelian group G and every subset S, write α = |S|/|G|. The question asks whether the fraction of solutions of Mx = 0 in Gᵐ whose entries all lie in S is at least αᵐ. The denominator counts **all** solutions. Coordinates may coincide. There is no assumption about characteristic.

The [constructor](../frontier/forge/correspondence.py) seeks sparse zero-one columns annihilated by M. It assembles a family of such columns so each row has the same number of ones and all rows are distinct. Regard columns as vertices and rows as hyperedges. Neither the vertices, the edge list nor the arity come from the caller. The relation on a tuple of vertex labels is membership of their sum in S.

Let B be this incidence matrix. Replay checks the following identities over the integers.

$$ MB=0, \qquad BC+DM=I_m. $$

The first gives a map from arbitrary vertex labels to solutions. For any solution x the second gives B(Cx)=x. Every fiber of the resulting surjective homomorphism onto the solution set has the same cardinality. Independent uniform labels thus give exactly the uniform solution measure. This works in the presence of torsion. Multiplying an equation by two can change its solution set, so the scheduler preserves such coefficients. It removes repeated rows, row orientations and coordinate ordering.

## Inventing an observable and testing a principle

The search partitions the hyperedges into isomorphic pieces. Every pair must meet in the same boundary, and the isomorphisms must fix it pointwise. The new observable F(b) is the fraction of interior assignments satisfying one piece for fixed boundary labels b. Its definition is executable from the returned prototype and incidence list.

Given b the interiors are independent. For r pieces the full density is E Fʳ. Repeating the construction with any number of independent copies gives a family of moment laws. For the original system, with μ = E F,

$$ \mathbb E F^r \ge \mu^r + \mu^{r-2}\operatorname{Var}(F)
   \ge \alpha^m + \mu^{r-2}\operatorname{Var}(F). $$

For the first inequality, monotonicity of probability space norms gives E Fʳ ≥ (E F²)^(r/2) ≥ μ^(r−2) E F². For r = 2 the coefficient of the variance is one. For the second, recurse on the prototype. An edge containing a private variable contributes exactly α after averaging over that variable. A single edge starts the induction. Replay checks the partition, each bijection, every private variable and the recursion.

When there is room, the engine adds another copy along the discovered boundary and derives a **new system of equations** by eliminating its latent variables. The resulting prediction must pass the same two integer identities. Use `extension(problem, certificate["receipt"])` to obtain a standalone new target and inner receipt. The method checks the original derivation and reuses it without running representation search.

## Can the boundary be compressed?

Test candidate statistics on the cyclic groups of orders 2, 3 and 4, using all residues except the last as S. Two boundary assignments agreeing on a statistic but having different extension counts refute it. For a+b=c+d the sum survives order two, then fails at order three. The learned statistic is a difference. The six-variable balanced sum yields a sum instead. Failed hypotheses with witnesses are retained separately from the verified identity.

Write the prototype's edge sums as Ux + Vb, with x interior. A proposed quotient Q has pivot embedding P, with QP = I. Replay checks V = VPQ + UL over the integers. Translation x ↦ x+Lb gives F(b) = F(PQb) for every finite abelian group and every subset. A fit to the small groups alone cannot certify this statement.

The minimum number of linear coordinates valid uniformly is at least

$$ d=\operatorname{rank}_{\mathbb Q}[U\ V]-\operatorname{rank}_{\mathbb Q}U. $$

Indeed take a prime field large enough to preserve both ranks and S = {0}. Positivity of F is then membership in the subspace of b with Vb in the image of U, of codimension d. The kernel of any sufficient linear statistic must lie in that subspace, by comparison with b = 0. A checked Q with d rows therefore attains the minimum. This concerns uniform linear statistics for the chosen prototype. It makes no minimality claim over arbitrary encodings, subsets or other prototypes.

The [eight-coordinate example](../examples/prism-correspondence.json) produces a ternary relation. One linear coordinate cannot suffice. The search changes to a tuple and recovers two differences on the four boundary coordinates. This reduction is a property of the constructed observable.

## Connection to open research

With no typed goal a literal balanced equation on distinct single-letter variables can trigger an auxiliary test. A recognized extremal graph question can run the construction in reverse. In the Erdős 60 pilot a four-cycle produces an additive relation and a difference statistic. The original graph need not be a sum graph. Repeated vertices contribute to the auxiliary count. A uniform lower bound after correcting for collisions and transferring back to arbitrary simple graphs remains open. The harness retains this gap in the research brief.

The search supports 1–8 equations, 4–10 coordinates, coefficient magnitudes up to 32, arities 2–4, at most 16 latent vertices and 128 candidate incidences. The optional statistic search covers boundaries of size 2–4 and at most four interior vertices. Free parameters in linear solves are set to zero, which may miss integral lifts. The work meter charges support and partition attempts, incidence and transport trials, hypothesis tests and finite assignments. It excludes the cost of matrix operations and replay. Exhaustion is inconclusive.

The combinatorial primitives, arithmetic interpretation and proof rules are implemented by hand. The discovered diagrams, dictionaries, statistics and conjectures depend on the inputs. This is bounded discovery. Novelty in the literature, unrestricted theory formation and a host advantage on open problems remain unestablished. See [controls](../BENCHMARKS.md#correspondence-discovery).
