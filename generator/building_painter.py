"""Paints the buildings and their ground plates.

Design space is 64x64 with the ground center at (32, 57). Every
layer (plate, start/end ring, building, flag) uses the same frame
size and anchor, so the game just stacks them.
"""

import math
from enum import Enum

import pygame

from generator.canvas import PixelCanvas
from display.colors import OUTLINE, WHITE, Color, mix, shade

FONT: dict[str, tuple[str, ...]] = {
    "S": ("111", "100", "111", "001", "111"),
    "A": ("010", "101", "111", "101", "101"),
    "L": ("100", "100", "100", "100", "111"),
    "O": ("111", "101", "101", "101", "111"),
    "N": ("110", "101", "101", "101", "101"),
    "B": ("110", "101", "110", "101", "110"),
    "K": ("101", "101", "110", "101", "101"),
}

START_GLOW: Color = (120, 230, 255)
END_GLOW: Color = (255, 220, 100)
START_FLAG: Color = (150, 225, 255)


class Building(Enum):
    """Buildings the generator can paint (value = asset name)."""

    SALOON = "saloon"
    BANK = "bank"
    FLOATING_ISLAND = "floating_island"
    MYSTIC_FOREST = "mystic_forest"


class BuildingPainter:
    """Paints every layer of the buildings."""

    WIDTH = 72
    HEIGHT = 78
    ORIGIN = (4, 12)
    ANCHOR = (36, 69)
    FRAMES = 4

    def _canvas(self) -> PixelCanvas:
        """Empty canvas with the design origin set."""
        cv = PixelCanvas(self.WIDTH, self.HEIGHT)
        cv.set_origin(*self.ORIGIN)
        return cv

    def building(self, kind: Building, frame: int) -> pygame.Surface:
        """One animation frame of a building, without its plate."""
        cv = self._canvas()
        painters = {
            Building.SALOON: self._saloon,
            Building.BANK: self._bank,
            Building.FLOATING_ISLAND: self._island,
            Building.MYSTIC_FOREST: self._forest,
        }
        painters[kind](cv, frame)
        cv.outline(OUTLINE)
        return cv.surface

    def plate(self) -> pygame.Surface:
        """Gray ground plate; the game tints it with the zone color."""
        cv = self._canvas()
        c = WHITE
        cv.ellipse(32, 57, 30, 6.5, shade(c, 0.5))
        cv.ellipse(32, 56, 29, 5.5, shade(c, 0.78))
        cv.ellipse(30, 55, 22, 3.5, shade(c, 0.9))
        cv.outline(OUTLINE)
        return cv.surface

    def ring(self, end: bool, frame: int) -> pygame.Surface:
        """Blinking lights around the plate of the start or end hub."""
        cv = self._canvas()
        glow = END_GLOW if end else START_GLOW
        for i in range(24):
            a = 2 * math.pi * (i + frame * 0.5) / 24
            if i % 2 == frame % 2:
                cv.put(32 + math.cos(a) * 29, 56 + math.sin(a) * 5.5, glow)
        return cv.surface

    def flag(self, end: bool, frame: int) -> pygame.Surface:
        """Pennant (start) or checkered flag (end), waving."""
        cv = self._canvas()
        if end:
            cv.vline(60, 14, 56, (110, 100, 95))
            cv.put(60, 13, END_GLOW)
            for i in range(11):
                wave = round(math.sin(i * 0.7 - frame * 1.6))
                for j in range(7):
                    dark = (i // 2 + j // 2) % 2 == 0
                    cv.put(49 + i, 15 + j + wave,
                           (30, 30, 35) if dark else (245, 245, 245))
        else:
            cv.vline(3, 18, 56, (110, 100, 95))
            cv.put(3, 17, (230, 200, 90))
            for i in range(12):
                wave = round(math.sin(i * 0.7 - frame * 1.6))
                h = max(1, 4 - i // 3)
                cv.vline(4 + i, 21 - h + wave, 21 + h + wave,
                         START_FLAG if i % 4 else shade(START_FLAG, 0.8))
        cv.outline(OUTLINE)
        return cv.surface

    def _text(self, cv: PixelCanvas, x: int, y: int, text: str,
              color: Color) -> None:
        """Write with the 3x5 pixel font."""
        for i, ch in enumerate(text):
            for row, bits in enumerate(FONT.get(ch, ())):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        cv.put(x + i * 4 + col, y + row, color)

    def _saloon(self, cv: PixelCanvas, frame: int) -> None:
        """Western saloon with a false front and swinging doors."""
        wood = (164, 104, 60)
        dark = (90, 52, 32)
        cv.rect(12, 24, 40, 6, (110, 60, 40))
        for y in (25, 27, 29):
            cv.hline(12, 51, y, (90, 48, 34))
        cv.rect(10, 29, 44, 26, wood)
        for y in range(31, 54, 3):
            cv.hline(10, 53, y, shade(wood, 0.82))
        cv.vline(10, 29, 54, shade(wood, 1.15))
        cv.vline(53, 29, 54, shade(wood, 0.7))
        front = (178, 116, 68)
        cv.hline(24, 39, 12, shade(front, 0.8))
        cv.rect(24, 13, 16, 2, front)
        cv.hline(20, 43, 14, shade(front, 0.8))
        cv.rect(20, 15, 24, 2, front)
        cv.hline(15, 48, 16, shade(front, 0.8))
        cv.rect(15, 17, 34, 13, front)
        cv.vline(48, 17, 29, shade(front, 0.75))
        cv.rect(18, 18, 28, 8, dark)
        cv.hline(18, 45, 18, shade(dark, 1.3))
        self._text(cv, 21, 20, "SALOON", (245, 222, 170))
        flicker = (1.0, 0.85, 1.0, 0.92)[frame]
        light = shade((255, 200, 90), flicker)
        for wx in (14, 41):
            cv.rect(wx, 39, 9, 8, dark)
            cv.rect(wx + 1, 40, 7, 6, light)
            cv.vline(wx + 4, 40, 45, dark)
            cv.hline(wx + 1, wx + 7, 42, dark)
            cv.put(wx + 1, 40, shade(light, 1.3))
        cv.rect(27, 40, 10, 15, (40, 24, 16))
        swing = (0, 1, 0, -1)[frame]
        for dx in (27, 32):
            cv.rect(dx + (swing if dx == 27 else -swing), 43, 5, 7,
                    (196, 140, 90))
            for sy in (45, 47):
                cv.hline(dx, dx + 4, sy, (150, 100, 60))
        awning = (128, 52, 42)
        cv.rect(6, 32, 52, 3, awning)
        for x in range(6, 58, 4):
            cv.vline(x, 32, 34, (230, 210, 170))
        cv.hline(8, 55, 35, (60, 34, 24), 160)
        for px in (8, 55):
            cv.rect(px, 35, 2, 20, dark)
        cv.rect(6, 54, 52, 3, (130, 82, 48))
        for x in range(8, 58, 5):
            cv.put(x, 55, (100, 62, 38))
        cv.rect(50, 48, 6, 7, (140, 85, 45))
        for y in (49, 52):
            cv.hline(50, 55, y, (70, 60, 60))
        lamp = (255, 230, 140) if frame % 2 == 0 else (255, 200, 90)
        cv.put(25, 37, lamp)
        cv.put(25, 38, shade(lamp, 0.8))
        cv.put(24, 37, lamp, 90)
        cv.put(26, 37, lamp, 90)

    def _bank(self, cv: PixelCanvas, frame: int) -> None:
        """Stone bank with columns, a pediment and a gold coin."""
        stone = (214, 204, 182)
        cv.rect(10, 55, 44, 2, shade(stone, 0.9))
        cv.rect(13, 53, 38, 2, stone)
        cv.rect(16, 51, 32, 2, shade(stone, 1.08))
        cv.rect(9, 27, 46, 24, stone)
        for y in range(30, 51, 4):
            cv.hline(9, 54, y, shade(stone, 0.88))
            off = 0 if (y // 4) % 2 else 3
            for x in range(9 + off, 55, 6):
                cv.vline(x, y + 1, min(y + 3, 50), shade(stone, 0.9))
        cv.vline(54, 27, 50, shade(stone, 0.75))
        cv.rect(28, 36, 8, 15, (90, 55, 35))
        cv.hline(29, 34, 35, (90, 55, 35))
        cv.hline(28, 35, 36, (200, 160, 50))
        cv.vline(31, 37, 50, (70, 42, 28))
        cv.put(34, 44, (255, 215, 80))
        pillar = (238, 234, 222)
        for px in (12, 21, 39, 48):
            cv.rect(px, 29, 4, 21, pillar)
            cv.vline(px, 29, 49, shade(pillar, 1.1))
            cv.vline(px + 3, 29, 49, shade(pillar, 0.8))
            cv.rect(px - 1, 28, 6, 2, shade(pillar, 0.92))
            cv.rect(px - 1, 49, 6, 2, shade(pillar, 0.88))
        cv.rect(7, 22, 50, 6, shade(stone, 1.05))
        cv.hline(7, 56, 27, shade(stone, 0.8))
        self._text(cv, 25, 22, "BANK", (190, 145, 40))
        for y in range(10, 22):
            half = (y - 10) * 25.5 / 11
            cv.hline(31.5 - half, 32.5 + half, y, shade(stone, 0.95))
            cv.put(32.5 + half, y, shade(stone, 0.75))
            cv.put(31.5 - half, y, shade(stone, 1.15))
        gold = (240, 190, 60)
        cv.disc(32, 17, 3, gold)
        cv.vline(32, 15, 19, shade(gold, 0.7))
        glint = ((30, 15), (34, 16), (33, 19), (31, 18))[frame]
        cv.put(*glint, WHITE)
        cv.ellipse(52, 53, 2.5, 2, (200, 170, 110))
        cv.put(52, 50, (160, 130, 80))
        cv.put(52, 53, gold)
        if frame in (1, 3):
            cv.put(49, 49, (255, 250, 200))

    def _island(self, cv: PixelCanvas, frame: int) -> None:
        """Rock island hovering above its shadow, with a waterfall."""
        cv.ellipse(32, 56, 16, 2.5, (0, 0, 0), 90)
        f = (0, -1, -2, -1)[frame]
        rock = (120, 84, 60)
        for y in range(27, 50):
            k = (y - 27) / 23
            half = 22 * (1 - k ** 0.85) + ((y * 7) % 3 - 1)
            if half < 0.5:
                continue
            c = mix(rock, (90, 76, 70), k)
            if y % 5 == 0:
                c = shade(c, 0.8)
            cv.hline(32 - half, 32 + half * 0.9, y + f, c)
            cv.put(32 + half * 0.9, y + f, shade(c, 0.7))
        for vx, length in ((14, 6), (22, 4), (44, 7), (50, 3)):
            for i in range(length):
                cv.put(vx + (i % 2), 28 + i + f, (70, 140, 60))
        cry = (0.7, 1.0, 0.8, 0.5)[frame]
        crystals = ((24, 43, (210, 110, 255)), (39, 46, (110, 230, 255)))
        for cx, cy, c in crystals:
            pts = [(cx, cy - 3 + f), (cx + 2, cy + f), (cx, cy + 3 + f),
                   (cx - 2, cy + f)]
            cv.polygon(pts, shade(c, 0.6 + 0.4 * cry))
            cv.put(cx, cy - 1 + f, WHITE)
        for i, y in enumerate(range(28, 52)):
            water = (110, 190, 255) if (i + frame) % 3 else (200, 235, 255)
            cv.put(34, y + f, water, max(60, 230 - i * 7))
            cv.put(35, y + f, shade(water, 0.85), max(50, 210 - i * 7))
        grass = (92, 170, 80)
        cv.ellipse(32, 26 + f, 24, 4, (110, 80, 55))
        cv.ellipse(32, 24 + f, 24, 5, grass)
        cv.ellipse(30, 23 + f, 18, 3, shade(grass, 1.15))
        for gx in range(10, 55, 4):
            cv.put(gx, 21 + f + (gx % 3 == 0), shade(grass, 1.3))
        cv.rect(17, 13 + f, 2, 10, (110, 70, 45))
        leaf = (70, 150, 70)
        cv.disc(14, 13 + f, 4, shade(leaf, 0.85))
        cv.disc(22, 13 + f, 4, shade(leaf, 0.85))
        cv.disc(18, 10 + f, 6, leaf)
        cv.disc(16, 8 + f, 2, shade(leaf, 1.3))
        stone = (180, 175, 165)
        cv.rect(40, 14 + f, 3, 10, stone)
        cv.vline(42, 14 + f, 23 + f, shade(stone, 0.75))
        cv.put(40, 13 + f, stone)
        cv.rect(46, 18 + f, 3, 6, stone)
        cv.vline(48, 18 + f, 23 + f, shade(stone, 0.75))
        g = (0, 1, 2, 1)[frame]
        cv.polygon([(44, 5 + g), (46, 8 + g), (44, 11 + g), (42, 8 + g)],
                   (120, 240, 255))
        cv.put(44, 7 + g, WHITE)
        cv.rect(7, 36 - g, 3, 2, rock)
        cv.rect(56, 31 - g, 2, 2, rock)

    def _forest(self, cv: PixelCanvas, frame: int) -> None:
        """Dense glowing forest behind a wall of thorns."""
        for tx, top in ((14, 18), (31, 13), (48, 17)):
            cv.rect(tx - 1, top + 10, 3, 18, (50, 38, 46))
            cv.disc(tx, top + 6, 7, (32, 66, 74))
            cv.disc(tx - 3, top + 9, 5, (28, 58, 66))
            cv.disc(tx + 1, top + 3, 4, (44, 86, 92))
        for tx, top in ((21, 20), (43, 22)):
            cv.rect(tx - 1, top + 12, 4, 22, (64, 44, 54))
            cv.vline(tx - 1, top + 12, top + 33, (84, 60, 70))
            cv.disc(tx, top + 8, 9, (40, 92, 84))
            cv.disc(tx - 5, top + 11, 6, (34, 80, 76))
            cv.disc(tx + 5, top + 10, 6, (36, 84, 78))
            cv.disc(tx - 1, top + 4, 6, (60, 124, 104))
            cv.disc(tx - 3, top + 2, 2, (100, 170, 130))
            for lx, ly in ((-6, 6), (5, 3), (2, 12), (-2, 9)):
                cv.put(tx + lx, top + ly, (130, 90, 190))
        for i in range(52):
            y = 49 + round(math.sin(i * 0.6) * 1.5)
            cv.put(6 + i, y, (40, 30, 40) if i % 2 else (90, 60, 90), 200)
        for i in range(48):
            fx = 6 + i
            fy = 52 + round(math.sin(i * 0.9) * 2)
            cv.put(fx, fy, (60, 40, 60))
            cv.put(fx, fy + 1, (80, 54, 76))
            if i % 4 == 0:
                cv.put(fx, fy - 1, (220, 210, 220))
                cv.put(fx + 1, fy - 2, (180, 160, 190))
        pulse = (0.6, 0.85, 1.0, 0.8)[frame]
        shrooms = ((12, 53, (100, 240, 255)), (33, 55, (255, 120, 230)),
                   (52, 52, (140, 255, 170)))
        for mx, my, c in shrooms:
            cv.vline(mx, my, my + 1, (230, 220, 200))
            cv.hline(mx - 1, mx + 1, my - 1, shade(c, pulse))
            cv.put(mx, my - 2, shade(c, pulse))
            cv.put(mx - 2, my - 1, c, int(90 * pulse))
            cv.put(mx + 2, my - 1, c, int(90 * pulse))
        for i in range(7):
            phase = frame * math.pi / 2 + i * 1.7
            bx = 10 + (i * 41) % 46 + math.cos(phase) * 2
            by = 22 + (i * 23) % 26 + math.sin(phase * 1.3) * 2
            cv.put(bx, by, (230, 255, 140))
            cv.put(bx + 1, by, (200, 255, 120), 110)
            cv.put(bx, by + 1, (200, 255, 120), 110)
        for row, alpha in ((46, 50), (47, 70), (48, 50)):
            for x in range(4, 60):
                if (x + row + frame * 2) % 7 < 5 and cv.alpha_at(x, row):
                    cv.put(x, row, (200, 220, 255), alpha)
