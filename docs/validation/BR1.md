# First opening, next event

[Interactive estimates](../index.html#passing-windows) · [Protocol](../experiment_contracts/BR1.md) · [Game results](../../artifacts/validation/br1.json) · [Manifest](../../artifacts/manifests/br1.json)

## What is the question?

Start when the first passing window is confirmed. What happens before the next 0.60 seconds are up? Separately, if that window expires while we can still observe the handler, how often is a different player newly open at the horizon? Did the replacement offer more time with at least as clear a lane?

The main predictive result is negative. A five-input ridge regression beat the Bayesian model at predicting the first event in all seven held-out games. The Bayesian estimates describe uncertainty in group rates. They cannot determine whether the player should have waited.

## Observations and competing events

Reuse the [WT1 selection](WT1.md) without changing thresholds. In 664 of 692 eligible first screens, at least one receiver had a confirmed opening. Tie-break by initial spare time, then lane score, then S,A,B,C. Spare time equals projected time to pressure minus direct pass flight and 0.8 seconds for release. It is a model input, not elapsed time. Forecasts use only information available when the first opening is confirmed. No coverage annotation, subsequent movement or pass destination enters the predictors.

At 25 Hz follow one original option per play. A change needs three consecutive samples. Stop at the first confirmed expiry, pass release or other observed boundary (repeat screen, shot, turnover, non-shooting foul or end of chance). A boundary that ends the eligible clip takes precedence over an unobserved geometry change. As in AC1, a non-pass event setting the exclusive clip boundary takes precedence over a tied pass. Identify the destination retrospectively only on a unique completed pass by the handler to an eligible teammate. No intended receiver is assigned to a failed pass. At unsupported tracking, lost control or the three-second administrative cap, censor after the last supported frame.

| First event by 0.60 s | Observed | Bayesian estimate | 95% model range |
|---|---:|---:|---:|
| Still active | 415 | 62.5% | 49.0–73.9% |
| Expired first | 152 | 22.5% | 15.0–31.8% |
| Pass to original teammate | 42 | 5.9% | 3.8–8.6% |
| Pass to different teammate | 33 | 5.5% | 3.5–8.1% |
| Other or unresolved pass | 4 | 0.5% | 0.2–1.1% |
| Other observed boundary | 18 | 3.0% | 1.6–4.8% |

The 97 unresolved persistence observations in WT1 comprise 79 pass starts and 18 other boundaries here. We know which event occurred. The hypothetical lifetime had the handler kept the ball remains unknown. The WT1 bounds still apply to that missing continuation. The first-event endpoint is observed for all 664 at 0.60 s and 661 at 0.80 and 1.00 s. Across the full available clips, 36 are censored before a first event (33 administrative stops and three tracking losses). Do not mix these denominators with the separate PT1 analysis of eventual completed targets.

## Model

For a nonparametric comparison, at each frame multiply the previous active probability by one minus the fraction of the risk set experiencing an event. Add the previous active probability times the cause-specific fraction to each cumulative incidence. This is the Aalen–Johansen estimator with one transient state. Censored plays contribute supported event-free steps. Beyond complete support, estimates assume conditionally noninformative censoring.

The hierarchical model stratifies by initial spare time below 0.60 seconds (208 plays) or at least 0.60 seconds (456). It also fits an unstratified description to all plays. Each time band has an independent game-specific probability of any exit per frame. Use frames 1–2, 3–5, 6–10, 11–15, 16–20 and 21–25 after confirmation.

For each band, let y be exits and n be observed steps at risk within a game. The likelihood is proportional to p^y (1−p)^(n−y). This is the product of conditional survival and exit probabilities. Games are the replication units. A game probability follows Beta(κμ, κ(1−μ)), with μ following Beta(1,49) and equal prior weights on κ = 50, 250, 1250. Larger κ means less game variation. The timeline shares a game probability within each band. Across bands the model assumes independent effects. It does not track player-specific tendencies or shared game effects over time.

Integrate out each game probability using the beta-binomial likelihood. Integrate μ on 192 equal midpoint cells in asin(sqrt(μ)) with the Jacobian and sum across κ. For j frames in the same band average the ratio of rising factorials ((1−μ)κ) rising j divided by κ rising j. This integrates (1−p)^j without treating repeated frames as new games. No MCMC or fitted policy is involved.

Allocate exits among expiry, pass and other event with a pooled Dirichlet posterior using 0.5 pseudo-counts within each time band and spare-time group. Expiry is impossible in the first two frames. Pass destination shares have the same smoothing and pool across time within the group. This assumes stable destination proportions over elapsed time. Only the four broad classes were scored. Pass subtypes have no separate predictive validation.

The reported intervals are central 95% ranges of rates from 12,000 independent posterior draws for a hypothetical comparable new game, including game variation in exit risk. They are neither individual prediction guarantees nor independent validation. Shared cause proportions and the fixed time bands can understate uncertainty. The description using all plays is a separate fit, not a weighted average of the two stratified fits.

## Replacement and timing gain

Of 152 expiries by 0.60 seconds, 136 had full follow-up. The other 16 are excluded from the replacement tree. Among these 136, ten original options reopened, 33 retained an existing or simultaneous alternative, 73 had no option and 20 had a fresh replacement. Six of those 20 gained at least 0.10 seconds without a worse lane score. WT1 gives reopening precedence over a fresh replacement.

Use separate game-level beta models for fresh versus remaining, gain given fresh, reopening among remaining and existing alternative given neither. Means have Beta(1,1) priors, with κ equally weighted over 5, 25 and 125. Products of independent branch draws give the joint rates. Sparse categories are prior-sensitive. The ordering and priors imply unequal prior mass on the final categories.

| Question | Observed | Estimated rate | 95% model range |
|---|---:|---:|---:|
| Fresh replacement given fully followed expiry | 20/136 | 16.1% | 4.8–34.5% |
| Timing gain given fully followed expiry | 6/136 | 5.3% | 0.6–14.6% |
| Timing gain given fresh replacement | 6/20 | 32.8% | 5.9–68.3% |

Never multiply the first-event expiry rate by these conditional estimates to claim a gain for all plays. Complete follow-up is selected. The secondary models are close to simple training frequencies with add-one smoothing. Mean game log loss was 0.4398 versus 0.4402 for fresh replacement and 0.6578 versus 0.6600 for gain given fresh. Both omission ranges for the difference crossed zero.

## Forecast evaluation

Hold out each whole game once. Fit on the remaining six. Give each game equal weight. The primary outcome at 0.60 seconds is active, expired, pass or other observed event. Log loss uses natural logarithms. Brier is the sum of squared errors over four classes, averaged over plays within games. Lower is better.

| Method | Log loss | Brier | Games Bayesian won on log loss |
|---|---:|---:|---:|
| Unstratified Aalen–Johansen | 0.9941 | 0.5467 | 6/7 |
| Pooled hazards by initial spare time | 0.9682 | 0.5331 | 2/7 |
| Hierarchical hazards by initial spare time | 0.9685 | 0.5334 | — |
| Ridge with continuous geometry | 0.9134 | 0.5024 | 0/7 |
| Ridge with the same two groups, post hoc | 0.9687 | 0.5331 | 4/7 |

Pooled hazards share a single beta probability across games in each band. Ridge uses a four-way softmax with training-only standardization, half a pseudo-observation per class at the training mean and L2 penalty 10 on slopes. The continuous inputs are nearest gap, pass flight, pressure time, spare time and lane score. Spare time is derived from two of the other inputs. The matched comparison suggests that continuous information matters. It does not establish that ridge is generally better than Bayesian inference.

The predeclared comparison failed. The hierarchical log-loss difference versus continuous ridge was +0.0551 and stayed positive after removing any single game score (+0.0481 to +0.0619). These are descriptive omissions of overlapping folds. All seven games informed prior work.

Across the held-out plays, expected versus observed counts for active, expired, pass and other were 420.3/415, 142.9/152, 79.6/79 and 21.2/18. For the lower-margin group the model expected 69.8 expiries and observed 78. For the higher-margin group the figures were 73.1 and 74. The saved report contains per-class predictions grouped into 0.20 probability bins by fold. Aggregate calibration can hide subgroup errors.

## Stress tests

* Doubling quadrature resolution changed the reported curve and conditional probability means by less than 0.00001. Sample means differed from analytic means by less than 0.003. Tests also check a known beta posterior, simulated rate recovery, tied events and prefix-only forecasting.
* At 0.60 seconds the all-play active estimate was 62.5%. Changing the exit prior to Beta(1,24) gave 61.8%. Fixing κ at 50 or 1250 gave 59.3% or 62.9%. The timing gain estimate among fresh replacements changed from 32.8% to 31.9% under Beta(0.5,0.5) branch priors.
* For each time band simulate 4,000 prior and posterior panels at the observed exposure counts. All six observed exit totals and across-game standard deviations of per-frame exit rates fell inside the posterior 95% ranges. These checks condition on exposure. They do not simulate the full selection process or establish external calibration.
* The model treats PT1 geometric flags as observed. The separate tracking perturbations in PT1 do not propagate into these posterior intervals. Independent unseen games are still pending.

## Running it

From the source directory after installing the toolkit, use the following commands.

```sh
uv run python scripts/race_study.py
uv run python scripts/race_study.py --clips docs/study_b/pass-demo.json
uv run python scripts/race_study.py --data DATA
```

The first command verifies saved evidence and shows the comparison. The second locates the first confirmation in each consecutive pre-pass clip and returns the four-class ridge forecast plus six Bayesian group estimates. The stored ridge coefficients are fitted on all seven games for reuse. The example positions are invented. No action is recommended. An unsupported clip returns no confirmed opening or an input error. DATA is the authorized local corpus described in PT1. The last command reproduces the report from those games.
