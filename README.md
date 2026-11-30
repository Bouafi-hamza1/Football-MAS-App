# Football Match Simulation — Multi-Agent System

A football match played by autonomous agents: players decide actions, a referee resolves duels and keeps the score, coaches adapt tactics, and a commentator narrates. Exposed as a CLI and a REST API.

## Problem statement
Modelling a team sport requires decentralised decisions (players), shared rules (referee) and strategy adaptation (coaches), which is a natural fit for a multi-agent architecture.

## Objectives
- Represent players, coaches, referee and commentator as agents.
- Simulate 90 minutes deterministically from a seed.
- Adapt tactics from the score and clock.
- Report score, shots, fouls, possession and commentary.

## Technologies used
Python, FastAPI, custom agent framework (`mas/`), pytest

## System architecture
```
Referee ─request(attack)─► Carrier ─propose(action, skill)─► Referee
        ─request(defend)─► Defender / Goalkeeper ─propose(skill)─► Referee ─► resolve duel ─► Commentator
Referee ─inform(score, minute)─► Coaches ─inform(tactic)─► Players
```

## Implementation methodology
A duel is resolved when all replies arrive. Skills are generated from a team strength in [0.1, 0.9] with seeded noise. Passing, dribbling and shooting have different base probabilities adjusted by the attacker-defender skill gap.

## Algorithms explained
- Message-passing agent loop (FIPA-style performatives).
- Probabilistic duel resolution with clamped probabilities.
- Rule-based coach: attacking when trailing after 45', defensive when leading after 70'.

## Installation guide
```bash
git clone https://github.com/Bouafi-hamza1/football-mas-app.git
cd football-mas-app
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## How to run
```bash
python run.py --home 0.7 --away 0.5 --seed 1 --commentary
uvicorn api:app           # GET /api/match?home=0.7&away=0.5&seed=1
```

Run the tests with `python -m pytest -q`.

## Results and evaluation
5 tests pass (deterministic full match, goal events equal the score, the stronger team wins more often over 40 seeds, coach rules, API validation). The model is a simplified simulation, not calibrated on real football data.

## Future improvements
2D player positions and pitch visualisation, set pieces, player fatigue, learning agents (reinforcement learning), a web UI.
