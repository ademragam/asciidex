"""Color palette shared by every colors.txt mask.

Each character in a mask selects one color for the character at the same
position in art.txt. Keep this table small: a short palette keeps the art
consistent across contributors. Values are xterm-256 color indexes.
"""

PALETTE: dict[str, int] = {
    "k": 240,  # dark gray - outlines, shadows
    "w": 255,  # white - eye shine, highlights
    "s": 248,  # light gray
    "r": 196,  # red
    "R": 124,  # dark red
    "o": 208,  # orange
    "y": 220,  # yellow
    "n": 130,  # brown
    "g": 112,  # light green
    "G": 28,   # green
    "t": 79,   # teal
    "T": 30,   # dark teal
    "b": 75,   # light blue
    "B": 26,   # blue
    "p": 211,  # pink
    "P": 165,  # purple
    "m": 177,  # lilac
}

# Characters that leave the art character uncolored (terminal default).
NO_COLOR = {" ", "."}

TYPE_COLORS: dict[str, int] = {
    "normal": 145, "fire": 202, "water": 33, "grass": 70, "electric": 220,
    "ice": 116, "fighting": 160, "poison": 134, "ground": 179, "flying": 147,
    "psychic": 205, "bug": 106, "rock": 136, "ghost": 97, "dragon": 63,
    "dark": 95, "steel": 109, "fairy": 218,
}
