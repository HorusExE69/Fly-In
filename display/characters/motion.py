"""Whole-body jumps played during some attacks (dodge, dive)."""

import math

from display.characters.spec import AttackStyle


def attack_motion(style: AttackStyle, t: float) -> tuple[float, float]:
    """Whole-body offset in art pixels during an attack.

    Args:
        style: The attack style.
        t: Attack progress from 0 to 1.

    Returns:
        (dx, dy) for a character facing right.
    """
    t = max(0.0, min(1.0, t))
    if style == AttackStyle.DODGE:
        if t < 0.15 or t > 0.85:
            return (0.0, 0.0)
        k = (t - 0.15) / 0.7
        return (-16 * math.sin(math.pi * k), -12 * math.sin(math.pi * k))
    if style == AttackStyle.DIVE:
        if t < 0.12:
            return (0.0, 0.0)
        if t < 0.45:
            k = _ease((t - 0.12) / 0.33)
            return (-5 * k, -30 * k)
        if t < 0.65:
            k = ((t - 0.45) / 0.2) ** 2
            return (-5 + 19 * k, -30 + 30 * k)
        k = _ease((t - 0.65) / 0.35)
        return (14 * (1 - k), 0.0)
    return (0.0, 0.0)


def _ease(t: float) -> float:
    """Smoothstep easing."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)
