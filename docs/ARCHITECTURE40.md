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

### Research extensions in 3.5

The independent certificate boundary is shared by typed proof graph search,
finite methods, separator discovery, and premise diagnostics. The host can use
`frontier.research35.dispatch` or the public CLI to build a proposal. A proposal
is not evidence until replay succeeds under its original scope. Bibliography
and training have separate data admission paths and cannot silently assert
lemmas. See [scope and acceptance](docs/RESEARCH-ENGINE-3.5.md).

### Research extensions in 3.6

The `frontier.research36` route layer adds independent verifier boundaries for
linear duality, transfer, constructive discovery, strategic tournaments and
trajectory replay. Existing commands remain available and old mission receipts
retain their original verifier digest. The [3.6 evidence matrix](docs/RESEARCH-ENGINE-3.6.md)
distinguishes mathematical scope, integration and scientific validation.

### Exact methods and corpus admission in 3.7

The new typed entry points share the persistent research workflow but keep
their own hypotheses, work accounting and certificate replay. A proof of a
finite contract cannot change the label of an open global investigation. The
corpus interface separates provenance and admitted evidence from inventory;
see [method scopes and validation](docs/METHODS-AND-GROUNDING-3.7.md).

## FRONTIER 4 • native theory route

```mermaid
flowchart LR
 H[Codex or ChatGPT] --> R[HERMENEIA typed request]
 R --> K[KOSMOS scope screen]
 K --> T[LOGOS translation theory]
 T --> E[EPISTEME word synthesis]
 E --> O[Collision obligations]
 O -->|refine subgroup| E
 O --> V[Independent HNF replay]
 V -->|explicit admission| L[Versioned ANAMNESIS library]
 L --> E
 L --> P[PAIDEIA optional ranking]
 P --> E
 T --> C[CHRONOS frontier and handoff]
 V --> A[Action or finite graph witness]
```

The research script invokes screening before search. Direct THEORY accepts mathematical data without requiring the literature route. The new synchronous commands execute in the trusted Python process with algorithm budgets. They do not inherit worker OS limits. The legacy portfolio and its verification boundaries remain available.
