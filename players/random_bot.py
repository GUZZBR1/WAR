"""Baseline player: a uniform choice over the legal actions (docs/players.md)."""


def choose(view, legal, rng):
    return rng.choice(legal)
