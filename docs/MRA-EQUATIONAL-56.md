# A shortcut in a signature PRISM has not seen

`equational_shortcut` proves identities conditional on the explicitly provided
universal equations. Symbols, arities and sorts are supplied by the caller,
not matched against a catalogue. A sort may be interpreted as any set and
operations as total functions of their declared types. No equation is inferred
from its name, from observed examples, or from the wording of a conjecture.

## Example

[Complete JSON input](../examples/forge_equational56.json). Given a binary
operation `glue`, an involution `turn`, and a labelled operation `paint`, assume
that turning reverses gluing order and commutes with painting. The target is

    turn(glue(paint(t,x),turn(y))) = glue(y,paint(t,turn(x))).

The engine joins two searches. One intermediate is
`glue(y,turn(paint(t,x)))`. The entire proof uses three local instances of the
supplied laws. Renaming the vocabulary preserves the result. An independent
unit test also evaluates the original statement on the two-element/single-label
interpretations and confirms that the conclusion **can fail** without the
order-reversal assumption. The certificate itself, unlike that finite check,
is an equational derivation valid for every interpretation satisfying the laws.

A separate family composes retractions `A → B → C` with chosen sections.
For the induced endomorphism `P = s ∘ j ∘ k ∘ h`, the search derives
`P(P(x)) = P(x)` in two contextual steps using the two section laws.
This example has three sorts, four unary operations, no involution and no
binary operation. Independent enumeration of all 1,152 map quadruples with
carrier sizes 3, 2 and 2 validates this finite control and exhibits failures
when either section law is removed. Neither example establishes that
all conjectures can be encoded in this fragment.

## Contract and checker

- Pass `kind`, `sorts`, `signature`, `variables`, `laws`, `left`, and `right`.
  A signature entry has `inputs` and `output`; a law has `name`, `variables`,
  `left`, and `right`. A variable is a string; an application is a list with
  its symbol first. A constant is a singleton list. No implicit binders or sorts.
- `discover(p,budget=N)` expands two indexed frontiers. At each term position,
  only compatible root symbols and variable-headed rules of the correct sort
  are considered. It never guesses a value for a variable absent from the
  matched side. The opposite frontier can supply such a witness (e.g., an
  inverse application of a projection).
- `verify(p,c,budget=N)` starts at the *original* left side, checks every named
  law, direction, typed substitution and contextual position, and checks the
  final right side. It never calls search. Changing a hypothesis, substitution,
  sibling, or contract invalidates the corresponding certificate. Constants
  cannot silently turn into metavariables.
- Work units count visited positions, attempted matches, and replay units (one
  for the statement plus one per step). They are not tokens or CPU timings.
  Certificates have at most 48 steps; search uses at most 2,048 states, terms
  with at most 96 nodes and depth 18, 16 sorts, 32 variables per context,
  48 operation symbols (arity at most 6) and 40 laws. Bounds are deterministic.
  No shortest-path guarantee is made. Sort checking and serialization are
  bounded separately and not counted in logical work.
- Exhaustion, an invalid input or a missing proof returns OPEN, never a proof
  of impossibility. The word problem for arbitrary equational presentations is
  undecidable; this module is not a universal shortcut oracle. There is no
  interpretation of higher-order binders, partial operators, inequations,
  side conditions, inductive definitions or arbitrary executable functions.
