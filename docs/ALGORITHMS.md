# Algorithm catalogue

[Typed inputs](MIR.md) enter logos/core.py. Each operator declares a version, applicability, estimated cost, execution, audit and obligations. Outputs include a status, evidence and any open goals. The limits below exclude arbitrary-precision bit costs.

| Operator | Method, assumptions and check | Complexity and failure |
|---|---|---|
| deduce, reverse, search | Memoized local sequents or [proof graph](SEARCH.md), scoped assumptions, modus ponens, implication introduction and replay | Exponential worst case. Cuts expose separate validity and utility obligations |
| specialize | Match a single universal consequent and substitute a typed witness. Recompute the instance and check any antecedent | Linear scan plus first-order matching. Nested binders may prevent matches |
| congruence, egraph | Ground equalities and guarded equalities with explicit antecedents. Union-find merges classes. Hash-cons operator plus child representatives, rebuild until stable or bounded. Generate integer identities and distributivity, minimize tree size by cost relaxation. Replay merges with separate explicit classes | Saturation can grow exponentially. Extraction up to quadratic passes over represented terms for bounded arity. Minimum refers to represented alternatives only |
| finite, sat, repairs | Enumerate a product of declared carriers, use SymPy DPLL2 as witness source, or enumerate nonvacuous guard subsets. Replay valuations. Deletion minimizes inconsistent premises in complete single-pass enumeration | Product of cardinalities times formula evaluation. At most 12 guards. Unsupported SAT unsatisfiability stays open |
| refute, modular | Grow boxes over free integers or test simultaneous polynomial equalities modulo small integers. Replay witnesses or re-evaluate all residues symbolically | O(m^n) for n variables modulo m. Only absence of solutions modulo m proves an integer obstruction |
| ideal, factor | Polynomial reduction over Q, alternate-order Gröbner check, or integer factor candidates for zero sets | Gröbner bases can be doubly exponential. Factor candidates remain open |
| invariant | Kernel of stacked substitution differences in a bounded monomial basis. Recheck conserved forms by substitution, ratios by cross-products, congruences by coefficient divisibility and quadratic norm by coefficient signs | Basis grows as binomial(n+d,d). Cubic dense linear algebra for square systems. Check denominators, initial data and descent bounds separately |
| recurrence | Exact rational window kernels and fraction replay | Up to quartic dense work in sample count. Fits are empirical |
| graph, scipy_graph | Enumerate independent sets and bounded permutations or obtain a SciPy MILP incumbent. Check integer edges and exclude the next cardinality exhaustively | Exponential verification, at most 32 vertices. Unchecked optimality remains open |
| synth, reuse, induction | [Restricted grammar](STRATEGY_SYNTHESIS.md), sample replay, or base, successor and negative obligations over integers | Bounded enumeration. No universal conclusion from a fit or an induction skeleton |

Inspect full evidence by checkpoint. Backends share some libraries with their auditors. See [verification boundaries](VERIFICATION.md).
