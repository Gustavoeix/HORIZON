# Invented coordinates and executable all-word procedures

The public source can be a rational matrix or a family of named rational
actions with an initial column and output row. The emitted procedures are
data, not Python. The algorithm is classical exact linear algebra, not a
claim to have invented weighted-realization theory. See
[Carlyle and Paz](https://doi.org/10.1016/S0022-0000(71)80005-3) and
[Kiefer et al.](https://lmcs.episciences.org/908) for mathematical context.

## One action

The list `x, Ax, A²x, …` grows until the next vector is proved to be a
linear combination of the preceding vectors over the rationals. The initial
vector can instead be the flattened identity matrix: then the emitted
identity acts on every column, not just a specified seed. A minor of the
predecessor columns proves independence; checking the original polynomial
identity proves that the relation persists at every later step. FORGE emits
a typed sum of scaled lag operators in oldest-first order; for an isolated
large index it computes the remainder of the index power of X modulo the
verified monic relation, using repeated squaring. No numerical guessing
or finite-sample extrapolation.

## Arbitrary, noncommuting named actions

Let the original initial and observation be x and y. Starting at x, close
under all named actions, keeping a basis R of the reachable span and a
prefix word for each basis vector. Write Bₐ for the matrix of Aₐ on R.
In those coordinates, close the output row under right multiplication by
each Bₐ. This second basis selects new observable functions of a reachable
state, not simply a subset of its stored coordinates. The engine constructs
new transition matrices, initial coordinates and a decoder in that dual
basis. The program's loop iterates the new transitions in word order;
the coefficients and dimension need not be supplied in the problem.

Replay checks the actual effect of every generator on R and on its image
in the proposed program, plus matching initial state and output on R.
Induction on word length proves equal scalar outputs for every word.
Separately, the engine supplies d prefixes and d suffixes whose d-by-d
matrix of original outputs on concatenations is nonsingular. Any t-state
linear realization factors this matrix through t coordinates, hence t≥d.
This certifies *minimal linear realization dimension*, not uniqueness of
coordinates, optimal runtime, or minimality among arbitrary programs.

For example, take the actions

    L = [[1,1,0],[0,1,0],[0,0,2]]
    R = [[1,0,0],[1,1,0],[0,0,3]]

with x=(1,0,1) and y=(1,0,0). All three original directions are reachable.
The synthesized state has two coordinates, transition matrices
`[[0,1],[-1,2]]` and `[[1,0],[1,1]]`, initial `[1,1]` and decoder
`[1,0]`. The results on LR and RL differ. A one-transition stochastic
recurrence would not encode this word-order dependence. Although this
example has an obvious redundant coordinate, the method works under a
change to non-axis-aligned coordinates as well.

## Transfer or reject a previous program

Given a candidate word-fold procedure and a **new** linear presentation,
`transport_program` closes their joint reachable span under paired actions.
If the difference of the two output rows vanishes on a generating span that
contains the initial state and is invariant under all actions, the procedure
applies to the new presentation for every word. If a reachable word already
distinguishes the two outputs, it is returned as a checkable counterexample.
The verifier reconstructs the claimed spanning certificate or directly
runs the exhibited word; it does not trust a cached “same representation”
flag. A rejected transfer does not refute the original result.

## Reproduction and limits

```sh
python -B -m unittest discover -s tests -p test_operator_invention52.py
```

Python entry points in `frontier.forge.invent52`: `discover`, `verify`,
`term`, `discover_actions`, `verify_actions`, `execute_word`,
`transport_program`, `verify_transport`. Status is scoped to the supplied
matrices, alphabet, initial state and observation; the source hash is not a
substitute for the mathematical replay. Limits include ≤24 dimensions per
input, ≤12 actions, bounded exact rationals and a logical search budget.
Parse, hashing, some auxiliary linear algebra and independent replay
are not charged as search units. Local work does not measure host tokens.
General typed procedure invention, unrestricted natural-language
formalization and host-level intelligence gains do not follow from these
contracts.
