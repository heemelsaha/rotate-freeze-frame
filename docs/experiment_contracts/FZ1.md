# FZ1 · Same screens, different timestamps

Exploratory observational measurement audit, 16 December 2026. All games, H1's native
window slopes and the no-early-pass result have been seen. No sealed inference.
This plan and configs/evaluation/fz1.json precede the new matched analysis.

**Population and trigger.** Use only pinned Study B picks, aligned to the provider screen
frame. Reproduce H1 C1 at offsets 25, 38 and 50 frames. Intersect by pick ID, using one
common set of terminal events and fixed matchups. Keep the latest qualifying pick per
game/chance if repeated. Require no next event at or before frame 50 to avoid same-frame
ordering ambiguity. Exclude absent positions, context or measures. Audit every loss and
show native counts. Require ten games and fixed outcome and baseline features. This
conditions on surviving the full window and is neither a forecast nor a statement about
quick plays. Match all outcomes rather than selecting makes, shots or rotations.

**One primary question.** Does the difference between relocation and help associations
increase from 1 to 2 s? Fit H1's same adjusted, penalized logistic model to each snapshot.
Outcome is a third-player shot as next event versus other C1 terminal events. For five
feet, D(t) = beta_RELOC(t) − beta_HELP(t). Target T = D(2) − D(1). Report slopes, D,
T and exp(T). The middle snapshot describes the shape. Neither a sign flip of one slope
nor two marginal intervals tests this question.

**Rule.** Use 2,000 paired draws of ten games, retaining all screens per game and separate
fixed effects for repeated copies. Refit every snapshot. Reject incomplete triplets, log
draws and reasons. Report percentile 95% intervals and delete-one-game estimates.
Require ≥1,980 complete draws and all ten deletions or call indeterminate. Support an
increase only if the lower T bound exceeds zero and ≥8 deletions are positive. Report
a decrease symmetrically, otherwise unresolved. Input or anchor drift stops the run.

**Secondary, descriptive only.** Report paired changes for each coefficient. Count how
often the larger measured distance changes directly from HELP to RELOC or vice versa.
Require a strict lead over 1 ft at both endpoints. Retain all remaining ambiguous cases
in the denominator. Repeat at 0 and 2 ft. This compares distances, never player identity,
intent or responsibility. Bootstrap the main reversal share with the same draws.
Report endpoint contrasts after excluding any recorded pass through 2 s, requiring
direct detection at all three offsets, and relaxing the same-frame exclusion. Show
sample and event counts, game coverage and failures. Also give slopes per within-window
SD to diagnose changing scale. No cherry-picking or claims of mechanism. No new primary
outcomes, timing sweep or simulator tuning.
