"""Offline adapter for authorized, user-supplied Study B files. No acquisition."""

import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from rotate.screens.events import classify_picks
from rotate.screens.measure import assign_matchups, distance, help_state, load_params
from rotate.screens.models import CONTEXT, help_measures
from rotate.screens.summary import Rows

FT_TO_M = 0.3048


def positions(directory, game_id, aliases, needed, clocks=None):
    frames = {}
    with gzip.open(
        directory / f"{game_id}_tracking_data.jsonl.gz", "rt", encoding="utf8"
    ) as stream:
        for line in stream:
            frame = json.loads(line)
            i = frame["frameIdx"]
            if i not in needed:
                continue
            if i in frames:
                raise ValueError("Repeated tracking frame")
            players = {}
            for p in frame["homePlayers"] + frame["awayPlayers"]:
                key = str(p["playerId"])
                key = aliases.get(key, key)
                if key in players:
                    raise ValueError("Duplicate player")
                x, y, _ = p["xyz"]
                if not all(
                    type(v) in (int, float) and math.isfinite(v) for v in (x, y)
                ):
                    raise ValueError("Invalid coordinate")
                # Preserve the reference adapter's round trip for boundary comparisons.
                xy = tuple(
                    ((v * FT_TO_M + o) - o) / FT_TO_M for v, o in [(x, 14.0), (y, 7.5)]
                )
                players[key] = (xy, p.get("isDetected") == 1)
            frames[i] = players
            if clocks is not None:
                clocks[i] = (frame["period"], frame["wallClock"])
    return frames


def measure_game(directory: Path, aliases: dict[str, str]) -> Rows:
    game_id = directory.name
    params = load_params()
    events = json.loads((directory / f"{game_id}_dynamic_events.json").read_text())
    if any(
        str(e["gameId"]) != game_id
        for events_table in events.values()
        for e in events_table
    ):
        raise ValueError("Mixed game IDs")
    offsets = params["measured_offsets_frames"]
    primary = str(params["t_star_frames"])
    hoop_ft = params["hoop_from_centre_m"] / FT_TO_M

    def canon(value: Any) -> str:
        return aliases.get(str(value), str(value))

    picks = classify_picks(events, params["rim_distance_ft"])
    chances = {c["id"]: c for c in events.get("chances", [])}
    provider: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for match in events.get("matchups", []):
        provider[match["chanceId"]].append(match)
    needed = {p.pick["frame"] + o for p in picks for o in offsets}
    frames = positions(directory, game_id, aliases, needed)

    rows: Rows = []
    for index, item in enumerate(picks):
        pick, f0 = item.pick, item.pick["frame"]
        row: dict[str, Any] = {
            "game": game_id,
            "pick_id": pick["id"],
            "chance_id": pick["chanceId"],
            "next_class": item.next_class,
            "scr_def_type": pick["scrDefType"],
            "bhr_def_type": pick["bhrDefType"],
            "location_type": pick["locationType"],
            "frames_to_next": None if item.next_frame is None else item.next_frame - f0,
            "frames_to_first_pass": (
                None if item.first_pass_frame is None else item.first_pass_frame - f0
            ),
            "def_team": pick["defTeamId"],
            "off_team": pick["offTeamId"],
            "usable": False,
            "states": {},
        }
        rows.append(row)
        chance, start = chances.get(pick["chanceId"]), frames.get(f0)
        if chance is None or not start:
            row["reason"] = "no chance row or empty tracking frame at the pick"
            continue
        offense = [canon(i) for i in chance["offPlayerIds"]]
        defense = [canon(i) for i in chance["defPlayerIds"]]
        handler, screener = canon(pick["ballhandlerId"]), canon(pick["screenerId"])
        handler_def, screener_def = (
            canon(pick["ballhandlerDefId"]),
            canon(pick["screenerDefId"]),
        )
        if (
            len(offense) != 5
            or len(defense) != 5
            or not all(i in start for i in offense + defense)
            or handler not in offense
            or screener not in offense
            or handler_def not in defense
            or screener_def not in defense
            or handler_def == screener_def
            or handler == screener
        ):
            row["reason"] = (
                "lineup or pick roles not resolvable in tracking at the pick"
            )
            continue
        attackers = [i for i in offense if i not in (handler, screener)]
        defenders = [i for i in defense if i not in (handler_def, screener_def)]
        side = -1.0 if sum(start[i][0][0] for i in offense + defense) < 0 else 1.0
        hoop = (side * hoop_ft, 0.0)
        assigned: dict[str, str] = {}
        for match in provider[pick["chanceId"]]:
            if match["startFrame"] <= f0 <= match["endFrame"]:
                assigned[canon(match["defPlayerId"])] = canon(match["offPlayerId"])
        matchups, from_provider = assign_matchups(
            defenders, attackers, {i: start[i][0] for i in offense + defense}, assigned
        )
        row.update(usable=True, provider_matchup=from_provider)
        for offset in offsets:
            at = frames.get(f0 + offset)
            if not at or not all(i in at for i in offense + defense):
                continue
            state = help_state(
                {i: at[i][0] for i in offense + defense},
                matchups,
                screener,
                hoop,
                params["paint_radius_ft"],
            )
            state["detected"] = all(at[d][1] and at[o][1] for d, o in matchups.items())
            row["states"][str(offset)] = state
        everyone = offense + defense
        xy0 = {i: start[i][0] for i in everyone}
        row["frame"], row["side"] = f0, side
        row["pairs"] = {attacker: defender for defender, attacker in matchups.items()}

        later = frames.get(f0 + int(primary))
        if primary not in row["states"] or later is None:
            continue
        xy1 = {i: later[i][0] for i in everyone}
        # Contract B3: defender-side help and attacker relocation, plus ids for season context.
        row["help"] = help_measures(xy0, xy1, matchups, handler, screener, hoop)
        row["roles_ids"] = {
            "handler": handler,
            "screener": screener,
            "attackers": attackers,
        }
        # Contract B5: the same measures at other offsets and under nearest-only pairing.
        variants = {}
        for other in params["sensitivity_frames"]:
            frame_at = frames.get(f0 + other)
            if frame_at and all(i in frame_at for i in everyone):
                moved_xy = {i: frame_at[i][0] for i in everyone}
                variants[str(other)] = help_measures(
                    xy0, moved_xy, matchups, handler, screener, hoop
                )
        row["help_variants"] = {
            k: {"HELP": v["HELP"], "RELOC": v["RELOC"]} for k, v in variants.items()
        }
        row["handler_hoop_ft"] = distance(xy0[handler], hoop)

    return rows


def _season_totals(
    path: Path, columns: tuple[str, ...], aliases: dict[str, str]
) -> dict[str, dict[str, float]]:
    """Per canonical player: the total row when present, else the sum of team rows."""
    by_id: dict[str, list[dict[str, str]]] = defaultdict(list)
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            by_id[row["player_id"]].append(row)
    out: dict[str, dict[str, float]] = defaultdict(lambda: dict.fromkeys(columns, 0.0))
    for player, rows in by_id.items():
        totals = [r for r in rows if r["team_name"] == "total"]
        for row in totals or rows:
            for column in columns:
                out[aliases.get(player, player)][column] += float(row[column] or 0)
    return dict(out)


def load_context(directory: Path, aliases: dict[str, str]) -> dict[str, Any]:
    """Season volume rates per player, with league medians for players that are absent."""

    picks = _season_totals(
        directory / "acb_picksaggregates_20252026.csv",
        (
            "handler_total_picks",
            "handler_pass_to_other",
            "screener_total_picks",
            "screener_shot_taken",
        ),
        aliases,
    )
    shots = _season_totals(
        directory / "acb_shotsaggregates_20252026.csv",
        ("three_attempts", "possessions_played"),
        aliases,
    )

    def rate(
        table: dict[str, dict[str, float]], top: str, bottom: str, scale: float
    ) -> dict[str, float]:
        return {
            p: scale * v[top] / v[bottom] for p, v in table.items() if v[bottom] > 0
        }

    rates = {
        "handler_pass_out_rate": rate(
            picks, "handler_pass_to_other", "handler_total_picks", 1.0
        ),
        "screener_shot_rate": rate(
            picks, "screener_shot_taken", "screener_total_picks", 1.0
        ),
        "spacer_three_rate": rate(shots, "three_attempts", "possessions_played", 100.0),
    }
    return {
        "rates": rates,
        "median": {k: float(np.median(list(v.values()))) for k, v in rates.items()},
    }


def attach_context(rows: Rows, context: dict[str, Any]) -> dict[str, int]:
    """Add season context to rows in place; returns the number of imputed values per variable."""
    imputed = dict.fromkeys(CONTEXT, 0)
    rates, median = context["rates"], context["median"]

    def value(name: str, player: str) -> float:
        if player in rates[name]:
            return float(rates[name][player])
        imputed[name] += 1
        return float(median[name])

    for row in rows:
        if "roles_ids" not in row:
            continue
        ids = row["roles_ids"]
        row["handler_pass_out_rate"] = value("handler_pass_out_rate", ids["handler"])
        row["screener_shot_rate"] = value("screener_shot_rate", ids["screener"])
        row["spacer_three_rate"] = max(
            value("spacer_three_rate", a) for a in ids["attackers"]
        )
    return imputed


def prepare(directory: Path) -> Rows:
    """Read only explicitly listed games. Context and alias CSVs live at the root."""
    games = json.loads((directory / "games.json").read_text())
    if (
        not isinstance(games, list)
        or not games
        or not all(isinstance(k, str) and k.isascii() and k.isdigit() for k in games)
        or len(games) != len(set(games))
    ):
        raise ValueError("Expected distinct numeric game strings")
    rows = []
    combined = {}
    for game in sorted(games):
        folder = directory / game
        path = folder / "player_id_aliases.csv"
        if not path.exists():
            path = directory / "player_id_aliases.csv"
        with path.open(newline="") as f:
            aliases = {
                r["player_id"]: r["canonical_player_id"] for r in csv.DictReader(f)
            }
        if any(k in combined and combined[k] != v for k, v in aliases.items()):
            raise ValueError("Conflicting aliases across games")
        combined.update(aliases)
        rows.extend(measure_game(folder, aliases))
    context = load_context(directory, combined)
    if not all(math.isfinite(v) for v in context["median"].values()):
        raise ValueError("Missing rate denominators")
    attach_context(rows, context)
    return rows
