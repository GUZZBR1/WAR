"""Rule tests. Each one cites its section in docs/rules.md."""

import random
from dataclasses import replace

import pytest

from war.engine import (
    ARMIES_PER_SEAT,
    SEATS,
    IllegalAction,
    _is_set,
    _reinforcements,
    _trade_value,
    legal_actions,
    new_game,
    step,
)
from war.world import TERRITORIES

INDEX = {name: i for i, name in enumerate(TERRITORIES)}
AUSTRALIA = ("Eastern Australia", "Indonesia", "New Guinea", "Western Australia")


def custom(owner_of, armies_of=None, **changes):
    """A state with chosen owners (unlisted territories belong to seat 1) and armies (default 5)."""
    s = new_game(0)
    owner = tuple(owner_of.get(name, 1) for name in TERRITORIES)
    armies = tuple((armies_of or {}).get(name, 5) for name in TERRITORIES)
    return replace(s, owner=owner, armies=armies, **changes)


def attack_until(s, action, conquered):
    """Try seeds until the dice give the wanted outcome. The engine is deterministic per seed."""
    for seed in range(2000):
        nxt = step(replace(s, rng=random.Random(seed).getstate()), action)
        if nxt.conquered == conquered:
            return nxt
    raise AssertionError("no seed gave the wanted outcome")


# Setup, docs/rules.md "Setup"

def test_setup_deals_round_robin_with_thirty_armies_each():
    s = new_game(7)
    assert [s.owner.count(seat) for seat in range(SEATS)] == [11, 11, 10, 10]
    for seat in range(SEATS):
        total = sum(s.armies[i] for i in range(len(TERRITORIES)) if s.owner[i] == seat)
        assert total + s.left[seat] == ARMIES_PER_SEAT
    assert s.left == (19, 19, 20, 20)
    assert s.phase == "setup" and s.seat == 0


def test_setup_places_one_at_a_time_in_seat_order():
    s = new_game(7)
    order = []
    while s.phase == "setup":
        order.append(s.seat)
        s = step(s, legal_actions(s)[0])
    assert order[:4] == [0, 1, 2, 3]
    assert len(order) == 19 + 19 + 20 + 20
    assert s.phase == "trade" and s.seat == 0


# Reinforce, docs/rules.md "Reinforce"

def test_reinforce_has_a_floor_of_three():
    s = custom({"Alaska": 0, "Alberta": 0, "Greenland": 0, "Northwest Territory": 0})
    assert _reinforcements(s, 0) == 3


def test_reinforce_is_a_third_plus_fully_owned_continent_bonuses():
    owner = {name: 0 for name in TERRITORIES if name not in ("Alaska", "Alberta")}
    s = custom(owner)  # 40 territories: 13 base; every continent but North America is full
    assert _reinforcements(s, 0) == 13 + 2 + 5 + 3 + 7 + 2


def test_continent_bonus_for_a_fully_owned_continent():
    s = custom({name: 0 for name in AUSTRALIA})
    assert _reinforcements(s, 0) == 3 + 2


def test_trade_values_follow_the_schedule():
    assert [_trade_value(n) for n in range(1, 9)] == [4, 6, 8, 10, 12, 15, 20, 25]


@pytest.mark.parametrize("cards, valid", [
    (("Alaska", "Alberta", "Central America"), True),  # infantry, cavalry, artillery
    (("Alaska", "Argentina", "Ukraine"), True),  # three infantry
    (("Alaska", "Alberta", "wild"), True),  # wild fills the gap
    (("wild", "wild", "Alberta"), True),
    (("Alaska", "Greenland", "Alberta"), False),  # two cavalry and one infantry
])
def test_card_set_rule(cards, valid):
    assert _is_set(cards) is valid


# Cards, docs/rules.md "Cards"

def test_trade_adds_value_plus_two_per_owned_card():
    hand = ("Alaska", "Alberta", "Central America")
    s = custom({"Alaska": 0, "Alberta": 0}, phase="trade", seat=0, budget=0,
               hands=(hand, (), (), ()), trades=0)
    after = step(s, {"action": "trade", "cards": list(hand)})
    assert after.budget == 4 + 2 * 2  # first trade is worth 4; Alaska and Alberta are owned
    assert after.hands[0] == () and len(after.discard) == 3 and after.trades == 1


def test_seat_with_five_cards_must_trade():
    hand = tuple(TERRITORIES[:5])
    s = custom({}, phase="trade", seat=0, budget=0, hands=(hand, (), (), ()))
    assert {a["action"] for a in legal_actions(s)} == {"trade"}
    with pytest.raises(IllegalAction):
        step(s, {"action": "place", "territory": TERRITORIES[0]})


def test_card_drawn_after_conquest_reshuffles_empty_deck_from_discard():
    discard = ("Alaska", "Brazil", "wild")
    s = custom({}, phase="fortify", seat=0, conquered=True, deck=(), discard=discard)
    after = step(s, {"action": "end_turn"})
    assert after.discard == () and len(after.deck) == 2
    assert len(after.hands[0]) == 1 and after.hands[0][0] in discard


def test_no_card_without_conquest():
    s = custom({}, phase="fortify", seat=0, conquered=False, deck=("Alaska",), discard=())
    after = step(s, {"action": "end_turn"})
    assert after.hands[0] == () and after.deck == ("Alaska",)


# Attack, docs/rules.md "Attack"

def test_losses_follow_the_dice_and_ties_go_to_defender():
    s = custom({"Alaska": 0}, phase="attack", seat=0)
    for seed in range(50):
        nxt = step(replace(s, rng=random.Random(seed).getstate()),
                   {"action": "attack", "from": "Alaska", "to": "Kamchatka"})
        att, dfn = nxt.last_dice
        att_loss = sum(1 for a, d in zip(att, dfn) if a <= d)
        def_loss = sum(1 for a, d in zip(att, dfn) if a > d)
        assert nxt.armies[INDEX["Alaska"]] == 5 - att_loss
        assert nxt.armies[INDEX["Kamchatka"]] == 5 - def_loss


def test_attack_needs_two_armies_and_an_adjacent_enemy():
    s = custom({"Alaska": 0}, {"Alaska": 1}, phase="attack", seat=0)
    assert {a["action"] for a in legal_actions(s)} == {"end_attack"}
    with pytest.raises(IllegalAction):
        step(s, {"action": "attack", "from": "Alaska", "to": "Kamchatka"})


def test_conquest_starts_occupy_with_attacker_dice_as_minimum():
    s = custom({"Alaska": 0}, {"Kamchatka": 1}, phase="attack", seat=0)
    after = attack_until(s, {"action": "attack", "from": "Alaska", "to": "Kamchatka"}, True)
    assert after.phase == "occupy"
    assert after.owner[INDEX["Kamchatka"]] == 0 and after.armies[INDEX["Kamchatka"]] == 0
    src, dst, low, high = after.pending
    assert (src, dst) == (INDEX["Alaska"], INDEX["Kamchatka"])
    assert low == 3 and high == after.armies[src] - 1
    with pytest.raises(IllegalAction):
        step(after, {"action": "end_attack"})


def test_occupy_moves_armies_within_range():
    s = custom({"Alaska": 0}, {"Kamchatka": 1}, phase="attack", seat=0)
    after = attack_until(s, {"action": "attack", "from": "Alaska", "to": "Kamchatka"}, True)
    low = after.pending[2]
    with pytest.raises(IllegalAction):
        step(after, {"action": "occupy", "n": low - 1})
    moved = step(after, {"action": "occupy", "n": low})
    assert moved.phase == "attack" and moved.armies[INDEX["Kamchatka"]] == low


def test_eliminating_a_seat_moves_its_cards_and_ends_game_at_one_seat_left():
    owner = {name: 0 for name in TERRITORIES}
    owner["Kamchatka"] = 1
    s = custom(owner, {"Kamchatka": 1}, phase="attack", seat=0,
               hands=((), ("Japan",), (), ()))
    after = attack_until(s, {"action": "attack", "from": "Alaska", "to": "Kamchatka"}, True)
    assert after.hands[0] == ("Japan",) and after.hands[1] == ()
    assert after.phase == "over" and after.winner == 0 and after.reason == "elimination"


# Fortify, docs/rules.md "Fortify"

def test_fortify_once_per_turn_then_end_turn():
    s = custom({"Alaska": 0, "Alberta": 0}, phase="fortify", seat=0)
    assert {a["action"] for a in legal_actions(s)} == {"end_turn", "fortify"}
    moved = step(s, {"action": "fortify", "from": "Alaska", "to": "Alberta", "n": 1})
    assert {a["action"] for a in legal_actions(moved)} == {"end_turn"}


def test_fortify_leaves_at_least_one_army_behind():
    s = custom({"Alaska": 0, "Alberta": 0}, phase="fortify", seat=0)
    counts = [a["n"] for a in legal_actions(s)
              if a["action"] == "fortify" and a["from"] == "Alaska"]
    assert counts == [1, 2, 3, 4]  # Alaska has 5 armies


# End, docs/rules.md "End" and "Ending"

def test_turn_passes_to_next_live_seat_skipping_the_eliminated():
    owner = {name: 0 for name in TERRITORIES} | {"Alaska": 3}
    s = custom(owner, phase="fortify", seat=3)
    after = step(s, {"action": "end_turn"})
    assert after.seat == 0 and after.turn == 1 and after.phase == "trade"


def test_turn_cap_ranks_by_territories_then_armies():
    owner = {name: 0 for name in TERRITORIES[:20]}
    owner |= {name: 1 for name in TERRITORIES[20:35]}
    owner |= {name: 2 for name in TERRITORIES[35:]}
    s = custom(owner, phase="fortify", seat=2, turn=399)
    after = step(s, {"action": "end_turn"})
    assert after.phase == "over" and after.reason == "turn_cap" and after.winner == 0


def test_turn_cap_is_a_draw_when_top_two_tie_on_both_keys():
    owner = {name: 0 for name in TERRITORIES[:21]} | {name: 1 for name in TERRITORIES[21:]}
    s = custom(owner, {name: 1 for name in TERRITORIES}, phase="fortify", seat=0, turn=399)
    after = step(s, {"action": "end_turn"})
    assert after.reason == "draw" and after.winner is None


# Engine contract, AGENTS.md "Rules for code"

def test_illegal_action_raises_and_state_is_untouched():
    s = new_game(3)
    before = replace(s)
    with pytest.raises(IllegalAction):
        step(s, {"action": "end_turn"})
    assert s == before


def test_events_keep_only_the_last_twenty():
    s = new_game(5)
    for _ in range(400):
        if s.phase == "over":
            break
        s = step(s, legal_actions(s)[0])
    assert 0 < len(s.events) <= 20


def test_expected_losses_match_exact_enumeration_of_the_dice():
    # Exact: enumerate every roll and apply the sorted-pair rule (docs/rules.md "Attack").
    import itertools

    att_n, def_n = 4, 2
    rolls = list(itertools.product(range(1, 7), repeat=3 + 2))
    exact_att = exact_def = 0
    for roll in rolls:
        att = sorted(roll[:3], reverse=True)
        dfn = sorted(roll[3:], reverse=True)
        for a, d in zip(att, dfn):
            if a > d:
                exact_def += 1
            else:
                exact_att += 1
    exact_att /= len(rolls)
    exact_def /= len(rolls)

    s = custom({"Alaska": 0}, {"Alaska": att_n, "Kamchatka": def_n}, phase="attack", seat=0)
    n = 3000
    lost_att = lost_def = 0
    for seed in range(n):
        nxt = step(replace(s, rng=random.Random(seed).getstate()),
                   {"action": "attack", "from": "Alaska", "to": "Kamchatka"})
        lost_att += att_n - nxt.armies[INDEX["Alaska"]]
        lost_def += def_n - nxt.armies[INDEX["Kamchatka"]]
    assert lost_att / n == pytest.approx(exact_att, abs=0.05)
    assert lost_def / n == pytest.approx(exact_def, abs=0.05)
