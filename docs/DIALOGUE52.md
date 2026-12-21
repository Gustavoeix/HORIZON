# Host-guided discovery with an extensible vocabulary

The host can now change the representation, add an operator, obtain a general
procedure, transport its inputs and reuse discoveries *within the same
investigation*. It need not encode the initial goal in a single solver's packet.
The caller may submit one structured proposal per turn, consume mathematical
feedback, and choose the next proposal. The local runtime never pretends to
call Astra; a host that does not use this loop will not benefit automatically.

## Interface

- `FRONTIER FORGE EXPLORE` accepts `spec`, optional `proposal`, optional
  `checkpoint`, and a per-proposal logical `budget`. With no proposal, it
  opens/restores the session and returns available actions and symbols.
- `FRONTIER FORGE EXPLORE VERIFY` accepts the original `spec` and a complete
  `checkpoint`. All added representations are typechecked anew, counterexamples
  are recomputed, and certificates are replayed; candidate searches are not
  repeated. A structurally valid journal can be constructed by any caller:
  this verifies the mathematics, not the actual provenance of its author.
- `FRONTIER FORGE EXPLORE UNDO` accepts `spec`, `checkpoint`, and prefix
  length `keep`. It returns a checked prefix without overwriting other work.
- Native Python: `dialogue52.drive(spec, host, budget=10000, max_turns=12)`
  calls the supplied callable with `feedback`, `previous` and `remaining_work`.
  The callable returns a JSON proposal or None to stop. The CLI does not
  start a provider or subagents and does not know provider token counts.

The source is `{"types":{...},"objects":{...},"goal":"optional prose"}`.
The prose is context, never a formally certified statement. Raw vector
entries and observable rows are in **canonical sorted carrier order**,
using ordinary column-vector action `x' = M x`; a row-source graph may
require an explicit transpose for forward propagation.

Every proposal specifies `action` and a fresh `name`. Exact actions:

| action | other fields | conclusion |
|---|---|---|
| declare | schema, objects (map of new name to raw value) | Fresh type and checked inhabitants. No rebinding. Constructors include products, finite carriers, structural aliases and value-checked refinements. |
| operator | params, body, witnesses | New declarative typed operation, by parameter substitution in an IR expression. Witnesses validate an instance only; use at a different type is rechecked. |
| define | expr | New typed ground value. Supports application of previously admitted operators; equivalent prior ground definitions are not new knowledge. |
| identity_law | left, right | A shared typed path normal form proves an identity across finite interpretations, not just agreement on the input example. |
| annihilator | matrix, seed, coefficients | Monic polynomial tested exactly on the seed; a nonzero coordinate is a concrete counterexample, reusable by the host. |
| invent | matrix, seed | Checked minimal recurrence for the orbit or, for null seed, the full operator. |
| invent_actions | actions, seed, observation | Checked minimal linear machine for all finite words; all maps must be endomorphisms of the same nominal carrier. |
| iterate / run_actions | procedure, at / word | Execute a formerly admitted recurrence or action procedure. |
| transport | matrix, seed, observables | Discover and verify a new observable quotient. Subsequent proposals can refer to its matrix and initial state via `{"from":name,"field":"U"}` and `{"from":name,"field":"y0"}`. |
| evolve | problem | Evolve a polynomial descent bound or exact clock for the supplied guarded transition system, then independently check the result. |
| transfer_program | source, problem | Apply a discovered ranking program on a new domain **only** if the target's original obligations replay. |

For `operator`, use `{"param":"x"}` as a formal argument in its body; use
`{"op":name,"args":[...]}` to apply the operator. Returned statuses distinguish
*admitted*, *refuted_proposal*, *open*, *duplicate* and *rejected*.
A witness against a proposed lemma does not refute the original goal.
Ground values in compact feedback may be replaced by a digest with a byte
count for display only. Source objects, assumptions and exact proof evidence
are never discarded from the session contract.

## Interactive example

Run `python -B -m examples.forge51_host_feedback`. Its intentionally scripted
callback, **not Astra**, submits a false candidate. The verified nonzero
residual triggers an observable reduction from three coordinates to two. A
newly synthesized recurrence uses these dynamically produced coordinates and
gives the first observed output 34 at step 8. The independent restore checker
replays the entire sequence. This tests the control flow, mathematical return
bridge and reuse of an invented object, not the host's independent creativity.

The journal stores at most 32 admitted definitions, certificates and checked
counterexamples; each entry is bounded and exact JSON. Rechecking, carrier
compilation and certificate validation are mandatory overhead in addition to
search units. OS limits on the public workers bound wall time, CPU and memory.
Removing a journal prefix or editing source assumptions must not silently
promote an old conclusion. Native Python callers must set their own process
isolation if they accept untrusted or unbounded host callbacks.

This DSL expands the active vocabulary but does not add arbitrary Python,
unrestricted axioms or universal synthesis. A real formalization of a general
Erdős problem and original-goal proof remain the host's responsibility.
