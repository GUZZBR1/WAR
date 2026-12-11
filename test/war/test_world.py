from war.world import BORDERS, CONTINENTS, NEIGHBORS, TERRITORIES


def test_forty_two_territories_in_six_continents():
    assert len(TERRITORIES) == 42
    assert len(CONTINENTS) == 6
    assert len(set(TERRITORIES)) == 42


def test_continent_bonuses_match_rules():
    bonuses = {name: bonus for name, (bonus, _) in CONTINENTS.items()}
    assert bonuses == {
        "North America": 5, "South America": 2, "Europe": 5,
        "Africa": 3, "Asia": 7, "Australia": 2,
    }


def test_adjacency_is_symmetric():
    for a, b in BORDERS:
        assert b in NEIGHBORS[a]
        assert a in NEIGHBORS[b]


def test_every_territory_has_a_neighbor_and_the_map_is_connected():
    seen = {TERRITORIES[0]}
    frontier = [TERRITORIES[0]]
    while frontier:
        name = frontier.pop()
        for other in NEIGHBORS[name]:
            if other not in seen:
                seen.add(other)
                frontier.append(other)
    assert all(NEIGHBORS[name] for name in TERRITORIES)
    assert seen == set(TERRITORIES)
