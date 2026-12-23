# Global proofs and stopping rules

## Exact extremal density

Run `python -B -m horizon.harness 'HORIZON PRISM DISCOVER' - < examples/prism-density.json`. The target asks for the maximum upper asymptotic density of a subset of the nonnegative integers containing no translate of any listed finite shape. In a shape, each offset marks a required member. Normalize by subtracting the smallest offset and sorting distinct entries. The example uses triples with differences 1 through 5. The controlled English equivalent is “Maximum upper density in N avoiding 3-term arithmetic progressions with differences 1, 2, 3, 4, 5?”

**Result.** For any set D of positive differences containing 1, 2, 3, 4 and containing no multiple of 9, the maximum upper density of a set avoiding three-term progressions with differences in D is 4/9.

**Lower bound.** Repeat 010110100. The occupied residues are 1, 3, 4, 6 modulo 9. For each difference from 1 through 8 modulo 9, checking the nine possible initial residues yields no occupied triple. Thus the same construction works for all such D. The verifier discovers admissible additional differences from the returned period by exhaustive residue checks for periods up to 128 within replay limits.

**Upper bound.** Use only the four mandatory differences. Encode membership by a binary sequence. Retain every proper prefix of a forbidden shape matching a suffix of the sequence so far. A transition that completes a forbidden shape is absent. The finite states and reachable transitions are generated from the input. PRISM finds a periodic lower bound and repeatedly improves it along a positive-weight cycle. For a proposed density p/q it seeks an integer potential satisfying

$$h(v)-h(u) \ge q b-p$$

on each allowed transition from u to v labeled b. Summation on a path of length N with S occupied positions gives qS ≤ pN + max h − min h. The bounded correction vanishes after division by qN. This covers nonperiodic sequences as well. Replay reconstructs transitions using sets of prefixes, checks every inequality and checks the periodic witness including wraparound.

Here is a standalone upper-bound check using complete eight-bit histories, independent of the prefix representation. Initial zero padding preserves admissibility because every forbidden pattern starts with one. After stabilization the array is a feasible potential.

```python
edges = []
for u in range(256):
    for bit in (0, 1):
        w = (u << 1) | bit
        if not any(all((w >> (k*d)) & 1 for k in range(3)) for d in range(1,5)):
            edges.append((u, w % 256, 9*bit-4))
h = [0]*256
for _ in range(256):
    for u,v,cost in edges:
        h[v] = max(h[v], h[u]+cost)
assert all(h[v]-h[u] >= cost for u,v,cost in edges)
```

The optional ATLAS experiment uses `examples/atlas-density.json` with HORIZON ATLAS ACTIVATE. It removes the fifth difference and then checks each individual deletion from the remaining four. Removing 4, 3, 2, 1 gives maxima 1/2, 2/3, 4/7, 4/7 respectively. Relaxation can only increase the optimum. A deletion that already increases it cannot become redundant after further deletions of other constraints that preserve the optimum. This certifies inclusion minimality. Scientific priority has not been assessed.

The graph is capped at 4,096 states, subject to the pattern, work and replay limits. An incomplete search leaves the target open. A finite list of differences does not encode unrestricted avoidance of every arithmetic progression.

## Ordered algebra and summation

Supply a text field to PRISM DISCOVER, for example:

- `forall x in R: (x^2-2)^2 >= 0`
- `forall x in Z: x*(x-1) >= 0`
- `para todo n em N: sum(k=0..n-1, 2*k+1) >= n^2`

The grammar supports explicit integer coefficients, a single variable, multiplication, addition, subtraction and nonnegative integer powers through degree 24. N includes zero. A sum on the left is converted to its unique polynomial antidifference vanishing at zero. Replay checks the resulting identity at enough distinct points to determine it by degree. The typed target global_polynomial_sign uses ascending coefficients for the polynomial added to the optional sum.

The solver tests the coefficient signs, then partitions the line using exact rational Sturm counts. Outside the Cauchy bound the sign cannot change. Within each cell containing at most one distinct root, a negative value between two nonnegative endpoints would require at least two distinct roots. For integers, the endpoints tested are the first and last in-domain integers of the cell. Empty cells are irrelevant. Replay sorts the cuts and checks coverage, root counts and signs. A counterexample is a rational input evaluated exactly. Search and replay share polynomial arithmetic.

## Mission control

RESEARCH and RESUME record the attempted cursor, typed input, search budget, ablations, library and source manifest for a private mission. An identical open or partial attempt returns unchanged_search, zero new work and the same checkpoint. A fresh cursor permits genuine continuation. Changing the search budget, representation or library permits a new search. Failed workers can be retried. Evaluation and standalone PRISM DISCOVER remain stateless.

This guard covers consecutive attempts in the same context. It cannot identify all equivalent reformulations or force a hosting model to stop. For a stalled user-facing investigation, report the unresolved obligation and required new evidence once. A local bound closes only its own scoped question.
