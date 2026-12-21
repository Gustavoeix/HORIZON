# Acceptance matrix · FRONTIER 3.0.0-rc.1

Statuses describe scope, not scientific effectiveness. Test names refer to [integration checks](../tests/test_frontier.py), [inherited regressions](../tests/test_logos.py) and the [run log](local-checks.txt).

| Requirement | Status | Implementation, entry point and boundary |
|---|---|---|
| 1 Native harness | IMPLEMENTED | frontier/harness.py invoke, test_guide. Linux host workspace required |
| 2 Preservation and data | IMPLEMENTED | frontier/migration.py migrate, test_compat. Copy on first use for v2 SQLite. Older formats remain archived |
| 2 Remote identity | BLOCKED | GitHub PATCH name and description and PUT topics returned HTTP 403. Current private URL retained |
| 3 Architecture | IMPLEMENTED | ARCHITECTURE.md and dependencies.json. Ten mathematical subsystems, eleven services sharing modules |
| 4 MORPHE | PARTIALLY IMPLEMENTED | logos/morphe.py sort and subst, exact.py infer, aphairesis.py unify. test_exact and test_scope. Rational fragment of reals, nominal abstract algebra, no unrestricted symbolic functions |
| 5 DIALEKTIKE | PARTIALLY IMPLEMENTED | logos/egraph.py Graph, saturate and check. test_egraph and test_rewrite_scope_and_guards. logos/search.py moves, dialektike.specialize. Limited resolution and induction skeletons |
| 6 ZETESIS | IMPLEMENTED | logos/search.py explore. test_search replays five algorithms after suspension. Unit-cost sequent fragment only |
| 7 KUBERNESIS | PARTIALLY IMPLEMENTED | logos/kubernesis.py rank and zetesis.run. test_evolution. Group and prefix estimates, uncertainty bonus, fallback. No calibrated information-gain estimator or autonomous model calling |
| 8 HEURESIS | PARTIALLY IMPLEMENTED | logos/heuresis.py invariant, factors, modular, graph and recurrence. test_algebra, test_ratio, test_factor, test_modular. No general inequality generator |
| 9 SYNTHESIS | PARTIALLY IMPLEMENTED | logos/procedure.py compile_function and strategy, synthesis.synth. test_procedures. Conditional priorities and bounded expansion. No general recursion or arbitrary construction language |
| 10 APHAIRESIS | EXPERIMENTAL | logos/aphairesis.py generalize, match and unify, frontier/kosmos.py retrieve. test_generalize and test_specialize. Restricted structural alignment, no validated cross-domain transfer |
| 11 PAIDEIA | EXPERIMENTAL | logos/paideia.py learn, trajectory, network and replay. test_learning_replay and test_procedures. Primitive actions, groups and sequences. State and lemma means do not yet drive all decisions |
| 12 APORIA | PARTIALLY IMPLEMENTED | logos/aporia.py repairs, search, refute and sat_witness. test_abduction and test_contradiction. Limited minimal cores and obstruction analysis |
| 13 APODEIXIS | PARTIALLY IMPLEMENTED | logos/apodeixis.py audit and replay. test_audit and test_guide. E4 local checks, no independent general formal checker |
| 13 Lean and Mathlib | BLOCKED | frontier/backends.py lean_ground supports a narrow translation. Lean and Mathlib unavailable. Mathlib integration limited to a probe |
| 14 EXELIXIS | EXPERIMENTAL | frontier/exelixis.py evolve, promote. test_reject_redundant and test_evolution. Restricted schedule mutation, explicit approval, no unrestricted self-change |
| 15 KOSMOS | PARTIALLY IMPLEMENTED | frontier/kosmos.py record, retrieve, references. test_library and test_safety. Explicit indexing and host-approved reference interface only |
| 16 PRAXIS | PARTIALLY IMPLEMENTED | frontier/praxis.py worker, logos/heuresis.py independent_hint. test_scipy. SymPy and SciPy active. Sage, FLINT, GP, GAP, Singular, Z3 and cvc5 operator integrations NOT IMPLEMENTED |
| 17 METRON | PARTIALLY IMPLEMENTED | frontier/harness.py compact and invoke. test_cache_and_rollback. Whole-request cache and proof memoization within attempts. No durable cross-task proof fragment reuse or direct token meter |
| 18 ANAMNESIS and CHRONOS | IMPLEMENTED | frontier/memory.py Store.commit, BRANCH, RESUME and ROLLBACK. test_cursor and test_search. Recovery at transaction boundaries |
| 19 SYNERGIA | PARTIALLY IMPLEMENTED | frontier/synergia.py coordinate and schedule. test_controls checks denial. No real delegation performed, host bridge required |
| 20 HERMENEIA | PARTIALLY IMPLEMENTED | frontier/harness.py invoke and skill. test_guide. Host translation required. No live ChatGPT installation verified |
| 21 PHYLAX and TELEIOSIS | PARTIALLY IMPLEMENTED | frontier/praxis.py worker, logos/zetesis.py run. test_model_integrity, test_safety. Resource-limited process, no OS security sandbox |
| 22 KRITERION | PARTIALLY IMPLEMENTED | frontier/kriterion.py freeze, compare, paired and aggregate. test_controls. Six path-level switches. Isolated provider and blinded reviewer required for A–D |
| 23 Commands | IMPLEMENTED | frontier/harness.py dispatch. README and HOST_INTEGRATION.md. Formal execution depends on Lean |
| 24 Visual assets | IMPLEMENTED | assets/ contains five original files. Rendered and visually inspected. Social preview upload BLOCKED by repository settings access |
| 25 README | IMPLEMENTED | English README.md with runnable example and license status. test_guide |
| 26 Documentation | IMPLEMENTED | ARCHITECTURE.md, docs/ and CHANGELOG.md. Historical records retain their languages |
| 27 Acceptance | IMPLEMENTED | This matrix and local-checks.txt. No claim of scientific performance |
| 28 Staging | IMPLEMENTED | dev/frontier commit history, baseline audit and focused verification |
| 29 Delivery | PARTIALLY IMPLEMENTED | Release candidate with known limitations, remote settings outstanding. Full scientific validation NOT IMPLEMENTED in this mission by design |
