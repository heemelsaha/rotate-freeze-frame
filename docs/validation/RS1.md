# Can we trust a closing window?

[Explore results](../reliability.html) · [Protocol](../experiment_contracts/RS1.md) · [Study output](../../artifacts/validation/rs1.json) · [Manifest](../../artifacts/manifests/rs1.json)

## Two different questions

Before the pass, which openings warrant closer attention? After the play, would an apparent loss still appear if tracked positions shifted slightly? The forecast uses only information through first confirmation. The repeatability calculation uses the subsequent play. Never feed it into a decision-time prediction.

These are exploratory results from seven previously studied SkillCorner Liga ACB games. The RS1 comparison plan was written before the RS1 results, after studying LO1. Leave-one-game-out evaluation separates games during fitting. The design has seen all seven games. No independent replication, causal effect or validated player assessment is claimed.

## Forecast at the first opening

Use [LO1](LO1.md) to select the first opening and stop at its confirmation. Among the 664 plays, 101 lost the last outlet within 0.60 seconds, 51 had another option at first expiry, 415 retained the original option and 97 stopped observation first. Keep the four categories distinct.

The earlier model uses separation, flight, pressure, spare time, lane score and number of confirmed backups. The expanded forecast adds three quantities.

1. How close is the strongest backup to qualifying? For each other receiver take the smallest of the gap above six feet, spare time divided by 0.20 seconds and lane score surplus over 0.50 divided by 0.10. Use the weakest value across the three confirmation frames. Take the strongest of those receivers and clip to ±3. Zero means a threshold is binding. The score is continuous even when a binary confirmation changes.
2. Change in the chosen receiver's spare time since two frames earlier.
3. Change in the chosen receiver's lane score over the same 80 milliseconds.

Use the BR1 multinomial ridge procedure with penalty 10. Fit standardization and coefficients on the other six games in every fold. A separate fit on all seven is supplied only for application to future data. It never generated the held-out results.

| Model | Four-class log loss | Brier | 5 clips/game | 10 clips/game | 20 clips/game |
|---|---:|---:|---:|---:|---:|
| Geometry and count | 0.96949 | 0.52245 | 18/35 | 33/70 | 48/140 |
| Expanded | 0.93359 | 0.49752 | 25/35 | 40/70 | 58/140 |

The expanded forecast won on log loss in all seven folds and met the planned advancement rule. At ten clips per game it found 40/101 original losses. The queue precision was 40/70. Folds overlap and the labels use the same geometry as the predictors. High ranking accuracy for this definition does not imply correct tactical judgement.

## Retrospective robustness

Keep the 513 LO1 openings confirmed by frame 10, so frame 25 covers the primary horizon unless play stops earlier. Six lacked usable errors for at least one player. The audit includes all 507 supported clips, with 69 original flags and 438 negatives. Later openings and missing-error cases remain outside this audit. They stay in the forecast.

Use player-specific median valid errors through the available first 26 frames. As in PT1, interpret each as a radial 90th percentile and divide by sqrt(−2 ln 0.1) to obtain the coordinate standard deviation. This is an assumed scale. Players are perturbed independently. Constant offsets leave individual velocities unchanged. The drift model uses a stationary AR(1) process with lag-one correlation 0.98. Both omit shared camera bias and identity errors.

Each draw recomputes all player paths, feasible lanes, first receiver, original confirmation and closure. If the opening vanishes or starts after frame 10, it adds zero to support and counts separately as unavailable. For 69 original losses, constant offsets reproduced a loss in 56.5% of draws, including 54.2% with the same receiver. In 19.0% the early opening disappeared. With drift these figures were 52.0%, 49.3% and 25.6%. New flags among negatives occurred in 2.9% and 6.7% respectively.

Average 64 offset and 64 drift indicators. Score that fraction against a separate 100 repeats per family with different random seeds. For a predicted fraction q and a repeat rate p the mean squared error is p(1−q)² + (1−p)q². Do not square the difference of the two means. Compare the raw indicator, the other-game original loss rate and their equal blend. Average games equally.

| Error against simulated repeat labels | Offset | Drift |
|---|---:|---:|
| Hard measurement | 0.08405 | 0.12270 |
| Other-game rate | 0.09433 | 0.11309 |
| Halfway blend | 0.05928 | 0.08798 |
| Repeat support | 0.04830 | 0.07500 |

The new score beat the binary flag in every game under both error models. These results measure agreement with the specified noise distributions. The evaluator uses the same distributions as the estimator, so it cannot validate those distributions. More draws reduce Monte Carlo error only.

At ten selections per game, support found an expected 38.05 repeated losses with offsets and 36.95 with drift versus 32.53 and 30.54 for binary selection averaging over ties. Gains were positive in each game under both assumptions. A second scoring seed kept 64/70 selections. This is seed repeatability on the same measured trajectory, not two real tracking systems. Unrestricted support selected 54 original positives versus 58 in the hard queue. The flag-preserving follow-up addresses this tradeoff.

## What happened in the same chance?

Of the 152 closures, 16 lack complete follow-up. Examine subsequent provider events in the same chance after screen start among the other 136. Counts can overlap. Shot quality uses the first shot only, excluding missing quality. Turns ending before the horizon can be selected out.

| Event | No immediate option | Another option |
|---|---:|---:|
| Plays | 92 | 44 |
| Shot recorded | 69 | 35 |
| No shot | 23 | 9 |
| First shot was a three | 28 | 21 |
| Turnover | 15 | 3 |
| Free throws | 8 | 5 |
| Mean quality / 100 | 38.73 on 68 | 39.86 on 35 |
| Points per chance | 0.72 | 0.98 |

This supplies possible explanations to inspect, not a decomposition of the score gap. For a stricter predictive check, refit points models on all 664 plays across the same seven folds. The context model uses team, opponent, period, chance start type, game and shot clocks at the screen and score margin. Categories, missing-value handling and scaling use training data only. Retrospective coverage is excluded. The training average won on mean squared error (1.3756), followed by context (1.3860), context plus the original six inputs (1.3979) and context plus the expanded set (1.4006). Keep scoring out of the decision recommendation.

## Use with local clips

From the extracted ROTATE folder in a fresh environment run the following commands.

```sh
uv sync
uv run second-look-review docs/study_b/pass-demo.json --forecast expanded
uv run second-look-review docs/study_b/pass-demo.json --forecast count
uv run second-look-review docs/study_b/pass-demo.json --radii 1 1 1 1 1 1 1 1 1 1
uv run python scripts/reliability_study.py
uv run python scripts/reliability_queue.py
node scripts/check_reliability.cjs
```

The four clips and one-foot radii are illustrative. The CLI applies one radius vector to the clips supplied together. Run clips separately when radii differ. Supply credible error radii in feet in HSABChsabc order. H handles the ball, S screens, A to C are the other attackers and lowercase roles are defenders. Role assignments must remain stable. A loss frame of null means no observed qualifying loss. Check the original outlet command for active versus truncated endings. Unavailable clips receive an explicit status.

For your own long-format CSV use the header `frame,period,role,player,x,y`, one row per player per 25 Hz frame, from screen start. Coordinates are centred on midcourt. Trim at the eligible clip boundary, ending before any new screen, loss of control, shot or other action stop. For an included pass frame, supply the absolute index. The importer checks continuity, unique identities, period and court bounds, rotates right-going attacks, and converts metres to feet. It cannot infer tracking quality, sample frequency or event eligibility. Review those before importing. Keep the output private.

```sh
uv run second-look-import play.csv --period 2 --id example --unit m --attack right --pass-frame 120 > play.json
uv run second-look-review play.json --forecast expanded
```

Run either study script with `--data DATA` to rebuild its evidence from the seven authorized pinned games. Other commands require no provider files. Full-development coefficients live in the installed package and are checked against the saved report. For genuine external evaluation keep the coefficients frozen, exclude games used in development and report every game and missing case using the same target. No new files were acquired for this study.

## Frozen replication runner

Only use newly authorized, independent, non-final data. Confirm provenance and lock inclusion decisions before running. A separate operator should prepare seven game files and a manifest mapping canonical numeric game IDs to SHA-256 file digests. Each file GAME.json contains a list of objects with a string game field and a clip field using the same schema as pass-demo.json. Preserve all eligible first screens in source order, including incomplete sequences. Enforce the LO1 stop rules before import. Unsupported or missing games must remain documented.

Run `uv run python scripts/replicate_rs1.py FOLDER MANIFEST` from the extracted toolkit. It checks the known-game exclusion list before reading clips and rejects digest mismatches, duplicated plays and invalid geometry. Numeric IDs alone cannot establish novelty or consent. Each model sees only the prefix through first confirmation. It does not refit. The runner records flow and stops short of a comparison if any game has fewer than ten confirmations. The declared comparison requires lower average log loss and Brier score, at least five log wins and no lower ten-clip yield. A generated seven-file fixture checks this software path. No external basketball results were obtained.

## Follow-up · preserve measured positives

The [follow-up plan](../experiment_contracts/RS1-followup.md) addresses the loss of original positives in unrestricted ranking. Rank observed losses first and use support within each group. Keep the original order for any remaining ties. This retains the original number of flags at every budget by construction. [Game totals](../../artifacts/validation/rs1-queue.json) use the same independent repeat draws as RS1. This is a post hoc choice.

| Picks per game | Original flags | Offset repeats | Drift repeats | Same picks across seeds |
|---|---:|---:|---:|---:|
| 5 | 35 | 23.39 | 21.21 | 32 |
| 10 | 58 | 37.81 | 36.67 | 67 |
| 20 | 69 | 48.98 | 54.28 | 132 |

For one game, save the retrospective output from second-look-review as review.json. Use separate credible radii for each clip where needed, concatenate the records into one JSON list and run `uv run python scripts/reliability_queue.py --rank review.json`. The response includes a ranked queue and unsupported records separately. Do not mix forecasts and retrospective results. The library cannot establish that the supplied radii are accurate.
