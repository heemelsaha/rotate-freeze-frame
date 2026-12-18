# ROTATE — The Freeze-Frame Problem

**How much does the pause button change what we see behind a ball screen?**

Freeze this illustration at one second. Defender **c** has stepped toward the action.
Let it run another second. Attacker **B** has cut away from where his defender started.
Which movement looks bigger now?

![Invented basketball play at one and two seconds. Blue help leads first, then orange relocation.](artifacts/figures/matchups.gif)

[Try the film room](https://heemelsaha.github.io/rotate-freeze-frame/film.html) · [Interactive story](https://heemelsaha.github.io/rotate-freeze-frame/) · [Full analysis](docs/validation/FZ1.md) · [Python example](docs/study_b/reuse.md)

Open `docs/film.html` offline. It opens blind. Make both calls and reveal the distances.
Play-02 reverses the first example. On Play-04, move the first pause to 0.88 seconds and watch the call change. All four plays are invented.
The [batch tool](docs/study_b/film.md) exports a review list and tests how the read changes
with the pause, the matchup and coordinate uncertainty.

## One play, three pauses

I measured the same **906 screens** from ten Liga ACB games at **1.00, 1.52 and 2.00 seconds**.
The players and the next event stay fixed. Only the time allowed for movement changes.

- **Help** measures how much ground an off-ball defender closes toward the handler or screener’s position at the pause.
- **Relocation** measures how much farther an attacker is from their defender’s starting spot than at the screen.

I kept the largest value for each across the three off-ball matchups. The two can come from different pairs.
These distances capture changes in spacing. An attacker can run a long arc around a defender's starting spot and register zero relocation.

## How often does the larger movement change?

**68 of 906 screens (7.5%)** switched between one and two seconds with a lead of more than
one foot at each pause. Help gave way to relocation 21 times. The reverse happened 47 times.
On 520 the same measure led twice. The other 318 were too close at one or both pauses and stayed in the denominator.

The second pause often settled a close call. Of 250 unclear at one second, 184 had a
clear lead at two seconds. Another 68 went from clear to unclear. These are separate
from the 68 reversals. Neither pause establishes who was responsible.

![Switches at three required margins. Any lead gives 203, over one foot gives 68 and over two feet gives 26.](artifacts/figures/freeze.png)

The game-resampled 95% interval for the 7.5% switch rate was 5.9–9.1%. The margin matters. The one-foot rule was set before this matched analysis. It has no verified coaching or tracking-error interpretation.

## Does the pause change the link to who shoots?

On **297** screens, the next event was a shot by someone outside the handler and screener.
I modelled that outcome against other qualifying events, adjusting for both movements, coverage,
screen location, starting geometry, season context and game.

Per five extra feet, help’s adjusted odds ratio went from **1.34 to 0.93**. Relocation’s went from
**1.33 to 1.26**. Did their relative association change? The paired estimate was **1.36**
(95% interval **0.985–2.041**). The interval includes 1, so **the primary question remains unresolved**.
The switch count above is a separate description of distances.

I fixed the [comparison](docs/experiment_contracts/FZ1.md) before fitting the matched sample and
refit all three pauses together in 2,000 whole-game resamples. All ten games had informed earlier work.
The earlier single-pause comparison used 999 screens at 1.52 seconds
and gave a relocation-to-help ratio of 1.23 (0.93–1.58).

## What to do in film review

Start with the 68 switches. Keep the 318 uncertain plays on a separate list. Mark the off-ball matchups at the screen. Pause at one second and again at two.
If the read changes, rewind through the pass and the next rotation. Check who covered the vacated space
before deciding who was responsible.

## Scope and limits

Only SkillCorner’s `opendata-basketball` release (commit `4bbed2e`) supplied tracking, events
and season context. Of 1,520 provider screens, 924 qualified at all three pauses. I excluded 18
with an event exactly at two seconds. The results omit quick finishes and include plays where the
pass had already happened. The matchups use provider assignments with a distance fallback.

This exploratory analysis cannot establish blame, defensive value or a reliable predictive gain.
Independent human review remains open. The animation uses invented positions.

## Run the toolkit

Use Python 3.12 from the project root.

```sh
python -m pip install . pytest
python scripts/example_timing.py
rotate-film docs/study_b/film-demo.json example-output
python scripts/audit.py
python -m pytest -q
node scripts/check_film.cjs
```

Open `example-output/review.html` locally. Use a new output directory for each run.
The tests and illustrated demo require no game data.

## Research scope

This distribution includes the measurement API, matching and game-resampling code, and [aggregate estimates](results.json). The audit checks published counts. Re-estimating the model requires separately prepared screen records and season covariates. The provider ingestion pipeline, tracking records and earlier simulation work are excluded.

With separately prepared study measurements, run `python scripts/refit.py /path/to/picks.json`. The script checks the three baseline fits and compares the matched output with the published estimates. The illustrative JSON exercises the film room only.

## Attribution

The study used SkillCorner basketball data. ROTATE code and original documentation are MIT licensed. AI assisted with coding, analysis checks and drafting. See [notices](THIRD_PARTY_NOTICES.md).
