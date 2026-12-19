# PT1 · The Pass That Never Happened

Exploratory amendment, before PT1 estimation. AC1 outcomes are already known.
Keep all seven non-final AC1 games, original cutoffs, controls and film-only
interpretation. No policy learning or new provider access. No claim of a
calibrated completion probability for unattempted passes.

## Primary question and test

Does a sequence of openings improve prediction of chance points beyond
game context and the openings themselves? Use one row per AC1 first screen
still supported at frame 50 (two seconds). Input ends there. Outcome is
provider chance points. Split by whole game. Fit fixed ridge (penalty 10,
unpenalized intercept) on the other six. Estimate pass speed and release
allowance by training medians only. Compare, in order, context (offence,
defence, period, score difference magnitude, game clock, shot clock at
screen, start type), geometry, pressure and travel feasibility, individual
window counts and duration, then chain presence, link count and longest path.
Predictive context omits retrospectively annotated coverage. Secondary
coverage-adjusted association includes both provider coverage tags and
game indicators. Report raw means, partial ridge-adjusted contrasts with
unpenalized chain indicator, and game omission. Repeat for AC1. No causal
claims. Report mean squared error equally across games and paired differences
with whole-game bootstrap. Require lower error in five of seven games and
an interval wholly below zero for positive incremental evidence. Also
compare to the original fixed-lane chain rule with fold-specific clocks.

## Feasibility and attribution

Use current receiver endpoint. At ten equal fractions of pass flight
project each defender's previous 0.20 s velocity (cap 14 ft/s) for up to
0.16 s, then allow 10 ft/s pursuit, with a 1.5 ft reach. Transform minimum
remaining clearance with a one-foot logistic scale. Score above 0.5 plus
AC1 gap and timing criteria defines a window. Retain continuous scores.
Compare reach at 1 and 2 ft. Compare ranking on identifiable actual pass
attempts from the same AC1 cutoffs against static segment distance.
No access to intended destination until after computing every option.
Count unused expirations, completed destinations and unresolved ends separately.
For each link freeze defenders individually at the earlier end less 0.20 s,
through the successor confirmation. Recompute both states from the preceding
history. Report how often one player's movement is necessary for both
transitions under this geometric substitution. Separate loss-only, gain-only,
different defenders and neither. No claims about player intent or blame.

## Measurement uncertainty

Recompute full two-second episode histories in 200 draws per play with
player-specific Gaussian tracking offsets, shared over each trajectory.
Scale by median valid player predError across the prefix as a scenario
90% radial bound. Exclude unsupported uncertainty rows explicitly.
Stress test 50 draws with slowly varying AR(1) errors (rho 0.98).
Report flag retention, new flags, count distribution and crude scoring
contrasts. These perturbations are assumptions, not confidence intervals.

## Replication

All seven games have been examined before. Keep the protected and excluded
sets sealed. Freeze the rule, point predictor comparison and acceptance
criterion for a later disjoint, authorized cohort. No retrospective fold
or noisy replicate qualifies as independent evidence.

## Post-run diagnostics and corrections

The intended receiver on failed attempts is unavailable. The pinned provider
passes dictionary identifies toReceiverId as the interceptor. The first
receiver-specific comparison therefore had zero negative cases. Do not
substitute a defender or infer an intended receiver. Instead test the
mean over all four passing options immediately before every supported
frontcourt non-inbound throw with known completion in the same games.
Use target-blind, single-predictor logistic models with a fixed ridge
penalty of 10 and a six-game intercept baseline. Compare log loss, Brier
and within-game AUC. This diagnostic cannot validate any particular
unthrown pass. Include an unadjusted training-mean points benchmark and
a context plus chain-flag-only check. Report later openings within the
same truncated play separately from AC1 links. Report the first expiration
per play, whether that teammate receives the terminating pass, and whether
another teammate newly opens before the cutoff. Label as post hoc.

Further descriptive check after seeing 46 later completions to the first
expired player: partition all completed screen passes by the receiver's
earlier expiry and confirmed state at the pass boundary, under both lane
models. Count ties for earliest expiry and show whether the later completion
was preceded by reopening. Do not interpret completion as shot viability.

## Implementation correction

During completed-target accounting an active receiver was counted twice.
Correct the shared three-sample transition and rerun both studies, retaining
every comparison and the preexisting thresholds. Require exact reconciliation
between active targeted windows and distinct completed targets still open.
