from players.view import view
from war.engine import legal_actions, new_game, step
from war.world import TERRITORIES


def midgame(seed, steps):
    s = new_game(seed)
    for _ in range(steps):
        s = step(s, legal_actions(s)[0])
    return s


def test_view_never_shows_opponent_cards():
    s = midgame(11, 300)
    for seat in range(4):
        v = view(s, seat)
        assert v["hand"] == list(s.hands[seat])
        assert all(isinstance(count, int) for count in v["other_hands"].values())
        assert set(v["other_hands"]) == {other for other in range(4) if other != seat}


def test_view_hides_deck_and_rng():
    s = midgame(11, 300)
    text = repr(view(s, 0))
    assert "rng" not in text
    assert len(s.deck) > 0 and repr(s.deck) not in text


def test_view_board_covers_every_territory():
    s = midgame(3, 50)
    v = view(s, 0)
    assert [row["territory"] for row in v["board"]] == list(TERRITORIES)
    assert all({"owner", "armies"} <= row.keys() for row in v["board"])


def test_view_lists_legal_action_types_only():
    s = midgame(3, 50)
    v = view(s, s.seat)
    assert set(v["legal_types"]) == {a["action"] for a in legal_actions(s)}
