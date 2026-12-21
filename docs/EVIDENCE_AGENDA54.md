# Evidence-gated search across routes

An investigation may receive a proposed certificate and a request for an
expensive search of the same target. The optional agenda orders checks and
searches, while keeping their meanings different: checking a *new witness*
is not the same as asking whether its target was settled.

`frontier.forge.schedule54.run(request)` accepts a JSON-compatible object:

```python
jobs = [
    {"id": "from_host", "problem": p, "certificate": candidate},
    {"id": "fallback", "problem": p, "budget": 100},
    {"id": "consequence", "problem": q, "requires": ["fallback"]},
]
report = run({"jobs": jobs, "budget": 500, "policy": "adaptive"})
```

Each `problem` is a native FORGE typed obligation; a supplied certificate can
also be wrong. Requests contain between 1 and 256 jobs. Dependencies reference
earlier IDs. A proved prerequisite only permits a dependent search to *run*;
it is not added to its assumptions. Every successful fresh proof, refutation
or partial bound must pass native replay on the original target. Neither
inconsistent premises nor a partial result unlocks a positive dependency. A
rejected certificate is not a refuted theorem. Other routes may still run.

The adaptive scheduler first rejects misbound native envelopes, reuses
within-call verdicts for byte-identical canonical problem/certificate pairs,
and prioritizes fresh supplied witnesses before more expensive searches. A
fallback search can use an exact proof or refutation already replayed on the
identical input. Reused verdicts point to the original job via `source` instead
of duplicating its certificate. Failed searches are not mathematical evidence; a retry with a
different grant is a distinct experiment. Every fourth dispatch reserves a
turn for a least-visited eligible family. Fairness is conditional on the
remaining budget. No cross-session trust, theorem transport, or automatic
formalization of arbitrary statements is provided.

**Accounting.** The logical cap charges dispatches, native search work
reported by the provider, top-level replay calls, and grant forfeited if a
provider raises without reporting costs. These categories are reported
separately. Provider-internal checking and exact replay arithmetic are not
individually metered; this is not a wall-clock, memory, FLOP or token claim.
Inputs and outputs are restricted to the existing bounded FORGE wire format.
The `declared` control uses the same certificates, backend, dependencies, job
and portfolio caps, but follows declaration order and does not reuse
certificate/target verdicts. If no eligible job can run with the remaining
budget, unanswered goals remain open.

**Measured controls.** From the repository root:
`python -B -m benchmarks.evidence_agenda54`.
In the mixed-evidence portfolio, both policies produce identical dispositions.
Native provider work falls from 63 to 18, search calls from 3 to 2, top-level
replays from 8 to 5, and total charged units from 79 to 31. In the control
with four distinct search requests and *no* supplied evidence, both spend
81 units and solve all four. With 22 units and useful supplied certificates,
the adaptive run establishes three distinct targets; the declared order
establishes one. Repeated dispositions of aliases are not extra discoveries.
The examples are existing native controls, not unseen research mathematics.
No general creativity improvement or host-model advantage follows.
