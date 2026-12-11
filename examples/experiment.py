"""Baseline experiment: four random bots over many seeds.

Measures game dynamics and seat bias, and checks the engine invariants at every step.
Usage: PYTHONPATH=. python3 examples/experiment.py --games 200 --out results.json
"""

import argparse
import json
import math
import random
import statistics
from collections import Counter

from players import random_bot
from war.engine import TURN_CAP, legal_actions, new_game, step
from war.world import TERRITORIES

CARDS = len(TERRITORIES) + 2


def play(seed):
    rngs = [random.Random(f"{seed}:{seat}") for seat in range(4)]
    s = new_game(seed)
    stats = {"attacks": 0, "conquests": 0, "eliminations": 0, "trades": 0, "violations": 0}
    alive = 4
    while s.phase != "over":
        action = random_bot.choose(None, legal_actions(s), rngs[s.seat])
        nxt = step(s, action)
        stats["attacks"] += action["action"] == "attack"
        stats["conquests"] += nxt.phase == "occupy"
        stats["trades"] += nxt.trades - s.trades
        now_alive = len(set(nxt.owner))
        stats["eliminations"] += alive - now_alive
        alive = now_alive
        cards = len(nxt.deck) + len(nxt.discard) + sum(len(h) for h in nxt.hands)
        if cards != CARDS or (nxt.phase != "occupy" and min(nxt.armies) < 1):
            stats["violations"] += 1
        s = nxt
    stats.update(seed=seed, winner=s.winner, reason=s.reason, turns=s.turn,
                 seat_counts=[s.owner.count(seat) for seat in range(4)])
    return stats


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (centre - half, centre + half)


def summarize(runs):
    n = len(runs)
    winners = Counter(r["winner"] for r in runs)
    wins_by_seat = {seat: winners.get(seat, 0) for seat in range(4)}
    seat0 = wins_by_seat[0]
    lo, hi = wilson(seat0, n)
    return {
        "games": n,
        "reasons": dict(Counter(r["reason"] for r in runs)),
        "wins_by_seat": wins_by_seat,
        "seat0_win_rate": seat0 / n,
        "seat0_win_rate_95ci": [lo, hi],
        "turns_mean": statistics.mean(r["turns"] for r in runs),
        "turns_median": statistics.median(r["turns"] for r in runs),
        "attacks_mean": statistics.mean(r["attacks"] for r in runs),
        "conquests_mean": statistics.mean(r["conquests"] for r in runs),
        "eliminations_mean": statistics.mean(r["eliminations"] for r in runs),
        "trades_mean": statistics.mean(r["trades"] for r in runs),
        "invariant_violations": sum(r["violations"] for r in runs),
        "turn_cap": TURN_CAP,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=200)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--out")
    args = parser.parse_args()
    runs = [play(seed) for seed in range(args.start, args.start + args.games)]
    summary = summarize(runs)
    print(json.dumps(summary, indent=2))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"summary": summary, "runs": runs}, f)


if __name__ == "__main__":
    main()
