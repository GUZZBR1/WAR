# WAR rules (rules-v1)

This file is the spec for the engine. If code and this file disagree, one of them is a bug. Change this file in the same PR as any rule change. Any rule change bumps the version (`rules-v1` to `rules-v2`), and logs record the version.

## Variant

- 4 players, seats 0 to 3. Seat order is set per match (see [arena.md](arena.md)).
- Classic 42-territory world map, 6 continents. Adjacency is symmetric.
- No secret missions. Win by elimination, or by the turn cap (see Ending).

| Continent     | Territories | Bonus armies |
|---------------|-------------|--------------|
| North America | 9           | 5            |
| South America | 4           | 2            |
| Europe        | 7           | 5            |
| Africa        | 6           | 3            |
| Asia          | 12          | 7            |
| Australia     | 4           | 2            |

Territory names, adjacency, and card types are map data in `war/`.

## Setup

1. Shuffle the 42 territories with the engine RNG. Deal them round robin in seat order (seat 0, 1, 2, 3, 0, ...). Seats 0 and 1 get 11 territories. Seats 2 and 3 get 10.
2. Each territory starts with 1 army.
3. Each seat has 30 armies in total. The remaining armies are placed in step 4: 19 for seats 0 and 1, 20 for seats 2 and 3.
4. Seats place one army at a time in seat order, on their own territories. Seats with no armies left to place are skipped.

No cards are held at setup.

## Turn

Seats take turns in seat order. Eliminated seats are skipped. A turn has these phases, in order: reinforce, attack, fortify, end. A conquest inserts an occupy step inside the attack phase.

### Reinforce

Armies gained = max(3, territories owned // 3) + continent bonuses + card bonus.

- Continent bonus: for each continent the seat fully owns, add its bonus.
- Card trade: only at the start of reinforce, before the first placement. If the seat holds 5 or more cards, it must trade until it holds fewer than 5.
- Card bonus: see Cards. Bonus armies join the budget and are placed freely, not forced onto the matching territory.
- Place the armies one at a time on own territories until the budget is 0.

### Attack

Attack from an own territory with at least 2 armies into an adjacent territory owned by another seat. Any number of attacks is allowed. `end_attack` ends the phase.

- Attacker rolls min(3, armies - 1) dice. Defender rolls min(2, armies) dice.
- Sort both rolls from high to low. Compare pairs in order, for min(attacker dice, defender dice) pairs. The higher die wins. Ties go to the defender.
- Each attacker win removes 1 defender army. Each defender win removes 1 attacker army.
- If the defending territory has 0 armies, it is conquered. The seat enters occupy.
- If the defending seat has no territories left, it is eliminated. Its cards go to the attacker.

**Occupy.** After a conquest, the seat must move `n` armies from the source territory to the conquered one before doing anything else. `min` = the attacker dice count of that attack. `max` = the source territory's armies - 1.

### Fortify

Optional, at most once per turn. Move `n` armies from an own territory to an adjacent own territory, with 1 <= n <= source armies - 1. Then `end_turn`.

### End

If the seat conquered at least one territory this turn, it draws one card. The turn passes to the next live seat.

## Cards

- Deck: one card per territory (42), typed infantry, cavalry, or artillery in map order (14 of each), plus 2 wild cards. Total 44.
- Discards are reshuffled into the deck (engine RNG) when the deck is empty.
- A trade is 3 cards forming a set: 3 of the same type, or one of each type. Wild cards count as any type.
- Trade values: 1st trade 4 armies, 2nd 6, 3rd 8, 4th 10, 5th 12, 6th 15. Each later trade adds 5 more (20, 25, ...).
- Card bonus: +2 armies for each traded card whose territory the seat owns.
- Traded cards go to the discard pile.

## Ending

- Elimination: a seat with 0 territories is out. When one seat remains, it wins and the game ends immediately.
- Turn cap: 400 seat-turns (100 rounds of 4 seats). At the cap, rank seats by territories owned, then by total armies, both descending. The top seat wins. If the top seat ties with another on both keys, the game is a draw.

## Invariants

The engine must keep these true. Fuzzing checks them (see AGENTS.md).

- Every territory has exactly one owner and at least 1 army.
- Armies change only by placement, card bonus, combat losses, occupy, and fortify.
- Every card is in exactly one place: deck, discard, or one seat's hand.
- The game terminates: it ends by elimination or by the turn cap.

## Engine clarifications

These settle points the rules leave open. They are part of rules-v1: the engine follows them, and tests check them.

- **Trade window.** A seat may trade only at the start of reinforce, before its first placement. The first `place` closes the window. A seat holding 5 or more cards cannot place until it has traded down to 4.
- **Card types.** A territory's card type is `CARD_TYPES[index % 3]`, where index is its position in map order. Infantry, cavalry, artillery.
- **Wild cards.** A wild belongs to no territory, so it adds no card bonus.
- **Trade count.** The value comes from the 1-based number of trades made in the whole game.
- **Conquest.** A conquered territory holds 0 armies until occupy moves armies in. The "at least 1 army" invariant applies once the occupy step is done.
- **Elimination of the last rival.** The game ends at once. A pending occupy is dropped.
- **Empty deck.** If the deck and the discard are both empty, no card is drawn.
- **Turn cap.** The end of the 400th seat-turn triggers the ranking.
- **Dice order.** The attacker rolls first, then the defender.
