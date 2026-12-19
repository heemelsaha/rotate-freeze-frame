# LO1 · The last outlet

Exploratory extension written before the LO1 run, after WT1 and BR1 were known. No independent holdout or registration. Use only the seven WT1 games and existing filters. No changes to labels, policy, raw data, earlier tests or thresholds.

Start at first confirmation. Break simultaneous ties by spare time, lane score and S,A,B,C. For 15 frames (0.60 s) classify in this order.

1. First confirmed expiry with zero confirmed receivers on that exact frame (last outlet lost).
2. First expiry with another confirmed receiver on that frame (continuous cover for the attack).
3. Original still active through the horizon.
4. Clip ends before any of these. This is an observed stop, never a hypothetical closure.

Include an expiry observed before truncation. Half-open intervals include same-frame openings. Track how often another option is present at expiry but absent at the horizon and vice versa. Repeat counts at 0.40 and 0.80 s. At the primary horizon report per-game counts, show/soft/switch separately, and a fully followed comparison of chance points and first-shot quality for the two expiry groups. No imputation. Within-game differences require both groups. These are descriptive associations, subject to timing and selection.

Use existing BR1 ridge settings and rotate the held-out game. Compare gap alone, five original geometry inputs, geometry plus number of confirmed alternatives, and that model plus the strongest alternative's current spare time (zero if absent). Primary comparison is last versus five on equal-game mean four-class log loss. Secondary checks are Brier score, per-game signs, omission of each fold score and top ten loss flags per game. No outcome tuning. Require improved log loss and Brier and at least five game wins on log loss to describe a promising forecast. Check value separately by predicting chance points at confirmation from original versus expanded geometry, using standardized ridge penalty 10 and the training mean baseline. No future label as a feature.

For the first second only, perturb positions using 50 PT1 constant offsets per supported clip, rerun confirmation and selection, and count retention and new flags. Require the original first confirmation by frame 10 for this audit so the full 15-frame horizon fits in the 26-frame error record unless the clip ended. Report eligibility changes separately. Do not interpret offset sensitivity as calibration.
