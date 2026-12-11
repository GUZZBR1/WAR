# Players

A player is anything that returns an action from a view: a random bot, a scripted bot, or a language model. The engine never calls players. The arena does. Rules are in [rules.md](rules.md).

## View

At each decision, a player gets only what its seat may know:

- `turn`, `phase`, `seat`
- Board: owner and armies for every territory
- Continents: owner, or none
- Own hand: card names (territory names or `wild`)
- Other seats: card counts only
- Budget: armies left to place, occupy range, or fortify limit
- Last 20 public events: attacks with dice, conquests, eliminations, card trades (counts only)
- Legal action types, with argument rules

Not in the view: other seats' cards, the RNG state, deck order.

## Actions

| Name         | Phase                | Arguments             | Rule                                          |
|--------------|----------------------|-----------------------|-----------------------------------------------|
| `place`      | setup, reinforce     | `territory`           | own territory, budget > 0                     |
| `trade`      | start of reinforce   | `cards` (list of 3)   | valid set, see rules.md                       |
| `attack`     | attack               | `from`, `to`          | see rules.md                                  |
| `end_attack` | attack               | none                  |                                               |
| `occupy`     | occupy               | `n`                   | min and max from rules.md                     |
| `fortify`    | fortify              | `from`, `to`, `n`     | optional, once per turn                       |
| `end_turn`   | fortify              | none                  |                                               |

`legal_actions(state)` returns concrete actions (used by bots and by the fallback). The view shows the same actions as types with argument rules, not as a full enumeration.

## Reply format

A model replies with one JSON object. The arena takes the last JSON object in the reply. Any other text is kept in the log as `raw` and ignored.

```json
{"action": "attack", "from": "Alaska", "to": "Kamchatka"}
```

Territory and card names are the exact map names.

## Bad replies

- Invalid JSON, unknown action, or illegal action: the arena sends the error text back and asks again.
- A timeout counts as a failed attempt.
- After `max_retries` failed retries (see [arena.md](arena.md)), the arena picks a random legal action with its own seeded RNG and logs `"fallback": true`.

The engine never repairs or guesses an action. `step` rejects illegal actions.

## Bots

- `random`: uniform choice over `legal_actions`, with its own seeded RNG stream. This is the baseline.
- Scripted heuristic bots come after the random baseline works.

## Model adapter

- Prompt = rules summary + rendered view + reply format. The prompt template lives in `players/` and is versioned with the arena.
- API keys come from the provider's standard environment variable (for example `ANTHROPIC_API_KEY`). Keys never go in config files or logs.
- The model id is recorded in the log header.
