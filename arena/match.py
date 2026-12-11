"""Runs one match and returns its log records (docs/arena.md). Replays a log with no player calls."""

import json
import random

from players import random_bot
from players.view import view
from war.engine import SEATS, legal_actions, new_game, state_hash, step


def run_match(config):
    """config: {"seed": int, "players": [{"name", "kind"}], "seats": [player index per seat]}."""
    seed = config["seed"]
    players = config["players"]
    seats = config.get("seats", list(range(SEATS)))
    rngs = [random.Random(f"{seed}:{seat}") for seat in range(SEATS)]
    s = new_game(seed)
    records = [{
        "type": "header", "rules": "rules-v1", "seed": seed,
        "seats": [players[i]["name"] for i in seats],
        "players": [{"name": p["name"], "kind": p["kind"]} for p in players],
    }]
    while s.phase != "over":
        seat = s.seat
        player = players[seats[seat]]
        action = _player(player["kind"])(view(s, seat), legal_actions(s), rngs[seat])
        nxt = step(s, action)
        record = {
            "type": "action", "turn": s.turn, "seat": seat, "action": action,
            "attempts": 1, "fallback": False,
        }
        if action["action"] == "attack":
            record["dice"] = [list(d) for d in nxt.last_dice]
        records.append(record)
        s = nxt
    records.append({
        "type": "end", "winner": s.winner, "reason": s.reason, "turns": s.turn,
        "state_hash": state_hash(s),
    })
    return records


def replay(records):
    """Rebuild the game from the logged actions alone. Raises if the final hash differs."""
    header = records[0]
    s = new_game(header["seed"])
    for record in records[1:-1]:
        if record["seat"] != s.seat:
            raise ValueError(f"log has seat {record['seat']} acting, expected {s.seat}")
        s = step(s, record["action"])
    if state_hash(s) != records[-1]["state_hash"]:
        raise ValueError("replay diverged from the logged state_hash")
    return s


def write_log(path, records):
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(record, sort_keys=True) + "\n" for record in records)


def _player(kind):
    if kind == "random":
        return random_bot.choose
    raise ValueError(f"player kind {kind!r} is not implemented yet")
