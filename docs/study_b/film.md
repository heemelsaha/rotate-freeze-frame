# Film room · a five-minute review

[Open the offline film room](../film.html) in its default blind view. Look at the three
off-ball pairs. Decide which distance leads at each pause, then reveal the measurements.
Try Play-02 for the opposite reversal and Play-04 for an uncertain read. Choose a pair
and follow its trail. Filtering changes the review list but leaves the selected play open.

On Play-04, select 0.88 s and 2.00 s in the timing grid after revealing the result.
The unclear first read becomes a help lead and the two pauses now agree. Reset to compare.
The grid shifts each default pause by up to three samples. Only 28 of 49 combinations
fit the illustrations. Disabled cells require unavailable frames.

All four examples are invented. Play-01 interpolates the story illustration onto a 25 Hz
grid. The others are constructed paths. None supplies evidence about the 906 observed screens.
The film room does not collect responses or replace the independent review.

## Run the batch tool

From the repository root, with Python 3.12, choose a new output directory.

```sh
python -m pip install .
python -m second_look.screens.film docs/study_b/film-demo.json artifacts/local/first-review
```

The command needs only the core install. Open `review.html` locally. The page makes no
network requests. Share only illustrations. A private review page contains every supplied
coordinate. The browser CSV uses the active sliders, filter and lead margin. The command's
`screens.csv`, `audit.json`, `stability.svg` and SHA-256 inventory use the original settings.

```python
import json
from pathlib import Path
from second_look import TimingAudit

plays = json.loads(Path("docs/study_b/film-demo.json").read_text())
audit = TimingAudit(timestamps=(1, 1.52, 2), margin_ft=1, fps=25)
review = audit.evaluate(plays, illustrative=True)
assert review.summary()["all"]["results"] == {"Reversal": 2, "Stable": 1, "Unclear": 1}
review.export_review(Path("example-review.html"))
```

## Adapt an approved input

Use the [JSON example](film-demo.json) as a schema. Supply an array of screens with unique
short alphanumeric IDs. Hyphens, underscores and periods may follow the initial letter or
digit. Each screen has a contiguous, equally sampled `frames` list starting at the screen.
Every frame maps ten fixed roles to [x, y] in feet. Put the origin at midcourt with the hoop
on the left. H handles, S screens, h and s defend them, and a–A, b–B and c–C are starting
matchups. Normalize orientation first. Use consistent lengths and sampling rates across a
batch. Reject or separately log incomplete screens before running. Never fill gaps by copying
frames. Record exclusions, assignments, game membership and original clocks outside the report.

Optional per-screen fields:

- `detected` lists one boolean per frame. True means all six off-ball players were detected.
- `max_error_ft` lists the largest reported position error over the players used at each frame.
- `pass_frames` lists zero-based pass offsets. Use an empty list only when absence is known.

Unknown fields fail validation. Omit unknown quality streams. Unknown quality never counts
as a pass. Quality subsets check frame zero and every requested pause. The no-pass subset
excludes passes through the last pause, inclusive. Each summary has its own denominator.
Provider-specific fields, IDs, permissions, event alignment and eligibility remain the
input owner's responsibility. The CLI never downloads tracking or opens evaluation splits.

## Interpret the output

**Who contributed?** Each frame retains both maxima followed by the help and relocation
distances for pairs a, b and c, in order. Identity comparisons preserve ties. Endpoint
reversals and within-pair reversals answer different questions. The summary counts a screen
once even if several pairs reverse. A change of contributor can coexist with a reversal
inside a pair. Neither establishes a defensive mistake.

**When did the read change?** The endpoints default to frames 25 and 50. Frame 38 is
another reported pause. Consecutive runs include both endpoints. Divide frame counts by
fps for sampled occupancy. The first reversal time is the onset of the new qualifying run
in seconds after the screen. Unclear frames separate runs and cannot satisfy the minimum
duration. Changes compare successive qualifying clear runs, even across an unclear interval.
The default sustained view requires three consecutive frames (120 ms at 25 Hz). The full
timeline has a one-frame minimum. The sampled onset is retrospective.

**Would the read survive a change of assumptions?** The smallest absolute endpoint
gap minus the required lead gives the clearance in feet. At exactly the margin the read
is unclear. The stress table compares endpoint labels under the following scenarios.

- Shift each pause independently by up to three frames. Preserve chronological order.
  Unsupported offsets stay unavailable. Supply three additional real frames after the
  last pause only if the action remains eligible throughout that interval.
- Reassign the same three attackers in all six permutations. These are sensitivity checks
  and need not represent plausible tactical matchups.
- Move the attackers radially toward or away from the original defender by up to the
  specified radius. These geometric scenarios can extend outside the playing area.
- Independently bound each position displacement by radius r. A distance changes by
  at most 2r, either movement by 4r and their gap by 8r. A gap farther than 8r from
  the nearest decision boundary certifies the label under that assumption. Failure
  to certify is inconclusive. The default 0.25 ft is illustrative.

A changed endpoint in any tested scenario gives **fragile**. A clear pair of endpoint
labels surviving all scenarios, with full timing support, the bound and both quality
checks, gives **stable**. Other cases stay **indeterminate**. This grade is separate
from the observed stable/reversal/unclear category. Neither is a confidence probability.
Use `--timestamps`, `--fps`, `--margin`, `--radius`, `--error-limit` and `--dwell`
to record different assumptions. No new fit, empirical replication or threshold
calibration is implied. The original [FZ1 contract](../experiment_contracts/FZ1.md) remains fixed.
