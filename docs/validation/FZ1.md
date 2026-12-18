# The Freeze-Frame Problem

**Exploratory measurement audit · 16 December 2026**
[Full estimates](../../results.json)

Holding 906 screens fixed, the measured lead switched on 68. The evidence for a change
in the relative association with shooter identity remains **unresolved**. The two questions use
different units. The first counts plays. The second compares coefficients across plays.

## Which screens survive?

The same 1,520 provider picks enter each pass. Counts below are sequential within each row.
A qualifying terminal event is a shot, turnover or non-shooting foul under the original C1 coding. The target
is a shot by someone other than the handler or screener. A pass can precede the pause.

| Pause | Earlier event | Nonterminal | Missing | Fitted | Target events |
|---|---:|---:|---:|---:|---:|
| 25 frames · 1.00 s | 64 | 407 | 1 | 1,048 | 304 |
| 38 frames · 1.52 s | 126 | 395 | 0 | 999 | 303 |
| 50 frames · 2.00 s | 212 | 384 | 0 | 924 | 299 |

Intersection by pick ID gave 924. Excluding 18 events on frame 50 removed two target events.
No additional repeated chances were removed. All 906 retained screens have the same outcome and
baseline adjustment values at all pauses. This restriction selects slower sequences. The earlier
H1 native estimates mix timing and changes in the eligible set.

## Primary comparison

At each pause the original penalized logistic model adjusts for both distances, game,
coverage, screen location, starting sag, handler distance to rim and three season rates.
Help uses the current handler or screener position as the target for both defender positions.
Relocation fixes the defender at their screen position. Maxima are taken separately across
three screen-time matchups. Estimates below are adjusted log odds per five feet with
percentile 95% intervals from the same 2,000 game draws. Repeated games receive separate intercepts.

| Pause | Help | Relocation | D = relocation minus help |
|---|---:|---:|---:|
| 1.00 s | 0.294 [−0.068, 0.662] | 0.285 [0.014, 0.536] | −0.008 [−0.566, 0.460] |
| 1.52 s | 0.119 [−0.084, 0.353] | 0.242 [0.079, 0.388] | 0.123 [−0.245, 0.417] |
| 2.00 s | −0.068 [−0.245, 0.105] | 0.232 [0.099, 0.364] | 0.300 [0.014, 0.563] |
| Paired change, last minus first | −0.362 [−0.695, −0.050] | −0.054 [−0.219, 0.122] | **0.308 [−0.015, 0.713]** |

The ratio of the two endpoint relocation-to-help odds ratios is **1.36 (0.985–2.041)**.
All 2,000 triplets converged. All ten leave-one-game-out differences were positive
(range 0.212–0.442). The lower bound for the paired change still falls below zero.
Neither the two-second result alone nor the secondary help change passes the primary rule.
Ten game clusters limit precision. Prior examination of all games precludes confirmatory inference.

## What happens on individual screens?

Rows give the larger measure at one second and columns at two. A lead must exceed one foot.
The one-foot band is an analysis choice. It has no validated perceptual or measurement-error meaning.

| 1 s to 2 s | Help | Unclear | Relocation |
|---|---:|---:|---:|
| Help | 244 | 26 | **21** |
| Unclear | 129 | 66 | 55 |
| Relocation | **47** | 42 | 276 |

**68 of 906** switched (7.5%, paired game interval 5.9–9.1%). Another 520 kept a clear
lead and 318 were unclear at least once. Any strict lead gives 203 switches (22.4%),
while over two feet gives 26 (2.9%) with 523 unclear. This is endpoint disagreement.
The measure does not count intermediate changes, identify a new player or establish fault.

### What a second look adds

Reading the archived table by row, 250 plays were unclear at one second.
Of those, 184 (73.6%) had a clear distance lead at two seconds and 66 remained
unclear. Another 68 moved from a clear lead to unclear (26 + 42). These 68 are
disjoint from the 68 clear reversals. Together the three close-call groups account
for all 318 uncertain plays. This descriptive breakdown was added after the analysis.
It cannot tell us which pause better represents tactical intent.

## Stress checks

| Restriction | Screens | Target events | D at 1 s | D at 2 s | Change |
|---|---:|---:|---:|---:|---:|
| No recorded pass through 2 s | 505 | 111 | −0.657 | 0.279 | 0.935 |
| All six off-ball players detected at all four frames | 705 | 222 | −0.053 | 0.315 | 0.368 |
| Include frame-50 events | 924 | 299 | −0.029 | 0.312 | 0.341 |

All variants retained ten games and converged. These are descriptive point estimates.
Excluding passes selects a different set of plays and cannot isolate the effect of passing.
Per within-pause standard deviation, help slopes were 0.119, 0.070 and −0.051.
Relocation slopes were 0.168, 0.205 and 0.241. Even the direction of relocation's small
trend depends on scale. Avoid a general claim that relocation weakens over time.

Study A varies execution under fixed policies in a separate drive simulator. Its interaction
does not establish that helping is beneficial or validate these screen measurements.
No new training or final-split evaluation was used. Independent measurement review remains open.
