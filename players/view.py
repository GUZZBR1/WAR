"""What one seat may see at a decision (docs/players.md). Opponent cards never appear here."""

from war.engine import SEATS, legal_actions
from war.world import CONTINENTS, TERRITORIES

ARGUMENT_RULES = {
    "place": "territory: own territory",
    "trade": "cards: a set of 3 from hand (3 of one type, or one of each; wild fills any)",
    "attack": "from: own territory with 2+ armies; to: adjacent territory of another seat",
    "end_attack": "no arguments",
    "occupy": "n: between the occupy range in budget",
    "fortify": "from, to: own adjacent territories; n: 1 to armies(from)-1",
    "end_turn": "no arguments",
}


def view(s, seat):
    owners = {}
    for continent, (_, territories) in CONTINENTS.items():
        owned_by = {s.owner[TERRITORIES.index(t)] for t in territories}
        owners[continent] = owned_by.pop() if len(owned_by) == 1 else None
    board = [
        {"territory": name, "owner": s.owner[i], "armies": s.armies[i]}
        for i, name in enumerate(TERRITORIES)
    ]
    legal_types = sorted({a["action"] for a in legal_actions(s)})
    return {
        "turn": s.turn,
        "phase": s.phase,
        "seat": seat,
        "board": board,
        "continents": owners,
        "hand": list(s.hands[seat]),
        "other_hands": {other: len(s.hands[other]) for other in range(SEATS) if other != seat},
        "budget": _budget(s, seat),
        "events": list(s.events),
        "legal_types": {kind: ARGUMENT_RULES[kind] for kind in legal_types},
    }


def _budget(s, seat):
    if s.phase == "setup":
        return {"place": s.left[seat]}
    if s.phase in ("trade", "reinforce"):
        return {"place": s.budget}
    if s.phase == "occupy":
        _, _, low, high = s.pending
        return {"occupy": [low, high]}
    if s.phase == "fortify":
        return {"fortify_used": s.fortified}
    return {}
