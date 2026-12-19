# The Advantage Window · Seven-game results

[Interactive replay](../window.html) · [Protocol](../experiment_contracts/AW1.md) · [Aggregates](../../artifacts/validation/aw1.json) · [Receipt](../../artifacts/manifests/aw1.json)

A snapshot gives distance. It misses the defender already sprinting out.
The practical question is whether a shooter has enough time for a direct pass
and a release before a defender gets within six feet.

## Who was eligible?

In seven previously studied Liga ACB games, 1,036 picks included 276 later
screens in the same provider chance. Of 760 first screens, 35 reached another
screen, terminal event or chance boundary before the decision could be used.
Another 115 lacked unique original-handler control or had a pass under way.
Eleven lacked a suitable tracking history or half-court geometry. That left
599 plays and 1,797 possible receivers outside the screen. Of those, 291
started inside or on the pressure radius, leaving 1,506 open options.

The pause is one second after the screen. The last six samples must cover ten
players in one half with consecutive 40 ms increments (2 ms tolerance). Require
a unique handler touch at the pause, treating touch end as exclusive. A pass
with no known end is conservatively treated as in flight once started.
The study uses provider player identities and aliases, without assigning each
attacker a particular defender. Tracking includes provider estimates. The
first-screen design omits fast decisions and repeated picks. It does not require
a two-second survival period.

## Two clocks

At the pause, take each defender's gap to the receiver 0.20 seconds earlier,
subtract the current gap and divide by 0.20. For positive closing speed, divide
the distance left to the pressure radius by that speed. Take the earliest
crossing across all five defenders. A defender moving away has no projected
crossing. Cap time at two seconds, and identify lower bounds explicitly.

**Margin in seconds = capped pressure time − direct pass distance / 53 − 0.80.**

The pass is from the current handler to the current receiver position. The model
assumes an immediate decision. Five training games supplied 1,457 completed
frontcourt, non-inbound passes of at least five feet with positive duration.
Median distance divided by elapsed time was 53.08 ft/s (quartiles 45.07 and
63.75). For 325 catch-and-shoot attempts with positive releaseTime, median
release time was 0.80 s (quartiles 0.68 and 1.00). These are proxies. Neither
the six-foot threshold nor constant radial motion is a physical law.
No model of lane obstruction, future acceleration or shot accuracy is implied.

## What happened on the recorded paths?

A positive estimate forecasts persistence. At each subsequent 25 Hz sample
through the estimated release time rounded up to a frame, check the nearest
defender. The first gap at or below six feet counts as closed, even if it reopens.
Stop before another pick, shot, turnover or non-shooting foul, after the chance
ends, or at a tracking break. An earlier crossing resolves the outcome. Otherwise
short follow-up stays unknown. The recorded paths can reflect a different pass
or no pass at all. This checks the timing forecast against movement, not the
hypothetical shot.

| Estimate | Lasted | Closed | Unknown | Lasted when resolved |
|---|---:|---:|---:|---:|
| Positive | 956 | 71 | 232 | 93.1% |
| Nonpositive | 102 | 124 | 21 | 45.1% |

The difference is 48.0 percentage points. Assigning all unknown positives to
closed and all unknown negatives to lasted leaves 26.1 points. Leaving one
game out gives 45.4–51.4 points among resolved options. These are sensitivity
ranges. Multiple attackers share a play and games can share teams. Do not
treat the options as independent trials.

| Game | Split | Positive lasted | Nonpositive lasted | Accuracy | Always open |
|---|---|---:|---:|---:|---:|
| 114086 | Training | 120/129 | 10/23 | 87.5% | 85.5% |
| 114099 | Training | 152/164 | 8/29 | 89.6% | 82.9% |
| 114169 | Training | 127/138 | 17/44 | 84.6% | 79.1% |
| 179612 | Training | 159/166 | 16/31 | 88.3% | 88.8% |
| 191313 | Training | 151/157 | 15/36 | 89.1% | 86.0% |
| 188630 | Validation | 143/156 | 21/33 | 82.0% | 86.8% |
| 114243 | Pilot | 104/117 | 15/30 | 81.0% | 81.0% |

Across 1,253 resolved cases, timing got 1,080 right (86.2%), always predicting
persistence got 1,058 (84.4%), and predicting persistence above eight feet got
970 (77.4%). Timing correctly flagged 124 closures while rejecting 102 openings
that lasted. The validation game maintained separation but lost nine correct
classifications against always open. There is no independent validation yet.

### Similar gaps and alternative assumptions

These post-hoc bands compare starting distances, with the upper boundary included.
They do not control for the pass length, defensive scheme or player ability.

| Gap | Positive lasted | Nonpositive lasted |
|---|---:|---:|
| 6–8 ft | 140/160 | 50/132 |
| 8–10 ft | 253/275 | 33/58 |
| 10–12 ft | 233/245 | 14/23 |
| Above 12 ft | 330/347 | 5/13 |

| One setting changed | Positive lasted | Nonpositive lasted |
|---|---:|---:|
| Pressure at 4 ft | 97.3% | 44.2% |
| Pressure at 8 ft | 84.1% | 32.1% |
| Pass at 45 ft/s | 91.0% | 44.4% |
| Pass at 64 ft/s | 94.4% | 43.0% |
| Release in 0.68 s | 94.9% | 42.0% |
| Release in 1.00 s | 89.3% | 45.9% |

Changing radius changes eligibility. Changing required time changes the
resolution horizon. These comparisons overlap.

## Who should receive the ball?

Among 559 plays with several open options, the widest and highest capped margin
differed on 371. In 278 disagreements both forecasts exceeded two seconds, so
the shorter pass determined the ranking. Of 289 fully observed disagreements,
both lasted on 249, neither on seven, only timing on 17 and only width on 16.
The other 82 lacked a paired verdict. There is little evidence for using this
ranking to prescribe a pass.

The handler's first pass started within one second and was completed to the
candidate in 90/1,259 positive and 20/247 nonpositive windows. The next event
was that player's shot in 89/1,259 and 17/247. These are candidate rates.
A player may never receive the ball, even with time available.

At the play level, 576 screens with any positive option produced 534 chance
points and a mean provider quality score of 42.55 on 336 rated next attempts.
The remaining 23 produced nine points and 36.30 on only nine rated shots.
The comparison is highly imbalanced. Quality is a provider score on actual
attempts. These data cannot establish a gain from choosing a different pass.

## Reproduction

Use Python 3.12 and install the package as described in the README.
Run `uv run python scripts/advantage_study.py` for the source hashes, count checks,
game comparisons and sensitivity results. For full reproduction run
`uv run python scripts/advantage_study.py --data "$DATA"` with the parent of the seven
authorized local game directories. Each folder needs its original dynamic events,
tracking gzip and player alias CSV. SHA-256 pins are in
[aw1-inputs.json](../../artifacts/manifests/aw1-inputs.json). No downloads or
final games are required. The script verifies exact agreement before printing.

The reviewer takes a JSON list of clips. Each has a unique id and 26–76
consecutive frames starting at the screen. Each frame maps H (ball handler),
S (screener), A/B/C (other attackers) and h/s/a/b/c (defenders) to [x,y] feet
in the left half, centred at midcourt. The user must verify control at frame 25,
truncate at the first event or missing frame, and omit private files from Git.
See [three synthetic examples](../study_b/window-demo.json). The Brake example
changes motion only after the decision. Reviewers should watch whether the
defender stops or switches before interpreting a short forecast.
