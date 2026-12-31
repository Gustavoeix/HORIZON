# HORIZON 5.1 architecture

PRISM 1.1 is the reasoning engine. The active system comprises six core components plus the APEX accelerator; file-level subdivisions are not subsystems.

| Component | Responsibility |
| --- | --- |
| APEX | Reasoning acceleration, compression and replayable shortcuts |
| PRISM | Shared typed problems and scopes, a bounded AND/OR obligation graph, choice of representations, and synthesis of proof-producing programs |
| ATLAS | Verified procedures, explicit guards and provenance, assumption-preserving abstraction and reversible local state |
| VECTOR | Exact arithmetic and bounded local search; existing backends remain available |
| LENS | Selective retrieval keyed by compatible mathematical obligations, plus historical literature and provenance tools |
| AXIOM | Exact replay of submitted evidence against the original typed problem |
| PULSE | Native JSON interface, isolated bounded work, scoped persistence, and operational benchmarks |

For open investigations, [RESEARCH with spec](docs/RESEARCH-DIRECTION.md) runs a policy over the existing inquiry journal. It projects a compact or independent view, selects tests, blocks repeated work and tries checked returns. Private inquiry missions have a separate reference namespace. The trusted host can supply new proposals through a bounded callback. Empirical contrasts have no authority in AXIOM.

For typed claims the execution path is scope → select a representation → discharge its obligations → replay the original claim → optionally admit a reusable operator. Unsupported or exhausted routes return an open obligation. The host remains responsible for checking that its typed encoding means what the user asked.

ATLAS and retrieval can suggest what to attempt; they cannot bless an argument. AXIOM does not trust the route label, whether the proposal came from symbolic synthesis, memory, or a human. No generated Python is executed. Missing premises do not turn into assumptions. Learning is selective and explicit; no inference campaign or neural training occurs on activation.

The same trusted, historical mathematical code remains callable where needed. Package names and historical entry points are compatibility surfaces, not active conceptual components; see [migration](MIGRATION.md) and [archived architecture](docs/ARCHITECTURE40.md).

## Structural routing in PRISM 1.1

For a typed structural request, capabilities match a target and its bound
object and require explicit relations on that object. They declare which
mathematical obligations and evidence they support. A candidate produced by
routing is not a proof: the checker replays it against the source packet and
distinguishes positive, refuting and incomplete outcomes. This changes the
path for structural requests without deleting historical packet handlers.

## Corpus-free discovery path

The native dispatch launches bounded local work and imports only providers
relevant to the contract. Historical training and corpus commands remain
separate opt-in paths. Inside PRISM, a contextual, separation or Horn candidate
is checked by AXIOM against the original packet before PULSE publishes a
receipt. Checkpoint reuse in a portfolio starts with replay, not trust in the
checkpoint. See [the refactor report](docs/REPORT51-DISCOVERY.md).

## Host-to-proof-to-host exploration

`HORIZON PRISM EXPLORE` allows an active typed mathematical session to gain
new representations and operators from checked proposals. It feeds reusable
programs, transformations and counterexamples back to the host. The journal
never licenses the unresolved prose goal and is verified before reuse.
See [architecture, reproducible evidence and scope](docs/EXTENSIBLE-FORGE.md).

## Structural compilation

PRISM acts as the Mathematical Intelligence Compiler for typed SCALE inputs. LENS can project relevant dependencies for a single optional proposal. APEX first checks a cheap proof, then admits nested supports, a closure cut or a shared frontier when the cheap witness misses its cap. Unary grouping reduces transitivity height only. VECTOR supplies exact arithmetic. AXIOM reconstructs from original rules or local tables. PULSE accounts for attempts and protects the replay allowance. Opt-in ATLAS series retain certified constructors for append-only submodular terms. Only the constructor inherits checked structure. Verification always uses the current full statement.

See the [MIAT contracts and verification boundaries](docs/MIAT.md) for the optional SCALE dependency, operator admission, work accounting and proof replay.
