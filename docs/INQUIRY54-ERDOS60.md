# A research pilot: Erdős 60

The overall problem is open in the [Formal Conjectures statement](https://github.com/google-deepmind/formal-conjectures/blob/main/FormalConjectures/ErdosProblems/60.lean).
[He, Ma and Yang](https://arxiv.org/abs/1912.00986) prove supersaturation
for infinitely many particular orders and additional structural results.
This exercise does not extend those results to all orders, settle a new
case, or claim mathematical priority.

Rather than give the workbench a preselected solver, the pilot starts from
the original question, an unresolved local witness-representation gap, and
an unresolved global stability gap. The host proposes two local
representations with different costs: retain both internal walk vertices,
or record only a Boolean endpoint relation. The typed synthesis task
asks for an equivalent query in the proposed vocabulary, not for a
proof of the Erdős problem. Rechecking that typed result does not
discharge the prose question.

## Local argument and obstruction

Let H be C4-free and u,v distinct nonadjacent vertices. All cycles in
H+uv contain uv. Removing uv gives a bijection to length-3 walks from
u to v in H: any repeated vertex would require a loop or the forbidden
edge uv. Keeping the two internal vertices retains cycle multiplicity.
Between the two nominal neighborhood copies this is a matching: if an
internal vertex on one side had two matching partners, those partners
would be distinct common neighbors of it and the opposite endpoint, which
would give a C4 in H. The same argument holds on the other side. Therefore
the desired count in this local case is the size of this witness matching.

The example gives two 8-vertex C4-free graphs with the same edge count,
the same endpoint degrees, no common neighbors at the chosen pair, and
a length-3 walk in both, but respectively one and two new C4s. The
compressed data at the chosen pair cannot recover the exact count.
It does not refute a structural route using richer data, nor the
conjecture at the extremal threshold. The source graphs are not asserted
to be extremal.

```sh
python -B -m examples.inquiry54_erdos60
```

The exact graph controls independently enumerate cycles and validate
the finite witnesses. The matching argument above is the written proof
of the local fact, not a claim of Lean certification. The automation
does not hide the unresolved part: show why the witness matching
has order √n, or find another global reduction.
