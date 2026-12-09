"""Chunky pixel particles used by every attack effect."""

from dataclasses import dataclass
from enum import Enum, auto

import pygame

from display.colors import Color, scale_color


class Blend(Enum):
    """How a pixel block is drawn on the screen."""

    SOLID = auto()
    ADD = auto()
    ALPHA = auto()


class PixelBrush:
    """Draws pixel blocks snapped to the art grid."""

    __alpha_cache: dict[tuple[int, Color, int], pygame.Surface] = {}

    def __init__(self, scale: int) -> None:
        """Remember the screen pixels per art pixel."""
        self.__scale: int = scale

    @property
    def scale(self) -> int:
        """Screen pixels per art pixel."""
        return self.__scale

    def block(self, surface: pygame.Surface, x: float, y: float,
              color: Color, size: int = 1, blend: Blend = Blend.ADD,
              strength: float = 1.0) -> None:
        """Draw a size*size art pixel block centered near (x, y).

        Args:
            surface: Target screen surface.
            x, y: Screen position.
            color: Block color.
            size: Side length in art pixels.
            blend: Solid, additive glow or alpha blending.
            strength: 0..1, fades the block.
        """
        if strength <= 0.02:
            return
        s = self.__scale
        side = size * s
        px = int(x // s) * s - (size // 2) * s
        py = int(y // s) * s - (size // 2) * s
        rect = pygame.Rect(px, py, side, side)
        if blend == Blend.ADD:
            surface.fill(scale_color(color, strength), rect,
                         special_flags=pygame.BLEND_RGB_ADD)
        elif blend == Blend.SOLID and strength >= 0.99:
            surface.fill(color, rect)
        else:
            alpha = int(255 * min(1.0, strength)) // 16 * 16
            key = (side, color, alpha)
            tile = self.__alpha_cache.get(key)
            if tile is None:
                tile = pygame.Surface((side, side))
                tile.fill(color)
                tile.set_alpha(alpha)
                self.__alpha_cache[key] = tile
            surface.blit(tile, rect.topleft)

    def shape(self, surface: pygame.Surface, x: float, y: float,
              color: Color, shape: str, size: int, blend: Blend,
              strength: float) -> None:
        """Draw a square, a plus or a diamond made of blocks."""
        s = self.__scale
        if shape == "plus" and size >= 2:
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                self.block(surface, x + dx * s, y + dy * s, color, 1,
                           blend, strength)
        elif shape == "diamond" and size >= 2:
            self.block(surface, x, y, color, 1, blend, strength)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self.block(surface, x + dx * s, y + dy * s, color, 1,
                           blend, strength * 0.55)
        else:
            self.block(surface, x, y, color, size, blend, strength)


@dataclass
class Particle:
    """One moving pixel. Positions and speeds are in screen pixels."""

    x: float
    y: float
    vx: float
    vy: float
    life: float
    color: Color
    size: int = 1
    gravity: float = 0.0
    drag: float = 0.0
    blend: Blend = Blend.ADD
    shape: str = "square"
    shrink: bool = True
    age: float = 0.0

    @property
    def alive(self) -> bool:
        """True until the particle reaches its life time."""
        return self.age < self.life


class ParticleSystem:
    """A bag of particles updated and drawn together."""

    def __init__(self, brush: PixelBrush) -> None:
        """Start empty."""
        self.__brush: PixelBrush = brush
        self.__items: list[Particle] = []

    def __len__(self) -> int:
        """Number of living particles."""
        return len(self.__items)

    def add(self, particle: Particle) -> None:
        """Add a particle."""
        self.__items.append(particle)

    def update(self, dt: float) -> None:
        """Move every particle and drop the dead ones."""
        for p in self.__items:
            p.age += dt
            p.vy += p.gravity * dt
            if p.drag:
                k = max(0.0, 1.0 - p.drag * dt)
                p.vx *= k
                p.vy *= k
            p.x += p.vx * dt
            p.y += p.vy * dt
        self.__items = [p for p in self.__items if p.alive]

    def draw(self, surface: pygame.Surface) -> None:
        """Draw every particle, fading and shrinking with age."""
        for p in self.__items:
            k = 1.0 - p.age / p.life
            size = p.size
            if p.shrink and size > 1 and k < 0.5:
                size -= 1
            self.__brush.shape(surface, p.x, p.y, p.color, p.shape, size,
                               p.blend, k if p.blend != Blend.SOLID
                               else min(1.0, k * 3))
