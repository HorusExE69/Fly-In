"""Small color helpers shared by every painter."""

import zlib

import pygame

Color = tuple[int, int, int]

WHITE: Color = (255, 255, 255)
BLACK: Color = (0, 0, 0)
OUTLINE: Color = (26, 20, 38)


def _clamp(value: float) -> int:
    """Keep a color channel inside 0..255."""
    return max(0, min(255, int(round(value))))


def mix(a: Color, b: Color, t: float) -> Color:
    """Blend two colors: t=0 gives a, t=1 gives b."""
    return (
        _clamp(a[0] + (b[0] - a[0]) * t),
        _clamp(a[1] + (b[1] - a[1]) * t),
        _clamp(a[2] + (b[2] - a[2]) * t),
    )


def shade(color: Color, factor: float) -> Color:
    """Darken (factor < 1) or lighten (factor > 1) a color."""
    if factor <= 1.0:
        return (
            _clamp(color[0] * factor),
            _clamp(color[1] * factor),
            _clamp(color[2] * factor),
        )
    return mix(color, WHITE, min(1.0, factor - 1.0))


def scale_color(color: Color, k: float) -> Color:
    """Multiply every channel by k (used to fade additive glows)."""
    return shade(color, max(0.0, min(1.0, k)))


def parse_color(name: str | None, default: Color) -> Color:
    """Turn a map color name into RGB.

    Known names (red, gold, ...) use pygame's color table. Any other
    word gets a stable color built from its hash, so every map color
    still gives visual feedback.

    Args:
        name: Color word from the map, or None.
        default: Color used when no name is given.

    Returns:
        An RGB tuple.
    """
    if not name:
        return default
    try:
        known = pygame.Color(name)
        return (known.r, known.g, known.b)
    except ValueError:
        made = pygame.Color(0, 0, 0)
        made.hsva = (zlib.crc32(name.encode()) % 360, 65, 85, 100)
        return (made.r, made.g, made.b)
