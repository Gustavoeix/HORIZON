# Research pilot: four-cycles just above ex(n,C4)

**Status:** a conditional local stability reduction and exact finite controls,
not a solution of Erdős #60 or a literature priority claim. This pilot combines
mathematical derivation by the implementation team with executable replay. It
does not attribute the derivation to unaided FORGE.

## What is open and what is known

[Erdős #60 (Formal Conjectures)](https://github.com/google-deepmind/formal-conjectures/blob/main/FormalConjectures/ErdosProblems/60.lean)
asks whether a simple graph on n vertices with more than ex(n,C4) edges
necessarily has at least a constant times sqrt(n) distinct four-cycles.
[He–Ma–Yang](https://arxiv.org/abs/1912.00986) prove a sharp result at sufficiently
large even projective-plane orders in the setting of their theorem, via a
near-extremal stability statement. [Füredi](https://doi.org/10.1006/jctb.1996.0052)
gives the extremal edge count at prime-power projective-plane orders q > 13.
The experiment does not extend the global results or assume stability at all
orders. The local numerical expression below is also present, with a different
edit parameter, in [He–Ma–Yang, Theorem 8.1](https://arxiv.org/html/1912.00986v4#S8.Thmtheorem8.1).
We reproduce a local bridge with explicit hypotheses; we do not count it as
new mathematics.

## A reusable edit inequality

Let H be a simple C4-free graph. Delete a set D of s edges of H and add a set
A of nonedges of H. For uv in A write p_H(uv) for the number of simple
three-edge paths from u to v in H. Then the graph G after the edits satisfies

    C4(G) >= sum over uv in A of max(0, p_H(uv) - s).

For fixed u,v, a deleted edge incident with an endpoint can destroy at most
one such path: for example a first edge ux leaves at most one choice of a
shared neighbor of x and v. An inner edge xy has at most one possible path
orientation; both orientations would make x,y two common neighbors of u,v,
giving a C4 in H. Thus each deletion destroys at most one path for that uv.
Every surviving path closes a different cycle using precisely the added edge
uv. Cycles charged to different uv cannot coincide because each of these
cycles uses exactly one edge of A.

The pointwise form also identifies a better next investigation: bound which
of the deletions can lie on the available paths, instead of charging all s
to every new edge.

## Transfer through projective incidence

In the loopless orthogonal polarity graph of a projective plane of order q,
for nonadjacent u,v consider each x in N(u). The two distinct polar lines of
x,v intersect in a unique projective point y. This gives the path u-x-y-v
unless y=x or y=v: y=u is impossible since u,v are nonadjacent. Both listed
exceptions require x to belong to N(u) and lie on the polar line of v.
There is at most one such x, since u,v have distinct polar lines. Every
vertex has degree q or q+1, so p_H(uv) >= q-1. This argument uses only the
incidence axioms for the nondegenerate symmetric polarity and loopless graph.

Consequently, if s <= q-2 and |A| >= s+1, the edit inequality certifies at least
(s+1)(q-1-s) >= q-1 cycles. The last inequality follows from
(s+1)(q-1-s)-(q-1) = s(q-2-s). At the applicable orders this proves the
desired scale for the specified edit neighborhood, without assuming
that every near-extremal graph lies in it. Far-away graphs and intermediate
orders are not covered. No novelty relative to earlier local arguments is
claimed.

## Replay

Run `python -B benchmarks/research51_erdos60.py`. The replay constructs the
small prime-order polarity graphs, computes three-path counts through exact
codegrees, and checks the surviving-path inequality against a separate cycle
count by opposite vertex pairs. The script tests finite controls; the
reasoning above establishes the conditional family. Neither evidence is
an Astra-vs-FORGE comparison.

The 5.1 public RESEARCH/VERIFY path also replayed the final algebraic
inequality on the real unit interval by an exact Bernstein certificate,
after the change of variables t=s/(q-2) for q>2. See
[the input](../examples/forge51_erdos60_polynomial.json) and
[the receipt](../benchmarks/research51_erdos60_algebra.json). The q=2 edge
case is immediate (s=0). This replay is for one algebraic obligation,
not for the conjecture or the entire graph argument.
