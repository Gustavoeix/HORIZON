# Research audit: corpus provenance and an open graph target

## Legacy NOUS checkpoint

The frozen source is FRONTIER commit `53216e83501d7579bd47397b688a0985e1dabdde`. Its [legacy checkpoint readme](https://github.com/Gustavoeix/FRONTIER/blob/53216e83501d7579bd47397b688a0985e1dabdde/legacy/checkpoints/README.md), manifest, metrics and compressed checkpoint provide the supporting metadata. The [semantic summary](https://github.com/Gustavoeix/FRONTIER/blob/53216e83501d7579bd47397b688a0985e1dabdde/legacy/semantic/summary.json) independently records the same 24,749 trajectories. The number 24,759 is not supported by these artifacts.

The manifest contains 756 distinct IDs in 381 families, with 9,809 file-path references. The checkpoint has 24,749 rows, of which 21,196 are TeX and 3,553 Lean; each manuscript ID is represented. Rows record a manuscript ID, block digest, modality, and lexical action sequence. Repeated block digests are possible across distinct rows. These are historical structural records, not 24,749 distinct verified proofs. The original local SQLite block/index files needed for exact semantic span reconstruction were not recovered as part of this audit. The artifact's identity is established by Git blob SHA and the compressed SHA-256 receipt, not by inferring a separate NOUS release tag from a project nickname.

One reviewed graph anchor is manuscript `M336` (family `089`, 20 historical rows). The [pinned Markov gluing proof](https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/L1-Embeddings-of-Graphs-of-Bounded-Treewidth-September-23-2026/build/02-cut-laws.tex#L103-L166) provides a proof-relevant local-to-global operation: condition adjacent bag assignments on agreeing separator marginals and assemble a compatible measure while preserving all bag marginals. This is evidence from the original allowed graph source, not a claim that a particular historical action row is its full proof text. The audit does not import the archive into training. The legacy next-action evaluation measured lexical prediction on 13,991 TeX actions (4,052 before vs 4,084 after), not discovery of theorems.

To reproduce the metadata audit, run `python -B benchmarks/audit_nous_checkpoint_safe.py PATH_TO_CHECKPOINT_FILES` with the four pinned checkpoint files. The routine emits only aggregate counts and the exact approved graph locator, without exporting proof text or model weights.

## Erdős–Gyárfás, problem 64: exact finite reproduction

[Formal Conjectures](https://github.com/google-deepmind/formal-conjectures/blob/main/FormalConjectures/ErdosProblems/64.lean) catalogs the general question as open. This frozen control does not settle the general question or claim a novel bound. Larger bounded verifications are already described, for example in [Ducoffe and Dumitru](https://arxiv.org/abs/2609.28594). Our target is only every labeled simple graph on 4–9 vertices with minimum degree at least three. We also check the Petersen graph as a positive 8-cycle calibration outside that enumerated interval.

A 4-cycle-free graph has at most one common neighbor per unordered vertex pair. Therefore the sum of binomial(deg(v),2) is at most binomial(n,2). The first enumerator exhausts every still-possible neighborhood of the next vertex; a new edge creates a 4-cycle exactly when its endpoints already have a simple three-edge path. It rejects incomplete degree or wedge-capacity obligations and counts only complete graphs. The second enumerator exhausts sorted degree profiles obeying the same valid bound and handshaking, then all labeled graphs of each profile by residual degrees; each candidate is checked by common-neighbor counts rather than by three-edge paths. Relabeling invariant totals are multiplied by the number of assignments of each degree profile. The two routines also use different 8-cycle procedures (bounded path DFS and explicit cyclic permutations) for surviving graphs. This is independent bounded enumeration, not an independent Lean proof of the software.

Both enumerators found zero 4-cycle-free graphs in the stated minimum-degree scope at each of orders 4–9. On the Petersen calibration, both reject a four-cycle, and the edge-by-edge certificate is the simple cycle `0,4,3,2,1,6,8,5,0`. The largest replay used 518,108 path-branch nodes and 286,822 codegree-branch nodes. This is a checked reproduction via an external exact verifier, not evidence that LOGOS alone discovered a proof, outperforms another system, or solves the conjecture. No model inference or tokens were measured.

Run `python -B benchmarks/erdos64_finite.py`. The frozen protocol lock and measured result are next to the script.


### An independent elementary proof of this finite control

Let `t(v)` denote the number of edges of the subgraph induced by the neighbors of `v`. In a graph with no four-cycle, that induced subgraph is a matching: two incident edges there would form a four-cycle with `v`. Also, the destinations of length-two paths from `v`, ignoring the return walk to `v`, are pairwise distinct. A repeated destination would have two distinct common neighbors with `v`. Exactly `2t(v)` destinations are already in the neighborhood of `v`. Therefore, for a graph of minimum degree at least three,

```text
n >= 1 + d(v) + sum[d(u)-1 : u adjacent to v] - 2t(v)
  >= 1 + 3d(v) - 2 floor(d(v)/2).
```

This is at least eight. At order eight, the degree bound rules out degree at least four, and every vertex must belong to a triangle (otherwise the first bound at a cubic vertex gives ten). Each vertex belongs to exactly one triangle because its neighbors induce a matching, so the vertices would partition into triples, which is impossible at order eight.

At order nine, the same inequality rules out degree at least five. A degree-four vertex must attain equality: its four neighbors are cubic and paired by two edges, and their four outward neighbors are distinct. Each outward vertex has exactly one neighbor among the neighbors of the original vertex; it cannot be adjacent to that original vertex. Thus the four outward vertices induce a graph of minimum degree at least two. Such a four-vertex graph has a four-cycle: if all degrees are two this is immediate; if one degree is three, its three neighbors form a graph with minimum degree at least one, hence contain a two-edge path that closes through the dominating vertex. This is a contradiction. If no vertex has degree four, the nine-vertex graph would be cubic, contrary to the handshaking lemma.

The elementary proof is independent of the executable enumerators. It explains this known range and does not improve the literature's general or finite bounds.

