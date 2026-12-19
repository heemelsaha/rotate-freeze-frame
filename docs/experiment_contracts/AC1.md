# AC1 · Advantage Chains

Exploratory extension after AW1 and AW2, written before measuring chains.
Use the same seven pinned non-final games. No new data, training or final access.

At the first screen per chance require unique continuous original handler
control. Track from the screen through at most three seconds, cutting before a
pass, new screen, shot, turnover, non-shooting foul, chance end, loss of control
or unsupported tracking. Count every exclusion. Use 25 Hz ten-player half-court
positions, starting estimates after five intervals. Include the screener.
A window requires more than six feet, a positive AW1 time budget and a direct
passing segment clear of defenders by over two feet. Require three consecutive
samples for each change. Use confirmation times. Never call an already active
opening at initial support a fresh onset. Score usage by a confirmed completed
pass to an active receiver immediately after the last sample. Separate unresolved
ends. Decompose the change in nearest distance into receiver and defence motion.

Link a confirmed end to a fresh start on another player 1–10 samples later.
Take the most recent eligible unused predecessor, with stable role ties.
Keep each episode in at most one chain. Report lengths and lifetimes.
Primary question: after an end with ten more supported samples, how often does
any other receiver newly open in that interval? Count once per end, independently
of chain assignment. Compare with 2,000 random shifts of onset times within
each play preserving receiver and onset spacing on a circle. Separately compare
to other plays in the same game at the same elapsed time with full support and
the same count of other active options, using the same role exclusion. Exclude
anchors with no match from both matched arms. Check each game and remove one
game at a time. If controls disagree or games reverse, report the uncertainty.
Stress test 5 and 15 frames, 5 and 7 feet, no lane filter and spacing alone.
Describe chance points and next shot quality by chain status, including a
common two-second landmark among plays still observed. No causal, tactical
responsibility, optimal decision, or independent confirmation claims.

## Post-run diagnostics

After inspecting the first results, isolate pressure near the passer by
trimming the first three feet from the segment. Count lane losses still
blocked farther down the path. Split lane clearance change between offensive
endpoints and defenders over the preceding 0.20 s by averaging both movement
orders. Repeat the timing comparison on trimmed lanes. The initial circular
shift included frames 7–9 where a fresh onset cannot occur. Restrict shifts
to frames 10 onward for all reported settings and retain the original mean
in the log. Observed counts and matched comparisons do not change.

## AC1 correction during PT1

An interruption shorter than three samples must keep the existing window.
The original implementation could append an overlapping episode on renewed
support. Correct the state transition and rerun the complete study without
changing the rule or the timing controls. Require any credited pass to
terminate with one of S, A, B or C. The initial AC1 package is historical.
