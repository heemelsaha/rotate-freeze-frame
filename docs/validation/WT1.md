# Pass or hold?

[Try four invented plays](../decision.html) · [Protocol](../experiment_contracts/WT1.md) · [Game totals](../../artifacts/validation/wt1.json) · [Manifest](../../artifacts/manifests/wt1.json)

## The coaching question

Pause at the first moment a teammate has room, a feasible direct lane and enough estimated time to catch and release. Watch the next 0.60 seconds. If the window closes, is there a new receiver, or has the defence taken away every option?

We use the seven previously studied SkillCorner ACB games, the [PT1 geometry](PT1.md) and the [AC1 first-screen cutoffs](AC1.md). Of 1,036 screens, 692 plays qualified. A first opening was confirmed on 664 plays. For ties, take the largest current spare time, then highest moving lane score, then S,A,B,C. Start at confirmation, including openings already present at the beginning of the available history. This measures remaining time from detection. The attacker may already have had the opportunity earlier.

## How long does an option last?

| Elapsed | Lasted | Expired | Unknown | Complete timeline | Possible survival |
|---|---:|---:|---:|---:|---:|
| 0.20 s | 599 | 43 | 22 | 642 | 90.2–93.5% |
| 0.40 s | 505 | 107 | 52 | 606 | 76.1–83.9% |
| 0.60 s | 415 | 152 | 97 | 551 | 62.5–77.1% |
| 0.80 s | 340 | 184 | 140 | 492 | 51.2–72.3% |
| 1.00 s | 277 | 210 | 177 | 442 | 41.7–68.4% |

Expiries count even if the play ends before the horizon. The 0.60-second row includes 16 such expiries. Of 97 still unknown, 79 ended at a pass frame. The lower bound counts only confirmed persistence. The upper adds every unknown. These are bounds on missing follow-up under this measurement rule, not sampling intervals or predictions of an alternative play. The same plays recur across horizons.

## What replaced the first option?

At 0.60 seconds, 551 plays had full follow-up. On 136 the first window had ended. In 73 of those 136 there was no confirmed option left. A different player newly opened after expiry and was still open at the horizon in 20. Just six satisfied the stronger timing test.

| State at 0.60 s | Plays | Chance points per play | Shots with quality | Mean quality / 100 |
|---|---:|---:|---:|---:|
| Original persisted | 415 | 0.95 | 315 | 41.5 |
| Original reopened | 10 | 0.70 | 7 | 39.4 |
| Fresh replacement with timing gain | 6 | 1.67 | 6 | 33.8 |
| Other fresh replacement | 14 | 0.79 | 9 | 34.2 |
| Other option open by expiry | 33 | 0.73 | 25 | 38.3 |
| Only one initially confirmed, none left | 67 | 0.66 | 50 | 40.0 |
| Multiple initially confirmed, none left | 6 | 2.17 | 6 | 47.5 |

First test for uninterrupted persistence, then reopening of the original receiver. Next require a different, newly confirmed opening after expiry with prior confirmed closure. Compare its time margin at the horizon against the original at first confirmation. Count a gain if any such receiver offers at least 0.10 additional seconds without a lower lane score. Requiring 0, 0.10 and 0.20 seconds gave 7, 6 and 5 cases respectively. Brief threshold interruptions use the PT1 three-sample rule. The comparison concerns time and path only. It omits shooting skill, location value and play intent.

Points are observed chance totals. Quality uses the first subsequent shot in that chance, excluding its quality if missing, even when other actions intervene. No quality is assigned to an unthrown pass. Six examples are far too few for a scoring recommendation. Plays lasting long enough to measure waiting are selected. This cannot tell us whether deliberately delaying a pass would improve the outcome.

## Defensive coverage

Provider screener coverage is retrospective. Duration bounds average uninterrupted time up to one second over plays with a first window. Censored windows contribute their observed duration to the lower estimate and one second to the upper. The next three counts use complete 0.60-second follow-up. Chain counts use all qualifying plays over their available timelines.

| Coverage | First / all | Duration (s) | Full | Fresh | Reopened | Chains present |
|---|---:|---:|---:|---:|---:|---:|
| Show | 285/297 | 0.705–0.841 | 235 | 11 | 7 | 55 |
| Soft | 273/284 | 0.709–0.847 | 224 | 7 | 2 | 56 |
| Switch | 93/98 | 0.689–0.765 | 79 | 1 | 3 | 18 |
| Ice, sparse | 6/6 | 0.840–0.860 | 6 | 1 | 0 | 1 |
| Blitz, sparse | 4/4 | 0.740–0.820 | 4 | 0 | 0 | 0 |
| None, sparse | 3/3 | 0.453–0.493 | 3 | 0 | 0 | 0 |

After a switch, 17/79 fully followed plays had no confirmed option left. Under show it was 24/235 and soft 29/224. Review opponent personnel and screen location before drawing tactical conclusions. Coverage groups are unequal and confounded.

## Which clips should we watch?

For this separate test, pause one second after the screen. Use only the first 26 samples for ranking. Require another 15 samples for scoring and valid tracking uncertainty for every player. Of 692 plays, 277 ended too soon and seven lacked error support. Of 408 retained, 68 had any receiver initially more than six feet away from every defender come within six feet of a defender over the next 0.60 seconds. Each method gets the same budget in every game.

| Method | 5 per game | 10 per game | 20 per game |
|---|---:|---:|---:|
| Random expectation | 6.0 | 12.0 | 24.1 |
| Seeded random selection | 7 | 12 | 21 |
| Widest gap | 9 | 12 | 25 |
| Largest decrease in nearest gap | 14 | 25 | 32 |
| Widest static passing lane | 5 | 7 | 20 |
| Confirmed links | 6 | 16 | 29 |
| Mean links over 50 tracking draws | 6 | 14 | 23 |
| Time to pressure, added after initial results | 28 | 46 | 61 |

Closing speed uses 0.20 seconds of nearest-gap change. A defender identity can change. Time to pressure takes the minimum projected arrival at six feet among currently open players, capped at two seconds. Only 28 plays had a confirmed link at the pause, leaving many ties. All ranks break ties with a deterministic game and chance hash. The separate random order hashes those keys again. Offsets use PT1 scaling over the prefix only.

At ten clips, chain selection averaged 1.29 fewer hits per game than closing speed. Omitting one game at a time gave differences of −1.67 to −1.00. It won one game. The uncertainty variant won none. Time to pressure was a follow-up benchmark motivated by AW2. The target closely matches its definition. Its 46 hits support using it to locate closing gaps in these games. Neither analyst time savings nor coaching value has been measured. The private clip command defaults to this follow-up rule with clip ID ties and can run without future frames. The evaluation subset required known follow-up.

## Which movement changed the signal?

At each newly confirmed opening or expiry, hold the receiver, handler and each defender separately at the position five frames earlier. Recompute the three samples that confirmed the change using the modified positions and velocities. Count a sensitivity if the three-sample run is broken. Counts overlap. This is a local geometric test, not a complete alternative possession.

| Signal | Fresh openings | Expiries |
|---|---:|---:|
| Eligible changes | 915 | 797 |
| Handler sensitive | 415 | 363 |
| Receiver sensitive | 398 | 304 |
| At least one defender sensitive | 574 | 513 |
| Multiple defenders sensitive | 102 | 0 |
| No tested individual changed the run | 52 | 16 |
| Screener was receiver | 151 | 75 |
| During recorded handler drive | 267 | 261 |
| Within 0.20 s after any off-ball screen | 6 | 6 |

Of receiver-sensitive openings, 50 involved moving at least half a foot closer to the rim, 273 other movements and 75 displacements under half a foot. For expiries the counts were 117, 110 and 77. Sensitive defenders moved toward the receiver's prior position, away or changed that distance by at most half a foot in 64/359/256 defender-opening pairs and 227/68/218 defender-expiry pairs. This does not identify defensive assignments or prove cuts, recovery intent or causal credit.

## Reproduction and private validation

Run the following commands in a clean source folder. DATA is the authorized seven-game directory from PT1. PRIVATE must be a new folder outside published paths.

```sh
python -m pip install .
python scripts/wait_study.py
python -m second_look.screens.decision docs/study_b/pass-demo.json pause.html --illustrative --pause 12
python scripts/wait_study.py --data DATA --private PRIVATE
```

The default study command checks the saved report and pinned files. The data command verifies inputs and recomputes all fields. Remove the private flag to skip packet generation. To select your own fastest-pressure pauses, run `python -m second_look.screens.decision clips.json queue.html --budget 10`. Use the example schema with ten roles, 25 Hz consecutive left-half coordinates in feet, at least 26 pre-pass samples per clip, and optional target S, A, B or C for a known terminating completion. Use `--method close` for nearest-gap closing speed. The teaching mode reveals the same observed continuation regardless of choice. Its 50-draw display tests three-sample eligibility at the pause with 0.5 ft standard deviation per axis, separate from the study's player-specific errors.

### Independent review protocol

The original five ranked queues plus the seeded random queue yield 254 distinct cases in seven packets after removing overlaps. The later pressure benchmark stays outside this panel. All generated pages contain private positions. Keep the key and debrief inaccessible to reviewers and allow only authorized, previously unexposed reviewers to use the corresponding review.html locally.

1. Have two separate basketball reviewers independently assess the same anonymized prefixes without outcomes or model overlays. Record eligibility and prior exposure separately. Exclude previously assisted raters for affected material.
2. For each pause choose the pass, hold or unsure. Separately mark whether each receiver could take a direct pass and release a shot before pressure. Use Unsure when ambiguous. Mark Yes for discussion if a staff discussion of the passing decision would be useful, No otherwise, or Unsure. Save each complete first-response file separately before closing. The page locks selections in memory. Reloading resets the page, so a custodian must preserve original responses.
3. After both sets are locked, run `python scripts/review_wait.py PRIVATE/GAME/key.json one.json two.json --independent` for each game. Attest only after checking independence. Archive all games, uncertain votes and overlapping membership. Compare raw agreement, Cohen's kappa and both-Yes yields per ten. A constant rating has undefined kappa. Do not treat matching the observed pass as correctness.
4. Only then inspect debrief.html. No independent answers or agreement estimates are included. These ratings would assess reviewer preference and discussion value. The withheld model flags are compared only against definite matching receiver judgements. Report disagreements and uncertainty separately. The four ratings per play are dependent and the queue is selected. Unseen-game validation and elapsed review time remain separate questions.
