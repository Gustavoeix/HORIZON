# Certified information for the next proof step: rational recurrences

**Status.** Implemented and replayable for the typed language below. This
is a symbolic accelerator inside FORGE, not a trained host, an arbitrary
program synthesizer, or evidence of an advantage on open research problems.

## Language

A contract supplies rational coefficients `c[0],…,c[k−1]`, the first
`k` terms, and a proposed target which is a sum of expressions
`P(n) q^n`. The recurrence is homogeneous and constant-coefficient:
`a[n+k] = sum(c[i] * a[n+i])` for every integer `n >= 0`. Order is 1–8.
Each of at most six terms has a distinct nonzero rational base and a nonzero
polynomial of degree at most four, supplied in ascending powers. An empty
target means identically zero. Write rational scalars exactly, e.g. `"-1/2"`,
not as floats. The representation does not license a claim about a different
index range, an inhomogeneous law, non-rational coefficients, or a target
that the user did not supply.

## The returned idea, with a proof to recover on demand

For `a[n+2]=3a[n+1]-2a[n]`, initial values 1 and 3, and target
`2*2^n-1`, the suggested observable is **the first difference**:
`b[n]=a[n+1]-a[n]`. Its recurrence is `b[n+1]=2*b[n]` and `b[0]=2`.
The proposed formula has exactly this same first difference. It starts at 1,
so the original sequences agree at all indices. This is not fit to any finite
prefix.

More generally, let `E` denote the forward shift and `C(x)=x^k−sum c[i]x^i`.
The search considers bases appearing in the target; exact synthetic division
gives candidate factorizations `C(x)=(x−r)Q(x)`. It considers sparse, small
filters first. For `b=Q(E)a`, the factorization proves `b[n]=b[0]*r^n`.
The two backwards obligations for a candidate target `t` are then

1. `Q(E)t = b[0]*r^n`;
2. `a[j]=t[j]` for `0 <= j < deg Q`.

The first says that the difference is killed by the monic filter. The second
and induction then force that difference to vanish everywhere. A mode's
annihilation in the projection does **not** entitle the caller to omit the
initial conditions. A first-order input goes directly to the substitution
check; higher order is supported without insisting the filter be a first
difference.

Discovery expands each `P(n+i)` by the binomial theorem. Verification separately
reconstructs `(x-r)Q`, recomputes the transformed initial value, and checks
each mode's residual polynomial at `deg P+1` distinct integer arguments.
This is an identity check by the polynomial root bound, not sampling of an
unbounded arbitrary sequence. If no projection is used, the reference
algorithm checks `C(E)t=0` plus every initial value.

For a wrong target we return one exact index, the actual value and the claimed
value. The certificate checker recomputes the original recurrence to that index.
The witness search never needs an unbounded loop: the difference is annihilated
by `C(x) * product_q (x-q)^(deg P_q+1)`. If its first as many terms as this
monic polynomial's degree vanished, it would vanish forever. Certified
rejection and an **open** result from a resource limit mean different things.

## Reproduce

The examples and tests run on the Python standard library:

```bash
python -B -m unittest discover -s tests -p 'test_mra_recurrence55.py' -v
python -B - <<'PY'
import json
from frontier.forge.recurrence55 import discover, verify
with open("examples/forge_mra_recurrence.json", encoding="utf-8") as f:
    p = json.load(f)["forge"]
for mode in ("auto","direct"):
    result = discover(p, budget=1000, strategy=mode)
    print(mode, result["work"], result["search_work"], result["replay_work"], result["insight"])
    print(verify(p, result["certificate"]))
PY
```

For the user's example, the projection mode used **17 search + 17 replay**
logical units; direct substitution used **16 search + 20 replay**. These are
the module's bounded coefficient/term and candidate charges, not milliseconds,
CPU instructions, host tokens, or a comparison with GPT. Fixed parsing,
serialization and outer-harness checks are not included. Either mode abstains
when its work budget or arithmetic limits run out; no nonexistence follows.
The candidate pool does not contain arbitrary factors absent from the target.
A particularly compact insight need not be the cheaper computation on every
contract. A universal efficiency or mathematical creativity claim is not tested.
