"""The colours and distances of Vatayana's own apps, in one place: deep blue and gold, with a green, a red and a teal beside them.

By day they stand on a pale blue sea, at night on a dark one. tools/test-colours.py measures whether everything can be read.
"""
DAY = {
    "ground": "#eef4fb",        # behind everything
    "card": "#ffffff", "rim": "#c6d5ea",                    # what cards are made of, and their edge
    "ink": "#13233f", "quiet": "#3f506b",                   # words, and less important ones
    "face": "#f5f9fe", "edge": "#5b6c86",                   # calm buttons and boxes to type in
    "pale": "#dfeafa",          # what's chosen in a list, or under the pointer
    "main": "#17479e", "over": "#1f57bb", "on": "#ffffff",  # the most important button, under the pointer, and the words on it
    "gold": "#b07818", "blue": "#1f5fc4",
    "good": "#17753f", "bad": "#b8261f", "warn": "#8f5b00", "teal": "#0b7285", "sign": "#ffffff",       # and the sign on those four
    "haze": "#ffffff"}          # between the picture and a page's name
NIGHT = {
    "ground": "#131c2e",
    "card": "#1c2840", "rim": "#354871",
    "ink": "#f3f6fc", "quiet": "#b3c0d6",
    "face": "#28375a", "edge": "#8194b6",
    "pale": "#2c3d63",
    "main": "#e8b64a", "over": "#f3c663", "on": "#1d1503",
    "gold": "#d9a441", "blue": "#8ab4ff",
    "good": "#5fd08a", "bad": "#ff8d85", "warn": "#ffc861", "teal": "#5ccfe0", "sign": "#131c2e",
    "haze": "#0a142e"}
HAZE = {False: .54, True: .60}  # how thick that is by day, and at night
GLASS = {False: .74, True: .74} # how much of a card's own colour there is. The rest is the painting behind it
SIDE, WIDEST = 28, 1000         # beside a page, and how wide it gets
ROUND = 8                       # corners of cards. Buttons have 6

# The windows' colours in Vatayana's two colour schemes, and its gold. With any others, the apps take on those.
SCHEMES, ACCENT = {(243, 243, 243): DAY, (32, 32, 32): NIGHT}, (166, 106, 0)
MIXED = {(192, 150, 76), (127, 85, 11)}         # KDE mixes the gold with the window's colour, once someone has switched between light and dark


def brightness(colour):
    """How bright a colour (red, green, blue) is to the eye, from 0 to 1."""
    red, green, blue = (x / 3294.6 if x <= 10 else ((x / 255 + .055) / 1.055) ** 2.4 for x in colour)
    return .2126 * red + .7152 * green + .0722 * blue


def contrast(one, other):
    """1 for the same colour, 21 for black on white. Words need 4.5, large ones and signs need 3."""
    dark, light = sorted((brightness(one), brightness(other)))
    return (light + .05) / (dark + .05)
