# Advantage Chains · Where does the next opening appear?

[Replay](../chains.html) · [Protocol](../experiment_contracts/AC1.md) · [Game aggregates](../../artifacts/validation/ac1.json) · [Receipt](../../artifacts/manifests/ac1.json)

Corrected during PT1 for brief interruptions and target eligibility. The earlier release counted five duplicate windows.

Two questions require different denominators. For film review we can count
any sequence we see. To compare how often a new option follows an ending, we
need enough follow-up to also observe a failure.

## Population and time

In the seven previously examined SkillCorner ACB games, take the first of
each chance's ball screens. Removing 276 later screens from 1,036 leaves 760.
Require at least eight consecutive frames from screen onset. The first
limiting condition excluded 43 for tracking or geometry, 13 for control,
10 for a pass and two for a boundary. Of 692 included plays, 384 stopped
at a pass, 301 at an event, chance or horizon boundary, five at tracking
loss and two at control loss.

At each frame require exactly one touch by the original handler, no pass
in flight and all ten canonical players in one half court. Use provider
frame indices and require wall time within 2 ms of the expected 40 ms grid
relative to the screen. Stop before the first pass, repeat screen, shot,
turnover, non-shooting foul or unsupported sample, after the chance ends,
or after frame 75. No interpolation across breaks. Provider positions can
be estimates. A new handler starts a different decision problem, so this
study ends before a catch. These are pre-pass sequences, not entire possessions.

## Four teammates, five defenders

At frame t from 5 onward evaluate S (screener) and A, B, C (the remaining
teammates, ordered by canonical ID). For each teammate take the nearest gap
to any of five defenders. Measure each defender's radial closing speed
as the gap five frames ago minus today's gap, divided by 0.20 seconds.
For an open player divide the excess over six feet by each positive closing
speed. Ignore receding players and cap the earliest pressure time at two seconds.

**Window margin = pressure time − current pass distance / 53 − 0.80 seconds.**

The speed and setup allowance come from 1,457 completed passes and 325
catch-and-shoot releases in five games. [Observed timing errors](AW2.md)
show why a small margin is uncertain. Require a gap above six feet, positive
margin, and more than two feet from every defender to the finite straight
segment between handler and receiver. This proxy omits height, lead passes,
interceptions, other attackers, acceleration and shot clock. It does not
establish that a shot is desirable or that an actual pass would succeed.

Three consecutive true or false observations confirm a state on the third
sample, without backdating. A state persists through two contrary samples.
An initial opening may start a chain, but only openings following a confirmed
closed state can extend it. Earliest initial confirmation is frame 7 and
earliest fresh onset is frame 10. Every link connects a confirmed end to a
different receiver's fresh start 1–10 frames later. Greedily take the latest
unclaimed qualifying end, breaking ties S, A, B, C. Concurrent openings
and same-player reopenings do not make a link. A player can return later
in a path. Each window belongs to one path, so no branching or double counting.

## What the detector found

663 of 692 plays contained a window. Of 1,685 windows, 971 had a confirmed
prior closed state. The others may already have existed. The mean observed
active time was 0.76 s, counting samples up to but excluding the end, or
through the final sample if unresolved. This is a truncated duration.

| End state | Windows |
|---|---:|
| Expired before a pass | 883 |
| Immediately followed by a completed pass to that option | 152 |
| Immediately followed by a completed pass to another teammate | 294 |
| No identifiable completed pass at the cutoff | 356 |

Several active receivers can share a single pass event. A window classified
as expired can still receive a pass later. Never interpret these counts as
the number of mistakes. 1,389 windows stood alone. The remaining 296 made
125 pairs, 14 triples and one chain of four across 129 plays. Mean visible
chain span including gaps was 1.45 s. Fourteen chains ended with a completed
pass to their final active receiver. The rest include truncated observations.

## Timing test

For each confirmed end with ten subsequent supported samples, count once
if any other receiver newly opens in the next ten. The same onset can
answer several timing questions. This differs from the disjoint film paths.
Incomplete follow-up removes 253 of 883 ends, even if a link was already
visible. The timing result conditions on continued handler control.

| Game | Chain plays | Observed / supported ends | Shifted mean count |
|---|---:|---:|---:|
| 114086 | 17 | 19 / 88 | 22.9 |
| 114099 | 18 | 20 / 83 | 18.6 |
| 114169 | 18 | 20 / 92 | 22.1 |
| 179612 | 19 | 19 / 83 | 19.3 |
| 191313 | 24 | 25 / 115 | 28.2 |
| 188630 | 29 | 31 / 111 | 31.5 |
| 114243 | 4 | 2 / 58 | 11.2 |

Shift all fresh starts within each play by one uniformly sampled offset
on a circle from frame 10 to the last supported frame. Keep ends fixed.
Use 2,000 replicates with game ID seeds. This preserves counts, receiver
labels and circular spacing, but can put starts in impossible states or
move them across the screen's natural tempo. It is a timing reference,
not a physical simulation or a test of causal rotations.

Observed 136/630 (21.6%) versus 154.0 expected (24.4%). The middle 95% of
shifted counts was 135–174. Removing one game at a time left differences
of −3.53 to −1.53 percentage points. We found no excess clustering by this
definition. The data also give little basis to assert suppression.

As a second reference, for each eligible end take other plays in the same
game with support through the same elapsed frame plus ten, the same number
of other confirmed active options, and no end for the index role at that
frame. Exclude that role when looking for an onset. Average donor hits per
anchor, allowing reuse. Among 626 matched ends there were 136 hits (21.7%)
versus 147.8 expected (23.6%). A/B/C are local identifiers. Matching does
not equate players, actions, geometry or schemes.

## Robustness

| Change | Chain plays | Subsequent openings / supported | Shifted mean |
|---|---:|---:|---:|
| Primary | 129 | 136 / 630 | 154.0 |
| 0.20 s delay | 94 | 103 / 756 | 97.3 |
| 0.60 s delay | 170 | 165 / 525 | 175.8 |
| 5 ft radius | 140 | 148 / 672 | 170.5 |
| 7 ft radius | 133 | 135 / 590 | 135.0 |
| Ignore pass line | 72 | 69 / 399 | 72.3 |
| Gap alone | 32 | 30 / 227 | 31.2 |
| Trim first 3 ft of pass line, post hoc | 149 | 169 / 652 | 167.8 |

Signs change with the rule. A smaller radius also changes projected time
to pressure. Changing delay changes the follow-up requirement.

## What closed the window?

On the confirmation frame assign failure in order of gap, lane, time. Four
windows were already within six feet, 615 still had space but failed the lane
check, and 264 had space and a clear segment but too little projected time.
A window can fail several checks. Forecasts anticipate pressure, so waiting
for the actual gap to cross six feet would label a different event.

In a post-hoc check 520 of the 615 crowded lanes remained crowded after
dropping the first three feet of the segment. For a shorter pass this leaves
only the receiver endpoint. Over the 0.20 s before confirmation, mean lane
clearance in these 615 cases fell 0.85 ft. Moving the two offensive endpoints
accounted geometrically for 0.55 ft and defender movement for 0.30 ft.
Calculate each contribution by moving that group first and last, averaging
its two changes with the other positions fixed. This arithmetic assigns
no tactical responsibility. Across all expirations, mean receiver and defence
contributions to nearest gap were −0.01 and +0.04 ft. Nearest defender identity
changed in 21 cases between those two frames.

## Scoring and common follow-up

| Group | Points / chances | Mean provider quality / rated shots |
|---|---:|---:|
| Any chain | 137 / 129 | 44.31 / 71 |
| Other | 463 / 563 | 41.12 / 301 |
| Chain by 2 s, still observed | 64 / 61 | 46.85 / 34 |
| Other at 2 s, still observed | 209 / 259 | 41.29 / 142 |

Use provider points for all chances. Include quality only when the next classified
event after the screen is a rated shot. The quality value is a provider
score. The points difference was +0.24 per chance, with a descriptive 95%
paired whole-game percentile bootstrap interval [+0.035, +0.467]. Requiring
support through frame 50 and classifying only links confirmed by then gave
+0.24 [+0.002, +0.478]. Enumerate all seven-game resamples with replacement,
weighting repeated game combinations by multiplicity and pooling points and
chances within each arm. This secondary analysis is exploratory. The groups
differ in play length, possible tactics and personnel. Neither estimate
measures the benefit of deliberately creating a chain. All games were
previously examined. Independent human and external validation remain open.

## Use your own clips

Follow [the JSON example](../study_b/chain-demo.json). Each clip has a unique
id and consecutive 25 Hz frames starting at the screen. Use left half-court
feet from midcourt, x between −46 and 0 and absolute y at most 24.7. Map H,
S, A, B, C and five lowercase defenders to [x,y]. Lowercase names identify
players only. No assignment is assumed. Supply at least eight pre-pass frames,
truncate at the first unsupported frame or event, and verify handler control.
Optional pass_frames are zero-based and excluded from the first pass onward.
Only the first 76 frames are used. The offline page contains positions.

```sh
python -m pip install .
python -m second_look.screens.chains docs/study_b/chain-demo.json review.html --illustrative
python scripts/chain_study.py
```

Choose a new output filename each time. Remove the illustrative flag for
your own film. The audit verifies digests, reconciles ledgers and summarizes
the saved game tables. For raw reproduction add `--data DATA` with the
[AW1 folder layout](AW1.md#reproduction). No provider data is bundled.
