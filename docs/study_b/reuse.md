# Compare two pauses on one screen

The [runnable example](../../scripts/example_timing.py) reads only the invented court in the
interactive story. No data download, graphics engine or trained policy is required.

```sh
export PYTHONPATH="$PWD/src"
python scripts/example_timing.py
python scripts/example_timing.py --margin 3
```

At one second help leads by 2.3 feet. At two seconds relocation leads by 5.1 feet.
The first pause is unclear under the three-foot rule. The paper uses one foot.

## Use the Python interface

```python
from second_look.screens.timing import compare_pauses

start = dict(H=(0, 0), S=(0, 1), a=(10, 0), A=(11, 0), b=(13, 1), B=(14, 1), c=(7, 8), C=(8, 8))
first = start | {"a": (7, 0)}
last = first | {"B": (20, 1)}
result = compare_pauses(
    start,
    first,
    last,
    handler="H",
    screener="S",
    matchups={"a": "A", "b": "B", "c": "C"},
    margin_ft=1,
)
assert result.switched is True
```

Use consistently oriented positions in feet and fixed defender-to-attacker assignments.
Only the eight players needed by the two measures appear in this minimal example.
The interactive illustration shows all ten. A tie or lead no greater than the margin
returns `None` for the switch. Preserve those cases in aggregate denominators.
The function measures one screen. It cannot estimate the association with shooting.

## Earlier single-pair example

From the repository root, run the example with Python 3.12 and uv. It uses invented positions and requires no tracking download.

```sh
uv run --locked --extra analysis python scripts/example_offball.py
```

The [example](../../scripts/example_offball.py) prints `6.6 7.2` feet. The defender closed 6.6 feet on the screener’s final spot. The attacker gained 7.2 feet relative to the defender’s original spot.

## Adapt the example

Supply two dictionaries of player IDs to (x, y) coordinates in feet with the same origin and orientation. Use the pick and the frame 38 samples later at 25 Hz. Supply defender-to-attacker assignments fixed at the pick. In the study there are three such pairs. The handler and screener are separate IDs.

- Hold each target’s later position fixed while comparing the defender’s two positions. Take the larger gain toward handler or screener. This measures movement toward the action even if the defender never intended to help.
- Hold the defender’s starting position fixed while comparing the attacker’s two positions. A stationary attacker scores zero even when the defender leaves.
- Inspect `per_attacker` before taking the two maxima. The attacker with the most relocation can be guarded by a different defender from the biggest helper.

The [implementation](../../src/rotate/screens/models.py) returns signed distances. It cannot infer intent, shot quality or instantaneous separation. Its second frame makes it unsuitable as an input for predictions at the screen.

## What the comparison adds

[FIBA’s coaching manual, section 1.2.2](https://assets.fiba.basketball/image/upload/documents-corporate-wabc-coaching-manual-level-3-eng.pdf#page=98) describes defensive options against on-ball screens. [Franks and colleagues](https://arxiv.org/abs/1405.0231) study spatial defence and uncertainty in inferred matchups. ROTATE takes the initial assignment as an input and checks sensitivity to alternative pairing. An assignment error can change both movement measures. Neither pairing scheme establishes who was supposed to rotate.

A growing gap between two players can arise from either player moving. A coverage label describes the two screen defenders. ROTATE holds different points fixed to measure the two movements away from the screen, then includes both in the same model. The follow-up splits shooter identity from shot type. This is a specific, reproducible comparison without a claim of priority.
