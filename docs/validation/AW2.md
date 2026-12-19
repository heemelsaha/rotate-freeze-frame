# The Advantage Window · Which ten clips should a coach watch?

For a coach looking for closeouts, a short clock was more useful than a small gap.
Across seven games the Advantage Window found **50 confirmed closures in 70 clips**.
Distance found 30. Pressure time alone found 52. For this task, start with
pressure time. Use the window to explain how much time a hypothetical pass and
release would consume.

[Protocol](../experiment_contracts/AW2.md) · [Study population](AW1.md) · [Game tables](../../artifacts/validation/aw2.json) · [Source](../../scripts/window_benchmark.py)

## Why a second test?

AW1 checks which openings last through a hypothetical release. A longer pass
both reduces the score and gives defenders more time to reach the receiver in
that test. AW2 holds follow-up at one second for everyone, removing that shared
clock. It also changes the unit of evaluation. A coach watches one play even
when three teammates get open. High accuracy from predicting that every gap
lasts cannot tell a coach what to watch first.

This exploratory comparison was designed after AW1. All seven games were
previously studied, including the designated validation game. The protocol
specified the primary endpoint before computing these queues. The two additional
outcome definitions below followed the first analysis. No thresholds were fit
to the new results.

## Make the list before watching the ending

1. Keep AW1's first ball screen per chance and pause one second later. Of
   1,036 screens, 599 qualified with the original handler in control and
   sufficient ten-player history. All 599 had an open option. The three
   off-screen teammates contributed 1,506 openings beyond six feet.
2. Use six consecutive positions at 25 Hz ending at the pause. For each of
   five defenders, divide the reduction in distance to the receiver by 0.20 s.
   For positive closing speed divide the excess over six feet by that speed.
   Take the earliest projected entry, capped at two seconds. Nonclosing
   defenders have no projected entry. Subtract current direct pass distance
   divided by 53 ft/s and a 0.80 s release allowance to get the window.
3. Nominate the open receiver with the smallest window on each play. Sort
   plays within each game from smallest to largest. Break receiver ties in
   A/B/C order and play ties in input order. Select ten distinct plays.
   This is retrospective film selection using only information available at
   each pause. It requires a full game's candidate list.
4. Compare with the same procedure using the smallest current gap to any
   defender. This selects the narrowest still-open gap. AW1's separate
   receiver-choice test asks about the widest gap.
5. On the recorded paths, credit a play once if **any initially open option**
   reaches six feet or less within samples 1–25. Stop at the AW1 event,
   chance or tracking boundary. An observed crossing resolves a play. Otherwise
   missing follow-up is unknown. Never replace an unknown clip. The yield is
   confirmed closures divided by all slots, so missing film costs time.

Across the pool, 127 plays had a confirmed closure, 421 lasted and 51 were
unknown. A random ten per game would yield 2.12 confirmed closures on average,
computed from each game's observed fraction. Plays with several openings
have more chances to register a closure. Crediting only the nominated receiver
still gives 48/70 for the window and 27/70 for distance.

## Did one game drive the result?

| Game | Role | Window | Distance | Pressure alone |
|---|---|---:|---:|---:|
| 114086 | Calibration | 6 | 4 | 6 |
| 114099 | Calibration | 6 | 3 | 6 |
| 114169 | Calibration | 9 | 7 | 8 |
| 179612 | Calibration | 9 | 4 | 9 |
| 191313 | Calibration | 5 | 5 | 8 |
| 188630 | Previously studied validation | 8 | 3 | 8 |
| 114243 | Development pilot | 7 | 4 | 7 |
| **Total** | **70 slots per method** | **50** | **30** | **52** |

The window gained **2.86 confirmed closures per ten clips** over distance,
winning six games and tying one. Removing any single game left a gain of
2.50–3.33. The paired 95% percentile bootstrap interval was 1.57–4.00.
We enumerated all 7⁷ ordered samples of seven games with replacement by
convolving the paired game differences. Each game carries equal weight.
Seven games give limited information about other teams or competitions.
The interval describes variation under resampling these games.

The methods shared 24 selections. Each queue had four unknowns, including one
shared clip. The shared outcome cancels. Even if every unresolved clip unique
to distance closed and every unresolved clip unique to the window lasted,
the window would gain 17. The reverse assignment gives 23. These bounds cover
missing endings within the selected clips only.

## Which ingredient matters?

| Ranking score | 5 per game (35) | 10 per game (70) | 20 per game (140) | One-second AUC | Release AUC |
|---|---:|---:|---:|---:|---:|
| Starting gap | 14 | 30 | 59 | .825 | .736 |
| Advantage Window | 24 | 50 | 85 | .858 | .793 |
| Pressure time alone | 27 | 52 | 85 | .884 | .808 |
| Window with nearest defender only | 24 | 50 | 81 | .778 | .710 |
| Window with straight-line motion | 26 | 53 | 79 | .779 | .726 |

The first three columns count confirmed plays. The last two evaluate all
resolved **receiver options**. AUC is the fraction of closed–lasting pairs
where the closed option ranks earlier, allowing half credit for ties. Average
within-game AUCs equally. The fixed second resolved 140 closed and 1,224 lasting
options with 142 unknown. The release horizon resolved 195 closed and 1,058
lasting with 253 unknown. Compare methods within a column.

The nearest-only version uses radial speed for the closest current defender.
The straight-line version fits each component of defender-minus-receiver
velocity by least squares over six samples, then solves for the first entry
into a six-foot circle from the current position. Both keep the pass and
release costs. Straight-line motion led at ten slots but fell behind at twenty.
Pressure alone matched or exceeded the window at each budget. Subtracting the
same 0.80 s from everyone cannot change rank. These comparisons give little
reason to add pass distance for finding closeouts. They do not identify a
universally best method.

**Post-hoc checks.** Keeping the ten selections fixed, requiring three
consecutive samples inside or on the radius within one second gave 48 versus
28, with 49 for pressure alone. Using each option's AW1 release horizon gave
54 versus 33, with 54 for pressure alone. Unknowns rose to 5 versus 12 in
the latter comparison. A brief crossing and sustained pressure can differ.

## How accurate are the two clocks?

Compare predicted durations with actual events across the same games. Use
completed frontcourt passes of at least five feet with positive measured
duration, excluding inbounds, and positive catch-and-shoot release times.
The constant flight benchmark is the five-game median of 0.32 s. All errors
below are mean absolute errors in seconds, weighted by event within each split.

| Split | Passes | Distance / 53 | Constant | Shots | 0.80 s release |
|---|---:|---:|---:|---:|---:|
| Calibration | 1,457 | .095 | .156 | 325 | .195 |
| Validation | 296 | .125 | .181 | 44 | .232 |
| Pilot | 340 | .092 | .144 | 57 | .156 |

On game 188630 the distance estimate and release estimate each ran about
0.072 s short on average. Only 68% of releases were within 0.20 s of the
allowance. A small positive window deserves scrutiny. These errors use
measured pass distances and observed shots from separate samples. They cannot
measure how an unattempted pass would travel or how a defender would respond.

## Reproduce and use

After installing the package from the repository root, run the following.

```sh
python scripts/window_benchmark.py
python -m second_look.screens.priority docs/study_b/window-demo.json --method pressure --budget 2
python -m second_look.screens.advantage docs/study_b/window-demo.json review.html --illustrative
```

The first command verifies file digests, reconciles counts with AW1 and
recomputes summaries from aggregate tables. Add `--data DATA` with the
authorized local [AW1 input layout](AW1.md#reproduction) to recompute every
table. The package excludes provider tracking. The second command returns
clip IDs, receiver and score. Use one game per input, with unique IDs,
the original handler still in control and the [AW1 format](AW1.md).
Omit `--method pressure` for the window. Lower values come first.
The reviewer embeds supplied positions. Keep private clips local.

Open the selected clips in the reviewer. Pause at the decision, identify
the nominated attacker and play forward one second. Check for a defender
braking, changing direction or being screened. Race and Brake are invented
examples with identical histories and different endings.

The endpoint is geometric. A closeout can still leave a clean shot, and a
lasting gap can hide a blocked passing lane. Coach usefulness, scoring impact,
independent human agreement and performance in fresh games remain open.
A future replication should lock the current rules, compare pressure and
distance on new whole games, and have blinded reviewers assess the same clips
for actionable closeouts before seeing the rankings.
