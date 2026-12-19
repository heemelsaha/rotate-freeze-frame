# [Selective review](validation/OR2.md)

# [Offensive resilience](validation/OR1.md)

[Reliability and forecasting](validation/RS1.md)

[The last outlet](validation/LO1.md)

[Bayesian estimates](validation/BR1.md)

[Pass or hold?](validation/WT1.md)

[The Pass That Never Happened](validation/PT1.md)

[Advantage Chains](validation/AC1.md)

[AW1 reproduction](validation/AW1.md) and [AW2 film review](validation/AW2.md) use seven games.

# Reproduce the two studies

The scripts read files you supply. They make no downloads. Use authorized SkillCorner Liga ACB inputs from the 2025–26 study release, revision 4bbed2e35e8fdd2cf083e8c8b280b3e5381a2c66, outside the repository. Keep the provider's frame numbers and centre-origin feet. Do not export private reports to a website.

## Seven games

Follow the [seven-game comparison](validation/seven.md) for the primary exposure analysis. Use the folder layout below for each authorized game.

## Original one-game pilot

Use a folder named for the game, such as 114243. It contains files named GAME_dynamic_events.json and GAME_tracking_data.jsonl.gz, with GAME replaced by the folder name, plus player_id_aliases.csv. The alias columns are player_id and canonical_player_id. Supply fully materialized gzip tracking.

Run `uv run python scripts/review_games.py /path/to/114243 --check-pilot`. The program checks the window exclusions, all 11 cutoff/time settings and the original-assignment subset against [help-results.json](../help-results.json). The pilot has 82 complete two-second screens. The timing grid uses a separate 79-screen subset with all 49 views.

For a new descriptive audit, pass one or more authorized game folders without the pilot flag. Each game is processed separately. The pooled rate weights screens equally. The equal-game rate gives each game the same weight. Neither validates a tactical label. Plays ending by frame 53 or missing the extra samples cannot enter the full grid. Gaps, period changes, out-of-bounds points and clock drift over 2 ms end a continuous sequence.

## Matched study

Create a parent directory containing the ten game folders and a games.json list of their distinct numeric names as strings. Only listed folders are read. Include acb_picksaggregates_20252026.csv and acb_shotsaggregates_20252026.csv at the parent level. The alias file may be shared at that level for the refit. Use the original season files and preserve event order.

Run `uv run python scripts/refit.py /path/to/parent`. The offline reader builds the fixed matchups, computes the help and relocation distances at each pause, adds season rates and checks the original baseline slopes. The refit uses [the fixed configuration](../configs/evaluation/fz1.json) and checks all aggregate fields against [results.json](../results.json) within a tolerance of 1e-6. An earlier prepared picks.json also works as input. A mismatch stops the command.

The published pilot was checked against its game. The new ten-game reader was exercised on invented inputs. Independent full-data replication of this distribution remains open.
