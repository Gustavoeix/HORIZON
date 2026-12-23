# Infinite colorings and minimal forcing families

The question is whether there exists a total function from the nonnegative integers to a finite alphabet avoiding every translate of a list of partial words. Each question mark matches one arbitrary symbol. For example, 0?0?0 forbids three zeros in arithmetic progression at distance two. This quantifies over an infinite function. Equivalently its color classes are unary sets partitioning the naturals.

Run the controlled Portuguese question or explicitly activate ATLAS for a local investigation.

```sh
python -B -m horizon.harness 'HORIZON PRISM DISCOVER' - < examples/prism-infinite.json
python -B -m horizon.harness 'HORIZON ATLAS ACTIVATE' - < examples/atlas-infinite.json
python -B -m unittest discover -s tests -p test_infinite.py
```

PRISM TRANSLATE also recognizes “Does a 2-coloring of N avoid all monochromatic 3-term arithmetic progressions with differences 1, 2, 3, 4?” A recognized question embedded on a separate line of a longer article is returned under infinite_questions with its source offsets. The context requires review. A standalone question compiles into a typed target. The general typed input allows mixed symbols and arbitrary spacings.

## A sharp asymmetric forcing result

For any positive integers a and h, color the thirteen positions a + ih for 0 ≤ i ≤ 12 with zeros and ones. There must be either three zeros in progression with step h or 2h, or three ones in progression with step 3h or 4h.

ATLAS started from both colors at all five differences 1 through 5. It tried deleting individual words, keeping deletions that preserve impossibility. The resulting inclusion-minimal family is 000, 0?0?0, 1??1??1 and 1???1???1. Other deletion orders may give different families. Scientific priority has not been investigated.

**Proof.** Index the positions by i. Start with the empty word. At each extension append either symbol and reject the word precisely when a forbidden triple ends at the new position. By induction every surviving word avoids all four patterns and every avoiding word survives, since its shorter prefix survives. The following exhaustive calculation yields 17 words at length twelve and zero at length thirteen.

```python
words = [""]
for length in range(1, 14):
    words = [w for prefix in words for w in (prefix+"0", prefix+"1")
             if all(len(w) <= 2*d or not (w[-1] == w[-1-d] == w[-1-2*d] == color)
                    for d, color in enumerate("0011", 1))]
    if length >= 12:
        print(length, len(words))
```

The word 001001100100 shows sharpness. Removing any one requirement permits a periodic infinite coloring avoiding the remaining three. Check the triples starting at each residue modulo the indicated period, wrapping indices around the period boundary.

| Removed word | Repeating block |
| --- | --- |
| 000 | 110000 |
| 0?0?0 | 10100 |
| 1??1??1 | 010 |
| 1???1???1 | 1100 |

The test suite separately checks all 12,288 binary assignments at the two lengths and replays the trials. The result applies to every infinite binary coloring by restriction to thirteen positions. It concerns this specified family of progressions.

## Proof and resource model

A state records the nonempty proper pattern prefixes matching suffixes of the current word. The empty prefix is always available. Appending a letter advances every compatible prefix and starts new matches. Completing any forbidden word rejects the edge. This invariant follows by deleting the last letter of a matching suffix. A reachable cycle yields an infinite path. Its periodic tail alone remains safe because every forbidden occurrence in the tail would also occur on the path. Conversely an infinite path in a finite graph must repeat a state.

Search uses packed bits and depth-first traversal. Replay checks periodic blocks directly. For an impossibility result it rebuilds prefix sets independently and checks the last nonempty and first empty levels. The request supports 2–8 colors, 128 words, 128 positions per word, 2,048 total positions and 8,192 search states. Exhaustion leaves the question open. The budget meters construction separately from bounded replay. Deletion trials record both costs. The forcing_trial and necessity_trials fields index the evidence in trials. Minimality is claimed only when each surviving word has a verified removal witness.

APEX ASSIST uses supplied cost estimates first. For missing estimates on the new routes it uses alphabet size and window length, finite assignment counts or first-order branching and depth. These estimates rank candidate paths. Only verified positive results enter the derivation. This is a heuristic for typed problems, with no guarantee of optimal time or memory.
