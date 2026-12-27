# Structural admission in PRISM

Selection uses the typed problem and remaining work. It does not require a solver label, a hidden witness or an estimate of model success. A candidate becomes a proof only after AXIOM replays it against the input.

## Admission rules

* For a seeded polynomial orbit, test the initial obligation first. For a target identity f, exact division can prove f(T(x)) = q(x)f(x) on every branch. Together with the seed this suffices by induction. A nonzero remainder only rejects this shortcut.
* If substitution closes a small monomial basis within the degree bound (at most ten coordinates), apply SCALE S2 to the induced linear action. For identities, close the target under pullback and check vanishing at the lifted seed. For exclusions, use the dual reachable space and its annihilators. Reconstruct actual polynomial obligations, so an incorrect lift cannot justify acceptance.
* For seeded path sums, match coefficients in a·(T(x)−x) = cost(x) for every branch. SCALE S3 must identify every slope from the known rows. The resulting potential telescopes on every path. An underdetermined system can still have solutions and returns to ordinary search.
* For shared Horn proofs, try cheap closure before planning. When affordable, LENS traces **all** producers backwards from the goals and joins dependencies through nonseed facts. If several components remain, run SCALE P2_depth separately and merge original rule IDs. A joint proof restricts to local proofs because only free hypotheses cross components. Conversely their union is executable, with additive price and maximum local depth. This argument requires independent rule costs and no extra cross-component constraints. PRISM checks the combined limits and proof. A shared optional premise can defeat decomposition even if the first proof found ignores it.

See [orbit recognition](../frontier/forge/orbit.py), [dependency analysis](../horizon/lens.py), [planning](../horizon/prism/structural.py) and [regressions](../tests/test_admission.py). The scan is charged even on connected inputs. Polynomial probes reserve fallback work. Missing optional kernels, depleted budgets or failed premises can leave the original problem open. Replay does not need SCALE. Work units are internal admission controls and have no conversion to CPU time.

## Frozen comparison

[Protocol and generator](../benchmarks/admission.py) at `f697577` · [All 375 attempts](../benchmarks/admission_results.json)

Linux, Python 3.12, fresh virtual environment in the repository root:

```sh
python -m pip install '.[scale]' sympy==1.14.0 z3-solver==4.16.0.0 ortools==9.15.6755
PYTHONHASHSEED=0 python -B -m benchmarks.admission --freeze
PYTHONHASHSEED=0 python -B -m benchmarks.admission > results.json
```

Seven generated positive families, five fixed seeds each, three rotated repetitions per input. Each attempt runs sequentially in a separate fork with one solver thread, 200 ms process CPU, 1 s wall and 1536 MiB virtual address limit. Includes JSON decoding, selection, solver construction, search, certificate reconstruction, serialization and common public verification, plus PRISM's own internal checks. Excludes imports, fork and corpus generation. Both PRISM arms also have a million logical units. Ablation disables the new polynomial selection or the Horn split. SymPy uses exact sparse division with residual generators or rational DomainMatrix elimination. Z3 and CP-SAT solve pseudo-Boolean rule selection on these acyclic inputs with the same proof price ceiling and reconstruct ordered proofs.

Each cell gives **verified completions by 10 / 50 / 200 ms** out of 15 attempts, followed by median process CPU in ms across all attempts. Earlier thresholds are readings from the same runs. Timers can overshoot, especially in native code. Overruns count as failures. Killed processes use child resource usage and lack wall samples.

| Family | PRISM | Ablation | SymPy | Z3 | CP-SAT |
|---|---|---|---|---|---|
| Cofactor | 0/15/15 · 17.9 | 0/11/15 · 40.5 | 0/15/15 · 19.9 | — | — |
| Coupled | 0/15/15 · 20.2 | 0/0/15 · 91.7 | 0/15/15 · 20.5 | — | — |
| Slopes | 0/15/15 · 17.1 | 0/0/0 · 244.7 | 0/15/15 · 16.9 | — | — |
| Mixed | 0/13/15 · 33.3 | 0/0/0 · 107.1 | — | 0/10/15 · 42.2 | 6/15/15 · 11.0 |
| Overlap | 0/12/15 · 33.2 | 12/15/15 · 8.1 | — | 0/13/15 · 35.1 | 7/15/15 · 10.1 |
| Alternatives | 0/0/0 · 178.9 | 0/0/0 · 139.3 | — | 0/0/0 · 288.0 | 0/9/15 · 38.7 |
| Direct | 13/15/15 · 6.9 | 12/15/15 · 6.8 | — | 0/13/15 · 34.3 | 4/15/15 · 11.5 |

The two additional families solved over ablation were slopes and mixed. Direct closure beat both Boolean encodings at 10 ms, an advantage already present before decomposition. Mixed improved over Z3 at 50 ms but lost to CP-SAT. Overlap shows a regression against ablation. On alternatives, PRISM returned open eleven times and exceeded the limit four times. CP-SAT solved all fifteen. SymPy matched all algebraic completion counts. These are machine-specific observations on five variants per family. Repetitions measure timing variation. They provide no evidence of general solver dominance or neural amplification.
