"""Classic 42-territory world map for rules-v1. Map data only, no logic.

Map order (the order of TERRITORIES) fixes card types: index % 3 gives the type.
"""

CONTINENTS = {
    "North America": (5, ("Alaska", "Alberta", "Central America", "Eastern United States",
                          "Greenland", "Northwest Territory", "Ontario", "Quebec",
                          "Western United States")),
    "South America": (2, ("Argentina", "Brazil", "Peru", "Venezuela")),
    "Europe": (5, ("Great Britain", "Iceland", "Northern Europe", "Scandinavia",
                   "Southern Europe", "Ukraine", "Western Europe")),
    "Africa": (3, ("Congo", "East Africa", "Egypt", "Madagascar", "North Africa",
                   "South Africa")),
    "Asia": (7, ("Afghanistan", "China", "India", "Irkutsk", "Japan", "Kamchatka",
                 "Middle East", "Mongolia", "Siam", "Siberia", "Ural", "Yakutsk")),
    "Australia": (2, ("Eastern Australia", "Indonesia", "New Guinea", "Western Australia")),
}

TERRITORIES = tuple(name for _, (_, names) in CONTINENTS.items() for name in names)

CONTINENT_OF = {name: cont for cont, (_, names) in CONTINENTS.items() for name in names}

CARD_TYPES = ("infantry", "cavalry", "artillery")

# Each pair is one undirected border. Adjacency is built from these pairs, so it is symmetric.
BORDERS = (
    # North America
    ("Alaska", "Alberta"), ("Alaska", "Northwest Territory"), ("Alberta", "Northwest Territory"),
    ("Alberta", "Ontario"), ("Alberta", "Western United States"),
    ("Central America", "Western United States"), ("Central America", "Eastern United States"),
    ("Eastern United States", "Western United States"), ("Eastern United States", "Ontario"),
    ("Eastern United States", "Quebec"), ("Greenland", "Northwest Territory"),
    ("Greenland", "Ontario"), ("Greenland", "Quebec"), ("Northwest Territory", "Ontario"),
    ("Ontario", "Quebec"), ("Ontario", "Western United States"),
    # South America
    ("Argentina", "Peru"), ("Argentina", "Brazil"), ("Brazil", "Venezuela"),
    ("Brazil", "Peru"), ("Peru", "Venezuela"),
    # Europe
    ("Great Britain", "Iceland"), ("Great Britain", "Scandinavia"),
    ("Great Britain", "Northern Europe"), ("Great Britain", "Western Europe"),
    ("Iceland", "Scandinavia"), ("Northern Europe", "Western Europe"),
    ("Northern Europe", "Southern Europe"), ("Northern Europe", "Ukraine"),
    ("Northern Europe", "Scandinavia"), ("Scandinavia", "Ukraine"),
    ("Southern Europe", "Western Europe"), ("Southern Europe", "Ukraine"),
    # Africa
    ("Congo", "North Africa"), ("Congo", "East Africa"), ("Congo", "South Africa"),
    ("East Africa", "Egypt"), ("East Africa", "Madagascar"), ("East Africa", "South Africa"),
    ("East Africa", "North Africa"), ("Egypt", "North Africa"), ("Madagascar", "South Africa"),
    # Asia
    ("Afghanistan", "China"), ("Afghanistan", "India"), ("Afghanistan", "Middle East"),
    ("Afghanistan", "Ural"), ("China", "Mongolia"), ("China", "Siberia"), ("China", "Ural"),
    ("China", "India"), ("China", "Siam"), ("India", "Middle East"), ("India", "Siam"),
    ("Irkutsk", "Siberia"), ("Irkutsk", "Yakutsk"), ("Irkutsk", "Kamchatka"),
    ("Irkutsk", "Mongolia"), ("Japan", "Kamchatka"), ("Japan", "Mongolia"),
    ("Kamchatka", "Yakutsk"), ("Kamchatka", "Mongolia"), ("Mongolia", "Siberia"),
    ("Siberia", "Ural"), ("Siberia", "Yakutsk"),
    # Australia
    ("Eastern Australia", "Western Australia"), ("Eastern Australia", "New Guinea"),
    ("Indonesia", "New Guinea"), ("Indonesia", "Western Australia"),
    ("New Guinea", "Western Australia"),
    # Between continents
    ("Alaska", "Kamchatka"), ("Greenland", "Iceland"), ("Central America", "Venezuela"),
    ("Brazil", "North Africa"), ("Western Europe", "North Africa"),
    ("Southern Europe", "North Africa"), ("Southern Europe", "Egypt"),
    ("Southern Europe", "Middle East"), ("Ukraine", "Middle East"), ("Ukraine", "Afghanistan"),
    ("Ukraine", "Ural"), ("Egypt", "Middle East"), ("East Africa", "Middle East"),
    ("Siam", "Indonesia"),
)

NEIGHBORS = {name: tuple(sorted({b for a, b in BORDERS if a == name} |
                                {a for a, b in BORDERS if b == name}))
             for name in TERRITORIES}
