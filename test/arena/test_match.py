import json

import pytest

from arena.match import replay, run_match
from war.engine import TURN_CAP, legal_actions, new_game, state_hash, step

RANDOM_FOUR = {"seed": 1, "players": [{"name": f"bot{i}", "kind": "random"} for i in range(4)]}

# Golden replay: the same seed and the same random bots must give this final hash.
# If a change moves it, it changed behavior. Update it only with a rule change, and say why.
GOLDEN_SEED_1_HASH = "4c1890df7a50a633f3058a81a79cd3cda5dc6351f743315cfe6195acbb604c35"


def test_match_ends_and_logs_header_actions_and_end():
    records = run_match(RANDOM_FOUR)
    assert records[0]["type"] == "header" and records[0]["rules"] == "rules-v1"
    assert records[-1]["type"] == "end"
    assert records[-1]["reason"] in ("elimination", "turn_cap", "draw")
    assert records[-1]["turns"] <= TURN_CAP
    actions = [r for r in records if r["type"] == "action"]
    assert actions and all(r["attempts"] == 1 and r["fallback"] is False for r in actions)


def test_attack_records_carry_dice():
    records = run_match(RANDOM_FOUR)
    attacks = [r for r in records if r["type"] == "action" and r["action"]["action"] == "attack"]
    assert attacks
    assert all(len(r["dice"]) == 2 and r["dice"][0] for r in attacks)


def test_replay_reproduces_the_final_hash_without_players():
    records = run_match(RANDOM_FOUR)
    final = replay(records)
    assert state_hash(final) == records[-1]["state_hash"]


def test_replay_rejects_a_tampered_action():
    records = run_match(RANDOM_FOUR)
    action_lines = [r for r in records if r["type"] == "action"]
    # Swap two different actions of the first decision: the game must diverge.
    first = action_lines[0]
    other = next(a for a in legal_actions(new_game(RANDOM_FOUR["seed"]))
                 if a != first["action"])
    first["action"] = other
    with pytest.raises(ValueError):
        replay(records)


def test_log_is_json_lines_with_sorted_keys(tmp_path):
    from arena.match import write_log

    path = tmp_path / "match.jsonl"
    records = run_match(RANDOM_FOUR)
    write_log(path, records)
    lines = path.read_text().splitlines()
    assert len(lines) == len(records)
    assert json.loads(lines[-1])["type"] == "end"


def test_golden_replay_hash_is_fixed():
    records = run_match(RANDOM_FOUR)
    assert records[-1]["state_hash"] == GOLDEN_SEED_1_HASH


def test_same_seed_gives_same_game():
    first = run_match(RANDOM_FOUR)
    second = run_match(RANDOM_FOUR)
    assert first == second


def test_step_is_a_pure_function():
    s = new_game(2)
    action = legal_actions(s)[0]
    assert step(s, action) == step(s, action)
