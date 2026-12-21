# Synthesis of observable representations

**What is invented.** Given exact rational matrices for one or several
state transformations, explicit observations and an initial state, FORGE
constructs new rational coordinates. It does not assume the coordinates
are classes of a partition. They may be signed or overlapping linear
combinations picked from a space generated during this investigation.

A system with named actions is specified by `operators` (a finite map of
action names to matrices), `initial` (a column vector written as a flat
array) and `observables` (one row per output). A single transformation can
instead be specified by `matrix`. Equivalent actions must have the same
name on the two systems being compared; automatic interpretation of names
as real-world concepts is outside scope.

**Construction.** Begin with the rows of the observation matrix H.
Whenever a row is linearly independent of the retained rows, retain it
and apply every supplied transition on its right. Exact elimination
removes duplicate directions. At most n independent rows are kept for
an n-dimensional input. The resulting matrix P is a new representation;
coordinates of advanced rows give a separate executable update U_a for
every action. Whole proof traces are unnecessary.

**Certificate.** A separate checker does not call discovery. It checks
that the rows of P are independent and that each is an original output
or a supplied action applied to an earlier row. It checks every original
column in each identity P A_a = U_a P, as well as H = C P and y₀ = P x₀.
By induction over arbitrary action words, the new system's decoded
observations equal the original ones. In any sufficient linear quotient
valid for *all initial states*, the observer's rows and their successive
right translates must belong to that quotient's row space. This proves
minimality in this class. It does not imply minimal nonlinear state size,
minimal dimension for one specially chosen trajectory, or improved host
reasoning scores.

**Real transfer between two presented dynamics.** Form their block direct
sum and subtract the corresponding outputs. Compute a common observable
quotient. A zero projected initial point proves equality of every
observation on every action word. Otherwise the generating path of a
nonzero coordinate gives a concrete separating word (read in chronological
order, reversing the backward row-construction order). No finite testing
threshold is used to conclude universality. Bad interfaces or exhausted
search budgets result in OPEN, not inequivalence.

**Controls.** A four-state domino-strip boundary model and a three-state
binary-language automaton recognizing concatenations of 0 and 11 give
the same counts at every length, with two sufficient difference coordinates.
Changing one transition creates a discrepancy already at length 2.
A deterministic automaton recognizing the suffix `ab` and a linear reset
register with two noncommuting updates similarly agree on all input words.
These are demonstrations of a verified reusable technique, not new
combinatorial theorems or a general-purpose semantic parser. The examples
are generated from the stated combinatorial rules by a developer, not
automatically interpreted from those prose descriptions.

The [complete all-words packet](../examples/forge51_transfer_all_words.json)
uses state order (no suffix, suffix a, suffix ab) on the left and
register order (constant one, previous letter was a, last two were ab)
on the right. The left matrices distribute one DFA token while the
right matrices implement linear register updates, so they are not merely
renamed states. Submit it to the primary command:

```sh
python -B -m frontier.harness 'FRONTIER RESEARCH' - < examples/forge51_transfer_all_words.json
```

Run `python -B -m unittest discover -s tests -p test_transport52.py`.
Exact arithmetic is bounded to 32 state dimensions (combined for
comparisons), 16 observations/actions, and 2,048-bit intermediate
rationals. Search work counts scored coordinate operations; it excludes
input parsing, certificate replay, and host tokens. The certificate is
separately checkable even when discovery is not run.
