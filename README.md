# ROTATE · Competing-Risks Modeling of How Fast Passing Windows Close After a Ball Screen

**When the first passing window closes, is anyone else still open?**

[Track every option](https://heemelsaha.github.io/rotate-freeze-frame/#passing-windows). At 0.60 seconds, 25 of 478 plays with a confirmed option had already lost all options and recovered. Opening history failed to improve points prediction. [Reproduce the analysis and try rotate.analyze()](docs/validation/OR1.md).

[Forecast the next interruption](https://heemelsaha.github.io/rotate-freeze-frame/#interruptions) and [check tracking stability](docs/validation/OR2.md). History improved short-term interruption forecasts in all seven development games. Points prediction tied the training mean.

Watch the corner. A shooter has eleven feet of space, but a defender is moving across the passing lane. Would you throw it now or wait for the defence to shift again?

In the [offline exercise](https://heemelsaha.github.io/rotate-freeze-frame/decision.html), make your choice before revealing the next frames. Try Cutoff in the [replay](https://heemelsaha.github.io/rotate-freeze-frame/unthrown.html). Switch the lane rule at the same instant, then rewind. Orange circles attack and blue squares defend. All four examples use invented positions. The [study](https://heemelsaha.github.io/rotate-freeze-frame/) reports aggregate results from seven previously studied SkillCorner Liga ACB games.

## The last outlet

In [101 of 152 closures](https://heemelsaha.github.io/rotate-freeze-frame/#passing-windows) within 0.60 seconds, no teammate had a confirmed window at the instant of expiry. In 51, someone else was available. On 23 of 92 fully followed plays with no immediate option, a window was back by the deadline. A later pause can hide that interruption.

Those 92 plays averaged 0.72 points against 0.98 on the 44 with an immediate alternative. The adjusted gap of 0.19 is exploratory. [Methods](docs/validation/LO1.md).

## Can we trust the flag?

The [forecast](https://heemelsaha.github.io/rotate-freeze-frame/#forecast) checks how close another teammate is to qualifying and how rapidly the first option changes. At ten picks per game it found 40 losses in 70 clips against 33 for the earlier model. Log loss improved in all seven development folds. Scoring forecasts still lost to the training average.

Only 56% of early loss flags repeated under simulated offsets. A separate retrospective score estimates how often the flag survives perturbations. Use it to review sensitive plays. It cannot establish player intent. [Tests and reuse](docs/validation/RS1.md).

## What happens if the handler waits?

On 664 plays with a confirmed opening, 415 first openings lasted 0.60 seconds. Another 152 closed first. A pass began on 79 plays and another event ended 18 before we could observe continued waiting. Of the 136 closures with full follow-up, 73 left no confirmed option. Only 20 had a fresh replacement still available. Six offered at least 0.10 seconds more spare time without a worse lane score. These are observed sequences. We cannot infer what a different choice would have produced.

See [waiting, coverage, movement and film selection](docs/validation/WT1.md) for the denominators, uncertainty, shot outcomes and independent review protocol.

## What happens first?

The [Bayesian analysis](docs/validation/BR1.md) separates a closing window from a pass that ends the decision. Within 0.60 seconds, 79 plays reached a pass first and 18 reached another basketball boundary. The first event was observable on all 664 plays. What would have happened after an earlier pass remains unknown.

The model estimates a 16.1% fresh replacement rate among fully followed expiries, with a 4.8–34.5% range for a comparable game. A five-input regression beat the Bayesian first-event forecast in every held-out game (average log loss 0.9134 versus 0.9685, lower is better). Use the regression for an exploratory forecast and the probability ranges to understand group uncertainty. Neither grades the decision.

## What the film can tell us

Of 1,036 ball screens, 692 first screens qualified. We followed four potential receivers against all five defenders. A window requires space, a feasible direct path and enough estimated time for a catch and release. An advantage chain connects successive openings for different teammates.

* **46 of 206** plays with an expired opening and a known subsequent completed pass still went to the first player whose window expired. Thirteen had reopened. In 33 the model still said closed. Another 230 plays with an expiry lacked a known completed destination. A catch alone tells us little about the quality of the next shot.
* **15 of 161** links changed at both boundaries when we held one defender still. Use these clips to study rotations. The substitution cannot assign responsibility.
* **0 of 7** games saw lower prediction error when moving-lane chains were added to context, spacing and individual windows. The earlier fixed-lane version improved in six games. Both lost to the training average.

Use expiry to choose where to rewind. Check the passing angle, the next receiver and what the defence did. Avoid grading a decision from the flag.

## Try it locally

From the source directory in a fresh Python environment run these commands.

```sh
python -m pip install .
python scripts/reliability_study.py
rotate-review docs/study_b/pass-demo.json --forecast expanded
python -m rotate.screens.outlet docs/study_b/pass-demo.json
python -m rotate.screens.decision docs/study_b/pass-demo.json pause.html --illustrative --pause 12
python scripts/wait_study.py
python scripts/race_study.py --clips docs/study_b/pass-demo.json
python -m rotate.screens.unthrown docs/study_b/pass-demo.json review.html --illustrative
python scripts/pass_study.py
```

Open pause.html to make a decision and review.html to compare lane rules. For private clips, follow the example schema and omit the illustrative flag. The generated file embeds positions. Keep it private. The study command verifies the saved aggregates. Recompute with authorized local files using `python scripts/wait_study.py --data DATA` and `python scripts/pass_study.py --data DATA`. Rebuild the Bayesian analysis with `python scripts/race_study.py --data DATA`.

Read the [methods, negative results and replication instructions](docs/validation/PT1.md), [protocol and amendments](docs/experiment_contracts/PT1.md) and [fixed-lane comparison](docs/validation/AC1.md). Independent testing on new games remains pending.

## Earlier studies

The [Advantage Window](docs/validation/AW1.md) tested a single pause on 599 plays.
Of 1,506 open options, 253 had unknown outcomes. Among resolved options,
93.1% lasted with a positive forecast versus 45.1% otherwise. Accuracy was
86.2% versus 84.4% for always predicting persistence. The simple rule won on
the validation game. The [film benchmark](docs/validation/AW2.md) compared
five rankings, including pressure alone. These samples stay separate from AC1.

The separate [help-defence study](docs/validation/seven.md) observed gap
growth on 205/371 helper matchups versus 197/742 others. Of 205 flags, 141
had no sustained return. Its assignment rules do not define chains.

Tracking © SkillCorner. Competition data excluded. [MIT licence](LICENSE.md).
AI assisted with implementation, testing and drafting.
