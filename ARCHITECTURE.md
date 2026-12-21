# FRONTIER 5.1 architecture

FORGE 1.1 is the reasoning engine. The active system comprises exactly six components; file-level subdivisions are not subsystems.

| Component | Responsibility |
| --- | --- |
| FORGE | Shared typed problems and scopes, a bounded AND/OR obligation graph, choice of representations, and synthesis of proof-producing programs |
| LIBRARY | Verified procedures, explicit guards and provenance, assumption-preserving abstraction and reversible local state |
| WORKBENCH | Exact arithmetic and bounded local search; existing backends remain available |
| SCOUT | Selective retrieval keyed by compatible mathematical obligations, plus historical literature and provenance tools |
| PROOF | Exact replay of submitted evidence against the original typed problem |
| RUNTIME | Native JSON interface, isolated bounded work, scoped persistence, and operational benchmarks |

The execution path is one loop, not a dialogue among software components: scope → select a representation → discharge its obligations → replay the original claim → optionally admit a reusable operator. Unsupported or exhausted routes return an open obligation. The host remains responsible for checking that its typed encoding means what the user asked.

LIBRARY and retrieval can suggest what to attempt; they cannot bless an argument. PROOF does not trust the route label, whether the proposal came from symbolic synthesis, memory, or a human. No generated Python is executed. Missing premises do not turn into assumptions. Learning is selective and explicit; no inference campaign or neural training occurs on activation.

The same trusted, historical mathematical code remains callable where needed. Package names and historical entry points are compatibility surfaces, not active conceptual components; see [migration](MIGRATION.md) and [archived architecture](docs/ARCHITECTURE40.md).

## Structural routing in FORGE 1.1

For a typed structural request, capabilities match a target and its bound
object and require explicit relations on that object. They declare which
mathematical obligations and evidence they support. A candidate produced by
routing is not a proof: the checker replays it against the source packet and
distinguishes positive, refuting and incomplete outcomes. This changes the
path for structural requests without deleting historical packet handlers.

## Corpus-free discovery path

The native dispatch launches bounded local work and imports only providers
relevant to the contract. Historical training and corpus commands remain
separate opt-in paths. Inside FORGE, a contextual, separation or Horn candidate
is checked by PROOF against the original packet before RUNTIME publishes a
receipt. Checkpoint reuse in a portfolio starts with replay, not trust in the
checkpoint. See [the refactor report](docs/REPORT51-DISCOVERY.md).

## Host-to-proof-to-host exploration

`FRONTIER FORGE EXPLORE` allows an active typed mathematical session to gain
new representations and operators from checked proposals. It feeds reusable
programs, transformations and counterexamples back to the host. The journal
never licenses the unresolved prose goal and is verified before reuse.
See [architecture, reproducible evidence and scope](docs/EXTENSIBLE-FORGE.md).
