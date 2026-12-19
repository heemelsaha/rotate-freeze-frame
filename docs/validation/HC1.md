# The hidden cost of help defence

[Try the offline reviewer](../help.html) · [Measurement plan](../experiment_contracts/HC1.md) · [Aggregate results](../../help-results.json)

This report is the original pilot. See [the seven-game extension](seven.md) for the current findings.

## What did the helper leave behind?

In development game 114243, 135 SkillCorner picks produced 82 windows. The existing
selection removed 34 nonterminal cases and 19 with a qualifying event at or before
two seconds. A qualifying event is a shot, turnover or non-shooting foul. A pass
could already have occurred. The target population therefore favours slower actions.
The five offensive and five defensive positions are measured in feet at 25 Hz.
The three off-ball matchups come from the initial provider assignment where available,
otherwise from the existing distance-based fallback.

At one second, take the larger reduction in each off-ball defender's distance to
the handler or screener. Hold each target at its one-second location for both
distances so the target cannot earn credit for moving toward the defender.
The unique leader must close at least two feet. This selected 61 screens.
Twenty-one fell short and none tied. Keep the original matchup throughout.

For attacker A at time t let g(t) be the minimum distance to any of the five
defenders. Flag A when g(1) − g(0) ≥ 2 ft. Use the same rule on the other two
off-ball attackers. Count each screen once on the first side and twice on the second.

| At one second | Flags | Rate |
|---|---:|---:|
| Helper's original matchup | 36 / 61 | 59.0% |
| Other off-ball matchups | 36 / 122 | 29.5% |

This is a within-game description. The two comparison observations share each play.
The largest inward movement may mechanically select an outward gap. The attacker
can move too. We cannot separate those effects, infer tactical switches, establish
who was responsible, or infer shot value. The unobserved alternative without help
is unknown. This game informed development. No population inference or independent
human validation is claimed.

## Following the gap

The distance to the original helper alone grew by at least two feet in 37 cases.
In 34 both definitions flagged. Three qualified only for the original pair and
two only for the nearest defender. The starting distances themselves can differ.
A teammate was strictly closer than the helper on 11 of 61 screens at one second.

For each of the 36 nearest-defender flags, watch the next second. Eleven fell
below the growth threshold for three consecutive samples. Twenty-five windows
ended without a confirmed return. A gap may close briefly or reopen. At the last
sample 23 were above or at the cutoff. Across the 36 flags the average accumulated
time above or at the cutoff was 0.823 s in the following second, counting left
endpoints. This is neither time to first return nor total exposure beyond the clip.

## What changes the count?

| Help minimum | Gap minimum | Pause | Helper's matchup | Other matchups |
|---|---|---|---:|---:|
| 2 ft | 1 ft | 1.00 s | 47/61 | 52/122 |
| 2 ft | 2 ft | 1.00 s | 36/61 | 36/122 |
| 2 ft | 3 ft | 1.00 s | 26/61 | 19/122 |
| 2 ft | 2 ft | 0.88 s | 31/52 | 30/104 |
| 2 ft | 2 ft | 1.12 s | 40/64 | 38/128 |

The selected rate was higher in all nine combinations of 1, 2 and 3 ft thresholds
and both alternate pauses. These checks overlap. Reselecting at a different pause
changes eligibility, the helper and follow-up time. Among 72 provider-paired screens,
55 qualified and rates were 32/55 versus 31/110. No threshold is calibrated to
tracking error or coaching practice. The ten-game [freeze-frame study](FZ1.md)
uses a different question and denominator.

## Run the reviewer with your own sequences

Start with [the four invented clips](../study_b/help-demo.json). The [film guide](../study_b/film.md)
defines the ten roles and coordinate convention. Supply complete windows starting
at screen onset with stable roles, one observation every 40 ms and a minimum of
51 samples. Extra samples are ignored. Check clocks, data quality and eligibility
before import. Quality fields are validated for shape but do not select cases.

```python
import json
from pathlib import Path
from second_look import ExposureAudit

plays = json.loads(Path("docs/study_b/help-demo.json").read_text())
audit = ExposureAudit()
print(audit.evaluate(plays))
with Path("review.html").open("x") as page:
    page.write(audit.review(plays, illustrative=True))
```

For your own footage-derived tracking, omit illustrative=True. Playback runs at
half speed. The dashed vertical line is the selection time. The horizontal line
marks the nearest starting gap plus the threshold. The CSV uses seconds after
the selection for closure_s. A blank means no confirmed return or no initial flag.
Check status first. The list filter leaves the overall counts unchanged.
