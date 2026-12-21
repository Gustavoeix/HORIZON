# FRONTIER 3.6 evidence: host A/B gate and independent topology controls

## Host experiment: not run

The current execution surface does not expose independently authenticated
Astra invocation receipts or exact token usage for host/subagent sessions.
It cannot establish two clean, reproducible, matched provider runs. No
provider calls were made for this benchmark, and no token values are inferred
from elapsed time, text length, or model estimates. Local timings in the
topology check characterize only those local operations.

`benchmarks.validation36.verify_host_comparison` admits a prospective real
comparison under a precommitted protocol. It has no default network transport,
credential access, test receipt factory or reconstruct-from-output mode. The
caller must preauthorize three trusted adapters, independently of the submitted
result file:

1. **Isolated runner:** retrieves a closed run from an authenticated control
   plane; attests a fresh session and separate workspace, treatment actually
   applied, complete call accounting, requested budgets, matching locked
   problem/prompt/configuration fingerprints and serial monotonic elapsed
   times. It cannot construct these attestations from the submitted JSON.
2. **Provider usage:** retrieves exact original-provider counts bound to this
   run's call and session, with unique provider invocation IDs and matching
   model, build and inference settings. Each call's input plus output equals
   total; cached and reasoning counts are subsets, not additional charges.
   Missing, guessed, repeated or partial usage rejects the batch. No cost
   estimate is produced.
3. **Mathematical verifier:** validates the precise problem and submitted
   artifact; confirms only a replayed proof/refutation or an inspected open
   artifact. An open artifact means no proven verdict, not mathematical
   impossibility.

The externally supplied protocol digest binds both treatments, case-specific
prompts, the common model settings and budgets, and the complete paired
schedule. Only opaque receipt references are accepted. Individual calls
are accounted for before the per-arm aggregate token ceiling is checked.
An admitted batch is *evidence for that run*, not a confidence interval or
a universal performance claim. Authenticity is a trust boundary: callbacks
created from self-reported data do not satisfy it, regardless of schema.
Mocked unit tests exercise the gate but report no host experiment. A real
adapter may reject a platform whose build identity, usage fields or proof
artifacts are unavailable, instead of weakening the definition after the run.

## Offline check: graphs to finite (\mathbf F_2) homology

```sh
PYTHONDONTWRITEBYTECODE=1 python benchmarks/validation36.py
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_validation36.py'
```

The frozen control digest is
`a8e5fe62fe6bc6b1267057babdd71475d4ceb94c8ccd91829e7031973adedf62`.
The product uses public `HOMOLOGY TRANSFER` and `VERIFY`: it compiles
simplicial cycles into coordinates supplied by a spanning forest and checks
a certificate for the quotient by face boundaries. Independent validation
constructs the **full** boundary matrices on all vertices, edges and faces
and computes their ranks by dense binary elimination. For each test chain,
it checks its boundary directly and compares the rank of the boundary matrix
with and without the chain as an added column. This oracle does not use
spanning forests, chord reduction, the production certificate, or a model.

| Finite complex | (Vertices, edges, faces) | ((\operatorname{rank}\partial_1,\operatorname{rank}\partial_2)) | ((b_0,b_1,b_2)) |
| --- | ---: | ---: | ---: |
| Periodic torus | (9,27,18) | (8,17) | (1,2,1) |
| Torus with one face removed | (9,27,17) | (8,17) | (1,2,0) |
| Triangulated Möbius strip | (15,35,20) | (14,20) | (1,1,0) |
| Torus wedged with the real projective plane, plus one isolate | (15,42,28) | (13,26) | (2,3,2) |

All four Betti triples and the 18 selected **bounds / nontrivial /
not a cycle** query outcomes matched. The punctured torus's missing-face
edge cycle is a boundary over (\mathbf F_2): sum every remaining face.
The Möbius central cycle is not a boundary; its full outer boundary is.
The large control distinguishes cycles on the torus and projective plane
and counts an isolated connected component separately. At allowance 1,
each problem remains open. Corrupting each Betti triple causes rejection.

These exact results show a verified mathematical change of representation
on nontrivial finite inputs. They are not a new theorem, a calibrated
speedup, or evidence that host-assisted FRONTIER beats unassisted Astra.
