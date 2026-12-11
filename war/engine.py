"""Rules engine for WAR, rules-v1 (docs/rules.md).

`step(state, action)` returns the next state. It never mutates its input and never
does I/O. The RNG state lives inside `State`, so dice and deck shuffles are part of
the state: the same state and action always give the same next state.
"""

import hashlib
import json
import random
from dataclasses import asdict, dataclass, replace
from itertools import combinations

from war.world import CARD_TYPES, CONTINENTS, NEIGHBORS, TERRITORIES

SEATS = 4
ARMIES_PER_SEAT = 30
TURN_CAP = 400  # seat-turns
HAND_LIMIT = 5  # a seat holding this many cards must trade
TRADE_VALUES = (4, 6, 8, 10, 12, 15)  # later trades add 5 each
CARD_BONUS_PER_OWNED = 2
WILD = "wild"
EVENTS_KEPT = 20

CARD_TYPE = {name: CARD_TYPES[i % 3] for i, name in enumerate(TERRITORIES)}
INDEX = {name: i for i, name in enumerate(TERRITORIES)}


class IllegalAction(ValueError):
    pass


@dataclass(frozen=True)
class State:
    phase: str  # setup, trade, reinforce, attack, occupy, fortify, over
    seat: int  # seat that acts next
    turn: int  # seat-turns finished so far
    owner: tuple  # seat per territory
    armies: tuple  # armies per territory
    left: tuple  # setup placements left per seat
    budget: int  # armies still to place in reinforce
    hands: tuple  # card names per seat
    deck: tuple
    discard: tuple
    trades: int  # trades made in the whole game
    conquered: bool  # a territory was conquered this turn
    fortified: bool  # fortify was used this turn
    pending: object  # occupy range (source, target, low, high), or None
    last_dice: tuple  # (attacker dice, defender dice) of the last attack
    events: tuple  # last EVENTS_KEPT public events
    rng: tuple  # random.Random state
    winner: object  # seat, or None
    reason: object  # elimination, turn_cap, draw, or None


def new_game(seed):
    rng = random.Random(seed)
    order = list(range(len(TERRITORIES)))
    rng.shuffle(order)
    owner = [0] * len(TERRITORIES)
    for i, territory in enumerate(order):
        owner[territory] = i % SEATS  # round robin in seat order
    owner = tuple(owner)
    left = tuple(ARMIES_PER_SEAT - owner.count(seat) for seat in range(SEATS))
    deck = list(TERRITORIES) + [WILD, WILD]
    rng.shuffle(deck)
    return State(
        phase="setup", seat=0, turn=0, owner=owner, armies=(1,) * len(TERRITORIES),
        left=left, budget=0, hands=((),) * SEATS, deck=tuple(deck), discard=(),
        trades=0, conquered=False, fortified=False, pending=None,
        last_dice=((), ()), events=(), rng=rng.getstate(), winner=None, reason=None,
    )


def state_hash(s):
    text = json.dumps(asdict(s), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def legal_actions(s):
    if s.phase == "over":
        return []
    if s.phase == "setup":
        return [_place_action(TERRITORIES[t]) for t in _owned(s, s.seat)]
    if s.phase == "trade":
        actions = [_trade_action(cards) for cards in _trade_sets(s.hands[s.seat])]
        if len(s.hands[s.seat]) < HAND_LIMIT:
            actions += [_place_action(TERRITORIES[t]) for t in _owned(s, s.seat)]
        return actions
    if s.phase == "reinforce":
        return [_place_action(TERRITORIES[t]) for t in _owned(s, s.seat)]
    if s.phase == "attack":
        return _attack_actions(s) + [{"action": "end_attack"}]
    if s.phase == "occupy":
        _, _, low, high = s.pending
        return [{"action": "occupy", "n": n} for n in range(low, high + 1)]
    if s.phase == "fortify":
        actions = [{"action": "end_turn"}]
        if not s.fortified:
            actions += _fortify_actions(s)
        return actions
    raise ValueError(f"unknown phase {s.phase}")


def step(s, action):
    action = _normalize(action)
    if action not in legal_actions(s):
        raise IllegalAction(f"{action} is not legal in phase {s.phase}")
    rng = random.Random(0)
    rng.setstate(s.rng)
    kind = action["action"]
    if kind == "place":
        new = _place(s, action)
    elif kind == "trade":
        new = _trade(s, action)
    elif kind == "attack":
        new = _attack(s, action, rng)
    elif kind == "end_attack":
        new = replace(s, phase="fortify")
    elif kind == "occupy":
        new = _occupy(s, action)
    elif kind == "fortify":
        new = _fortify(s, action)
    else:
        new = _end_turn(s, rng)
    return replace(new, rng=rng.getstate())


def _normalize(action):
    # Card order in a trade does not matter, so sort it before the legality check.
    if action.get("action") == "trade" and isinstance(action.get("cards"), list):
        return {"action": "trade", "cards": sorted(action["cards"])}
    return action


def _owned(s, seat):
    return [i for i, o in enumerate(s.owner) if o == seat]


def _place_action(territory):
    return {"action": "place", "territory": territory}


def _trade_action(cards):
    return {"action": "trade", "cards": list(cards)}


def _place(s, action):
    t = INDEX[action["territory"]]
    armies = _with(s.armies, t, s.armies[t] + 1)
    if s.phase == "setup":
        left = _with(s.left, s.seat, s.left[s.seat] - 1)
        nxt = _next_setup_seat(left, s.seat)
        if nxt is None:
            return _begin_turn(replace(s, armies=armies, left=left), seat=0, turn=s.turn)
        return replace(s, armies=armies, left=left, seat=nxt)
    # The first placement ends the trade window, so cards cannot be traded after it.
    budget = s.budget - 1
    phase = "attack" if budget == 0 else "reinforce"
    return replace(s, phase=phase, armies=armies, budget=budget)


def _trade_sets(hand):
    return sorted({tuple(sorted(c)) for c in combinations(hand, 3) if _is_set(c)})


def _is_set(cards):
    # Three of one type, or one of each type. Wild cards fill any gap.
    types = {CARD_TYPE[c] for c in cards if c != WILD}
    nonwild = sum(1 for c in cards if c != WILD)
    return len(types) <= 1 or len(types) == nonwild


def _trade_value(n):
    # n is the 1-based number of this trade in the game.
    return TRADE_VALUES[n - 1] if n <= len(TRADE_VALUES) else 15 + 5 * (n - 6)


def _trade(s, action):
    seat = s.seat
    hand = list(s.hands[seat])
    for card in action["cards"]:
        hand.remove(card)
    owned_bonus = sum(
        CARD_BONUS_PER_OWNED
        for card in action["cards"]
        if card != WILD and s.owner[INDEX[card]] == seat
    )
    gained = _trade_value(s.trades + 1) + owned_bonus
    event = {"type": "trade", "turn": s.turn, "seat": seat, "armies": gained}
    return replace(
        s, hands=_with(s.hands, seat, tuple(hand)), trades=s.trades + 1,
        budget=s.budget + gained, discard=s.discard + tuple(action["cards"]),
        events=_add_event(s, event),
    )


def _attack_actions(s):
    actions = []
    for t in _owned(s, s.seat):
        if s.armies[t] < 2:
            continue
        for name in NEIGHBORS[TERRITORIES[t]]:
            if s.owner[INDEX[name]] != s.seat:
                actions.append({"action": "attack", "from": TERRITORIES[t], "to": name})
    return actions


def _attack(s, action, rng):
    src, dst = INDEX[action["from"]], INDEX[action["to"]]
    attackers, defenders = s.armies[src], s.armies[dst]
    att_dice = sorted((rng.randint(1, 6) for _ in range(min(3, attackers - 1))), reverse=True)
    def_dice = sorted((rng.randint(1, 6) for _ in range(min(2, defenders))), reverse=True)
    att_loss = def_loss = 0
    for a, d in zip(att_dice, def_dice):
        if a > d:
            def_loss += 1
        else:
            att_loss += 1  # ties go to the defender
    left_src = attackers - att_loss
    left_dst = defenders - def_loss
    event = {
        "type": "attack", "turn": s.turn, "seat": s.seat, "from": action["from"],
        "to": action["to"], "attacker_dice": att_dice, "defender_dice": def_dice,
        "conquered": left_dst == 0,
    }
    armies = _with(_with(s.armies, src, left_src), dst, left_dst)
    new = replace(s, armies=armies, last_dice=(tuple(att_dice), tuple(def_dice)),
                  events=_add_event(s, event))
    if left_dst > 0:
        return new
    # Conquest: the territory is empty until occupy fills it.
    defender = s.owner[dst]
    owner = _with(s.owner, dst, s.seat)
    new = replace(new, owner=owner, armies=_with(armies, dst, 0), conquered=True,
                  phase="occupy", pending=(src, dst, len(att_dice), left_src - 1))
    if defender not in owner:
        hands = _with(new.hands, s.seat, new.hands[s.seat] + new.hands[defender])
        hands = _with(hands, defender, ())
        new = replace(new, hands=hands, events=_add_event(new, {
            "type": "elimination", "turn": s.turn, "seat": defender}))
        alive = [seat for seat in range(SEATS) if seat in owner]
        if len(alive) == 1:
            return replace(new, phase="over", pending=None, winner=alive[0], reason="elimination")
    return new


def _occupy(s, action):
    src, dst, _, _ = s.pending
    armies = _with(s.armies, src, s.armies[src] - action["n"])
    armies = _with(armies, dst, armies[dst] + action["n"])
    return replace(s, phase="attack", armies=armies, pending=None)


def _fortify_actions(s):
    actions = []
    for t in _owned(s, s.seat):
        if s.armies[t] < 2:
            continue
        for name in NEIGHBORS[TERRITORIES[t]]:
            if s.owner[INDEX[name]] == s.seat:
                for n in range(1, s.armies[t]):
                    actions.append({"action": "fortify", "from": TERRITORIES[t], "to": name, "n": n})
    return actions


def _fortify(s, action):
    src, dst, n = INDEX[action["from"]], INDEX[action["to"]], action["n"]
    armies = _with(s.armies, src, s.armies[src] - n)
    armies = _with(armies, dst, armies[dst] + n)
    return replace(s, armies=armies, fortified=True)


def _end_turn(s, rng):
    new = _draw_card(s, rng) if s.conquered else s
    turn = s.turn + 1
    if turn == TURN_CAP:
        return _rank_at_cap(replace(new, turn=turn))
    return _begin_turn(replace(new, turn=turn), seat=_next_live_seat(s.owner, s.seat), turn=turn)


def _draw_card(s, rng):
    deck, discard = s.deck, s.discard
    if not deck and discard:
        pile = list(discard)
        rng.shuffle(pile)
        deck, discard = tuple(pile), ()
    if not deck:
        return replace(s, deck=deck, discard=discard)
    card = deck[0]
    return replace(s, deck=deck[1:], discard=discard,
                   hands=_with(s.hands, s.seat, s.hands[s.seat] + (card,)))


def _rank_at_cap(s):
    rows = []
    for seat in range(SEATS):
        territories = s.owner.count(seat)
        armies = sum(s.armies[i] for i in _owned(s, seat))
        rows.append((territories, armies, seat))
    rows.sort(reverse=True)
    (t1, a1, top), (t2, a2, _) = rows[0], rows[1]
    if (t1, a1) == (t2, a2):
        return replace(s, phase="over", winner=None, reason="draw")
    return replace(s, phase="over", winner=top, reason="turn_cap")


def _begin_turn(s, seat, turn):
    return replace(
        s, phase="trade", seat=seat, turn=turn, budget=_reinforcements(s, seat),
        conquered=False, fortified=False, pending=None,
    )


def _reinforcements(s, seat):
    armies = max(3, len(_owned(s, seat)) // 3)
    for bonus, territories in CONTINENTS.values():
        if all(s.owner[INDEX[t]] == seat for t in territories):
            armies += bonus
    return armies


def _next_setup_seat(left, after):
    for k in range(1, SEATS + 1):
        seat = (after + k) % SEATS
        if left[seat] > 0:
            return seat
    return None


def _next_live_seat(owner, after):
    for k in range(1, SEATS + 1):
        seat = (after + k) % SEATS
        if seat in owner:
            return seat
    raise ValueError("no live seat left")


def _add_event(s, event):
    return (s.events + (event,))[-EVENTS_KEPT:]


def _with(tup, i, value):
    return tup[:i] + (value,) + tup[i + 1:]
