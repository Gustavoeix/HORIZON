# Exact backend boundaries

`FRONTIER FORMAL` translates the original typed MIR sequent, including hypotheses and scope, to a fresh Lean declaration. Free symbols are universally bound, with generated variable names; Boolean propositions, integers, naturals and explicitly declared finite carriers are supported. Rational and real arithmetic may require one of the Mathlib profiles. Uninterpreted symbols over supported carriers are universally bound with generated function names, so a law must hold for every such interpretation. Fixed-modulus residues, integer vector dot products, literal matrices and homogeneous sequence equality have exact embeddings. General matrix multiplication, set operations and undeclared carriers do not yet have embeddings. No raw Lean text, tactic script, path or shell command is accepted from a mission.

Accepted formal profiles: `decide`, `omega`, `simp`; Mathlib profiles add `ring`, `norm_num`, `linarith`, `nlinarith` and `tauto`. A successful Lean exit is not enough: the generated theorem must report only core standard axioms (or no axioms). It is never run with `native_decide`, `sorry` or custom axioms. An optional `receipt` exactly binds a resubmitted statement and source hash; rechecking still runs Lean. Failed proof search is not a mathematical refutation. The engine certifies the encoded MIR statement, not the host's informal translation.

Use an actual Lean binary on PATH. For Mathlib, the operator (not the mission) sets `FRONTIER_MATHLIB_LEAN_PATH` to the trusted, precompiled absolute paths printed by `lake env printenv LEAN_PATH` in an operator-approved pinned checkout. At request time no Lake configuration or mission source is executed. Reproduce the optional test with Lean 4.35.0 and Mathlib `56a005855ea17e0b0958f73ec801ae140b0a1679`.

`FRONTIER PRAXIS` selects a single structured task:
- `polynomial_gcd`: `a` and `b` are ascending integer coefficient arrays; available routes SymPy, python-flint, SageMath, PARI/GP, Singular. Results are monic over Q[x], including 0 convention, and checked with an independent exact Fraction Euclidean algorithm.
- `graph_distance`: NetworkX proposes an unweighted simple-graph path; independent BFS checks shortest distance and reachability.
- `independent_set`: SciPy proposes a set on a simple graph of up to 12 vertices; independent exhaustive comparison proves maximal size or withholds the claim.
- `bounded_linear_witness`: Z3/cvc5 propose small bounded integer assignments. Every constraint and variable bound is rechecked; UNSAT alone remains open.
- `permutation_order`: GAP proposes the order of a permutation; independent cycle lengths and LCM check it.

Backend programs run with a fixed grammar, wall/CPU/address-space/output limits and a disposable working directory. This is not an OS security sandbox for hostile binaries. Optional engines are installed by the operator and may be missing. Operator configuration `FRONTIER_TRUSTED_PYTHONPATH` may point to absolute directories containing approved optional dependencies for these isolated Python workers. Never populate it from a mission. PyTorch is a separate optional feature of the learning subsystem.



The isolated Debian trixie replay used PARI/GP 2.17.2-1, GAP 4.14.0-3 and Singular 4.4.1+ds-2. See `DEBIAN-OPTIONAL-PACKAGES.json` for exact package URLs, versions and SHA-256 values verified against APT's signed Debian index. The packages were extracted without installing them on the host, then operator-owned PATH wrappers supplied shared-library locations, the GAP library root and the Singular modules directory. The archive contains receipts, not executables. Re-run `python -B -m unittest discover -s tests -p test_exact_backends.py -v` with the trusted binaries on PATH. An absent executable is not counted as a passed live replay.


The SageMath replay separately used Debian bookworm SageMath 9.5 (package `python3-sage=9.5-6`) and its isolated Python 3.11.2, with its own glibc loader. See `DEBIAN-SAGEMATH-PACKAGES.json` for the 778 package/version/URL/SHA-256 records checked against the signed APT index. The Sage wrapper accepts the `sage -python` entry point and configures only its pinned Python/library/data directories. In this bookworm layout the Singular modules directory is `usr/libexec/x86_64-linux-gnu/singular/MOD`; in the trixie layout used above it is `usr/lib/x86_64-linux-gnu/singular/MOD`. The public PRAXIS route verified the monic GCD of `2x²+x−1` and `2x²+3x−2` as `x−1/2`, by replaying Sage's value independently over rational coefficients.
