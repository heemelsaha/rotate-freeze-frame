# ROTATE — The Hidden Cost of Help Defence

**A defender leaves the corner to help on a ball screen. Who covers the corner now?**

[Open the interactive reviewer](https://heemelsaha.github.io/rotate-freeze-frame/help.html) · [Read the findings](docs/validation/HC1.md) · [Inspect the measurements](src/rotate/screens/exposure.py)

Play **Late**, then **Early**. Watch the same defender make exactly the same move.
At one second the corner attacker is 11.7 feet from the nearest defender in one
version and 4.5 feet away in the other. The difference is a teammate's rotation.
These four examples are invented. All game findings below use tracking data.

## What happened in a game?

I started with 135 ball screens in one SkillCorner Liga ACB development game.
I retained 82 with two full seconds before a qualifying event. This excludes quick finishes.
At one second I picked the off-ball defender who closed the most ground toward
the handler or screener. On 61 screens a single defender closed at least two feet.

I followed the attacker originally matched to that defender. Did the distance to
the nearest of **all five defenders** grow by at least two feet from the screen?

| Matchups on the same 61 screens | Flags | Rate |
|---|---:|---:|
| Helper's original attacker | 36 of 61 | 59.0% |
| Other two off-ball attackers | 36 of 122 | 29.5% |

The flag rate was twice as high for the helper's matchup in this game. In **11 of 36**
flagged cases the gap returned below the threshold for three straight frames
during the next second. The other **25** clips ended without a sustained return.
Start there in film review. Rewind and check the pass, the attacker's movement and
the next defender before drawing a conclusion.

The cutoff matters. One extra foot flags 47 of 61, while three feet flags 26.
The rate difference kept its direction across [11 settings](help-results.json).
These overlapping checks all use one game. Selecting the largest inward movement
can itself favour a widening gap. Movement alone cannot establish intent,
responsibility, shot quality or the causal cost of helping. Independent review is pending.

## Coaching application

In [the reviewer](https://heemelsaha.github.io/rotate-freeze-frame/help.html), choose **No sustained return**. Pause at the help frame and play forward. On **No-fill**, ask who could cover the corner, then replay **Early** to see what a different rotation would look like. Check the actual coverage call and passing lane with the staff before assigning responsibility. A flagged gap can be a deliberate trade.

## Does the pause matter?

A separate [timing study](docs/validation/FZ1.md) measured the same 906 screens across ten games at 1.00, 1.52 and 2.00 seconds. On **68 of 906** screens the larger movement switched between help and attacker relocation with a lead over one foot at both endpoints. The same measure led twice on 520 screens. The remaining 318 were unclear at one or both pauses.

The game-resampled interval for the switch rate was 5.9–9.1%. The relative association with shooter identity remained unresolved across 2,000 whole-game resamples (ratio 1.36, 95% interval 0.985–2.041). All ten games informed development. These movement comparisons cannot establish a causal effect.

![Illustrative screen at two pauses](artifacts/figures/matchups.gif)

[Try the blind timing exercise](https://heemelsaha.github.io/rotate-freeze-frame/film.html) · [Read the API guide](https://heemelsaha.github.io/rotate-freeze-frame/guide.html) · [Open the story](https://heemelsaha.github.io/rotate-freeze-frame/)

## Install and test

From the repository root with Python 3.12 and Node.js installed, use a fresh virtual environment.

```sh
python -m pip install . pytest
python -m rotate.screens.exposure docs/study_b/help-demo.json help.html --illustrative
rotate-film docs/study_b/film-demo.json example-output
rotate-batch docs/study_b/help-demo.json
python scripts/audit.py
python -m pytest -q
node scripts/check_film.cjs
node scripts/check_exposure.cjs
```

Use new output paths. Keep reports made from private coordinates local. The [input guide](docs/study_b/film.md) covers roles, clocks and measurement limits.

## Reproduce the studies

Use only authorized local data. The [reproduction guide](docs/reproduction.md) describes the game folder and season files.

```sh
python scripts/review_games.py /path/to/114243 --check-pilot
python scripts/refit.py /path/to/authorized-study
```

The pilot command verifies the [one-game results](help-results.json). The second refits the ten-game analysis and compares it with the [published estimates](results.json). The synthetic examples exercise the software separately.

## Attribution

Tracking and season data © SkillCorner. The data is excluded from this repository. Original code and documentation are MIT licensed. AI assisted with software, checks and drafting. See [notices](THIRD_PARTY_NOTICES.md) and [citation](CITATION.cff).
