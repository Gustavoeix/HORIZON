# Open-question investigation

Start from an actual question, not a guessed solver kind. For example, someone
investigating whether two time-evolution models produce the same measurements
may be unsure whether to construct an intertwiner or seek a measurement that
separates their trajectories. An inquiry records both possibilities before
there is a formal target. The host proposes the mathematical ideas; the engine
does not simulate an independent researcher or claim general creativity.

## Input and lifecycle

`FORGE INQUIRY` accepts `spec`, optional `proposal`, optional `checkpoint`
and `budget`. The Python API is `frontier.forge.inquiry54.step`. Begin with:

```json
{"spec":{"statement":"Do the two rules produce the same readings at every step?",
         "gaps":[{"id":"reading","question":"Which observation could separate the two rules?"}]}}
```

An initial packet merely opens the question. Set a native `goal` on the *original*
spec only if it is genuinely known at the start. If a formalization is discovered
later, submit
`{"action":"formalize","goal":<native contract>,"interpretation":"...","unverified_assumptions":[...]}`.
A late formalization is labelled a host interpretation, not a semantic
equivalence. A second, different formalization requires a separate branch; it
cannot silently replace the bound target or reuse its evidence.

One rival can be proposed without **any** typed packet:

```json
{"action":"approach","id":"conjugacy","gap":"reading",
 "idea":"Try an observable-preserving change of basis, not equality of the internal states.",
 "bridge":"Such a conjugacy would preserve all future readings; the intertwining equations still need proof.",
 "discriminator":"Compare readings for all times in the two proposed finite-dimensional models."}
```

To make a rival's discriminator executable, put its own native contract in
`test` and specify `expect:"proof"` or `"refutation"` (default `"proof"`).
The expectation is necessary for **the proposed approach as described by the
host**; its necessity is not certified. A negative native result does not
eliminate every possible version of that approach. Different candidates can
make opposite predictions on the same test.

The scheduler ranks untried tests ahead of already inconclusive ones. Within
that class, a test distinguishing more competing pairs **in the same gap** comes
first; the next tie-break is how many routes can reuse the result. No semantic
distance is inferred from prose. `feedback.next_tests` contains recommended
route IDs, discrimination counts and coverage. Submit `{"action":"test","route":id}`
to execute one, or add `certificate` to replay externally supplied native evidence.
A route whose declared prediction loses is marked `blocked_on_declared_test`;
the host sees which rivals still need attention and the journal event containing
the witness. A search cutoff changes a scheduling hint only, never a theorem.

Two routes with an identical native test share one result even when their prose
or predictions differ. Same-or-lower-allowance searches without results are not
repeated. Unknown contract types, partial bounds, and inconsistent-premise
outcomes do not close a target. A route that supplies certified evidence of
only a subgoal never certifies the text or a stronger typed target.

`check_goal` runs or replays the declared typed original. When different tests
have already established relations, `compose_goal` with an optional list of
`routes` asks the checked return-bridge engine to synthesize a path between the
**exact endpoints of the typed goal** from journal evidence. It may also transport
a specific checked counterexample. Unsupported relations or insufficient
premises do not prove the target. Passing an explicit empty list of routes
instead requests autonomous quotient synthesis on supported observable
comparisons or finite-term equivalences, not an empty-premise assertion. The engine does not use a natural-language
bridge as a logical premise.

`FORGE INQUIRY VERIFY` takes the original `spec` and `checkpoint`.
Replay reconstructs all statuses and runs native checkers, never the search.
`accepted:true` means that the journal is internally valid, **not** that the
research question is solved. Keep `feedback.text_status` and
`feedback.typed_goal_status` separate. The journal has no author signature;
prose proposals are conjectural data, irrespective of origin.

## Economy and boundaries

The batch API `batch(spec, proposals, checkpoint=None, *, budget=10000)`
validates a prefix once and shares one nonnegative logical search allowance.
The native research calls are local and evaluation-only. Each action costs one
scheduling unit plus instrumented native exploration. Marshalling and
certificate replay cost CPU but are **not** model tokens or charged search
units. Use the runtime's timeout for wall-clock control. Batch stops at the
first rejected action or exhausted budget and returns the preceding valid
prefix. Limits: 32 original gaps, 96 rival routes, 224 journal entries, 64
steps per Python batch, 145 kB per canonical journal and 48 kB per original spec.
No libraries are trained and no online service is contacted.

`tests/test_inquiry54.py` covers independent replay after checkpoint transfer,
opposing predictions, scope mutations, late formalization, positive and
negative goal composition through different intermediate presentations, bounded
batch and duplicate/capacity handling. The examples demonstrate this
protocol and these mathematical inferences, not open-problem performance.
