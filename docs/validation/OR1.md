# Second Look · Open again or open all along?

At 0.60 seconds after the first opening, **25 of 478 plays with a confirmed option had already lost every option and recovered**. Pause at the end and those plays look connected. For film review, rewind to the first blank sample and watch which teammate reopens the play. A blank means no direct pass met the rule. It says nothing definitive about a player's intent or best decision.

## How the counts fit together

We reused seven development games from SkillCorner Liga ACB. Of 1,036 sequences, 692 were eligible and 664 had a first confirmed option. Apply the existing direct-pass rule to all four teammates at 25 Hz. Start with the first confirmed window and include the endpoint. A change of receiver can preserve continuity. Timing uses the left sample of each 40 ms interval. A loss on the last sample counts as an interruption with zero elapsed time so far.

| From first opening | Complete | Continuous | Back after gap | Empty at end | Early stop | Continuity bounds over 664 |
|---|---:|---:|---:|---:|---:|---:|
| 0.40 s | 606 | 533 | 9 | 64 | 58 | 80.3–88.3% |
| 0.60 s | 551 | 453 | 25 | 73 | 113 | 68.2–83.7% |
| 0.80 s | 492 | 387 | 36 | 69 | 172 | 58.3–81.0% |

At the primary horizon 453/551 complete plays stayed connected. Ten early stops had already lost continuity. Assigning the remaining 103 unresolved cases to either extreme gives the bounds above. These bounds reflect missing follow-up only. Average empty time was 41 ms and multiple-option time was 196 ms across complete plays including zeros.

All seven games had at least two restored plays. Complete-case continuity ranged from 46/62 (74.2%) to 73/82 (89.0%).

Of 551 complete plays, 415 kept the original window. Among 44 with an immediate replacement, 38 stayed connected, two lost access and recovered, and four ended empty. Among 92 without an immediate replacement, 23 recovered and 69 ended empty. This explains why the full timeline finds two extra recoveries. Descriptive continuity was 196/235 for shows, 189/224 for soft coverage and 59/79 for switches. These retrospective groups do not establish tactical superiority.

## Restart at the loss

Use all 101 original last-outlet losses within the first 0.60 seconds. This clock counts the first confirmed return even if it later disappears. Its follow-up can extend past the previous endpoint.

| After loss | Same | Different | Together | Observed without return | Early stop |
|---|---:|---:|---:|---:|---:|
| 0.20 s | 0 | 15 | 0 | 79 | 7 |
| 0.40 s | 9 | 31 | 0 | 48 | 13 |
| 0.60 s | 14 | 34 | 1 | 35 | 17 |

Among the 49 observed returns by 0.60 seconds, median delay was 0.28 seconds. Possible return rates span 49/101 to 66/101. A different receiver alone accounted for 34 of 49 returns. On film, inspect the second side before concluding the offence stalled.

## What can change the measurement?

Hold positions fixed at the sample just before the three failures that confirmed expiry. Recompute the original receiver's eligibility with earlier history retained. One qualifying sample breaks the run. Holding the defence changed the call exclusively in 41 cases, the offence exclusively in 35, either independently in 20 and neither in five. In a separate check, holding one defender at a time changed 66 calls for at least one defender. Individual holds can differ from a joint hold because another moving defender may take away a different lane. These artificial trajectories isolate rule sensitivity and cannot establish responsibility.

With the opening time fixed, 427 of 433 early complete clips supported 50 simulated position offsets and 50 correlated drift draws each. Six continuous clips lacked support. Among 361 continuous clips the interruption label flipped in 9.6% of offset draws and 20.2% of drift draws. Among 66 interrupted clips it flipped in 20.2% and 15.9%. Mean absolute duration changes were 20 and 38 ms for continuous clips versus 115 and 129 ms for interrupted clips. The simulation assumes an error process. It neither measures actual tracking errors nor covers uncertainty in choosing the opening. Treat short gaps as review prompts.

## Does the history improve prediction?

We specified the comparison after earlier studies on the same games. Leave one game out at a time, fit transformations on the six training games and weight games equally. Compare the training mean, ridge regression with offence, opponent, period, possession start type, shot and game clocks and absolute score margin, then current geometry, then the path to that geometry. Current features include confirmed receiver count and maximum gap, lane score and spare time. History adds empty time, multiple-option time, longest gap and an interruption flag. Ridge penalty is 10. Clip binary predictions to the unit interval for Brier scores.

| Chance points, 551 complete plays | Mean squared error |
|---|---:|
| Training mean | 1.4002 |
| Context | 1.4140 |
| Context and current geometry | 1.4160 |
| Add opening history | 1.4304 |

History increased error by 0.01444 and lost in five games. A descriptive 10,000-draw paired game bootstrap gave a difference interval of +0.00426 to +0.02529. Training folds overlap. In 147 of 199 within-game shuffles, shuffled history did at least as well. The primary test failed. The training mean also won for turnovers, shots, free throws and recorded first-shot quality (418 plays for quality). No new games were used. These comparisons assess predictive information in this sample and cannot tell us whether a particular pass would have scored.

## Reproduce from the toolkit root

After `uv sync`, run the following on the invented Relay clip.

```python
import json
from pathlib import Path
import second_look

clip = json.loads(Path("docs/study_b/pass-demo.json").read_text())[0]
play = second_look.analyze(clip)
print(play.forecast())  # Only the prefix through first confirmation
print(play.passing_windows())
print(play.last_outlet())
print(play.offensive_resilience(frames=15))
print(play.movement_checks())
```

Only forecast uses the opening prefix alone. Passing windows require at least eight pre-release samples. Movement checks return None when the first expiry does not leave the offence empty. The illustrative Relay gap lasts 0.12 seconds.

```sh
uv run second-look-resilience docs/study_b/pass-demo.json --frames 15
uv run python scripts/resilience_study.py
node scripts/check_resilience.cjs
```

Open docs/resilience.html offline. The default study check verifies the saved evidence. For a full authorized development rebuild pass --data followed by the local corpus root to scripts/resilience_study.py. The archive excludes source tracking data. See docs/experiment_contracts/OR1.md for the decision rule and artifacts/validation/or1.json for fold results.
