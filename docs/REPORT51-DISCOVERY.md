# FRONTIER 5.1 RC1 / FORGE 1.1: discovery refactor

The version, the six architectural components, the visual identity and legacy
proofs remain unchanged. This is a candidate update, not a claim of general
mathematical amplification. The reproducible findings concern local mathematical
search without a model call. See [algorithmic foundations](DISCOVERY51-FOUNDATIONS.md).

## Implementation and acceptance

| Requirement | Verified implementation and boundaries |
|---|---|
| Remove neural training and mass corpus work from live discovery | The native dispatcher is separate from the historical command path. The observation and sensor rules replay from explicit finite hypotheses; they do not load the source index. Older files and opt-in archive audits remain available for historical reproducibility. No neural training, weight change, new training system, or corpus ingestion in this revision. |
| Invent useful concepts and executable procedures | Typed contextual subword counts, integer coefficients and sums are synthesized from the rewrite rules. Alternative candidates are kept by the obstruction they leave; exact contextual decrease proves termination. The host can submit its own typed mathematical program for exact check. Not arbitrary program execution or a decision procedure for all rewriting systems. |
| Find lemmata, reformulations and justified transfer | Bounded elimination invents intermediate separation identities and checks the original finite factors. In the partition application the minimum cost and exact tightness constraints are transferred to a counting problem; the resulting leading term is valid without expanding the polynomial. The search can remain open on excessive width. |
| Recursive decomposition, resumable research and obstructions | A ground-Horn dependency workspace computes relevant AND/OR obligations, propagates only founded support, and rechecks deductions or countermodels. Alternate clauses, invalidation and resumable work are scoped to the supplied theory; the labels do not formalize arbitrary external mathematics. |
| Compute allocation and compression | A bounded local portfolio measures CPU and elapsed time, interns exact context/goal structures and retains checked certificates across sessions. It skips duplicate contracts and compares adaptive grants to FIFO. Logical work is an instrumented proxy, not FLOPs, tokens or proof quality. |
| Independent validity | Candidate generation and original-goal replay are separate. Changed premises invalidate reused receipts; countermodels do not promote to positive conjunctions. Open search does not imply impossibility. No new Lean certification claimed. |
| Host integration and multiagent use | A bounded typed host proposal channel and public CLI operate without API or agent calls. Legacy commands remain explicit; the host must still specialize the request and interpret unsupported goals. Six Astra 6.2 Ultra agents worked on this code and audit; this is not a six-agent default and is not a host benchmark. |
| Research readiness and scientific acceptance | Bounded families and adversarial oracles support the stated claims. Unrestricted semantic representation, conjecture invention and cross-domain analogy remain open. The update neither resolves an Erdős problem nor shows the Astra host beating its own control. No provider-token receipt or reproducibly budgeted paired host run was available in this environment. |

The FORGE routes use exact math in memory; a local command does not run
untrusted generated code or change its own verifier. Separated mathematical
contracts are compositional but still expressible only in implemented
fragments. The host still provides semantic interpretation and can suggest
a different representation when no typed route applies.

## Reproducible findings

- The [independent targeted audit](DISCOVERY51-INDEPENDENT-AUDIT.md) found
  6/6 verified positive controls against 0/6 in the published 5.1, with
  18/18 tampered goals or receipts rejected. Three new factor tasks were
  unsupported by the old packet interface; this is not a natural-language
  capability comparison.
- For a count-preserving word system, the engine synthesized
  `6 N(ba) + 4 N(ac) + N(bc)`, where `N` counts occurrences as
  subsequences. The decline is checked in every surrounding context.
- Boundary-factor invention closed an obstruction at width four:
  exact total 28,295, while disabling the invented lemma left the
  search open. A separate nine-site spin-ring transfer certified the
  first partition-polynomial term `18t` without expanding the polynomial.
  On three smaller reserved factor cases invention cost *more* than direct
  elimination. See [boundary lemmata](FORGE51-BOUNDARY-LEMMAS.md).
- The [archive boundary probe](DISCOVERY51-ARCHIVE-AND-HOST.md) returned the
  same result while avoiding an archive open: local median 237.5 → 98.7 ms
  in five matched cold runs. This does not measure hosted inference.
- [Portfolio development controls](FORGE51-ALLOCATION.md) show wins and
  losses versus FIFO depending on the budget, so adaptive allocation does
  not dominate. In the duplicate-contract control, six identical submitted
  obligations needed one search and one stored receipt.
- The pre-tuning holdout found a costly case: inverse rewrite rules exhausted
  4,096 candidate units without a proof. A later targeted cycle shortcut
  returns a rechecked refutation in 4 and 2 logical units for the two cyclic
  controls, from the repeated full-word sequence, not
  merely a cheaper abstention. This is a post-audit regression fix, not
  a second clean holdout win.

## Archive and removed automatic work

- Historical corpus records are retained on disk/in Git for reproducibility.
  The old archive audit is explicit, not a prerequisite for research.
- Pure observation and sensor-rule mechanisms no longer depend on a corpus
  import. The original source-provenance report is historical evidence, not
  live proof evidence.
- Optional neural and prior research commands are compatibility paths, not
  dependencies of the default FORGE engine. Old mission state is not imported
  implicitly into a new discovery mission.

## How to reproduce

```sh
python -B -m frontier.harness 'FRONTIER CHECK'
python -B -m frontier.harness 'FRONTIER RESEARCH' - < examples/forge51_evolved_context.json
python -B -m frontier.harness 'FRONTIER RESEARCH' - < examples/forge51-discovery-bootstrap.json
python -B -m unittest discover -s tests
```

For a returned certificate, use `FRONTIER VERIFY` with the original `forge`
packet and the receipt. For a program proposal, use `FRONTIER FORGE CHECK PROGRAM`
with the same packet and its typed `program`. For a local comparison of
resource allocation, pass the same jobs and budget to `FRONTIER FORGE ALLOCATE`
with `policy: "fifo"` or `"adaptive"`. An optional returned checkpoint can be
submitted as `resume`. Private research state is not part of the release.

Further references: [contextual evolution](FORGE51-EVOLVED-CONTEXT.md),
[proof workspace and scope](DISCOVERY-HYPERGRAPH.md), and the
[prior Erdős 60 pilot](RESEARCH51-ERDOS60.md). The prior pilot is preserved
unchanged and is not evidence of a new open-problem result here.
