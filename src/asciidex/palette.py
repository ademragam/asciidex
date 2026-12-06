"""Type colors and color helpers for the terminal."""

from __future__ import annotations

TYPE_COLORS: dict[str, str] = {
    "normal": "#a8a77a", "fire": "#ee8130", "water": "#6390f0", "grass": "#5fae3c",
    "electric": "#e8c22a", "ice": "#74cec0", "fighting": "#c22e28", "poison": "#a33ea1",
    "ground": "#d6b55a", "flying": "#9a87e6", "psychic": "#f95587", "bug": "#a6b91a",
    "rock": "#b6a136", "ghost": "#735797", "dragon": "#6f35fc", "dark": "#705746",
    "steel": "#9ea5b8", "fairy": "#d685ad",
}


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def rgb_to_256(r: int, g: int, b: int) -> int:
    """Nearest xterm-256 color, for terminals without truecolor."""
    steps = (0, 95, 135, 175, 215, 255)

    def nearest(v: int) -> int:
        return min(range(6), key=lambda i: abs(steps[i] - v))

    cube = 16 + 36 * nearest(r) + 6 * nearest(g) + nearest(b)
    cube_rgb = (steps[nearest(r)], steps[nearest(g)], steps[nearest(b)])
    gray_i = max(0, min(23, round((sum((r, g, b)) / 3 - 8) / 10)))
    gray = 8 + gray_i * 10

    def dist(c: tuple[int, int, int]) -> int:
        return sum((a - b) ** 2 for a, b in zip(c, (r, g, b)))

    return cube if dist(cube_rgb) <= dist((gray, gray, gray)) else 232 + gray_i
