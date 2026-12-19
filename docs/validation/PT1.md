# The Pass That Never Happened

[Protocol and amendments](../experiment_contracts/PT1.md) · [Fixed-lane reference](AC1.md) · [Reviewer](../unthrown.html)

## A film question and a prediction test

The film question came from the analysis. How often does the player whose window expired still catch the ball? The primary test asked whether sequences of openings improve predictions of points per chance. These are separate questions with different denominators. All seven games informed past development. Whole-game cross-validation here is internal.

## Reconstructing the options

Use the first eligible screen per chance under AC1 and stop at its event or tracking cutoff. There were 692 plays from 1,036 screens. Follow the handler, four possible receivers and five defenders at 25 Hz. The reviewer uses invented clips. Orange circles attack and blue squares defend.

At each sample compare the current receiver location with every defender. Apply the AC1 six-foot space and positive pass-plus-release time tests. For the new lane score, sample ten equally spaced points along direct flight. Project each defender using the trailing 0.20 seconds of velocity capped at 14 ft/s for up to 0.16 seconds. Allow 10 ft/s pursuit thereafter. Subtract pursuit distance and 1.5 feet of reach from separation. Take the minimum across defenders and samples and apply a logistic transform on a one-foot scale. Above 0.5 qualifies. This estimates geometric feasibility under fixed assumptions. It ignores pass height, deception and receiver movement after release. No probability calibration is implied.

Require three consecutive samples to confirm a transition. Short interruptions cannot create duplicate openings. The completed-pass audit exposed a double count in the earlier implementation. After repair and rerun the fixed rule counted 1,685 windows instead of 1,690 and retained 129 chain plays. See AC1 for the chain matching, timing controls and play cutoffs.

## What happened next?

The moving rule identified 1,613 windows in 664 plays. Of those windows, 797 expired, 176 remained active at a completed pass to that player, 290 ended with another target and 350 were unresolved. Windows within plays are dependent.

For the exploratory film analysis take the first expiry in each of 436 plays, breaking seven ties in S,A,B,C order. Only 206 had a known completed destination at the cutoff. Of those, 46 (22.3%) went to the first expired player and 160 elsewhere. The remaining 230 are unknown for this comparison. Among the 46, thirteen reopened before the catch and 33 were still classified closed at the pass boundary. A pass can get through without room to shoot. The denominator selects completions, so this cannot estimate the success rate of passing after expiry.

Across all 368 identified completed passes the target was active without prior expiry in 158, active again in 18, expired and inactive in 52 and never confirmed in 140. The corresponding fixed-lane counts were 138, 14, 65 and 151. Separately, 192 of 436 plays had another receiver newly open before cutoff. Follow-up varies. With full 0.40-second follow-up, 85 of 344 had a new opening within that time.

## Which defender moved?

The disjoint matching rule produced 145 chains on 130 plays and 161 links. For each link hold one defender at a time at their position five samples before expiry through the next confirmation. Recompute both transitions with their histories. A common defender changed both boundaries on 15 links. On nine of those the movement was toward the first receiver’s earlier location and away from the second’s. Different defenders changed the two boundaries on 42 links, only expiry changed on 36, only onset on 35 and neither on 33. The other nine players cannot react in this substitution. It measures sensitivity, with no inference about assignments, intent or blame.

## Points per chance at a common two-second landmark

Only 320 plays remained observable. This selects longer plays and removes unequal opportunity to accumulate links within the prefix. Points cover the provider chance. In 62 moving-chain plays there were 56 points, compared with 217 in 258 other plays. Partial ridge regression leaves the intercept and chain flag unpenalized, with penalty 10 on controls. Include offence, defence, period, game, absolute score margin, clock and shot clock at screen, start type and both coverage tags. Numeric controls are standardized. Coverage is retrospective and used only for association.

| Lane rule | Raw difference | Adjusted | Omit one game, adjusted range | Also adjust for geometry |
|---|---:|---:|---:|---:|
| Moving | +0.062 | +0.096 | −0.009 to +0.162 | −0.073 |
| Fixed | +0.242 | +0.188 | +0.101 to +0.320 | +0.128 |

Geometry partly defines the exposure. The sign change highlights dependence on specification. None estimates the effect of making a different pass.

## Can we predict points in another game?

Fit each ridge predictor on six games, holding one entire game out. Compute scaling and pass-speed and release medians from training only. Remove game identity and retrospective coverage. Average each game's mean squared error equally. Lower is better.

| Inputs | Error |
|---|---:|
| Training mean | 1.317 |
| Context | 1.368 |
| Context plus chain flag | 1.371 |
| Context and spacing | 1.390 |
| Add pressure | 1.433 |
| Add feasibility | 1.473 |
| Add individual windows | 1.464 |
| Add moving chains | 1.475 |
| Fixed-lane window comparison | 1.490 |
| Add fixed chains | 1.475 |

Adding moving chains increased error in all seven games. The paired change was +0.0110, with a game bootstrap range of +0.0061 to +0.0162. Fixed chains improved six games, −0.0152 [−0.0263, −0.0045], meeting the internal five-win and negative upper-bound rule only for that comparison. Neither beat the training mean. Resampling seven fold differences with overlapping training sets gives descriptive intervals. Selection and model complexity limit generalization.

## Does the lane score track completed passes?

The intended target on failed throws is unavailable. The provider's passes dictionary records the interceptor. All 368 usable targeted examples were completed. We therefore added a separate exploratory diagnostic using the mean over all four options in the six-frame pre-release history of frontcourt non-inbound throws. Exclusions were 34 unknown outcomes, 88 support, 15 tracking and 136 geometry failures. Of 2,089 retained throws just 44 failed. A six-game ridge logistic fit with penalty 10 gave mean within-game AUC 0.521 for moving feasibility versus 0.615 for static clearance. Log loss was 0.10356 versus 0.10202 and 0.10339 for the constant benchmark. This gives no support for superior completion prediction. Unattempted passes have no observed completion outcome.

## Tracking sensitivity

For 316 supported prefixes (four missing error support), treat each player's median valid predError as a hypothetical 90% isotropic radial bound. Divide by sqrt(−2 ln 0.1) for per-axis Gaussian scale. Draw a constant offset per player over the prefix and reconstruct all transitions 200 times. Of 61 original flags, 61.2% survived on average. Of originally negative plays, 10.4% became positive. The median count was 64 with a central 95% simulation range of 53–74. Raw points contrasts ranged from −0.051 to +0.396 at those percentiles.

Fifty AR(1) draws with correlation 0.98 gave 63.7% retention, 20.1% new flags and median count 90 (79–104). Drifting errors affect velocity too. These are assumed error scenarios, neither fitted tracking errors nor sampling confidence intervals. Review close calls in context.

## Reproduction and independent test

Run `uv run python scripts/pass_study.py` to check the saved results and manifest. Add `--data DATA` for the pinned local corpus arranged as in AC1. Numerical outputs live in artifacts/validation/pt1.json. Keep all provider clips outside the repository.

For an independent custodian, freeze seven previously unseen, authorized games before scoring. Apply identical inclusion and cutoff rules to all qualifying chances. Supply a JSON object mapping canonical numeric game ID strings to SHA-256 file digests. Each GAME.json contains an array of rows with game (string), id, frames (51 samples following the demo schema), points (nonnegative integer) and context (off, opp, period, clock, shot, start, score using the units and coding in pass_study.extract). Run `uv run python scripts/new_games.py DATA FOLDER MANIFEST`. The runner rejects known game IDs and duplicate prefixes within the new set. Verify provenance, disjointness and complete sampling independently. A renamed game cannot be detected by ID checks alone. Keep the training cohort and decision rule fixed and report all seven results. No such cohort was available. Protected games remain sealed.
