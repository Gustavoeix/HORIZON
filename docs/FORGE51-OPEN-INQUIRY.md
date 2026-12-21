# FRONTIER 5.1: open inquiry before a solver is selected

The starting point is the original problem and a current obstacle, not a
request to use a preselected provider. The host supplies and revises ideas.
FORGE tracks rivals, chooses tests that can distinguish them, synthesizes
objects in supported exact languages, and returns checked consequences or
scoped counterexamples. Prose and conjectural implications stay separate
from certificates. Every claim about a typed goal is verified against
the original contract independently of its generator.

## Scope of creativity

- A host can begin with an arbitrary statement and explicit open gaps through the [inquiry protocol](OPEN-INQUIRY54.md).
  It need not choose a mathematical provider before it can record rival
  representations and define discriminators. A disproved discriminator
  blocks only the route that required it, not the original question.
- [Relational invention](RELATIONAL_INQUIRY.md) extracts repeated
  substructures and invents auxiliary views, or composes a new plan from
  supplied primitive views. Two structural maps prove query equivalence
  over every interpretation in the supported conjunctive language; fitting
  examples is not a proof. In its matched factoring ablation, breadth search
  used 1,833 work units and submitted 207 plans; cover-first used 63 and
  submitted one. Both used the same verifier and found an equivalent plan.
- The [return bridge](CHECKED-RETURN-BRIDGE.md) composes independently justified relationships back to
  an exact typed question. When two direct observation models are too large
  for the combined comparison, it can synthesize smaller quotients, compare
  those, and recheck the lifts. A 17-state/18-state pair exceeded the direct
  combined dimension limit; independently derived quotients closed the
  all-time comparison without the caller specifying a middle model.
  It does not accept an unrestricted host
  assertion that a resemblance proves the original conjecture.
- In the [Erdős 60 pilot](INQUIRY54-ERDOS60.md), the original statement stays
  open while a synthesized view proves preservation of the proposed local
  witnesses. The finite checks support a local analysis; they do not
  establish the uniform lower bound or priority.

This is a reusable investigation process and real synthesis within
declared kernels. The host supplies the mathematical interpretation and
can propose an entirely new representation; the software does not yet
invent or validate arbitrary mathematics silently. It is not a
demonstration of universal creativity or leverage over the Astra host.

## Compute policy and reproductions

The [evidence agenda](EVIDENCE_AGENDA54.md) caches verdicts only on the
exact original packet (and supplied candidate where applicable). It
does not spend search again for equivalent identical requests.
Unproved or refuted prerequisites do not unlock dependent positive work.
In a mixed development control the same statuses took 31 instead of
79 charged units; four independent unreusable jobs tied at 81.
Hardware timings and work counters measure different things.

The [public batch receipt](../benchmarks/open_inquiry_batch_results.json)
contains seven paired runs of the same five preplanned steps. A single
worker produced the same replayable checkpoint as five workers, with
median elapsed time 50.7 ms versus 239.9 ms in that run. The batch
short-cut is useful only if the next proposals are already available;
interactive shifts still depend on host feedback.

The [invariant-kernel report](INQUIRY54-INVARIANT-COST.md) includes identical
certificates and budget accounting on 100 seeded systems. A dense quartic
case improved from 23.4 to 9.3 ms in the warm exact kernel and from 149.0
to 136.1 ms through the cold public command. The small Vieta cold command
did not improve. These are local measurements, not tokens.

```sh
python -B -m frontier.harness 'FRONTIER CHECK'
python -B -m frontier.harness 'FORGE INQUIRY' - < examples/inquiry54_erdos60.json
python -B -m examples.inquiry54_erdos60
python -B -m benchmarks.open_inquiry_batch
python -B -m benchmarks.evidence_agenda54
python -B -m unittest discover -s tests
```

The [independent audit receipt](../benchmarks/open_inquiry_audit_results.json)
and [extended locked synthesis query](../benchmarks/open_inquiry_secondary_lock.json)
record checks against changed claims, replayed negative evidence, and an
independent finite interpretation oracle. These are not an out-of-domain
live-host comparison.

`FORGE INQUIRY VERIFY` replays a supplied checkpoint and exact spec.
`FORGE INQUIRY BATCH` accepts bounded declared proposals with one shared
budget. `FORGE INQUIRY PORTFOLIO` runs an explicit native proof/check agenda;
it does not call a model or fabricate unmetered token usage.
