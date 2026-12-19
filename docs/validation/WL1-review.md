# Independent passing-window review

## Custodian

Use only authorized reviewers and a private environment permitted for the tracking material. This package contains derived player positions. Keep it outside the public repository. The local folder is artifacts/local/window-lab/review. Give each reviewer access only to review.html. Withhold private-key.json, the analysis report, other answers and model outputs. The offline viewer has no network dependency. No answers are prefilled.

Recruit two basketball reviewers who did not develop the rules, see the model calls or review these examples previously. Record prior exposure and exclude affected cases from independent reliability claims. If independent review cannot be established, keep the panel pending. Use a separate adjudicator after both forms are locked. The same 200 clips appear in the same randomized order. Of these, 150 were sampled uniformly without replacement from the 551 fully followed sequences. The remaining 50 deliberately prioritize restored and then empty cases. Report the two groups separately.

## Reviewer instructions

Work alone. Orange H has the ball and attacks the left basket. S, A, B and C are teammates. Blue players defend. The replay shows 16 frames at 40 ms intervals, played at half speed. Pause or scrub as often as needed. Only player locations are available. You cannot infer body orientation or intent with certainty.

1. At frame 15, rate each orange teammate. For **pass**, can H get a direct pass to that player before a defender intervenes? For **shoot**, assuming the pass reaches them, would they have room and time for a normal catch and release? For **open**, would you call this an available direct catch-and-shoot option overall?
2. For **gap**, inspect the entire sequence. Was there any frame at which no teammate offered that option? A change of receiver alone does not establish a gap. Record the first such frame from 0 through 15 when identifiable. Leave timing blank if uncertain.
3. For **return**, was at least one option available at frame 15 after a gap? Mark N when there was no gap or the play ended empty. A brief recovery followed by another loss ends empty.
4. Use Y, N or ? for every question. Use ? when the display cannot support a decision. Never infer a missing judgement from another field.
5. Save answers frequently and before closing. The browser downloads a JSON file. Resume with the most recent saved file. Keep the final version private and send it to the custodian only through an approved channel.

## Analysis after lock

Keep original files immutable, record dates and reviewer identity separately, and hash each file before opening the debrief. Archive uncertain votes. An adjudicator can use a fresh copy of the viewer and the locked responses to resolve disagreements. Keep model outputs hidden until adjudication is complete. If a judgement remains uncertain, retain the question mark.

Run locally from the repository root after independently verifying eligibility. Supply two complete files for agreement, then optionally a third independently locked file for adjudication.

```sh
uv run --locked python scripts/window_review.py --independent A.json B.json
uv run --locked python scripts/window_review.py --independent A.json B.json adjudicated.json
```

Report usable and uncertain counts with agreement and Cohen’s kappa. The adjudicated comparison adds precision, recall, F1, timing error on mutually timed gaps, and simulation-frequency bins for supported receivers. Treat undefined metrics as unavailable. Agreement describes consistency among these reviewers on these tracking diagrams. It cannot validate the outcome of a pass that was never attempted.
