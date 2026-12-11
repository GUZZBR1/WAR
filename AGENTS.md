# AGENTS.md

Instructions for AI agents and humans working in this repo. Read this before editing.

## Project

WAR is a Risk-style territory game for 4 players. The engine enforces the rules. Players choose moves. A player can be a scripted bot or a language model, and models play each other in matches run by the arena.

The goal is a reproducible arena for comparing models on a game with hidden information and multi-turn planning. Reproducible means: the same seed and the same actions give the same game.

Status: `rules-v1` engine, random baseline player, and match arena exist. Language-model players are planned.

## Specs (source of truth)

- `docs/rules.md`: game rules, versioned (`rules-v1`).
- `docs/players.md`: what a player sees, the action names, the reply format.
- `docs/arena.md`: match config, determinism, log format, metrics.

If code disagrees with a spec, the code is wrong or the spec must change in the same PR.

## Philosophy: tinygrad

This project follows tinygrad's approach. In priority order:

1. **Tiny and readable.** Less code and fewer concepts win. Line count is a guide, not a score. No code golf: dense one-liners and tricks that only save characters are rejected. The aim is less complexity, not fewer newlines.
2. **Nothing hidden.** No metaclasses, implicit registries, or decorators that change behavior silently. A reader must be able to trace any game step by reading the code.
3. **Functional core.** Rules are pure functions: `(state, action) -> state`. Keep mutable state only where it must exist, such as the match runner.
4. **No abstraction without two real uses.** A function beats a class. A class beats a framework. No base classes "for flexibility".
5. **Dependencies are a decision, not a default.** Add one when it removes more complexity than it adds, and justify it in the PR description. Model provider SDKs live in adapters outside the core.
6. **Tests with every change.** Each feature and bug fix comes with a regression test. Tests check behavior, not incidental details, so harmless refactors do not break them.
7. **Refactors keep behavior.** Golden replays (see Testing) must stay identical. Title such PRs `[refactor]`.
8. **Benchmark speed claims.** Simplicity beats a small speedup unless a benchmark shows the gain is worth the complexity.
9. **Small diffs.** One logical change per PR. Split large changes. Do prerequisite refactors first.
10. **No dead code.** Delete unused code in the core. Do not write code "for later".
11. **Docs describe what exists.** Mark planned features as planned. No docs-only or whitespace-only churn.
12. **Disclose AI use.** PR descriptions say which tool was used and for what. Read and understand all generated output before submitting it.

## Stack

- Python 3.11+. The engine uses the standard library only.
- Tests: pytest. Lint: ruff.
- Setup: `pip install -e ".[dev]"`.
- Test: `pytest`. Lint: `ruff check .`.
- Experiment: `PYTHONPATH=. python3 examples/experiment.py --games 200`.

## Layout

`war/`, `players/` (view and random bot), `arena/`, `test/`, and `examples/` exist. The rest is planned. Create each directory when its part lands.

- `war/`: engine. State, actions, legal moves, `step`. Pure and deterministic. Highest bar for tests and review.
- `players/`: player interface and implementations: random, scripted, language-model adapters.
- `arena/`: match loop, seeding, action logs, tournaments.
- `docs/`: specs (see above).
- `test/`: mirrors the package layout.
- `examples/`: small runnable scripts.

## Rules for code

- The engine owns every state change. Players never mutate state.
- `step` rejects illegal actions with an error. It never silently corrects them.
- Randomness comes only from a seeded RNG passed in explicitly. `war/` never uses the global `random` module or time-based seeds.
- Players receive a view, not the full state. A view shows the board, public information, and the player's own cards. Opponent cards never appear in a view.
- `war/` does no I/O: no network, no file writes, no printing.
- Illegal or unparseable player output never changes state. The arena decides what happens (retry, forfeit, fallback) from its config. Do not hard-code those limits in the engine.
- Type hints on public functions in `war/`.
- Names are short and plain. Avoid invented abbreviations (`cfg`, `impl`, `fn`). Comments explain why, not what.

## Testing

Run `pytest`. These test kinds are required:

- **Rule tests** for each phase: reinforce, attack, occupy, fortify, card trade, elimination, turn cap. Each test cites its section in `docs/rules.md`.
- **Invariant fuzzing.** Play many random games across many seeds. Check that no army count goes negative, every game ends, and army counts change only by the rules' reinforcement and combat steps.
- **Golden replays.** A fixed seed plus a fixed action log gives a fixed final state hash. If a refactor breaks a golden replay, the refactor changed behavior: fix the code. If a rule change is intended, update the hash in the same PR and explain why.
- **View leak tests.** Views never contain opponent cards.

For bugs: write the failing regression test first, then the fix.

## Workflow

1. Read this file and the code you will touch.
2. Keep the change small. If a diff is too large for one review, split it.
3. Run the tests when they exist. If you cannot run them, say so. Do not claim they pass.
4. Commit in logical steps. Do not amend published commits or force-push shared history. Add a new commit instead.
5. PR description: why the change, what changed, and AI disclosure.

## Do not

- Add config systems, plugin registries, or abstract base classes.
- Let the engine call a model or do any I/O.
- Change a rule to make a failing test pass before checking the rule spec.
- Commit match logs, API keys, or other secrets. Read keys from environment variables.
- Commit tool state (`.omc/`).

Keep this file short and current. Update it in the same PR that changes a convention.
