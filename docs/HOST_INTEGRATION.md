# Operating FRONTIER

Load the trusted workspace in Codex, or provide the tree to a Linux-backed ChatGPT session. Read the skill in .agents/skills/frontier. No account installation is implied. The host should bypass routine questions, translate a mathematical question to [MIR](MIR.md), clarify essential ambiguity and inspect pending obligations before reporting results.

```python
from frontier.harness import invoke
d = dict(mission="example", objects={"p":"Bool","q":"Bool"},
         context=["p",["implies","p","q"]], goal="q")
r = invoke("FRONTIER SEARCH", dict(d, algorithm="astar", full=True))
audit = invoke("FRONTIER VERIFY", dict(d, certificate=r["attempts"][-1]))
assert audit["status"] == "proved"
```

For shell integration pass a JSON object or a final hyphen to read stdin. Select mission on every request. Use root in Python to select a private database directory. DISCOVER selects a portfolio. REASON restricts its defaults. SYNTHESIZE selects discovery effort. LIGHT caps work at 32. ADAPTIVE, DISCOVERY, DEEP RESEARCH, LEARNING and CERTIFICATION default to 128, 512, 4096, 256 and 4096 units. FORMAL invokes a separate translator. BYPASS does no mathematical work. Limit a portfolio with operators. Override budget and seconds within 1–100000 work units and 1–120 CPU seconds. Kernel calls may consume more than one logical unit.

SHOW takes checkpoint. CHECKPOINT labels the latest committed head and returns its hash. BRANCH accepts name. RESTORE accepts checkpoint. RESUME advances a pending cursor. Cache hits return a reference without moving the head. Use refresh to recompute. BATCH runs two local workers, independent of host delegation. Use full only when detailed evidence is needed.

INDEX records source and kind alongside a typed statement. QUERY retrieves hashes by kind and pattern. ABSTRACT retrieves compatible patterns and returns new obligations. No theorem is implicitly imported. frontier.kosmos.references requires an authorized fetch provider and one validated arXiv, OEIS or Mathlib identifier. Retrieved excerpts are unverified. No live lookup is automatic.

SYNERGIA requires a real host with capacity, no_delegation, spawn, receive and close. Only zero, four or six authorized slots are allowed. coordinate partitions the budget, distributes a common immutable request, audits answers and flags conflicting verdicts. No subprocess stands in for a model agent.
