# Four extensions to the existing Mathematical Reasoning Accelerator

This is one APEX in PRISM 1.1, on HORIZON 5.1 RC1. The same native verifier,
compact handoff, local receipt and recheck are used by each new capability.
No extra model invocation, training mechanism or proof kernel is introduced.

| Capability | Implementation | What is and is not established |
|---|---|---|
| Shortcut discovery in unfamiliar structures | [Sorted equational search](MRA-EQUATIONAL-56.md) takes fresh sorts, symbols and caller-supplied universal identities. It searches for a short contextual rewrite chain and independently replays every typed substitution on the original terms. | Universality means all interpretations **satisfying the supplied laws**. The engine does not infer those laws from prose, prove that they describe an external structure, or decide arbitrary equations. With a failed search the claim remains open. |
| Dynamic operator synthesis | [Finite term synthesis](MRA-FINITE-OPERATOR-SYNTHESIS.md) constructs a program from a fresh exact signature, validates it on every input tuple, and quotients observationally equivalent terms. A checked operation can become a temporary local grammar rule; after synthesis on the new goal the call is inlined and the expanded program rechecked against the original primitives. | Finite, explicitly specified sorts (1–8), nonempty carriers (up to 16 elements), bounded terms/tables. A closed semantic frontier can certify nondefinability **in the declared term grammar**, not impossibility for arbitrary programs. No primitive or axiom is silently installed. |
| Adaptive insight selection | [The adaptive scheduler](MRA-ADAPTIVE-SELECTION.md) ranks executable checks by which minimal repair they could advance and their estimated work. It stops once the typed conditional proof closes. Each gap is bound to a single exact contract; positive evidence is replayed and a false binding cannot enter the proof. | The order and cost estimates are heuristic, not mathematical evidence. An equal attempt cap can favor either order. The goal is conditional on supplied rules and the user's interpretation, not on the meaning of arbitrary prose. |
| Bottleneck detection | The [verified gap boundary](MRA_BOTTLENECK56.md) finds all minimal repair sets and minimal cuts, with complementary derivations/closed models and an independently checked original-rule boundary. It distinguishes an unavoidable gap from optional alternatives and from no route even under all listed gifts. | Complete only for the supplied finite positive Horn graph, up to ten gaps. Missing facts remain missing. It neither reads Astra's internal reasoning nor proves that an undeclared strategy cannot avoid the gap. |

## Reusing programs across representations

The APEX can [discover a finite typed isomorphism](MRA56-OPERATOR-TRANSPORT.md)
and check that retained tables, required output and transferred program
commute with it. Alternatively it accepts an explicit symbol
reinterpretation into a different finite algebra and tests that exact
program again on **all target inputs**. The latter does not assert an
isomorphism. In the integration test, a term synthesized on a three-element
chain is executed and checked as set intersection in a four-element
powerset algebra. Changing a symbol into an operation of the wrong arity
does not verify, and failure to reuse a proposed definition does not rule
out other definitions.

This separates search from trust in both cases. Work reported by a native
constructor may include its own checks; public receipt replay is a separate
boundary. A smaller number of candidates, reduced logical work and lower
provider token use are distinct measurements.

## Reproduce

```sh
python -B -m horizon.harness 'HORIZON CHECK'
python -B -m horizon.harness 'APEX' - < examples/forge_equational56.json
python -B -m horizon.harness 'APEX' - < examples/forge56-finite-shortcut.json
python -B -m horizon.harness 'APEX' - < examples/forge56-bottleneck.json
python -B -m horizon.harness 'APEX' - < examples/forge56-adaptive-assist.json
python -B -m benchmarks.adaptive56_selection
python -B -m unittest discover -s tests
```

The [matched routing receipt](../benchmarks/adaptive56_selection_results.json)
reports both proposition outcomes and charged work at two equal caps. With
two attempts the adaptive arm reached a proof while the declared order
spent its two attempts on other results; the adaptive arm used *more*
work to obtain that stronger result. With four allowed attempts both
finished, and the adaptive arm took two dispatches instead of four.
This case is intentionally feature-aware, not a general scheduling theorem.

The [independent audit](MRA56-INDEPENDENT-AUDIT.md) records locked controls,
negative cases, equal-cost and wrong-order controls, and checks for
tampered receipts. None of this measures hosted inference tokens,
demonstrates improvement on arbitrary mathematical structures, or claims
a new result on a public open conjecture. Unsupported domains still
abstain, rather than treating an unverified insight as a theorem.
