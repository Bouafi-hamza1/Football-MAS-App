from __future__ import annotations

from mas import Environment

from .agents import (TICKS_PER_MINUTE, MATCH_MINUTES, CoachAgent, CommentatorAgent,
                     PlayerAgent, RefereeAgent)

FORMATION = ["GK"] + ["DEF"] * 4 + ["MID"] * 4 + ["FWD"] * 2          # 4-4-2


def _skill(rng, base, bias):
    return max(0.05, min(0.95, base + bias + rng.uniform(-0.08, 0.08)))


def simulate_match(home_strength: float = 0.6, away_strength: float = 0.6, seed: int = 0) -> dict:
    for s in (home_strength, away_strength):
        if not 0.1 <= s <= 0.9:
            raise ValueError("strength must be in [0.1, 0.9]")
    env = Environment(seed)
    squads, names = {}, {}
    for team, strength in (("home", home_strength), ("away", away_strength)):
        outfield, all_names = [], []
        for i, pos in enumerate(FORMATION):
            n = f"{team}_{pos}{i}"
            att = _skill(env.rng, strength, {"FWD": .1, "MID": 0, "DEF": -.1, "GK": -.3}[pos])
            dfn = _skill(env.rng, strength, {"FWD": -.1, "MID": 0, "DEF": .1, "GK": 0}[pos])
            gk = _skill(env.rng, strength, 0.1) if pos == "GK" else 0.0
            env.register(PlayerAgent(n, team, pos, att, dfn, gk))
            all_names.append(n)
            if pos != "GK":
                outfield.append((n, pos))
        squads[team] = {"GK": [f"{team}_GK0"], "outfield": outfield}
        names[team] = all_names
    ref = env.register(RefereeAgent(squads))
    com = env.register(CommentatorAgent())
    coaches = [env.register(CoachAgent(f"coach_{t}", t, names[t])) for t in ("home", "away")]
    env.run(MATCH_MINUTES * TICKS_PER_MINUTE + 3)
    tot = sum(ref.stats["possession_ticks"].values()) or 1
    return {"score": dict(ref.score), "shots": ref.stats["shots"], "fouls": ref.stats["fouls"],
            "possession_pct": {t: round(100 * v / tot, 1) for t, v in ref.stats["possession_ticks"].items()},
            "final_tactics": {c.team: c.tactic for c in coaches}, "commentary": com.lines,
            "finished": ref.finished}
