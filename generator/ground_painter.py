"""Paints the ground, the path textures and the scenery.

Tiles (grass, dirt, cobble) wrap around their edges so they can be
repeated without seams. Scenery sprites are small and outlined.
"""

import math
import random

import pygame

from generator.canvas import PixelCanvas
from display.colors import OUTLINE, WHITE, Color, mix, shade

GRASS: Color = (74, 122, 72)
DIRT: Color = (150, 114, 80)


class GroundPainter:
    """Paints every background asset."""

    TILE = 16
    PATH = 32
    DECO = 16
    DECO_NAMES = (
        "flower_red", "flower_yellow", "flower_blue", "rock_small",
        "rock_big", "mushroom", "bush", "berry_bush", "stump", "tuft",
        "pebbles",
    )

    def _wrap(self, cv: PixelCanvas, size: int, x: int, y: int,
              color: Color) -> None:
        """Put a pixel, wrapping around the tile edges."""
        cv.put(x % size, y % size, color)

    def grass(self, variant: int) -> pygame.Surface:
        """16x16 grass tile; variant 4 has flowers, variant 5 a pebble."""
        size = self.TILE
        cv = PixelCanvas(size, size)
        cv.rect(0, 0, size, size, GRASS)
        rng = random.Random(100 + variant)
        for _ in range(9):
            x, y = rng.randrange(size), rng.randrange(size)
            self._wrap(cv, size, x, y, shade(GRASS, 1.12))
            self._wrap(cv, size, x, y + 1, shade(GRASS, 0.85))
        for _ in range(8):
            self._wrap(cv, size, rng.randrange(size), rng.randrange(size),
                       shade(GRASS, 0.92))
        if variant == 4:
            for c in ((240, 230, 120), (250, 250, 250)):
                self._wrap(cv, size, rng.randrange(size),
                           rng.randrange(size), c)
        elif variant == 5:
            x, y = rng.randrange(size), rng.randrange(size)
            self._wrap(cv, size, x, y, (150, 150, 140))
            self._wrap(cv, size, x + 1, y, (120, 120, 112))
        return cv.surface

    def dirt(self) -> pygame.Surface:
        """32x32 dirt path texture with pebbles."""
        size = self.PATH
        cv = PixelCanvas(size, size)
        cv.rect(0, 0, size, size, DIRT)
        rng = random.Random(7)
        for _ in range(70):
            k = rng.choice((0.88, 0.93, 1.08))
            self._wrap(cv, size, rng.randrange(size), rng.randrange(size),
                       shade(DIRT, k))
        for _ in range(9):
            x, y = rng.randrange(size), rng.randrange(size)
            self._wrap(cv, size, x, y, (188, 154, 114))
            self._wrap(cv, size, x + 1, y, (176, 142, 104))
            self._wrap(cv, size, x, y + 1, shade(DIRT, 0.72))
            self._wrap(cv, size, x + 1, y + 1, shade(DIRT, 0.72))
        for _ in range(3):
            x, y = rng.randrange(size), rng.randrange(size)
            for i in range(3):
                self._wrap(cv, size, x + i, y + (i == 2), shade(DIRT, 0.8))
        return cv.surface

    def cobble(self) -> pygame.Surface:
        """32x32 cobblestone texture (4 rows of offset stones)."""
        size = self.PATH
        cv = PixelCanvas(size, size)
        mortar = (92, 84, 76)
        cv.rect(0, 0, size, size, mortar)
        rng = random.Random(11)
        stones = ((150, 146, 138), (160, 154, 142), (138, 134, 128))
        for row in range(4):
            off = 4 if row % 2 else 0
            for col in range(4):
                x0, y0 = col * 8 + off, row * 8
                c = rng.choice(stones)
                for y in range(1, 7):
                    for x in range(1, 7):
                        corner = x in (1, 6) and y in (1, 6)
                        if corner:
                            continue
                        color = c
                        if y == 1 or x == 1:
                            color = shade(c, 1.12)
                        elif y == 6 or x == 6:
                            color = shade(c, 0.78)
                        self._wrap(cv, size, x0 + x, y0 + y, color)
                if rng.random() < 0.3:
                    self._wrap(cv, size, x0 + 3, y0 + 4, (90, 140, 80))
        return cv.surface

    def deco(self, name: str) -> pygame.Surface:
        """One 16x16 outlined scenery sprite (see DECO_NAMES)."""
        cv = PixelCanvas(self.DECO, self.DECO)
        flowers = {
            "flower_red": (225, 70, 70),
            "flower_yellow": (245, 210, 70),
            "flower_blue": (110, 150, 240),
        }
        if name in flowers:
            c = flowers[name]
            for sx, top, h in ((5, 8, 5), (9, 7, 6), (12, 10, 3)):
                cv.vline(sx, top + 1, top + h, (70, 130, 60))
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    cv.put(sx + dx, top + dy, c)
                cv.put(sx, top, (255, 240, 150))
            cv.put(7, 12, (90, 160, 70))
        elif name == "rock_small":
            cv.ellipse(8, 11, 4, 2.6, (140, 136, 128))
            cv.hline(6, 8, 9, (175, 172, 164))
            cv.hline(7, 11, 13, (105, 100, 95))
        elif name == "rock_big":
            cv.ellipse(9, 10, 5.5, 4, (132, 128, 122))
            cv.ellipse(4, 12, 2.5, 2, (120, 116, 110))
            cv.hline(6, 9, 7, (170, 166, 158))
            cv.put(7, 8, (170, 166, 158))
            cv.hline(6, 14, 13, (98, 94, 90))
            for x, y in ((11, 7), (12, 8), (5, 11)):
                cv.put(x, y, (90, 150, 80))
        elif name == "mushroom":
            cv.rect(7, 9, 2, 4, (235, 225, 200))
            cv.ellipse(8, 8, 4, 2.4, (210, 60, 60))
            cv.hline(5, 11, 9, (160, 40, 45))
            for x, y in ((6, 7), (9, 6), (10, 8)):
                cv.put(x, y, WHITE)
        elif name in ("bush", "berry_bush"):
            green = (70, 140, 70)
            cv.disc(5, 10, 3, shade(green, 0.85))
            cv.disc(11, 10, 3, shade(green, 0.85))
            cv.disc(8, 8, 4, green)
            cv.disc(7, 6, 1.5, shade(green, 1.3))
            cv.hline(3, 13, 13, shade(green, 0.65))
            if name == "berry_bush":
                for x, y in ((5, 9), (10, 7), (8, 11), (12, 10)):
                    cv.put(x, y, (220, 50, 80))
        elif name == "stump":
            bark = (110, 74, 48)
            cv.rect(5, 9, 6, 4, bark)
            cv.vline(10, 9, 12, shade(bark, 0.75))
            cv.ellipse(8, 8, 3, 1.4, (190, 150, 100))
            cv.put(8, 8, (150, 110, 70))
            cv.put(4, 12, bark)
            cv.put(11, 12, bark)
        elif name == "tuft":
            self._blades(cv, 0)
        elif name == "pebbles":
            for x, y in ((4, 11), (9, 12), (12, 9), (6, 8)):
                cv.rect(x, y, 2, 1, (165, 160, 150))
                cv.put(x, y + 1, (110, 105, 100))
        cv.outline(OUTLINE)
        return cv.surface

    def _blades(self, cv: PixelCanvas, sway: int) -> None:
        """Five grass blades bending with `sway` (-1..1)."""
        for bx, h in ((4, 5), (6, 7), (8, 8), (10, 6), (12, 5)):
            for k in range(h):
                x = bx + round(sway * k / h * 1.6)
                color = mix((50, 100, 55), (130, 200, 100), k / h)
                cv.put(x, 13 - k, color)

    def tuft(self, frame: int) -> pygame.Surface:
        """Grass tuft swaying in the wind (4 frames)."""
        cv = PixelCanvas(self.DECO, self.DECO)
        self._blades(cv, (-1, 0, 1, 0)[frame])
        cv.outline(OUTLINE)
        return cv.surface

    def flower(self, color: Color, frame: int) -> pygame.Surface:
        """Tall flower swaying in the wind (4 frames)."""
        cv = PixelCanvas(self.DECO, self.DECO)
        sway = (-1, 0, 1, 0)[frame]
        top = (8.0, 4.0)
        for k in range(9):
            x = 8 + sway * (k / 8) ** 2 * 2
            cv.put(x, 13 - k, (70, 130, 60))
            top = (x, 13 - k - 1)
        cv.put(top[0] - 1, top[1] + 4, (90, 160, 70))
        cx, cy = top
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            cv.put(cx + dx, cy + dy, color)
        for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
            cv.put(cx + dx, cy + dy, shade(color, 0.8))
        cv.put(cx, cy, (255, 235, 140))
        cv.outline(OUTLINE)
        return cv.surface

    def butterfly(self, color: Color, frame: int) -> pygame.Surface:
        """9x8 butterfly flapping its wings (4 frames)."""
        cv = PixelCanvas(9, 8)
        upper = ((3, 1), (2, 1), (3, 2), (2, 2), (1, 2), (2, 3), (1, 3))
        lower = ((2, 4), (1, 4), (2, 5))
        squeeze = (0, 1, 2, 1)[frame]
        for side in (-1, 1):
            for wing, k in ((upper, 1.0), (lower, 0.8)):
                for dx, y in wing:
                    d = max(1, dx - squeeze)
                    cv.put(4 + side * d, y, shade(color, k))
            cv.put(4 + side * max(1, 3 - squeeze), 1, shade(color, 1.3))
        cv.vline(4, 2, 5, (50, 40, 50))
        cv.put(3, 1, (50, 40, 50))
        cv.put(5, 1, (50, 40, 50))
        cv.outline(OUTLINE)
        return cv.surface

    def bird(self, frame: int) -> pygame.Surface:
        """16x12 seagull flying (4 frames)."""
        cv = PixelCanvas(16, 12)
        body = (240, 240, 235)
        tip_y = (2, 6, 9, 6)[frame]
        joint_y = (4, 6, 7, 6)[frame]
        for side in (-1, 1):
            jx = 8 + side * 3
            tx = 8 + side * 6
            cv.line(8, 6, jx, joint_y, body)
            cv.line(jx, joint_y, tx, tip_y, shade(body, 0.85))
            cv.put(tx, tip_y, (70, 70, 80))
        cv.ellipse(8, 6, 2, 1, body)
        cv.put(10, 6, (240, 180, 60))
        cv.outline(OUTLINE)
        return cv.surface

    def leaf(self, color: Color, frame: int) -> pygame.Surface:
        """8x8 leaf or petal tumbling (4 frames)."""
        cv = PixelCanvas(8, 8)
        a = frame * math.pi / 4
        for t in range(-2, 3):
            x = 4 + math.cos(a) * t
            y = 4 + math.sin(a) * t
            cv.put(x, y, color)
            if abs(t) < 2:
                cv.put(x - math.sin(a), y + math.cos(a), shade(color, 0.8))
        cv.put(4, 4, shade(color, 1.25))
        cv.outline(OUTLINE)
        return cv.surface

    def cloud(self) -> pygame.Surface:
        """64x32 soft cloud shadow drifting over the map."""
        cv = PixelCanvas(64, 32)
        blobs = ((20, 17, 11), (34, 13, 13), (47, 18, 10), (30, 21, 10))
        for y in range(32):
            for x in range(64):
                v = 0.0
                for bx, by, r in blobs:
                    d = math.hypot(x - bx, (y - by) / 0.7)
                    v = max(v, 1 - d / r)
                if v > 0:
                    k = min(1.0, v * 2.2)
                    cv.put(x, y, (10, 20, 30), int(60 * k * k * (3 - 2 * k)))
        return cv.surface

    def sparkle(self, frame: int) -> pygame.Surface:
        """7x7 twinkle (4 frames)."""
        cv = PixelCanvas(7, 7)
        size = (0, 1, 2, 1)[frame]
        c = (255, 250, 200)
        cv.put(3, 3, WHITE)
        for d in range(1, size + 1):
            alpha = 255 if d == 1 else 150
            for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                cv.put(3 + dx, 3 + dy, c, alpha)
        return cv.surface

    def firefly(self, frame: int) -> pygame.Surface:
        """5x5 glowing firefly pulsing (4 frames)."""
        cv = PixelCanvas(5, 5)
        k = (0.5, 0.8, 1.0, 0.8)[frame]
        glow = (210, 255, 120)
        cv.put(2, 2, mix(glow, WHITE, k * 0.6))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            cv.put(2 + dx, 2 + dy, glow, int(150 * k))
        for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
            cv.put(2 + dx, 2 + dy, glow, int(60 * k))
        return cv.surface
