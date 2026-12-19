# Second Look · How sensitive is the three-frame gap?

19 December 2026 · Exploratory development work on the original seven games. This follow-up preserves the original submission results and default models. [Download the aggregate results](../../artifacts/validation/wl1.json).

[Open the sensitivity explorer](../sensitivity.html) · [Reader study protocol](Efficiency.md)

## What I would use for film review

Start with current spacing and passing lanes to select ten plays per game. Add recent movement when estimating interruption risk. Check how long the gap lasts and replay uncertain cases before drawing a tactical conclusion. The most important new finding is that **the confirmation rule changes how often we find a hidden gap**.

## 1. Sensitivity and calibration

The reference replay reproduced 692 screens, 664 openings, 551 fully observed sequences, 453 continuously open plays, 25 restored plays and 73 empty endings. A hidden gap is a restored play divided by all plays open at the endpoint. The following rows change the number of agreeing frames required to switch the window on or off. Each row recomputes eligibility and the start time.

| Frames | Restored / open at pause | Hidden gaps | Geometry Brier | History Brier |
|---|---:|---:|---:|---:|
| 1 | 37 / 491 | 7.54% | 0.09486 | 0.09335 |
| 2 | 30 / 485 | 6.19% | 0.08802 | 0.07879 |
| 3 | 25 / 478 | 5.23% | 0.07924 | 0.06709 |
| 4 | 16 / 466 | 3.43% | 0.07040 | 0.06049 |
| 5 | 11 / 464 | 2.37% | 0.06755 | 0.05975 |

Across all 27 one-factor specifications, history had lower equal-game Brier error than current geometry. Those correlated comparisons reuse the same games. The relative gain fell to about 1.6% with a one-frame detector. Some of the signal comes from the detector's memory. With the reference rule, removing the consecutive-failure predictor yielded 0.07120. Changes in difficulty and follow-up mean that raw scores across rows cannot select the best rule.

The other checks varied separation from four to eight feet, release from 0.5 to 1.1 seconds, speed by up to 20%, velocity history from 3 to 10 frames, and the endpoint from 10 to 20 frames. At 25 Hz, the sweep brackets 0.50 and 0.70 seconds with adjacent real frames. It does not interpolate new observations. The horizon sweep changes the question. Longer histories can delay first eligibility. A flip compares two classifications on jointly complete plays, each with its own start.

At the 0.20-second forecast landmark, 74 of 609 eligible plays had a subsequent observed gap. The 81 early stops without a recorded gap count as zero for this endpoint. The resolved-only sensitivity excludes them. The reference history forecast achieved pooled average precision 0.679 and equal-game Brier skill 37.7% against the training mean. Logistic calibration intercept and slope were 0.061 and 1.115 after clipping probabilities to [0.00001, 0.99999]. Calibration summaries pool held-game predictions. A ten-bin reliability curve, per-game errors, top 5/10/20 counts and omitted-game contrasts are in sweep.json. Ties follow input order.

## 2. Joint passing windows

For 502 of 609 eligible prefixes, 100 joint draws used all ten players, temporally correlated drift (0.98), frame-specific radial 90% error estimates, five equally represented speeds from 42.4 to 63.6 ft/s, and receiver-specific triangular release times (0.50, 0.80, 1.10 seconds). A draw preserves each player's trajectory and the shared defence. Speed and release assumptions stay fixed through a draw. The reported fraction counts how often the detector finds an option at the original landmark.

Fourteen supported prefixes fell below 50% availability. The 107 unsupported prefixes lacked full error coverage. No estimates were imputed. On the same 502 plays, adding simulated availability features reduced error from 0.06183 to 0.06091 in five games out of seven. The paired difference interval included zero. These are frequencies under assumptions. Actual pass success needs separate evidence.

## 3. Movement and interception

The physics comparison used 2,089 observed live passes, including 44 failures, across all seven games. It used six pre-pass frames, estimated the catch point with constant receiver velocity, and compared ball time to defender arrival at 20 points along the path. The defender moves at current velocity during a 0.16-second response delay. An optimistic one-dimensional bound then allows acceleration of 18 ft/s² up to 16 ft/s. Moving away costs time to reverse. Lateral braking, obstacles and orientation remain unmodelled. Out-of-bounds targets receive a penalty. The model sees all four options without the chosen receiver.

Brier error was 0.02086 versus 0.02088 for the training mean. Only three games improved. Changing response delay, acceleration or target motion did not establish a reliable advantage. This comparison concerns observed attempts, which are selected by players.

## 4. Recurrent gaps and competing exits

A discrete-time model tracks the original window, another receiver, an empty frame, recovered availability, a pass and another observation stop. The last two states absorb. First-loss incidence absorbs at the first future gap separately. The occupancy process permits multiple losses and returns. Ten 40 ms transition matrices shrink each row toward pooled training transitions with a weight of 50 and half a count per possible destination.

The time-only model scored 0.10756. An exploratory extension tilted the allowed transition odds with the seven standardized landmark features and a fixed ridge penalty of 25. All estimation stays within the six training games. The extension scored 0.06632 against 0.06709 for the original history model. It improved four games, with a paired difference interval from −0.00325 to +0.00138. Its ten-per-game queue found 36 interruptions versus 37 for history and 39 for geometry. The average forecast was 15.6% against 12.2% observed, so recalibration needs independent testing.

## 5. Independent review pending

The separate [review protocol](WL1-review.md) covers 150 random cases and 50 deliberately difficult cases. No human judgements have been recorded. The panel covers only fully observed development clips and cannot establish generalization to new games.

## 6. External validation pending

The frozen challenge compares the original history model with current geometry. It was locked before the exploratory conditional transition extension. The serialized fit contains seven-game coefficients, development clip fingerprints and source hashes. The public code re-creates that fit with a new source fingerprint. Record the digest printed by window_freeze.py independently before evaluating any new games. Rebuilding the fit is not evidence of a prospective test.

Only an authorized custodian should supply seven new complete games, pinned independently before inspection. Use the same WT1 eligibility rules, source order, 25 Hz, feet, HSABChsabc role order, and terminate before the first pass or earlier observation boundary. The Python entry point window_freeze.evaluate_external(frozen, lock, panel, pins) expects numeric game ID strings mapped to lists of 8–76 frame arrays, plus the independently recorded canonical digest of each list. The custodian must verify completeness, identity and event boundaries. The scorer checks hashes, excluded IDs, exact duplicate clips, bounds and at least ten eligible forecasts per game. It cannot detect relabelled or transformed copies of games.

The proposed rule requires lower error in at least five games and an upper paired bootstrap bound below zero. The scorer has only synthetic test evidence. No protected games were opened. No external data were obtained.

## 7. Observed pass value

A separate sample of 2,056 live passes with clock and outcome support includes 44 failures and 333 known catch-and-shoot attempts by the receiver within two seconds of pass start and before the next pass. Every attempt contributes, so several passes may share a chance. The immediate target is field-goal points on that event, zero otherwise. Unknown shot flags do not count as a known event. Total points means the recorded chance total.

The model combines completion, normalized destination weights, immediate shot, make and three-point probabilities. Inputs include time, lane, movement, location and a shooter prior shrunk toward the training mean with 20 pseudo-observations. Training priors exclude both the row's game and the outer held game. Unknown shooters fall back to the training prior. Continuation terms model other completions, failure and residual points on direct shots. Only training labels identify destination for fitting. Evaluation averages over all four candidate receivers.

| Target | Training mean | Clock alone | Direct ridge | Component model |
|---|---:|---:|---:|---:|
| Immediate points MSE | 0.44718 | 0.43969 | 0.42029 | 0.41613 |
| Total chance points MSE | 1.35502 | — | 1.35172 | 1.35366 |

Immediate error fell 6.9% versus the mean and improved all seven games. Against direct ridge the advantage narrowed to 1.0%, with a paired difference interval of −0.01067 to +0.00253. Total points did not beat direct ridge. No estimate assigns value to withholding a pass or choosing another receiver. This is a distinct population from the submitted ball-screen study.

## Reproduction

Run `uv run --locked python scripts/window_results.py` without tracking data to check the published aggregate relationships. The tests use synthetic clips. Neither command reads the original games.

For a full local rebuild, use the [pinned input layout](../reproduction.md) and replace DATA with the authorized local directory. Install Node.js to check the offline review script. In a fresh workspace, run each file under scripts/ with uv run --locked python, in the order below. The reviewer builder and freeze command refuse to overwrite existing records. Keep all local outputs private.

```sh
uv run --locked python scripts/window_data.py --data DATA
uv run --locked python scripts/window_sweep.py
uv run --locked python scripts/window_draws.py
uv run --locked python scripts/window_compare.py
uv run --locked python scripts/window_motion.py --data DATA
uv run --locked python scripts/window_states.py
uv run --locked python scripts/window_review.py --build
uv run --locked python scripts/window_freeze.py
uv run --locked python scripts/window_value.py --data DATA
uv run --locked python scripts/window_results.py --local
uv run --locked pytest -q tests/unit/test_window_lab.py
```

The local receipt under artifacts/local/window-lab records source and output hashes, the base commit, environment and commands. To check existing results, run just the last two commands. Intervals use 10,000 paired resamples of seven held-game errors. They are descriptive. Training folds overlap, and the analysis explored multiple variants after seeing results. Independent reviewers, an independent custodian and a new-game replication remain outstanding.

### Custodian command

Use a fresh directory and the exact code and lockfile used to create the frozen fit. Code or dependency changes can invalidate an earlier fingerprint. Preserve any existing freeze on its original revision. Before opening new games, register the printed model digest and a separate digest of the pins mapping with an independent custodian. Use window_freeze.digest for both canonical digests. Do not derive expected digests from the files being tested at scoring time.

```sh
uv run --locked python scripts/external_check.py --frozen frozen.json --lock MODEL_DIGEST --panel panel.json --pins pins.json --pin-lock PINS_DIGEST
```

Only run on separately authorized inputs. No external test has been conducted.
