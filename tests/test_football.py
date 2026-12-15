import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from football.agents import CoachAgent  # noqa: E402
from football.match import simulate_match  # noqa: E402


def test_match_finishes_and_is_deterministic():
    a, b = simulate_match(seed=7), simulate_match(seed=7)
    assert a == b and a["finished"]
    assert a["commentary"][-1].endswith(f"FULL TIME {a['score']['home']}-{a['score']['away']}")


def test_goal_events_match_score():
    for seed in range(5):
        r = simulate_match(0.7, 0.5, seed)
        goals = sum(1 for l in r["commentary"] if "GOAL for" in l)
        assert goals == r["score"]["home"] + r["score"]["away"]
        assert abs(sum(r["possession_pct"].values()) - 100) < 0.2


def test_stronger_team_wins_more_often():
    wins = {"home": 0, "away": 0}
    for seed in range(40):
        s = simulate_match(0.8, 0.4, seed)["score"]
        if s["home"] != s["away"]:
            wins["home" if s["home"] > s["away"] else "away"] += 1
    assert wins["home"] > wins["away"]


def test_coach_logic():
    assert CoachAgent.choose(60, 0, 1) == "attacking"
    assert CoachAgent.choose(80, 2, 1) == "defensive"
    assert CoachAgent.choose(20, 0, 1) == "balanced"


def test_invalid_strength_and_api():
    with pytest.raises(ValueError):
        simulate_match(1.5, 0.5)
    from fastapi.testclient import TestClient
    from api import app
    c = TestClient(app)
    assert c.get("/api/match?home=0.6&away=0.6&seed=1").status_code == 200
    assert c.get("/api/match?home=2").status_code == 422
