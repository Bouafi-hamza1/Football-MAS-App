"""uvicorn api:app  ->  GET /api/match?home=0.7&away=0.5&seed=1"""
from fastapi import FastAPI, Query

from football.match import simulate_match

app = FastAPI(title="Football MAS")


@app.get("/api/match")
def match(home: float = Query(0.6, ge=0.1, le=0.9), away: float = Query(0.6, ge=0.1, le=0.9),
          seed: int = Query(0, ge=0)):
    return simulate_match(home, away, seed)
