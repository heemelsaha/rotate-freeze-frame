# Second Look · Competing-Risks Modeling of How Fast Passing Windows Close After a Ball Screen

A ball screen gets a teammate open. The ball handler can throw the pass now or hold the ball and see what else comes. Holding only pays off if something better turns up, so I wanted to know how often it does.

**[Watch the video](https://youtu.be/iuQ_VWE-7aU)**

I used SkillCorner's tracking data from seven Liga ACB games and followed every teammate after 692 ball screens. I timed how long each passing window stayed open, then asked four questions:

1. How long does the first window last?
2. When it closes, is anyone else open?
3. How often does a better option replace it?
4. Can a model say what will happen first in a game it has not seen?

![A real play at half speed. C is open from 0.28 to 0.40 seconds, A from 0.64 and B from 1.12.](docs/figures/play.gif)

*C is open in the corner from 0.28 to 0.40 seconds. Nobody is open again until A at 0.64, then B at 1.12. The handler passes to A at 1.80 and A makes the three. I chose this play because a new window opens, which is not the usual result.*

You can [make the call yourself](https://heemelsaha.github.io/second-look/decision.html) on four demo plays, or [step through them](https://heemelsaha.github.io/second-look/unthrown.html) frame by frame.

## What counts as open

Every 0.04 seconds I check each teammate against all five defenders. A passing window is open when three things are true:

- The nearest defender is more than six feet away.
- A direct pass gets there before any defender, given how each one is moving, can reach it.
- There is still time to catch and shoot before pressure arrives. I allow 0.8 seconds for the release.

A window opens or closes only after three checks in a row agree, so one noisy frame does not count.

The second test changes the answer. In the demo play called Cutoff, the corner shooter has more than eleven feet of space the whole time, but a defender is stepping into the passing lane. Switch the lane rule in the replay and his window lasts 0.40 seconds longer.

## What happened to the first window

![Bars for 664 first openings. At 0.60 seconds, 415 were still open, 51 had closed with someone else open, 101 had closed with nobody open and 97 were not known.](docs/figures/openings.svg)

*Each bar is the same 664 plays. "Not known" means a pass or another event ended the wait first.*

Of the 692 plays, 664 had an opening. Most were still there 0.60 seconds later. On 152 the window closed first, and on 101 of those nobody else was open when it did.

A pass came first on 79 plays. Once the ball leaves the handler's hands, I cannot see how long the window would have lasted. Dropping those plays would bias the answer, and so would calling them closed. A competing-risks model treats a pass as its own way for the wait to end.

I could follow 136 of the 152 closures for the full 0.60 seconds. By then 73 had no option left and 20 had a new one. Only six of the new ones gave the shooter at least 0.10 seconds more without a worse passing lane.

## What the models add

**How often a new option appears.** A Bayesian competing-risks model puts it at 16.1% of closures, with a 95% range of 4.8% to 34.5% for a similar game. Seven games leave a lot of uncertainty.

**What happens first.** I held out one game at a time and predicted it from the other six. A regression with five inputs beat the Bayesian model in all seven (log loss 0.913 against 0.969, lower is better). I use the regression to forecast and the Bayesian model for the range.

**Which clips to watch.** With ten clips from each game, ranking by time to pressure found 46 closing windows in 70 clips. Ranking by advantage chains, where one teammate's window leads to another's, found 16.

**What did not work.** None of my models predicted points better than the average of the other games. I cannot say what a missed pass was worth.

## Using it

An analyst can sort a game's ball screens by time to pressure, pause each clip at the opening and ask the player what they saw. The replay then shows who was open and for how long.

A closed window does not mean the handler was wrong. The model knows where players are and how they are moving. It does not know who can shoot, what the play call was or what a different pass would have led to. I also studied all seven games while building it, so it still needs a test on new ones. It is sensitive to tracking error too. On the 69 plays I flagged early for losing every option, adding simulated error brought the flag back only 56.5% of the time.

## Run it

The project uses [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python and every package.

```sh
git clone https://github.com/heemelsaha/second-look.git
cd second-look
uv sync
uv run second-look-pass docs/study_b/pass-demo.json review.html --illustrative
uv run second-look-decide docs/study_b/pass-demo.json pause.html --illustrative --pause 12
uv run second-look-review docs/study_b/pass-demo.json --forecast expanded
```

Open `review.html` for the replay and `pause.html` for the pass-or-hold exercise.

These check the published results without the tracking data:

```sh
uv run python scripts/wait_study.py
uv run python scripts/outlet_study.py
uv run python scripts/race_study.py
uv run python scripts/pass_study.py
uv run python scripts/reliability_study.py
```

Add `--data DATA` to rebuild them from the SkillCorner files. `uv run python scripts/readme_figures.py --data DATA` redraws both figures. The [folder layout](https://github.com/heemelsaha/second-look/blob/main/docs/reproduction.md) is documented.

For your own tracking, `second-look-import` turns a CSV in feet or metres into a clip that every command can read. The [format](docs/validation/RS1.md#use-with-local-clips) and the [Python functions](docs/validation/OR1.md) are short.

The full methods are in [windows](docs/validation/PT1.md), [waiting](docs/validation/WT1.md), [other options](docs/validation/LO1.md), [models](docs/validation/BR1.md) and [tracking error](docs/validation/RS1.md).

Tracking data © SkillCorner, not included here. Code under the [MIT licence](LICENSE.md).
