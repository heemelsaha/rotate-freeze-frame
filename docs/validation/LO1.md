# The last outlet

[Interactive results](../outlet.html) · [Analysis plan](../experiment_contracts/LO1.md) · [Aggregates](../../artifacts/validation/lo1.json) · [Source hashes](../../artifacts/manifests/lo1.json)

Who is open on the exact frame that the first passing window expires? A snapshot taken later can hide an interruption. Use this measure to find a spot to rewind in film.

## How to follow one play

The invented Relay clip starts with A confirmed at frame 7. At frame 15 A closes and no teammate qualifies. By frame 22 B qualifies. A pause only at frame 22 misses the interruption. In the invented Late clip the second pause still shows no option. The two clips share the same initial call. Neither assigns blame.

Use the [moving lane definition](PT1.md) and [WT1](WT1.md) eligibility without changing cutoffs. Three eligible samples confirm an opening. Three consecutive failures confirm expiry. Match by role at the first confirmation. Break ties by spare time, lane score and role order S,A,B,C. Include simultaneous new confirmations. Count an expiry only if observed before the exclusive cutoff. A lost outlet means no confirmed option among four receivers on that frame. A drive or a slower catch can remain possible.

## What happened

The same 664 first openings from seven previously studied Liga ACB games contribute to every row. Each row sums to 664. Horizon runs from first confirmation.

| Seconds | No outlet at expiry | Alternative at expiry | First still active | Observation stopped first |
|---|---:|---:|---:|---:|
| 0.40 | 74 | 33 | 505 | 52 |
| 0.60 | 101 | 51 | 415 | 97 |
| 0.80 | 114 | 70 | 340 | 140 |

The 97 stops at 0.60 s comprise 79 pass starts and 18 other events. All 152 closures are observed. Nine losses and seven closures with an alternative lack complete follow-up. Of 92 remaining losses, 69 were still empty at the deadline and 23 had a window again. Of 44 with another receiver open at expiry, four were empty later and 40 had an option. This recovers WT1's 73 empty endings. Availability again includes the same player reopening.

When the initial window stood alone, 96/512 openings ended in a loss by 0.60 s, versus 5/152 with multiple options. This comparison partly reflects the definition. It does not estimate the benefit of moving a teammate. Among closures the loss counts were 42/61 for show, 35/56 for soft and 20/31 for switch. Other coverages account for four closures. Do not rank coverages using these selected counts.

## Outcome check

In the fully followed sample the loss group scored 66/92 points per chance versus 43/44 for immediate alternatives. The raw difference was −0.26. All seven within-game differences were negative. Mean first recorded shot quality among available scores was 38.73/100 on 68 shots versus 39.86 on 35. Counts are small and shots are selected. This is compatible with little difference in average shot quality.

After inspecting this contrast we added a partial ridge association. The intercept and loss flag are unpenalized. Adjust for offence, defence, game, period, chance start type, both retrospective coverage tags, clocks at screen, absolute score margin, seven geometry inputs and elapsed time to expiry. Standardize numeric controls and use PT1 missing-value rules. At penalty 10 the coefficient was −0.190. At 1 and 100 it was −0.213 and −0.202. Refitting after excluding each game gave −0.331 to −0.058. These are sensitivity ranges. Follow-up selection, shooter skill and play design could explain the gap. A pass made earlier has no observed outcome here.

## Can first-frame geometry forecast the event?

Use BR1 four-class ridge settings, fitting on six games at a time. LO1 predicts the four columns above. BR1 separated pass and other and combined the expiry types, so its losses cannot be compared directly. LO1 ranks by probability of losing the last outlet. The top ten per game use stable source order for ties. Each game weighs equally in the mean scores.

| Inputs | Log loss | Multiclass Brier | Losses in 70 picks |
|---|---:|---:|---:|
| Receiver gap | 1.0745 | 0.5663 | 10 |
| Gap, flight, pressure, spare time and lane score | 0.9938 | 0.5293 | 30 |
| Add number of confirmed alternatives | 0.9695 | 0.5224 | 33 |
| Also add their best spare time, zero if absent | 0.9626 | 0.5203 | 33 |

The expanded model beat first-receiver geometry on log loss in six games. Omitting one fold score at a time gave differences from −0.0376 to −0.0268. Folds overlap. Only three additional hits resulted and adding count to geometry already matched the full model. The WT1 pressure queue targets any expiry at a different pause. It is not a head-to-head comparator. For points, mean squared error was 1.3756 with the training average, 1.3792 with geometry and 1.3855 with expanded geometry. No demonstrated scoring forecast improvement.

## Reliability limits

Of 513 openings confirmed by frame 10, six lacked adequate position errors. Repeat PT1 constant player offsets 50 times per supported clip, holding the offset fixed through time and reselecting the first option through frame 10. Of 3,450 perturbations of 69 positives, 1,937 retained a loss and 671 no longer qualified early. Of 21,900 draws for 438 negatives, 651 became losses and 901 no longer qualified. Eligibility changes remain in denominators. These perturbations share clips and cannot be counted as independent plays. The offsets model one assumed error structure.

A separate post hoc sensitivity varies one assumption at a time. Of 101 losses, 46 retained the same first receiver, confirmation frame and loss state with both pass speeds (48 and 58 ft/s) and release times (0.7 and 0.9 s). Expiry time can change. In the three failed samples confirming expiry, 60 losses included a lane failure and 43 a time failure. Checks overlap. Review path and timing before interpreting a flag.

## Reproduce

From an extracted installation run the following commands.

```sh
uv sync
uv run python -m second_look.screens.outlet docs/study_b/pass-demo.json --frames 15
uv run python scripts/outlet_study.py
node scripts/check_outlet.cjs
```

The CLI accepts a JSON list of consecutive 25 Hz half-court clips in centre-origin feet using the sample's ten roles. Cut at the first pass or other end of eligibility. If pass_frames is supplied the first pass frame is excluded. Quality arrays are validated for shape but do not filter frames. Screen clips for tracking quality first. Frame indices start at zero. Missing observations are null and observed empty sets are empty lists. Each variant recomputes all windows. Run `uv run python scripts/outlet_study.py --data DATA` with authorized local inputs to compare every saved aggregate after rounding to eight decimal places. Other commands verify saved evidence or use invented examples. All results are exploratory.

## Follow-up film budget comparison

Added after seeing LO1. Rank the same 664 openings at their first confirmation for the same target (last outlet lost within 0.60 seconds). Pressure ranks the first receiver by shortest time to pressure. Count then pressure sorts by fewer confirmed backups first, then shorter pressure time. Both use source order to break remaining ties. The three ridge rankings use probabilities from the other six games. Random expectation sums each game's observed loss prevalence times its budget.

| Per game | Total picks | Random expected | Pressure | Count then pressure | Geometry | Geometry + count | Geometry + count + time |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5 | 35 | 5.3 | 13 | 13 | 16 | 18 | 17 |
| 10 | 70 | 10.6 | 23 | 23 | 30 | 33 | 33 |
| 20 | 140 | 21.1 | 30 | 34 | 44 | 48 | 48 |

At ten per game the geometry-plus-count model found ten more losses than pressure and three more than geometry. It retrieved 33 of the 101 losses. A count-first heuristic alone retrieved only 23. These are search results on known games. They establish neither decision quality nor points gained. The clip CLI reports measured events and rule variants, without trained probability weights. Use `uv run python scripts/outlet_budget.py` to check the [aggregate rankings](../../artifacts/validation/outlet-budget.json), or add `--data DATA` for a full rebuild.
