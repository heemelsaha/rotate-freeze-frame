# The hidden cost of help defence · Seven games

[Open the reviewer](../help.html) · [Return to the story](../index.html)

The gap grew more often for the helper’s original attacker in **all seven games**.
The six additional games alone gave 169/310 (54.5%) versus 161/620 (26.0%).
They had already appeared in earlier research. This is an exploratory extension of
[the pilot](HC1.md), with no independent validation or change to the selection rule.

Of 1,036 picks, 604 had usable two-second windows. On 371 a unique off-ball defender
closed at least two feet toward the handler or screener by one second. A flag means
the attacker's distance to the nearest defender increased by at least two feet.
The two other attackers on each screen share the same play, so these observations
are dependent. Selecting the largest inward move can itself favour a larger gap.

| Game | Windows | Helper flags | Other flags | No sustained return | Timing changes / complete |
|---|---:|---:|---:|---:|---:|
| 114086 | 83 | 29/50 | 18/100 | 21/29 | 14/81 |
| 114099 | 85 | 26/49 | 26/98 | 20/26 | 20/82 |
| 114169 | 89 | 20/46 | 23/92 | 11/20 | 10/87 |
| 179612 | 88 | 29/46 | 28/92 | 22/29 | 15/87 |
| 191313 | 94 | 39/66 | 36/132 | 24/39 | 14/92 |
| 188630 | 83 | 26/53 | 30/106 | 18/26 | 17/82 |
| 114243 | 82 | 36/61 | 36/122 | 25/36 | 13/79 |
| Pooled | 604 | 205/371 | 197/742 | 141/205 | 103/590 |

Start with the 141 flags without three consecutive frames below the threshold
by two seconds. Check passing lanes and whether a teammate rotated. These counts
measure space. They cannot establish intent, defensive error or points conceded.
Across 11 overlapping settings the pooled difference ranged from 16.2 to 32.6
percentage points. It stayed positive in every game at every setting.

## How much does the pause matter?

With a one-foot margin, 46 of 604 windows reversed movement leads between one and
two seconds. Moving each endpoint independently by up to three frames (120 ms)
gave 49 pairs. Fourteen windows lacked full support. Among the other 590, 103
changed category at least once (stable, unclear or reversal) and 30 were reversals
at every pair. These are different questions from the [ten-game study](FZ1.md),
which used a different population. Do not add their counts.

## Reproduce

With [the offline folder layout](../guide.html) and authorized local files, run
from the repository root with the package installed. Set DATA to the parent folder.

```sh
uv run python scripts/review_games.py "$DATA/114086" "$DATA/114099" "$DATA/114169" "$DATA/179612" "$DATA/191313" "$DATA/188630" "$DATA/114243" > review.json
uv run python scripts/audit.py review.json
```

Run `uv run python scripts/audit.py` alone to verify the published arithmetic.
In [the aggregate file](../../seven-games.json), each setting gives the movement
cutoff, gap cutoff (feet) and selection frame at 25 Hz. Its four counts are
selected screens, helper flags, other flags and helper flags without sustained return.
