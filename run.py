"""python run.py --home 0.7 --away 0.5 --seed 1 --commentary"""
import argparse
import json

from football.match import simulate_match

ap = argparse.ArgumentParser()
ap.add_argument("--home", type=float, default=0.6)
ap.add_argument("--away", type=float, default=0.6)
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--commentary", action="store_true")
a = ap.parse_args()
res = simulate_match(a.home, a.away, a.seed)
if not a.commentary:
    res.pop("commentary")
print(json.dumps(res, indent=2))
