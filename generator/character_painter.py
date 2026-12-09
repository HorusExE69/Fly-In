"""Paints one character frame, pixel by pixel, from a spec and a pose.

Design space is a 32x32 character facing right, feet on row 28.
The canvas is padded so raised weapons and wings still fit.
"""

import math

import pygame

from generator.canvas import PixelCanvas
from generator.poses import Pose
from display.characters.spec import (
    CharacterSpec, EffectKind, Extra, HeadGear, Outfit, WeaponKind,
)
from display.colors import OUTLINE, WHITE, Color, mix, shade

Point = tuple[float, float]

LONG_HAIR = (HeadGear.TIARA, HeadGear.LEAF_CROWN)
HOODS = (HeadGear.WIND_HOOD, HeadGear.STONE_HOOD, HeadGear.PSY_HOOD,
         HeadGear.FEATHER_HOOD)


def along(x: float, y: float, angle: float, d: float,
          p: float = 0.0) -> Point:
    """Point at distance d along angle, plus p on the side.

    Positive p goes to the left of the direction (up when the
    direction points forward).
    """
    a = math.radians(angle)
    q = math.radians(angle - 90)
    return (x + math.cos(a) * d + math.cos(q) * p,
            y + math.sin(a) * d + math.sin(q) * p)


class CharacterPainter:
    """Draws frames for one character spec."""

    WIDTH = 40
    HEIGHT = 44
    ORIGIN = (4, 10)
    ANCHOR = (20, 39)

    def __init__(self, spec: CharacterSpec) -> None:
        """Prepare the derived colors of the spec."""
        self.__s: CharacterSpec = spec
        if spec.outfit in (Outfit.GI, Outfit.DRESS):
            self.__pants: Color = shade(spec.main, 0.8)
        elif spec.outfit == Outfit.ARMOR:
            self.__pants = shade(spec.main, 0.7)
        else:
            self.__pants = shade(spec.main, 0.55)
        if spec.outfit == Outfit.VEST:
            self.__sleeve: Color = spec.accent
        else:
            self.__sleeve = spec.main

    def paint(self, pose: Pose) -> pygame.Surface:
        """Paint and outline one frame.

        Args:
            pose: Body part positions for this frame.

        Returns:
            A transparent WIDTH x HEIGHT surface.
        """
        cv = PixelCanvas(self.WIDTH, self.HEIGHT)
        cv.set_origin(self.ORIGIN[0] + pose.shift,
                      self.ORIGIN[1] + pose.lift)
        tdx = 1 if pose.lean >= 2 else 0
        hx = max(-1, min(2, pose.lean))
        ty = 18 + pose.body_dy
        hy = 8 + pose.body_dy
        x0 = 12 + tdx

        self._back_extra(cv, pose, x0, ty)
        back_front = pose.arm_back < 30
        if not back_front:
            self._arm(cv, pose.arm_back, x0 + 1, ty + 1, True)
        self._leg(cv, 13, pose.leg_back, True)
        self._leg(cv, 16, pose.leg_front, False)
        self._torso(cv, x0, ty)
        self._head(cv, 10 + hx, hy, pose)
        self._front_extra(cv, x0, ty)
        if back_front:
            self._arm(cv, pose.arm_back, x0 + 1, ty + 1, True)
        hand = along(x0 + 5, ty + 1, pose.arm_front, 4)
        self._weapon(cv, hand, pose)
        self._arm(cv, pose.arm_front, x0 + 5, ty + 1, False)
        if pose.armor > 0:
            self._stone(cv, pose.armor, 10 + hx, hy)
        cv.outline(OUTLINE)
        return cv.surface

    def _leg(self, cv: PixelCanvas, x: int, off: tuple[int, int],
             back: bool) -> None:
        """One leg with its boot; dy < 0 lifts the foot."""
        k = 0.78 if back else 1.0
        pants = shade(self.__pants, k)
        boots = shade(self.__s.boots, k)
        lx = x + off[0]
        bottom = 28 + off[1]
        for y in range(25, bottom - 1):
            cv.hline(lx, lx + 2, y, pants)
        cv.hline(lx, lx + 2, bottom - 1, boots)
        cv.hline(lx, lx + 3, bottom, boots)
        cv.put(lx + 3, bottom, shade(boots, 0.8))

    def _torso(self, cv: PixelCanvas, x0: int, ty: int) -> None:
        """Torso with its outfit details."""
        s = self.__s
        main = s.main
        outfit = s.outfit
        if outfit in (Outfit.ROBE, Outfit.DRESS):
            self._skirt(cv, x0, ty, outfit == Outfit.DRESS)
        cv.hline(x0 + 1, x0 + 6, ty, main)
        cv.rect(x0, ty + 1, 8, 6, main)
        cv.vline(x0, ty + 1, ty + 5, shade(main, 1.12))
        cv.vline(x0 + 7, ty + 1, ty + 6, shade(main, 0.78))
        cv.hline(x0 + 1, x0 + 6, ty + 6, shade(main, 0.85))
        if outfit == Outfit.ROBE:
            cv.vline(x0 + 5, ty + 1, ty + 6, s.accent)
            cv.hline(x0, x0 + 7, ty + 4, shade(s.accent, 0.8))
        elif outfit == Outfit.DRESS:
            cv.hline(x0, x0 + 7, ty + 4, s.accent)
            cv.put(x0 + 5, ty + 1, s.accent)
        elif outfit == Outfit.ARMOR:
            cv.hline(x0 + 2, x0 + 3, ty + 1, shade(main, 1.4))
            cv.put(x0 + 2, ty + 2, shade(main, 1.25))
            cv.rect(x0 + 4, ty + 2, 2, 6, s.accent)
            cv.hline(x0, x0 + 7, ty + 5, s.boots)
            cv.put(x0 + 5, ty + 5, (230, 200, 90))
        elif outfit == Outfit.TUNIC:
            cv.hline(x0 + 2, x0 + 5, ty, s.accent)
            cv.hline(x0, x0 + 7, ty + 4, s.boots)
            cv.put(x0 + 5, ty + 4, (230, 200, 90))
            cv.hline(x0, x0 + 7, ty + 7, shade(main, 0.9))
        elif outfit == Outfit.VEST:
            cv.rect(x0 + 3, ty, 3, 7, s.accent)
            cv.vline(x0 + 6, ty + 1, ty + 4, shade(main, 0.9))
            star = (255, 215, 80)
            cv.put(x0 + 6, ty + 2, star)
            cv.put(x0 + 6, ty + 1, shade(star, 1.3))
            cv.put(x0 + 7, ty + 2, shade(star, 0.8))
            cv.hline(x0, x0 + 7, ty + 5, (80, 50, 30))
            cv.put(x0 + 4, ty + 5, star)
        elif outfit == Outfit.GI:
            cv.put(x0 + 4, ty, s.skin)
            cv.put(x0 + 5, ty, s.skin)
            cv.put(x0 + 5, ty + 1, s.skin)
            for x in range(x0 + 1, x0 + 7, 2):
                cv.put(x, ty + 1, (110, 60, 40))
            cv.hline(x0, x0 + 7, ty + 4, s.accent)
            cv.vline(x0 + 5, ty + 5, ty + 6, s.accent)
        elif outfit == Outfit.LEATHER:
            cv.line(x0 + 1, ty, x0 + 6, ty + 5, s.accent)
            cv.hline(x0, x0 + 7, ty + 5, s.boots)
            cv.put(x0 + 3, ty + 5, (200, 200, 210))

    def _skirt(self, cv: PixelCanvas, x0: int, ty: int,
               flare: bool) -> None:
        """Robe or dress lower part, covering the legs."""
        s = self.__s
        last = 25 if flare else 26
        for i, y in enumerate(range(ty + 6, last + 1)):
            grow = (i + 1) // 2 if flare else 1
            left, right = x0 - grow, x0 + 7 + grow
            cv.hline(left, right, y, s.main)
            cv.put(right, y, shade(s.main, 0.75))
        cv.hline(x0 - (3 if flare else 1), x0 + (10 if flare else 8),
                 last, s.accent)

    def _head(self, cv: PixelCanvas, x0: int, hy: int, pose: Pose) -> None:
        """Head, hair, headgear and face."""
        s = self.__s
        gear = s.headgear
        if gear in LONG_HAIR:
            cv.rect(x0 - 1, hy + 3, 5, 10, shade(s.hair, 0.8))
            cv.vline(x0 - 1, hy + 4, hy + 12, shade(s.hair, 0.65))
        if gear == HeadGear.WINGED_HELM:
            for i in range(9):
                c = s.hair if i % 3 else shade(s.hair, 0.7)
                cv.rect(x0, hy + 5 + i, 2, 1, c)
        rows = ((2, 9), (1, 10), (0, 11), (0, 11), (0, 11), (0, 11),
                (0, 11), (0, 11), (1, 10), (2, 9))
        for r, (a, b) in enumerate(rows):
            cv.hline(x0 + a, x0 + b, hy + r, s.skin)
        cv.vline(x0 + 11, hy + 2, hy + 7, shade(s.skin, 0.86))
        cv.hline(x0 + 2, x0 + 9, hy + 9, shade(s.skin, 0.86))
        cv.put(x0 + 3, hy + 5, shade(s.skin, 0.8))
        self._headgear(cv, x0, hy, pose)
        if gear != HeadGear.HELMET:
            self._eye(cv, x0 + 5, hy + 4, pose.blink, s.eyes)
            self._eye(cv, x0 + 9, hy + 4, pose.blink, s.eyes)
            blush = mix(s.skin, (255, 110, 120), 0.35)
            if gear != HeadGear.MASK:
                cv.put(x0 + 4, hy + 6, blush)
                cv.put(x0 + 10, hy + 6, blush)
                cv.put(x0 + 8, hy + 7, shade(s.skin, 0.65))

    def _eye(self, cv: PixelCanvas, x: int, y: int, blink: bool,
             color: Color) -> None:
        """2x2 eye with a highlight, or a line when blinking."""
        if blink:
            cv.hline(x, x + 1, y + 1, shade(color, 0.35))
            return
        cv.put(x, y, shade(color, 0.35))
        cv.put(x + 1, y, WHITE)
        cv.put(x, y + 1, color)
        cv.put(x + 1, y + 1, shade(color, 0.7))

    def _hair_cap(self, cv: PixelCanvas, x0: int, hy: int,
                  color: Color) -> None:
        """Default short hair: top, fringe and back of the head."""
        cv.hline(x0 + 2, x0 + 9, hy - 1, color)
        cv.hline(x0 + 1, x0 + 10, hy, color)
        cv.hline(x0, x0 + 11, hy + 1, color)
        cv.hline(x0, x0 + 11, hy + 2, color)
        for x in range(x0, x0 + 12):
            if x <= x0 + 3 or (x - x0) % 3 == 1:
                cv.put(x, hy + 3, color)
        cv.rect(x0, hy + 3, 3, 4, color)
        cv.hline(x0 + 3, x0 + 5, hy, shade(color, 1.3))
        cv.hline(x0 + 1, x0 + 11, hy + 2, shade(color, 0.85))

    def _hood(self, cv: PixelCanvas, x0: int, hy: int, color: Color,
              opening_top: int) -> None:
        """Hood covering the head, with a face opening."""
        s = self.__s
        cv.hline(x0 + 1, x0 + 10, hy - 2, color)
        cv.hline(x0, x0 + 11, hy - 1, color)
        cv.rect(x0 - 1, hy, 14, 9, color)
        cv.hline(x0, x0 + 11, hy + 9, color)
        cv.vline(x0 - 1, hy, hy + 8, shade(color, 0.8))
        cv.hline(x0 + 2, x0 + 5, hy - 1, shade(color, 1.25))
        top = hy + opening_top
        cv.hline(x0 + 5, x0 + 10, top, s.skin)
        cv.rect(x0 + 4, top + 1, 8, hy + 9 - top - 1, s.skin)
        cv.hline(x0 + 5, x0 + 10, top, shade(s.skin, 0.75))
        cv.vline(x0 + 11, top + 1, hy + 8, shade(s.skin, 0.86))

    def _headgear(self, cv: PixelCanvas, x0: int, hy: int,
                  pose: Pose) -> None:
        """Draw the head item over the bare head."""
        s = self.__s
        g = s.gear_color
        gear = s.headgear
        if gear in (HeadGear.WIZARD_HAT, HeadGear.FLAME_HAT):
            self._hair_cap(cv, x0, hy + 1, s.hair)
            self._wizard_hat(cv, x0, hy, gear == HeadGear.FLAME_HAT)
        elif gear in HOODS:
            self._hood(cv, x0, hy, g, 3 if gear != HeadGear.PSY_HOOD else 2)
            if gear == HeadGear.WIND_HOOD:
                for i in range(3 + pose.flutter):
                    cv.put(x0 - 2 - i, hy + 2 + (i + pose.flutter) % 2, g)
            elif gear == HeadGear.STONE_HOOD:
                for x, y in ((1, 0), (4, -1), (8, 0), (0, 5), (2, 7)):
                    cv.put(x0 + x, hy + y, shade(g, 0.65))
                cv.hline(x0 + 4, x0 + 11, hy + 3, shade(g, 0.7))
            elif gear == HeadGear.PSY_HOOD:
                cv.put(x0 + 8, hy + 3, s.magic)
                cv.put(x0 + 8, hy + 2, shade(s.magic, 1.4))
            else:
                feather = (220, 70, 60)
                for i in range(5):
                    cv.put(x0 + 1 - i, hy - 1 - i // 2, feather)
                cv.put(x0 - 2, hy - 1, shade(feather, 0.7))
        elif gear == HeadGear.LEAF_CROWN:
            self._hair_cap(cv, x0, hy, s.hair)
            for lx in (1, 4, 7, 10):
                cv.put(x0 + lx, hy - 2, g)
                cv.put(x0 + lx + 1, hy - 3, shade(g, 1.3))
                cv.put(x0 + lx, hy - 1, shade(g, 0.8))
            cv.put(x0 + 9, hy, (255, 150, 200))
            cv.put(x0 + 9, hy - 1, (255, 230, 120))
        elif gear == HeadGear.GOGGLES:
            self._hair_cap(cv, x0, hy, s.hair)
            for sx in (1, 4, 7, 10):
                cv.put(x0 + sx, hy - 2, s.hair)
                cv.put(x0 + sx - 1, hy - 3, shade(s.hair, 1.2))
            cv.hline(x0, x0 + 11, hy + 2, g)
            for lx in (5, 8):
                cv.rect(x0 + lx, hy + 1, 2, 2, (110, 220, 255))
                cv.put(x0 + lx, hy + 1, WHITE)
        elif gear in (HeadGear.SPIKY, HeadGear.CLOCK_BAND):
            hair = s.hair
            self._hair_cap(cv, x0, hy, hair)
            spikes = ((1, -3), (4, -4), (7, -3), (10, -2), (-1, 1))
            for sx, sy in spikes:
                cv.line(x0 + sx, hy + sy, x0 + sx + 1, hy, hair, 2)
            band = s.accent if gear == HeadGear.SPIKY else g
            cv.hline(x0, x0 + 11, hy + 2, band)
            if gear == HeadGear.CLOCK_BAND:
                cv.rect(x0 + 7, hy + 1, 2, 2, s.magic)
                cv.put(x0 + 7, hy + 1, WHITE)
        elif gear == HeadGear.WINGED_HELM:
            cv.hline(x0 + 1, x0 + 10, hy - 2, g)
            cv.rect(x0, hy - 1, 12, 3, g)
            cv.hline(x0 + 2, x0 + 4, hy - 1, shade(g, 1.35))
            cv.hline(x0, x0 + 11, hy + 2, shade(g, 0.75))
            cv.rect(x0, hy + 3, 3, 3, s.hair)
            wing = (250, 250, 255)
            for i, (wx, wy) in enumerate(((-1, 0), (-2, -1), (-3, -2),
                                          (-4, -3), (-2, -2), (-3, -3))):
                cv.put(x0 + wx, hy + wy, wing if i < 4 else shade(wing, .8))
            cv.put(x0 + 12, hy - 1, wing)
            cv.put(x0 + 13, hy - 2, wing)
        elif gear == HeadGear.COWBOY:
            cv.rect(x0, hy + 2, 3, 4, s.hair)
            cv.rect(x0 + 2, hy - 3, 9, 4, g)
            cv.put(x0 + 6, hy - 3, shade(g, 0.7))
            cv.hline(x0 + 3, x0 + 5, hy - 2, shade(g, 1.2))
            cv.hline(x0 + 2, x0 + 10, hy, shade(g, 0.45))
            cv.hline(x0 - 3, x0 + 14, hy + 1, shade(g, 0.85))
            cv.put(x0 - 4, hy, shade(g, 0.85))
            cv.put(x0 + 15, hy, shade(g, 0.85))
        elif gear == HeadGear.HELMET:
            cv.hline(x0 + 1, x0 + 10, hy - 1, g)
            cv.rect(x0 - 1, hy, 14, 9, g)
            cv.hline(x0, x0 + 11, hy + 9, shade(g, 0.8))
            cv.vline(x0 + 12, hy + 1, hy + 8, shade(g, 0.75))
            cv.hline(x0 + 1, x0 + 4, hy, shade(g, 1.4))
            cv.vline(x0, hy + 1, hy + 4, shade(g, 1.2))
            cv.hline(x0 + 5, x0 + 12, hy + 4, (25, 25, 35))
            cv.put(x0 + 10, hy + 4, (230, 240, 255))
            for x in range(x0 + 7, x0 + 12, 2):
                cv.put(x, hy + 7, shade(g, 0.55))
            plume = s.accent
            for i in range(7):
                px = x0 + 5 - i
                py = hy - 2 - (1 if 1 <= i <= 4 else 0) + max(0, i - 4)
                cv.put(px, py, plume)
                cv.put(px, py - 1, shade(plume, 1.3))
        elif gear == HeadGear.MASK:
            self._hair_cap(cv, x0, hy, s.hair)
            cv.hline(x0, x0 + 11, hy + 2, s.accent)
            for i in range(3 + pose.flutter):
                cv.put(x0 - 1 - i, hy + 2 + (i + pose.flutter) % 2,
                       s.accent)
            cv.rect(x0 + 4, hy + 6, 8, 3, g)
            cv.hline(x0 + 5, x0 + 10, hy + 9, g)
            cv.hline(x0 + 4, x0 + 11, hy + 6, shade(g, 1.3))
        elif gear == HeadGear.BALD:
            cv.hline(x0 + 3, x0 + 5, hy, shade(s.skin, 1.25))
            cv.put(x0 + 4, hy + 1, shade(s.skin, 1.2))
            for x in (5, 7):
                cv.put(x0 + x, hy, shade(s.skin, 0.7))
        elif gear == HeadGear.TIARA:
            self._hair_cap(cv, x0, hy, s.hair)
            cv.hline(x0 + 3, x0 + 9, hy + 1, g)
            for x in (4, 6, 8):
                cv.put(x0 + x, hy, g)
            cv.put(x0 + 6, hy - 1, (255, 120, 190))
        elif gear == HeadGear.HORNS:
            self._hair_cap(cv, x0, hy, s.hair)
            back = shade(g, 0.75)
            for hx, hy2 in ((3, 0), (2, -1), (1, -2), (1, -3), (2, -4)):
                cv.put(x0 + hx, hy + hy2, back)
                cv.put(x0 + hx + 1, hy + hy2, back)
            for hx, hy2 in ((9, 0), (10, -1), (11, -2), (11, -3),
                            (10, -4)):
                cv.put(x0 + hx, hy + hy2, g)
                cv.put(x0 + hx - 1, hy + hy2, shade(g, 0.9))

    def _wizard_hat(self, cv: PixelCanvas, x0: int, hy: int,
                    flame: bool) -> None:
        """Pointy hat bending backward, with a brim and a band."""
        s = self.__s
        g = s.gear_color
        cv.hline(x0 - 2, x0 + 13, hy + 2, shade(g, 0.85))
        cv.hline(x0 - 1, x0 + 12, hy + 3, shade(g, 0.6))
        tip = (0.0, 0.0)
        for k in range(9):
            y = hy + 1 - k
            w = max(0.6, 5.5 - k * 0.65)
            cx = x0 + 6 - (k * k) / 10
            left, right = cx - w, cx + w
            c = s.accent if k == 0 else g
            cv.hline(left, right, y, c)
            if k > 0:
                cv.put(right, y, shade(g, 0.75))
                cv.put(left + 1, y, shade(g, 1.2))
            tip = (cx, y)
        if flame:
            fx, fy = tip
            cv.put(fx, fy - 1, (255, 140, 40))
            cv.put(fx - 1, fy - 1, (230, 60, 30))
            cv.put(fx, fy - 2, (255, 210, 80))
            cv.put(fx + 1, fy - 2, (255, 140, 40))
            cv.put(fx, fy - 3, (255, 240, 170))

    def _arm(self, cv: PixelCanvas, angle: float, sx: int, sy: int,
             back: bool) -> None:
        """Arm from the shoulder, with the hand at the end."""
        s = self.__s
        k = 0.72 if back else 1.0
        hx, hy = along(sx, sy, angle, 4)
        cv.line(sx, sy, hx, hy, shade(self.__sleeve, k), 2)
        if s.weapon == WeaponKind.FISTS:
            cv.rect(hx - 1, hy - 1, 3, 2, shade(s.weapon_color, k))
        else:
            cv.rect(hx - 1, hy - 1, 2, 2, shade(s.skin, k))

    def _back_extra(self, cv: PixelCanvas, pose: Pose, x0: int,
                    ty: int) -> None:
        """Accessories drawn behind the body."""
        s = self.__s
        extra = s.extra
        f = pose.flutter
        if extra in (Extra.CAPE, Extra.FUR_CAPE):
            color = s.extra_color if extra == Extra.CAPE \
                else shade(s.main, 0.7)
            pts = [(x0 + 2, ty), (x0 + 5, ty + 1), (x0 + 3, 27),
                   (x0 - 3 - f, 27 - f // 2), (x0 - 1, ty + 3)]
            cv.polygon(pts, color)
            cv.line(x0 + 1, ty + 2, x0 - 2 - f, 26 - f // 2,
                    shade(color, 0.75))
        elif extra == Extra.SCARF:
            for strand in (0, 1):
                for i in range(4 + f):
                    wave = round(math.sin(i * 0.9 + f + strand) * 0.8)
                    cv.put(x0 + 1 - i, ty + 1 + strand + wave + i // 3,
                           shade(s.extra_color, 0.85 - strand * 0.1))
        elif extra == Extra.QUIVER:
            cv.line(x0 - 1, ty + 6, x0 + 2, ty - 2, s.extra_color, 2)
            for i, c in enumerate((WHITE, s.magic, WHITE)):
                cv.put(x0 + 1 + i, ty - 3 - i % 2, c)
        elif extra == Extra.BAT_WINGS:
            self._bat_wing(cv, x0 + 4, ty - 1, pose.wings,
                           shade(s.extra_color, 0.7))
            self._bat_wing(cv, x0 + 2, ty + 1, pose.wings, s.extra_color)
        elif extra == Extra.FAIRY_WINGS:
            self._fairy_wings(cv, x0 + 2, ty + 1, pose.wings)

    def _bat_wing(self, cv: PixelCanvas, rx: int, ry: int, spread: float,
                  color: Color) -> None:
        """Membrane wing opening backward from the root (rx, ry)."""
        def lerp(a: Point, b: Point) -> Point:
            return (a[0] + (b[0] - a[0]) * spread,
                    a[1] + (b[1] - a[1]) * spread)
        tip = lerp((rx - 4, ry - 4), (rx - 14, ry - 10))
        mid = lerp((rx - 5, ry + 1), (rx - 15, ry))
        low = lerp((rx - 2, ry + 5), (rx - 7, ry + 6))
        root = (float(rx), float(ry))
        cv.polygon([root, tip, mid, low], color)
        bone = shade(color, 0.6)
        cv.line(rx, ry, tip[0], tip[1], bone)
        cv.line(rx, ry, mid[0], mid[1], bone)
        cv.put(tip[0], tip[1] - 1, shade(color, 1.3))

    def _fairy_wings(self, cv: PixelCanvas, rx: int, ry: int,
                     flap: float) -> None:
        """Two translucent wing lobes."""
        c = self.__s.extra_color
        up = 2 * flap
        cv.polygon([(rx, ry), (rx - 5, ry - 9 - up), (rx - 9, ry - 6 - up),
                    (rx - 7, ry - 1)], c, 150)
        cv.polygon([(rx, ry + 1), (rx - 7, ry + 2), (rx - 6, ry + 6),
                    (rx - 2, ry + 5)], shade(c, 0.9), 140)
        cv.put(rx - 5, ry - 9 - up, WHITE)
        cv.put(rx - 7, ry + 2, WHITE, 200)

    def _front_extra(self, cv: PixelCanvas, x0: int, ty: int) -> None:
        """Accessories drawn over the torso."""
        s = self.__s
        if s.extra == Extra.SCARF:
            cv.hline(x0 + 1, x0 + 6, ty, s.extra_color)
            cv.hline(x0 + 2, x0 + 5, ty + 1, shade(s.extra_color, 0.8))
        elif s.extra == Extra.FUR_CAPE:
            for x in range(x0 - 1, x0 + 8):
                cv.put(x, ty, s.extra_color)
                if (x - x0) % 2 == 0:
                    cv.put(x, ty - 1, shade(s.extra_color, 1.15))
        elif s.extra == Extra.PAULDRONS:
            c = s.extra_color
            cv.rect(x0 + 5, ty - 1, 4, 3, c)
            cv.put(x0 + 6, ty - 1, shade(c, 1.3))
            cv.put(x0 + 7, ty, shade(c, 0.6))
            cv.rect(x0 - 1, ty, 3, 2, shade(c, 0.75))

    def _weapon(self, cv: PixelCanvas, hand: Point, pose: Pose) -> None:
        """Draw the held item from the front hand."""
        s = self.__s
        x, y = hand
        a = pose.weapon
        g = pose.glow
        w = s.weapon
        if w == WeaponKind.STAFF:
            self._staff(cv, x, y, a, g)
        elif w == WeaponKind.SWORD:
            self._blade(cv, x, y, a, g, 2, 9, 2)
        elif w == WeaponKind.GREATSWORD:
            self._blade(cv, x, y, a, g, 3, 12, 3)
        elif w == WeaponKind.CLOCK_SWORD:
            self._blade(cv, x, y, a, g, 2, 12, 0)
            cx, cy = along(x, y, a, 1)
            cv.disc(cx, cy, 2, s.accent)
            cv.put(cx, cy, s.magic)
            cv.put(cx, cy - 1, (40, 40, 40))
        elif w == WeaponKind.AXE:
            self._axe(cv, x, y, a, g)
        elif w == WeaponKind.REVOLVER:
            body = shade(s.weapon_color, 0.7)
            p0, p2 = along(x, y, a, 0), along(x, y, a, 2)
            cv.line(p0[0], p0[1], p2[0], p2[1], body, 2)
            p5 = along(x, y, a, 5)
            cv.line(p2[0], p2[1], p5[0], p5[1], s.weapon_color)
            grip = along(x, y, a, -0.5, -2)
            cv.line(x, y, grip[0], grip[1], (110, 70, 40), 2)
            cv.put(*along(x, y, a, 1), shade(s.weapon_color, 1.3))
        elif w == WeaponKind.KUNAI:
            self._line(cv, x, y, a, 0, 4, s.weapon_color)
            cv.put(*along(x, y, a, 4), shade(s.weapon_color, 1.3))
            cv.put(*along(x, y, a, -1), s.accent)
        elif w == WeaponKind.BOW:
            self._bow(cv, x, y, a, g)
        elif w == WeaponKind.WAND:
            self._line(cv, x, y, a, -1, 5, s.weapon_color)
            sx, sy = along(x, y, a, 7)
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                cv.put(sx + dx, sy + dy, s.magic)
            cv.put(sx, sy, WHITE)
            if g > 0.5:
                for dx, dy in ((2, 2), (-2, -2), (2, -2), (-2, 2)):
                    cv.put(sx + dx, sy + dy, s.magic, 160)
        elif w == WeaponKind.TRIDENT:
            self._line(cv, x, y, a, -6, 11, (60, 40, 40))
            c = s.weapon_color
            p1, p2 = along(x, y, a, 11, -2), along(x, y, a, 11, 2)
            cv.line(p1[0], p1[1], p2[0], p2[1], c)
            for side, length in ((-2, 14), (0, 15), (2, 14)):
                self._line(cv, x, y, a, 11, length, c, side)
                tip = s.magic if g > 0.5 else shade(c, 1.4)
                cv.put(*along(x, y, a, length, side), tip)

    def _line(self, cv: PixelCanvas, x: float, y: float, a: float,
              d0: float, d1: float, color: Color, p: float = 0.0,
              thick: int = 1) -> None:
        """Line along the weapon direction, from d0 to d1."""
        ax, ay = along(x, y, a, d0, p)
        bx, by = along(x, y, a, d1, p)
        cv.line(ax, ay, bx, by, color, thick)

    def _staff(self, cv: PixelCanvas, x: float, y: float, a: float,
               g: float) -> None:
        """Mage staff with a head matching the mage's element."""
        s = self.__s
        m = s.magic
        self._line(cv, x, y, a, -4, 11, s.weapon_color)
        self._line(cv, x, y, a, -4, 10, shade(s.weapon_color, 1.25), 0.4)
        cx, cy = along(x, y, a, 13)
        kind = s.effect
        if kind == EffectKind.ICE:
            pts = [along(x, y, a, 10.5), along(x, y, a, 13, 2),
                   along(x, y, a, 16.5), along(x, y, a, 13, -2)]
            cv.polygon(pts, m)
            cv.put(cx, cy, WHITE)
            cv.put(*along(x, y, a, 14, 0.8), shade(m, 1.4))
        elif kind == EffectKind.STONE:
            cv.rect(cx - 1, cy - 1, 3, 3, (120, 110, 100))
            cv.put(cx - 1, cy - 1, (160, 150, 140))
            cv.put(cx, cy, m)
        else:
            cv.disc(cx, cy, 2, shade(m, 0.8))
            cv.put(cx, cy, shade(m, 1.5))
            cv.put(cx - 1, cy - 1, shade(m, 1.3))
            if kind == EffectKind.PSYCHIC:
                cv.put(cx, cy, (40, 10, 60))
            elif kind == EffectKind.NATURE:
                for side in (-2.5, 2.5):
                    cv.put(*along(x, y, a, 11, side), (90, 200, 80))
            elif kind == EffectKind.WIND:
                cv.ring(cx, cy, 2.5, 2.5, shade(m, 1.2), 200)
        if kind == EffectKind.FIRE and g > 0.3:
            cv.put(cx, cy - 3, (255, 140, 40))
            cv.put(cx + 1, cy - 4, (255, 210, 80))
            cv.put(cx - 1, cy - 4, (255, 90, 40))
            cv.put(cx, cy - 5, (255, 240, 170))
        if kind == EffectKind.LIGHTNING and g > 0.5:
            for dx, dy in ((3, -1), (-3, 1), (1, -3)):
                cv.put(cx + dx, cy + dy, WHITE)
        if g > 0.5:
            cv.ring(cx, cy, 3.4, 3.4, m, int(120 * g))

    def _blade(self, cv: PixelCanvas, x: float, y: float, a: float,
               g: float, thick: int, length: int, guard: int) -> None:
        """Sword or greatsword: grip, guard and blade."""
        s = self.__s
        self._line(cv, x, y, a, -thick, 0, (90, 60, 40))
        if guard:
            self._line(cv, x, y, a, 1, 1, s.accent, 0)
            g1, g2 = along(x, y, a, 1, -guard), along(x, y, a, 1, guard)
            cv.line(g1[0], g1[1], g2[0], g2[1], s.accent)
        blade = shade(s.weapon_color, 0.85)
        self._line(cv, x, y, a, 2, length, blade, 0, thick)
        edge = mix(s.weapon_color, s.magic, g) if g > 0 \
            else shade(s.weapon_color, 1.3)
        self._line(cv, x, y, a, 2, length - 1, edge, thick / 2.5)
        cv.put(*along(x, y, a, length + 1), shade(edge, 1.2))

    def _axe(self, cv: PixelCanvas, x: float, y: float, a: float,
             g: float) -> None:
        """Double-bladed axe."""
        s = self.__s
        self._line(cv, x, y, a, -4, 10, (110, 75, 45))
        head = s.weapon_color
        for i, length in enumerate((2, 3, 4, 4, 3)):
            d = 6 + i
            for side in (-1, 1):
                p0 = along(x, y, a, d, side * 1)
                p1 = along(x, y, a, d, side * length)
                cv.line(p0[0], p0[1], p1[0], p1[1], head)
                edge = s.magic if g > 0.5 else shade(head, 1.4)
                cv.put(p1[0], p1[1], edge)
        cv.put(*along(x, y, a, 11), shade(head, 1.3))

    def _bow(self, cv: PixelCanvas, x: float, y: float, a: float,
             g: float) -> None:
        """Bow held across the aim direction, with the string drawn."""
        s = self.__s
        pts = [along(x, y, a, 2.5 - (t * t) / 14, t) for t in range(-6, 7)]
        for p, q in zip(pts, pts[1:]):
            cv.line(p[0], p[1], q[0], q[1], s.weapon_color)
        cv.put(*pts[6], shade(s.weapon_color, 1.3))
        pull = along(x, y, a, -3 * g)
        string = (235, 230, 210)
        for end in (pts[0], pts[-1]):
            cv.line(end[0], end[1], pull[0], pull[1], string)
        if g > 0:
            head = along(x, y, a, 5)
            cv.line(pull[0], pull[1], head[0], head[1], s.magic)
            cv.put(head[0], head[1], WHITE)

    def _stone(self, cv: PixelCanvas, amount: float, x0: int,
               hy: int) -> None:
        """Cover the body with rock plates from the feet up."""
        top = int(round(29 - amount * 25))
        base = (128, 118, 105)
        for y in range(top, 30):
            for x in range(9, 25):
                if cv.alpha_at(x, y) < 200:
                    continue
                c = base
                if (x * 7 + y * 13) % 11 == 0:
                    c = shade(base, 0.6)
                elif (x + y) % 4 == 0:
                    c = shade(base, 1.2)
                elif (x * 3 + y) % 5 == 0:
                    c = shade(base, 0.85)
                cv.put(x, y, c)
        if amount > 0.6:
            for ex in (5, 9):
                cv.rect(x0 + ex, hy + 4, 2, 1, self.__s.magic)
