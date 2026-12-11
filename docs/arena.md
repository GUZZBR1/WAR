# Arena

The arena runs matches and tournaments. It logs everything needed to reproduce a game.

**Status.** Built: match loop with random players, the JSON Lines log below (header, action, end), replay from the log with the `state_hash` check, and `dice` on attack records. Planned: model players, retries and timeouts (`max_retries`, `call_timeout_s`, fallback), the `attempts`/`fallback` fields' real use, metrics, tournaments, and seat rotation.

## Match config

- `players`: 4 entries. Each is `{name, kind}`, where `kind` is `random` or a model id.
- `seed`: integer. Drives the setup, dice, and deck.
- `seats`: seat order. Default: the order of `players`.
- `max_retries`: 2 (so 3 attempts per decision).
- `call_timeout_s`: 60.
- `log_path`: where the JSON Lines log is written.

The turn cap is a rule, not a config value (see [rules.md](rules.md)).

## Determinism

Each random stream is derived from the seed: the engine stream (setup, dice, deck), the fallback stream, and one stream per random bot (derived from the seed and its seat).

- The same config and the same model replies give the same game.
- Model replies are not deterministic on their own. The log stores every action, so replay uses the logged actions and makes no model calls.
- Golden replay: replaying a log must produce the same `state_hash` as the original game. A refactor that breaks this changed behavior.

## Log

JSON Lines: one JSON object per line.

1. **Header**: `type: "header"`, `rules`, `seed`, `seats`, and each player's name, kind, and model id.
2. **Decision**: `type: "action"`, `turn`, `seat`, `action`, `attempts`, `fallback`. `dice` is `[attacker dice, defender dice]` on attacks. `raw` (model reply text) is planned, for model players.
3. **End**: `type: "end"`, `winner` (seat or null), `reason` (`elimination`, `turn_cap`, or `draw`), `turns`, `state_hash`.

`state_hash` is the SHA-256 of the final state in canonical JSON (sorted keys).

## Metrics

Per player, across matches: games played, wins, win rate, invalid reply rate, fallback rate, and timeouts. Per-model metrics are what compare models.

## Tournaments

- Use the same seeds for every model.
- Rotate seats so each model plays each seat equally. With 4 models, that is 4 seat rotations per seed.
