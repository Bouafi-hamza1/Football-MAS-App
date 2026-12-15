"""Football match simulated by cooperating/competing agents.

Referee   : owns the match state (clock, possession, score) and resolves duels.
Player    : decides an action (pass / dribble / shoot) or a defensive effort when the referee asks.
Coach     : adapts the team tactic from the score and the clock.
Commentator: turns events into text.
"""
from __future__ import annotations

from mas import Agent

TICKS_PER_MINUTE = 3
MATCH_MINUTES = 90
TACTICS = ("defensive", "balanced", "attacking")


def clamp(x: float, lo: float = 0.05, hi: float = 0.95) -> float:
    return max(lo, min(hi, x))


class PlayerAgent(Agent):
    role = "player"

    def __init__(self, name, team, position, attack, defense, goalkeeping=0.0):
        super().__init__(name)
        self.team, self.position = team, position
        self.attack, self.defense, self.goalkeeping = attack, defense, goalkeeping
        self.tactic = "balanced"

    def decide(self, zone: int, rng) -> str:
        if zone >= 4:
            return "shoot" if rng.random() < (0.65 if self.tactic == "attacking" else 0.5) else "pass"
        return "dribble" if rng.random() < 0.15 + 0.35 * self.attack else "pass"

    def defensive_effort(self) -> float:
        return self.defense + (0.05 if self.tactic == "defensive" else 0.0)

    def step(self, tick):
        for m in self.drain():
            c = m.content
            if m.performative == "inform" and "tactic" in c:
                self.tactic = c["tactic"]
            elif m.performative == "request" and c["kind"] == "attack":
                self.send(m.sender, "propose", duel=c["duel"], kind="attack",
                          action=self.decide(c["zone"], self.env.rng), skill=self.attack, who=self.name)
            elif m.performative == "request" and c["kind"] == "defend":
                skill = self.goalkeeping if self.position == "GK" else self.defensive_effort()
                self.send(m.sender, "propose", duel=c["duel"], kind="defend", skill=skill, who=self.name)


class CoachAgent(Agent):
    role = "coach"

    def __init__(self, name, team, players):
        super().__init__(name)
        self.team, self.players, self.tactic = team, players, "balanced"

    @staticmethod
    def choose(minute: int, my_goals: int, their_goals: int) -> str:
        if my_goals < their_goals and minute >= 45:
            return "attacking"
        if my_goals > their_goals and minute >= 70:
            return "defensive"
        return "balanced"

    def step(self, tick):
        for m in self.drain():
            if m.performative == "inform" and "score" in m.content:
                s = m.content["score"]
                new = self.choose(m.content["minute"], s[self.team], s["away" if self.team == "home" else "home"])
                if new != self.tactic:
                    self.tactic = new
                    for p in self.players:
                        self.send(p, "inform", tactic=new)
                    self.send("commentator", "inform", text=f"{m.content['minute']}' {self.team} coach switches to {new} tactic")


class CommentatorAgent(Agent):
    role = "commentator"

    def __init__(self):
        super().__init__("commentator")
        self.lines: list[str] = []

    def step(self, tick):
        for m in self.drain():
            self.lines.append(m.content["text"])


class RefereeAgent(Agent):
    role = "referee"

    def __init__(self, squads: dict):
        super().__init__("referee")
        self.squads = squads                       # team -> {"GK": [...], "outfield": [(name, position)]}
        self.score = {"home": 0, "away": 0}
        self.possession, self.zone = "home", 1
        self.stage, self.duel_id, self.replies, self.duel_team = "idle", 0, {}, None
        self.stats = {"shots": {"home": 0, "away": 0}, "fouls": 0, "possession_ticks": {"home": 0, "away": 0}}
        self.finished, self.last_report = False, 0

    @property
    def minute(self) -> int:
        return self.env.tick // TICKS_PER_MINUTE

    def _say(self, text):
        self.send("commentator", "inform", text=f"{self.minute}' {text}")

    def _other(self, t):
        return "away" if t == "home" else "home"

    def _carrier(self):
        weights = {"DEF": 5, "MID": 4, "FWD": 1} if self.zone <= 1 else (
            {"DEF": 1, "MID": 5, "FWD": 3} if self.zone == 2 else {"DEF": 0.2, "MID": 3, "FWD": 6})
        pool = self.squads[self.possession]["outfield"]
        return self.env.rng.choices([n for n, _ in pool], [weights[p] for _, p in pool])[0]

    def _start_duel(self):
        self.duel_id += 1
        self.replies = {}
        carrier = self._carrier()
        # defender is the goalkeeper only when the attacker is in the box and may shoot: ask both options
        opp = self.squads[self._other(self.possession)]
        defender = self.env.rng.choice([n for n, _ in opp["outfield"]])
        gk = opp["GK"][0]
        self.expected = {carrier, defender, gk}
        self.carrier, self.defender, self.gk = carrier, defender, gk
        self.send(carrier, "request", kind="attack", duel=self.duel_id, zone=self.zone)
        self.send(defender, "request", kind="defend", duel=self.duel_id)
        self.send(gk, "request", kind="defend", duel=self.duel_id)

    def _resolve(self):
        rng, team = self.env.rng, self.possession
        att = self.replies[self.carrier]
        action, a = att["action"], att["skill"]
        d = self.replies[self.defender]["skill"]
        if action == "shoot":
            self.stats["shots"][team] += 1
            g = self.replies[self.gk]["skill"]
            if rng.random() < clamp(0.14 + 0.35 * (a - g), 0.03, 0.6):
                self.score[team] += 1
                self._say(f"GOAL for {team}! scored by {self.carrier}  ({self.score['home']}-{self.score['away']})")
                self.possession, self.zone = self._other(team), 1
            else:
                self._say(f"{self.carrier} ({team}) shoots, saved/missed")
                self.possession, self.zone = self._other(team), 0
            return
        p = clamp((0.62 if action == "pass" else 0.42) + 0.5 * (a - d))
        if rng.random() < p:
            self.zone = min(4, self.zone + 1)
        elif action == "dribble" and rng.random() < 0.2:
            self.stats["fouls"] += 1
            self._say(f"foul by {self.defender} on {self.carrier}")        # possession kept, zone kept
        else:
            self.possession, self.zone = self._other(team), max(0, 3 - self.zone)

    def step(self, tick):
        for m in self.drain():
            if m.performative == "propose" and m.content["duel"] == self.duel_id:
                self.replies[m.content["who"]] = m.content
        if self.finished:
            return
        if self.minute >= MATCH_MINUTES:
            self.finished = True
            self._say(f"FULL TIME {self.score['home']}-{self.score['away']}")
            return
        self.stats["possession_ticks"][self.possession] += 1
        if self.minute - self.last_report >= 15:
            self.last_report = self.minute
            for t in ("home", "away"):
                self.send(f"coach_{t}", "inform", score=dict(self.score), minute=self.minute)
        if self.stage == "idle":
            self._start_duel()
            self.stage = "waiting"
        elif self.stage == "waiting" and self.expected <= set(self.replies):
            self._resolve()
            self.stage = "idle"
