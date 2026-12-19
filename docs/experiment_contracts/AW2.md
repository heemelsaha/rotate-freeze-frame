# AW2 · Which plays should a coach review?

Exploratory extension designed after seeing AW1. Keep the AW1 reader, games,
decision times, control criteria, open threshold and exclusions unchanged.
No new training or final games. Define these comparisons before running AW2.

## Primary endpoint

Select ten separate plays per game. On each play use the smallest AW1 margin
among initially open receivers. Compare against sorting by the smallest starting
gap above six feet. Sort without outcomes or follow-up length and break ties in
source order. Credit a clip once if **any** initially open receiver reaches a
gap of six feet or less within the next 25 samples. A single observed crossing
settles the clip. Otherwise incomplete support is unknown. Compare confirmed
closures per ten slots, retaining unknowns in the denominator. Also score the
specific nominated receiver. This fixed horizon does not use assumed pass time.

Report overlap, paired per-game differences and leave-one-game-out stability.
Use a paired whole-game percentile bootstrap. Bound the difference by assigning
unknown exclusive clips to the opposing side, cancelling shared clips. Treat a
nonpositive difference or reversal in game 188630 as a failure to show a stable
gain. Report nonpositive and inconclusive results. Do not tune on these games.

## Secondary checks

Use five and twenty slots, the nearest defender alone, pressure time alone,
and straight-line relative motion fitted to all six samples. Compare with the
expected yield for random plays from the same games. Check closure discrimination
at a fixed second and at AW1 release time on the same resolved candidates per
endpoint. Compare forecast errors for pass and release clocks on actual measured
events by split. Score timing assumptions separately from receiver choice.
No causal or optimal-pass inference, no claim of external validation.

## Added diagnostics after the first queue comparison

Repeat the same ten-slot ordering with three consecutive samples inside the
six-foot radius within one second, and separately at each candidate's AW1 release
horizon. No queue can be refilled. These are post-hoc sensitivity checks.
