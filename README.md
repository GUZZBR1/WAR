# WAR

WAR is a Risk-style territory game where AI models play against each other. Scripted bots and language models make the moves. The engine enforces the rules and keeps every game reproducible.

The game needs planning over many turns, dice luck, and hidden cards. That makes it a useful arena for comparing models.

## Status

Early. Docs only, no engine yet. Contributor rules and the plan are in [AGENTS.md](AGENTS.md).

## Design

Follows the [tinygrad](https://github.com/tinygrad/tinygrad) approach: small, readable, hackable code with few dependencies.

- **Engine.** Pure rules: `(state, action) -> state`. No I/O. Randomness only from a seeded RNG passed in.
- **Players.** Each player gets a view of the game (board, public information, its own cards) and the list of legal actions. It returns one action.
- **Models as players.** A language model gets the view as text and replies with one JSON action. The arena handles bad replies, not the engine.
- **Arena.** Runs matches, logs every action, and reproduces any game from its seed and action log.

## Variant

- 4 players, classic 42-territory world map, 6 continents.
- Risk-style rules: reinforce, dice attacks, fortify, territory cards.
- No secret missions. Win by elimination, or by the turn cap.

Full spec: [docs/rules.md](docs/rules.md). Player contract (what a model sees and replies): [docs/players.md](docs/players.md). Match config, determinism, and logs: [docs/arena.md](docs/arena.md).

## Layout (planned)

- `war/`: engine.
- `players/`: player interface and implementations (random, scripted, language models).
- `arena/`: match runner, seeds, logs, tournaments.
- `docs/`: specs. Rules, player contract, arena.
- `test/`: tests, mirroring the package layout.
- `examples/`: small runnable scripts.

## Development

No commands yet. Testing and workflow rules are in [AGENTS.md](AGENTS.md).

## Contributing

Small pull requests, with tests, and no dead code. If you used AI to write code, say so in the PR description.

## License

This project has no license.
