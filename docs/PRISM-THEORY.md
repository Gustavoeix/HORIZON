# Discovering sharp bounds and reading mathematical identities

## PRISM works independently of ATLAS

```sh
python -B -m horizon.harness 'HORIZON APEX' - < examples/prism-sharp.json
python -B -m benchmarks.prism_compression
```

For a four-vertex path PRISM discovers the best constant in

$$(x_1-x_2)^2+(x_2-x_3)^2+(x_3-x_4)^2 \ge c(x_1-x_4)^2.$$

The answer is $1/3$. At $(3,2,1,0)$ the energy is 3 and the squared difference is 9. This rules out every larger coefficient. A separate exact decomposition proves that the bound works everywhere.

**Positivity.** Give `quadratic_nonnegative` a symmetric integer matrix of dimension 1–32 with entries bounded in absolute value by $10^9$. The claim is universal over real vectors. Fraction-free symmetric elimination chooses sparse pivots, extracts positively weighted squares and lifts counterexamples through earlier pivots. AXIOM checks the full coefficient matrix by integer arithmetic. A positive term is encoded as `[numerator, denominator, vector]`. A negative result carries an integer vector with negative energy.

**Minimality.** Every weighted square contributes rank at most one. A triangular minor in the coefficient vectors proves independence. With positive weights, the rank of the resulting Gram matrix equals the rank of those vectors. When the lower bound matches the number of terms, no real weighted-square representation can use fewer terms. A proof by another method may be shorter.

**Optimal constants.** The `quadratic_sharp` contract adds a nonzero integer `direction` with entries of magnitude at most 1,000. Suppose $A$ has energy $\sum_i w_i(v_i^Tx)^2$. Write $d=\sum_i a_i v_i$ when possible. Weighted Cauchy–Schwarz gives $c=1/\sum_i(a_i^2/w_i)$. Outside the span a null vector with nonzero projection forces $c=0$. The verifier only needs a positive decomposition of the scaled residual $qA-pdd^T$ and a contact vector with $d^Tx\ne0$ for $c=p/q$. Inputs outside the positive domain, oversized residuals or exhausted budgets can stay open.

## What LENS extracts

```sh
python -B -m horizon.harness 'HORIZON ATLAS ACTIVATE' - < examples/atlas-theory.json
```

The example uses two illustrative notes and a false control. Supply your own `papers` as an array of objects containing `source`, `domain` and `text`. Up to 128 documents and 512 displays are considered within the packet and worker limits. Delimit equations with double dollar signs or LaTeX display brackets. Supported expressions use integer coefficients, identifiers, addition, subtraction, explicit multiplication and squares. Write `a*b` because `ab` names one variable. Use one weak inequality per display and exact equality chains. Source strings never execute. This is a small grammar, with limited LaTeX normalization. Review variable bindings and assumptions before interpreting an extracted formula as an author's theorem.

For public HTML articles, explicitly request `HORIZON ATLAS ACTIVATE READ` with `conjecture` and an `arxiv` array. Each entry contains a modern numeric arXiv `id` and a user-provided `domain`. Only the IDs go to arXiv. Each batch accepts 1–3 IDs, reads at most 4 MB per page and keeps roughly 29,000 characters of MathML alt text per item. The retrieval log records availability, math tag counts and extraction counts. Offsets refer to the extracted text. Unsupported HTML, missing math annotations and unavailable pages can yield no formulas. The network stage precedes the isolated research worker. This adapter has been tested with simulated HTML.

Find the following in `literature.study`:

1. **Operators.** Normalize homogeneous degree-two forms into primitive integer matrices. Check equality chains coefficient by coefficient. For an equality alone, test the common expression for positivity. A counterexample concerns the extracted universal positivity candidate only. Source assumptions in prose may change its meaning.
2. **Connections.** Identify proportional forms after normalization and coordinate permutation across declared domains. Exhaustive permutation matching is limited to five variables. Larger examples use sorted variable order. Domain labels and citation metadata are supplied externally.
3. **Synthesis.** Search for embeddings whose positive combination reconstructs the target matrix. Rebuild the proof by substituting variables in the original certified squares and recheck the complete result. The bounded elimination heuristic may miss positive combinations. A failed search proves nothing.
4. **Autonomous models.** With no typed target, ATLAS may join the first two eligible verified operators from distinct sources and domains at one shared coordinate. The original prose stays open. This is a new auxiliary construction relative to the inputs. No claim of publication priority follows.
5. **Lemmas and obstacles.** Generate coordinate and pairwise contrast directions, prioritize indirect couplings, and certify sharp estimates. A zero constant includes a witness blocking any positive bound. Equality equations describe the kernel. Each returned lemma has its own problem and certificate.

The default reading cap is 2,000 logical units or half the total budget, whichever is smaller. Set `reading_budget` and `lemma_limit` (0–16) to control the study. This counter charges displays, candidate trials, embeddings, constructor units and explicit checks. It excludes network latency and internal arithmetic. The worker also enforces time and memory limits. The final target can use the compressed or composed certificate only after replay. Discovery of the base decomposition may precede lemma generation. The entire study runs before the final agenda. Reading can add work. Compare with `policy: "direct"` before assuming a benefit.

This workflow demonstrates exact semantic reasoning on a restricted mathematical language. It cannot reconstruct arbitrary prose proofs, infer unstated assumptions, judge an article as a whole or establish that a synthesized idea is new to mathematics.
