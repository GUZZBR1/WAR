"""Invariant fuzzing (AGENTS.md "Testing"): random games across many seeds, checked at every step."""

import random

import pytest

from war.engine import TURN_CAP, legal_actions, new_game, step
from war.world import TERRITORIES

CARDS_IN_GAME = len(TERRITORIES) + 2
SEEDS = range(8)


def check(before, action, after):
    assert all(o in range(4) for o in after.owner), "every territory has one seat"
    if after.phase != "occupy":
        assert all(a >= 1 for a in after.armies), "every territory keeps at least 1 army"
    cards = len(after.deck) + len(after.discard) + sum(len(h) for h in after.hands)
    assert cards == CARDS_IN_GAME, "every card is in exactly one place"
    delta = sum(after.armies) - sum(before.armies)
    kind = action["action"]
    if kind == "place":
        assert delta == 1
    elif kind in ("attack", "occupy", "fortify", "trade", "end_attack", "end_turn"):
        # Armies on the board only fall in combat, and only occupy/fortify/place add them.
        assert delta <= 0 if kind == "attack" else delta == 0
    assert after.turn <= TURN_CAP


@pytest.mark.parametrize("seed", SEEDS)
def test_random_games_keep_invariants_and_end(seed):
    rng = random.Random(seed)
    s = new_game(seed)
    steps = 0
    while s.phase != "over":
        action = rng.choice(legal_actions(s))
        nxt = step(s, action)
        check(s, action, nxt)
        s = nxt
        steps += 1
        assert steps < 200_000, "the game must end"
    assert s.reason in ("elimination", "turn_cap", "draw")
