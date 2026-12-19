# Second Look · Will the next pass still be there?

Use recent history to estimate the chance of **observing a gap in direct passing options**. Use current geometry when you have ten clips per game to review. Keep the training mean as the scoring benchmark. The seven Liga ACB development games support different conclusions for these three tasks.

## A forecast at 0.20 seconds

Start with the first confirmed passing window. Five 40 ms intervals later, 609 plays still had at least one option. The model sees only frames up to this landmark. Over the next ten samples, 74 plays lost all confirmed options at least once. An additional 81 stopped without an observed loss. The forecast target counts those stops as zero because it concerns what was observed before the clip ended. Future access after observation stops remains unknown.

| Information at the landmark | Brier error ↓ | Interruptions in 70 reviews ↑ | Resolved cases only, Brier ↓ |
|---|---:|---:|---:|
| Training mean | 0.10761 | 4 | 0.12438 |
| Confirmed count | 0.10322 | 12 | 0.11821 |
| Count + current geometry | 0.07924 | 39 | 0.08769 |
| Geometry + recent failure run | 0.07135 | 37 | 0.07971 |
| History without the failure run | 0.07120 | 38 | 0.07774 |
| Full history | 0.06709 | 37 | 0.07416 |

The full history reduced error relative to current geometry in all seven games, a 15.3% average relative reduction using equal-game scores. The absolute difference was −0.01215 with a descriptive paired game bootstrap interval of −0.01714 to −0.00757. Ranking ten clips per game gave geometry a two-hit edge. That small difference is uncertain. Ties use source order, so the mean has no substantive ranking.

A window stays active until three failures. A predictor that counts consecutive failures has an advantage built into this definition. Compared with geometry plus this count, the full model reduced error by 0.00426 in the aggregate and improved five of seven games. Removing the failure run still gave 0.07120. Dropping the 81 unresolved plays left 528 cases and preserved the direction in all seven games against geometry. Removing early stops conditions on later observation.

For each receiver, take the minimum of separation above six feet, spare time divided by 0.20 s and lane score surplus above 0.50 divided by 0.10. Clip this margin to ±3. Geometry uses the two largest margins and confirmed count. History adds change in the best margin, mean confirmed count, any earlier gap during the five intervals and consecutive failed samples for the strongest active receiver. Each model uses linear ridge with penalty 10, training-only standardization, an unpenalized intercept and predictions clipped to [0,1]. Each game was evaluated with a model fit on the other six.

## Points and four secondary outcomes

The original scoring question was tested first. The result motivated the later short-horizon forecast. That exploratory forecast is a separate endpoint. It provides no evidence of scoring gains.

| Outcome | Training mean | Previous history model | New history model |
|---|---:|---:|---:|
| Chance points | 1.40022 | 1.43044 | 1.40022 |
| Any shot | 0.17843 | 0.18538 | 0.17843 |
| Free throws | 0.09407 | 0.09759 | 0.09407 |
| Turnover | 0.10369 | 0.10550 | 0.10378 |
| Recorded shot quality | 235.05202 | 242.41081 | 236.13031 |

Lower is better. Compare within rows. There were 551 complete plays, including 418 with first-shot quality. Use squared error for points and quality and Brier error for binary outcomes. The new model beat the earlier history model on aggregate for every outcome. It matched the mean on three and lost on two. **The points model selected zero weight on ridge in every game.** Shrinking predictions removed excess error without establishing new scoring information.

At 0.60 s, add handler depth, absolute lateral position, recent displacement and distances to the nearest two defenders to OR1 context and current geometry. Compare nested versions with and without the four OR1 history features. Inside each outer training set, hold out each of six games to choose penalty 10, 100 or 1,000 and ridge weight 0 to 1 in steps of 0.25. Remaining weight goes to the training mean. Choose the smallest weight within one paired standard error of the best inner score, preferring the larger penalty. No outer test outcomes enter selection.

## Selective measurement

After the play, rerun the original interruption measurement at a fixed opening on each of 50 fixed offsets and 50 correlated drifts. Keep the original class if at least 45 draws in each family agree. Otherwise flag it for review. Separate OR1 simulations evaluate repeatability. They use different random draws on the same clips. All comparisons remain conditional on the assumed error models.

| Original class | Original test | Retained | Review | Drift flips, original → retained | Offset flips, original → retained |
|---|---:|---:|---:|---:|---:|
| Continuous | 361 | 199 | 160 | 20.19% → 1.95% | 9.56% → 0.64% |
| Interrupted | 66 | 26 | 40 | 15.94% → 3.62% | 20.18% → 3.92% |

Of 433 early complete plays, six lacked original support and two more lacked usable error estimates through the landmark endpoint. All eight were originally continuous. Of 425 jointly supported plays, 225 kept a label and 200 require review. The 26/66 retention rate missed the 50% target for interruptions. Selection makes the retained sample unsuitable for estimating prevalence. Among withheld continuous cases, 43.1% of drift replays flipped. Even among retained interruptions, absolute duration error under drift averaged 126 ms. Review the timing on film.

Use the simulated fraction when a hard label is too fragile. For predicting the label on another simulated drift draw, Brier error fell from 0.20290 to 0.09949 on 359 continuous clips and from 0.15939 to 0.11393 on 66 interrupted clips. This quantifies sensitivity to the specified perturbations. The fractions are neither true interruption probabilities nor measured tracking accuracy.

## Use on a clip

Install the private toolkit and run from its root. Relay uses invented positions. The error radii here are illustrative.

```python
import json
from pathlib import Path
import numpy as np
import second_look

clip = json.loads(Path("docs/study_b/pass-demo.json").read_text())[0]
play = second_look.analyze(clip)
print(play.next_interruption())
radii = np.full((len(clip["frames"]), 10), 0.5)
print(play.interruption_stability(radii))
```

The application uses separate all-seven-game fits for new clips. The history score estimates observed interruption risk. The geometry score orders a film queue. Neither is calibrated for a new league. No score is issued without confirmation, on an early stop or when the landmark is already empty. The API respects the first pass as an exclusive boundary.

For the retrospective screen supply one row of radial 90th-percentile error estimates in feet per frame, columns HSABChsabc. Use missing values for unknown measurements. The median usable radius through the endpoint for each player is converted to an isotropic Gaussian scale. Each player's offset is constant over time or follows an autoregressive process with correlation 0.98 per sample. Missing support for any player yields an unsupported result. The development benchmark uses early openings only. Other timings lack a benchmark.

## Reproduction and limits

Open docs/selective.html offline. Run python scripts/selective_study.py and node scripts/check_selective.cjs to verify aggregate integrity and display parity. For the authorized seven-game rebuild, pass --data and the local corpus root to scripts/selective_study.py and scripts/interruption_fit.py. The latter rechecks both sets of seven fold scores before comparing the separate application fits. No provider tracking files are distributed.

See docs/experiment_contracts/OR2.md for the order of decisions. All analyses reuse previously studied games. Overlapping training folds, exploratory endpoint selection and only seven games constrain interpretation. The bootstrap resamples paired game differences 10,000 times and is descriptive. Predicting a rules-based interruption does not establish whether a pass was feasible in a real game, whether help was correct or whether the offence would score.
