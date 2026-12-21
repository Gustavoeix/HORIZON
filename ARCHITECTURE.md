# FRONTIER and LOGOS

![Harness routing](assets/frontier-architecture.svg)
![Mathematical data flow](assets/logos-architecture.svg)

## Boundaries

The host selects mathematical meaning. HERMENEIA in frontier/harness.py normalizes commands. METRON uses compact outputs, input-sensitive cache keys and explicit bypass. KOSMOS performs optional typed retrieval. ANAMNESIS stores immutable compressed objects. CHRONOS maintains mutable heads over parent-linked snapshots. PRAXIS runs JSON requests in short-lived Python workers. PHYLAX limits grammar, process CPU, address space and output. TELEIOSIS classifies outcomes and continuation cursors. SYNERGIA, KRITERION and EXELIXIS have distinct authorization paths. Their presence does not start a background service.

MORPHE constructs a typed state. KUBERNESIS ranks eligible actions. ZETESIS schedules a portfolio or explores proof states. DIALEKTIKE, HEURESIS, SYNTHESIS and APORIA propose derivations, constructions and objections. APHAIRESIS supplies typed matches. APODEIXIS checks evidence. PAIDEIA records outcomes and updates local parameters in learning mode.

Workers receive a copy of the model and restricted program trees. Only the coordinator commits state. A worker timeout leaves the previous checkpoint intact. A process boundary and resource limits do not provide an OS sandbox for arbitrary code. The trusted workspace, source manifest and local database must remain under operator control.

[Baseline dependency audit](docs/AUDIT.md) · [Current import graph](docs/dependencies.json) · [Operational limits](docs/REPORT.md)


## FRONTIER 3.3 evidence boundary

```mermaid
flowchart TD
  Text[Controlled English or typed MIR] --> Scope[Formalization and typed scope]
  Scope --> Plan[Local planning, memory and host routing]
  Graph[Persistent provenance graph] -->|replay before weakening| Plan
  Plan --> Search[Neural and classical search or exact backend portfolio]
  Plan --> Synth[Guarded synthesis and typed mathematical transfer]
  Net[Calibrated attention or proof policy] -. ranks only .-> Search
  Search --> Check[Independent proof or mathematical receipt]
  Synth --> Check
  Check -->|verified only| Learn[Trajectory replay and retention gate]
  Check -->|verified only| Graph
  Learn -->|frozen candidate| Net
  Plan -->|explicit handoff| Host[Authorized native host or agent bridge]
```

See [the current acceptance matrix](docs/ACCEPTANCE-3.3.md) for the exact scope
of the experimental components and [knowledge/strategy contracts](docs/KNOWLEDGE-AND-STRATEGY.md)
for trust and persistence rules. The new gates are named additions; the baseline
verification contracts and historical routes are retained.
