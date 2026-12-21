# Controlled-English mathematical formalization

`FRONTIER FORMALIZE` converts a bounded sentence to a typed, explicitly scoped
MIR proposition. It does **not** solve the proposition or certify the meaning of
unrestricted prose. The command can also check a proposed MIR against the
controlled-language meaning.

```sh
python -B -m frontier.harness 'FRONTIER FORMALIZE' '{
  "source": "For every integer x, if x >= 3 then x > 2."
}'
```

Supported sentence forms:

- **Bound variables:** `For every integer x, ...`, `For all real y, ...`, and
  `There exists a natural number n such that ...`. Declare each binder
  separately. Variables are case-sensitive and must be bound. Types are
  natural, integer, rational, real and Boolean. Numerical prefixes such as
  `positive integer` or `nonzero real` become implication guards on universal
  binders, and conjuncts inside existential binders. They never disappear.
- **Numerical statements:** exact signed integers and literal fractions,
  `+`, `-`, `*`, and equality and order comparisons. Accepted English
  relations include `equals`, `is nonzero`, `is positive`, `is at most`
  and `is at least`. A numeral inherits the explicitly stated carrier of
  its surrounding relation, or defaults to integer when no carrier is given.
  Inter-sort coercions, symbolic division, and natural subtraction are not
  inferred. A fraction with a known zero denominator is rejected.
- **Logic:** Boolean variables, `true`, `false`, `if ... then ...`,
  `not (...)`, `and`, and `or`. Put parentheses around mixed conjunctions
  and disjunctions. A binder scopes over the following clause, including its
  grouped and ungrouped connectives; use parentheses to end that scope early.
  Quotation, arbitrary TeX, custom function definitions and pronoun references
  are outside this grammar.
- **Glossary:** e.g. `"glossary":{"counting value":"N"}` explicitly stipulates
  an alternative noun phrase for a known sort. Codes are N, Z, Q, R, Bool.
  The response records the supplied aliases. A glossary cannot redefine
  built-in types or conceal known restrictions such as positivity or primality.

## Hidden hypotheses

For example:

> For every real a, for every real b, for every real c, if a * c = b * c then cancelling c gives a = b.

returns `needs_clarification` with a `nonzero_factor` obligation and **no
accepted MIR**. For this recognized cancellation form, explicitly include
`c is nonzero` (or a strict sign) in the relevant conditions, or restrict
`c` in its own quantifier. The parser checks the matching product equality,
not just that the word “nonzero” occurred. A fact in another disjunct is not
usable as an assumption. Without the cancellation wording, a stated
implication is translated as written, even if it is false. The formalizer
does not silently repair false mathematics.

## Correspondence and replay

On success the source is first interpreted as a typed semantic tree. Each
candidate MIR (including newly generated MIR) then goes through the independent
MIR type checker and a reverse decoder. The latter reconstructs the meaning
with de Bruijn binders and exact normalized fractions. Renaming bound
variables or spelling 1/2 as 2/4 is allowed. Dropping a premise, swapping
quantifiers, changing a carrier or confusing strict and weak inequalities is
rejected with the first difference. General algebraic or logical equivalence
is not decided: two syntactically different but equivalent propositions can
be rejected conservatively. There is no inference from a numerical spot check.
The scope explicitly depends on any supplied glossary.

Pass an object through `candidate` to obtain `corresponds` or `rejected`.
Expected fields are `"source"`, optionally `"glossary"`, and optionally
`"candidate"`; another mathematical target in the same request is invalid.

## Lean interoperability

A separate `lean_request` contains exactly the resulting MIR plus a trusted
backend/profile suggestion. It routes only the supported universal linear
Nat/Int fragment to the fixed Lean `omega` profile. It does not claim that
the tactic will close every goal; nonlinear and existential problems are not
silently reassigned to that profile. `FRONTIER FORMAL` is the independent,
optional kernel step. A claim can be formalized without being true. No source
text is interpolated into generated Lean, and no unchecked theorem or tactic
body is accepted.

```sh
python -B -m unittest tests.test_english_formalization -v
python -B -m examples.formalize_english
```

The example script compares formalization, correspondence, and actual kernel
acceptance for fixed statements; it requires configured Lean and pinned
Mathlib for the real-arithmetic case. The recorded
`examples/formalize-english-checks.json` separates kernel-verified examples
from a deliberately false formalization and a missing-hypothesis obligation.
