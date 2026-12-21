# Restricted programs

SYNTHESIZE accepts examples such as [[0,0],[1,1],[2,4]]. Bottom-up synthesis enumerates x, constants and integer sums, differences and products. Candidate signatures retain one representative per tested output vector. A mismatch adds a discriminating sample and restarts enumeration. Successful output includes sample fibers. The budget bounds candidate visits, not proof of a minimal program.

Optional templates enable top-down filling of A and B from a finite grammar. Example for absolute value:

```json
{"examples":[[-2,2],[1,1],[0,0]],"templates":[["if",["lt","x",0],"A","B"]]}
```

compose f g expands to f(g(x)). iterate n f permits 0 through 12 repetitions. A structural limit bounds expansion. MIR checks the expanded integer tree. The shared evaluator checks every supplied pair. No Python source, dynamic imports, unbounded recursion or code evaluation are accepted. Library compositions attempt ordered pairs of stored terms, with quadratic growth before truncation.

A reasoning program orders registered operators. Example:

```json
{"strategy":["when","context",["then","specialize","search"],["then","egraph","ideal"]]}
```

Both branches are checked against the registry. At most 32 actions are accepted after expansion. Duplicate actions collapse. The result is a conditional priority schedule with ordinary fallback. Later actions do not automatically inherit speculative lemmas. Operator-internal traces account for actual mathematical composition. Full higher-order program synthesis remains unsupported.
