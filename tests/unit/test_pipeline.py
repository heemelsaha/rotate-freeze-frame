import csv
import gzip
import json
from pathlib import Path

import pytest

from rotate.batch import long_csv, summarize
from rotate.measurement.screens import population
from rotate.screens.film import ROLES
from rotate.study import prepare

plays = json.loads(
    (Path(__file__).parents[2] / "docs/study_b/film-demo.json").read_text()
)


def test_long_format(tmp_path):
    p = tmp_path / "test.csv"
    with p.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["game", "screen", "frame", "role", "x", "y"])
        for i, frame in enumerate(plays[0]["frames"]):
            for k, (x, y) in frame.items():
                writer.writerow(["g", "one", i, k, -x * 0.3048, -y * 0.3048])
    data = long_csv(p, "m", "right")
    assert data["g"][0]["frames"][25]["a"] == pytest.approx(plays[0]["frames"][25]["a"])
    assert summarize(data)["games"]["g"]["results"] == {"Reversal": 1}
    with p.open("a") as f:
        f.write("g,one,0,H,0,1\n")
    with pytest.raises(ValueError, match="duplicated"):
        long_csv(p)


def test_games():
    a = summarize({"A": plays, "B": [plays[0]]})
    assert a["pooled_reversal_rate"] == 0.6 and a["equal_game_reversal_rate"] == 0.75
    assert a["games"]["A"]["full_support"] == 0
    with pytest.raises(ValueError):
        summarize({"A": plays * 2})
    with pytest.raises(ValueError):
        summarize({})


def fixture(root, g):
    d = root / g
    d.mkdir()
    pick = dict(
        gameId=g,
        id="pick" + g,
        frame=0,
        chanceId=g,
        scrDefType="show",
        bhrDefType="over",
        locationType="middle",
        defTeamId=2,
        offTeamId=1,
        ballhandlerId=0,
        screenerId=1,
        ballhandlerDefId=5,
        screenerDefId=6,
    )
    chance = dict(
        gameId=g, id=g, offPlayerIds=list(range(5)), defPlayerIds=list(range(5, 10))
    )
    event = dict(gameId=g, chanceId=g, startFrame=60, three=True, shooterId=3)
    matches = [
        dict(
            gameId=g,
            chanceId=g,
            startFrame=0,
            endFrame=55,
            defPlayerId=i + 5,
            offPlayerId=i,
        )
        for i in range(2, 5)
    ]
    (d / f"{g}_dynamic_events.json").write_text(
        json.dumps(
            dict(picks=[pick], chances=[chance], shots=[event], matchups=matches)
        )
    )
    with gzip.open(d / f"{g}_tracking_data.jsonl.gz", "wt") as f:
        for i, frame in enumerate(plays[0]["frames"]):
            people = [
                dict(playerId=j, xyz=frame[r] + [0], isDetected=1)
                for j, r in enumerate(ROLES)
            ]
            print(
                json.dumps(
                    dict(frameIdx=i, homePlayers=people[:5], awayPlayers=people[5:])
                ),
                file=f,
            )


def test_offline_pipeline(tmp_path):
    games = [str(i) for i in range(10)]
    for g in games:
        fixture(tmp_path, g)
    (tmp_path / "games.json").write_text(json.dumps(games))
    (tmp_path / "player_id_aliases.csv").write_text(
        "player_id,canonical_player_id\n0,11\n"
    )
    (tmp_path / "acb_picksaggregates_20252026.csv").write_text(
        "player_id,team_name,handler_total_picks,handler_pass_to_other,screener_total_picks,screener_shot_taken\n0,total,10,3,10,4\n"
    )
    (tmp_path / "acb_shotsaggregates_20252026.csv").write_text(
        "player_id,team_name,three_attempts,possessions_played\n2,total,2,100\n"
    )
    rows = prepare(tmp_path)
    assert len(rows) == 10 and rows[0]["provider_matchup"]
    assert rows[0]["handler_pass_out_rate"] == 0.3
    for i in (25, 38, 50):
        block, _ = population(rows, i)
        assert len(block) == 10 and all(r["next_class"] == "third_three" for r in block)
        assert (block[0]["HELP"] > block[0]["RELOC"]) == (i == 25)
    (tmp_path / "games.json").write_text('["../other"]')
    with pytest.raises(ValueError):
        prepare(tmp_path)


def test_review_pipeline(tmp_path):
    from rotate.review import review

    dirs = []
    for g in ["1", "2"]:
        fixture(tmp_path, g)
        directory = tmp_path / g
        (directory / "player_id_aliases.csv").write_text(
            "player_id,canonical_player_id\n"
        )
        path = directory / f"{g}_tracking_data.jsonl.gz"
        with gzip.open(path, "rt") as f:
            frames = [json.loads(row) for row in f]
        with gzip.open(path, "wt") as f:
            for i, frame in enumerate(frames):
                frame.update(period=1, wallClock=40 * i)
                print(json.dumps(frame), file=f)
        dirs.append(directory)
    result = review(dirs)
    assert result["timing"]["screens"] == 2
    assert result["timing"]["pooled_reversal_rate"] == 1
    assert result["exposure"]["1"]["hc1"]["provider"]["total"] == 1
    with pytest.raises(ValueError, match="Repeated"):
        review(dirs * 2)
