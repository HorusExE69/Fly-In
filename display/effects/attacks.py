"""Attack effects, one per character.

Effects work in art pixels relative to the character's feet, for a
character facing right; the base class mirrors and scales them.
"""

import math
import random
from typing import Protocol

import pygame

from display.characters.spec import EffectKind
from display.colors import WHITE, Color, mix, shade
from display.effects.particles import (
    Blend, Particle, ParticleSystem, PixelBrush,
)


class Owner(Protocol):
    """What an effect needs to know about the character casting it."""

    def anchor(self) -> tuple[float, float]:
        """Feet position on the screen."""
        ...

    @property
    def facing(self) -> int:
        """1 when facing right, -1 when facing left."""
        ...


def ease(t: float) -> float:
    """Smoothstep easing clamped to 0..1."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Effect:
    """Base class: timing, coordinates, particles and pixel helpers."""

    DURATION = 1.0
    FOLLOW = False

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Start the effect at the owner's current position."""
        self._owner: Owner = owner
        self._scale: int = scale
        self._color: Color = color
        self._age: float = 0.0
        self._facing: int = owner.facing
        self._spawn: tuple[float, float] = owner.anchor()
        self._brush: PixelBrush = PixelBrush(scale)
        self._parts: ParticleSystem = ParticleSystem(self._brush)
        self._rng: random.Random = random.Random()
        self._clock: float = 0.0

    @property
    def alive(self) -> bool:
        """True while the effect or its particles are still visible."""
        return self._age < self.DURATION or len(self._parts) > 0

    def update(self, dt: float) -> None:
        """Advance the effect by dt seconds."""
        self._age += dt
        if self._age < self.DURATION:
            self._step(dt)
        self._parts.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the effect on the screen."""
        if self._age < self.DURATION:
            self._render(surface)
        self._parts.draw(surface)

    def _step(self, dt: float) -> None:
        """Per-frame logic (emitting particles). Override if needed."""

    def _render(self, surface: pygame.Surface) -> None:
        """Per-frame drawing. Override if needed."""

    def _every(self, dt: float, period: float) -> int:
        """How many emissions of `period` seconds fit in this frame."""
        self._clock += dt
        n = int(self._clock / period)
        self._clock -= n * period
        return n

    def _fade(self, fade_in: float = 0.12, fade_out: float = 0.3) -> float:
        """Strength 0..1 rising at the start and falling at the end."""
        a = min(1.0, self._age / fade_in) if fade_in > 0 else 1.0
        b = min(1.0, (self.DURATION - self._age) / fade_out)
        return max(0.0, min(a, b))

    def _origin(self) -> tuple[float, float]:
        """Owner position if the effect follows it, else spawn point."""
        return self._owner.anchor() if self.FOLLOW else self._spawn

    def _pos(self, ax: float, ay: float) -> tuple[float, float]:
        """Art offset (facing right) to screen position."""
        ox, oy = self._origin()
        return (ox + ax * self._facing * self._scale,
                oy + ay * self._scale)

    def _dot(self, surface: pygame.Surface, ax: float, ay: float,
             color: Color, size: int = 1, blend: Blend = Blend.ADD,
             strength: float = 1.0) -> None:
        """One art pixel block at an art offset."""
        x, y = self._pos(ax, ay)
        self._brush.block(surface, x, y, color, size, blend, strength)

    def _seg(self, surface: pygame.Surface, a: tuple[float, float],
             b: tuple[float, float], color: Color,
             blend: Blend = Blend.ADD, strength: float = 1.0) -> None:
        """Pixel line between two art offsets."""
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
        for i in range(n + 1):
            t = i / n
            self._dot(surface, a[0] + (b[0] - a[0]) * t,
                      a[1] + (b[1] - a[1]) * t, color, 1, blend, strength)

    def _ring(self, surface: pygame.Surface, cx: float, cy: float,
              rx: float, ry: float, color: Color, strength: float,
              blend: Blend = Blend.ADD) -> None:
        """Ellipse outline at an art offset."""
        steps = max(10, int((rx + ry) * 3))
        for i in range(steps):
            t = 2 * math.pi * i / steps
            self._dot(surface, cx + math.cos(t) * rx, cy + math.sin(t) * ry,
                      color, 1, blend, strength)

    def _emit(self, ax: float, ay: float, vx: float, vy: float,
              life: float, color: Color, size: int = 1,
              gravity: float = 0.0, drag: float = 0.0,
              blend: Blend = Blend.ADD, shape: str = "square") -> None:
        """Spawn a particle. Speeds are in art pixels per second."""
        x, y = self._pos(ax, ay)
        s = self._scale
        self._parts.add(Particle(
            x, y, vx * self._facing * s, vy * s, life, color, size,
            gravity * s, drag, blend, shape,
        ))

    def _rand(self, a: float, b: float) -> float:
        """Uniform random number."""
        return self._rng.uniform(a, b)


class IceWave(Effect):
    """A row of ice spikes growing in front, then shattering."""

    DURATION = 1.3
    COUNT = 7

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Track which spikes already shattered."""
        super().__init__(owner, scale, color)
        self.__broken: list[bool] = [False] * self.COUNT

    def _render(self, surface: pygame.Surface) -> None:
        for i in range(self.COUNT):
            age = self._age - 0.08 - i * 0.06
            if age < 0:
                continue
            dist = 9 + i * 6
            height = 5 + i
            if age > 0.6:
                if not self.__broken[i]:
                    self.__broken[i] = True
                    self._shatter(dist, height)
                continue
            h = int(round(height * ease(age / 0.08)))
            for dx in range(-4, 5):
                self._dot(surface, dist + dx, 0, self._color, 1, Blend.ADD,
                          0.3)
            self._spike(surface, dist, h)
            self._spike(surface, dist - 3, h // 2)

    def _spike(self, surface: pygame.Surface, dist: float, h: int) -> None:
        for r in range(h):
            half = int(round(2.2 * (1 - r / h)))
            for c in range(-half, half + 1):
                color = WHITE if r > h * 0.65 else self._color
                if c == half and half > 0:
                    color = shade(self._color, 0.7)
                if c == -half and half > 0:
                    color = mix(self._color, WHITE, 0.6)
                self._dot(surface, dist + c, -r, color, 1, Blend.SOLID)

    def _shatter(self, dist: float, height: int) -> None:
        for _ in range(8):
            self._emit(dist + self._rand(-2, 2), -self._rand(0, height),
                       self._rand(-40, 40), self._rand(-70, -20),
                       self._rand(0.35, 0.55),
                       mix(self._color, WHITE, self._rand(0, 0.7)),
                       gravity=220, blend=Blend.SOLID)


class Fireball(Effect):
    """A flickering fireball flying forward and exploding."""

    DURATION = 1.3
    SPEED = 150.0
    TRAVEL = 0.55
    COLORS = ((255, 240, 160), (255, 170, 50), (230, 70, 30))

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Remember whether the explosion happened."""
        super().__init__(owner, scale, color)
        self.__exploded: bool = False

    def _x(self) -> float:
        return 9 + self.SPEED * min(self._age, self.TRAVEL)

    def _step(self, dt: float) -> None:
        if self._age < self.TRAVEL:
            for _ in range(self._every(dt, 0.012)):
                self._emit(self._x() - 2 + self._rand(-1, 1),
                           -12 + self._rand(-2, 2),
                           -30 + self._rand(-15, 15), self._rand(-25, 5),
                           self._rand(0.3, 0.5),
                           self._rng.choice(self.COLORS),
                           size=self._rng.choice((1, 2)))
        elif not self.__exploded:
            self.__exploded = True
            x = self._x()
            for _ in range(34):
                a = self._rand(0, 2 * math.pi)
                v = self._rand(40, 110)
                self._emit(x, -12, math.cos(a) * v, math.sin(a) * v,
                           self._rand(0.35, 0.6),
                           self._rng.choice(self.COLORS),
                           size=self._rng.choice((1, 2)), drag=3.5)
            for _ in range(8):
                self._emit(x + self._rand(-4, 4), -12 + self._rand(-3, 3),
                           self._rand(-8, 8), self._rand(-30, -15), 0.8,
                           (90, 80, 80), size=2, blend=Blend.ALPHA)

    def _render(self, surface: pygame.Surface) -> None:
        if self._age < self.TRAVEL:
            x = self._x()
            r = 3 + (1 if math.sin(self._age * 45) > 0 else 0)
            for dy in range(-r - 2, r + 3):
                for dx in range(-r - 2, r + 3):
                    d = math.hypot(dx, dy)
                    if d <= r + 2:
                        self._dot(surface, x + dx, -12 + dy, self._color, 1,
                                  Blend.ADD, 0.3)
                    if d <= r:
                        k = 0 if d < r * 0.4 else 1 if d < r * 0.75 else 2
                        self._dot(surface, x + dx, -12 + dy, self.COLORS[k],
                                  1, Blend.SOLID)
        else:
            a = self._age - self.TRAVEL
            if a < 0.35:
                rad = 4 + a * 60
                self._ring(surface, self._x(), -12, rad, rad * 0.8,
                           self.COLORS[1], 1 - a / 0.35)


class Tornadoes(Effect):
    """Three small tornadoes orbiting the mage."""

    DURATION = 1.8
    FOLLOW = True

    def _centers(self) -> list[tuple[float, float]]:
        out = []
        for i in range(3):
            a = self._age * 3.2 + i * 2 * math.pi / 3
            out.append((math.cos(a) * 17, math.sin(a) * 5 - 1))
        return out

    def _step(self, dt: float) -> None:
        for _ in range(self._every(dt, 0.05)):
            cx, cy = self._rng.choice(self._centers())
            self._emit(cx, cy - 12, self._rand(-25, 25), self._rand(-30, -10),
                       0.5, mix(self._color, (120, 200, 90), 0.5),
                       blend=Blend.SOLID)

    def _render(self, surface: pygame.Surface) -> None:
        k = self._fade(0.2, 0.35)
        for cx, cy in self._centers():
            for j in range(7):
                rx = 1 + j * 0.6
                wob = math.sin(self._age * 14 + j * 0.8) * 1.2
                self._ring(surface, cx + wob, cy - j * 2.2, rx,
                           max(0.6, rx * 0.35), self._color,
                           k * (0.45 + 0.08 * j))


class Bloom(Effect):
    """Healing ring with rising sparkles and falling leaves."""

    DURATION = 1.6
    FOLLOW = True

    def _step(self, dt: float) -> None:
        for _ in range(self._every(dt, 0.035)):
            self._emit(self._rand(-18, 18), self._rand(-4, 2), 0,
                       self._rand(-30, -18), self._rand(0.6, 0.9),
                       mix(self._color, WHITE, self._rand(0, 0.5)), 2,
                       shape="plus")
            if self._rng.random() < 0.4:
                self._emit(self._rand(-14, 14), self._rand(-30, -18),
                           self._rand(-12, 12), 10, 0.9, (90, 180, 70),
                           gravity=15, blend=Blend.SOLID)

    def _render(self, surface: pygame.Surface) -> None:
        k = self._fade(0.05, 0.4)
        r = 26 * ease(self._age / 0.7)
        self._ring(surface, 0, 0, r, r * 0.38, self._color, k)
        self._ring(surface, 0, 0, r * 0.7, r * 0.27, (200, 255, 200),
                   k * 0.5)


class Rockfall(Effect):
    """Rocks flying onto the mage to build the armor, then dust."""

    DURATION = 1.0
    FOLLOW = True

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Pick where each rock comes from."""
        super().__init__(owner, scale, color)
        self.__rocks: list[tuple[float, float, float]] = [
            (self._rand(0, 2 * math.pi), self._rand(0, 0.15),
             self._rand(-12, -4)) for _ in range(12)
        ]
        self.__dusted: bool = False

    def _step(self, dt: float) -> None:
        if self._age > 0.45 and not self.__dusted:
            self.__dusted = True
            for _ in range(20):
                side = self._rng.choice((-1, 1))
                self._emit(side * self._rand(2, 8), 0,
                           side * self._rand(25, 60), self._rand(-12, -2),
                           self._rand(0.4, 0.7), (150, 135, 115), 2,
                           drag=2.5, blend=Blend.ALPHA)

    def _render(self, surface: pygame.Surface) -> None:
        for angle, delay, ty in self.__rocks:
            t = (self._age - delay) / 0.3
            if t < 0 or t > 1:
                continue
            k = ease(t)
            sx, sy = math.cos(angle) * 20, math.sin(angle) * 6
            x = sx + (0 - sx) * k
            y = sy + (ty - sy) * k - math.sin(math.pi * t) * 8
            self._dot(surface, x, y, (120, 110, 100), 2, Blend.SOLID)
            self._dot(surface, x, y - 1, (165, 155, 140), 1, Blend.SOLID)
            self._dot(surface, x + 1, y, self._color, 1, Blend.ADD, 0.5)


class Lightning(Effect):
    """Bolts striking the ground in front of the mage."""

    DURATION = 0.95
    TIMES = (0.0, 0.14, 0.28, 0.42)

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Choose where each bolt lands."""
        super().__init__(owner, scale, color)
        self.__spots: list[tuple[float, float]] = [
            (self._rand(10, 44), self._rand(-3, 3)) for _ in self.TIMES
        ]
        self.__hit: list[bool] = [False] * len(self.TIMES)

    def _step(self, dt: float) -> None:
        for i, t in enumerate(self.TIMES):
            if self._age >= t and not self.__hit[i]:
                self.__hit[i] = True
                x, y = self.__spots[i]
                for _ in range(12):
                    self._emit(x, y, self._rand(-60, 60),
                               self._rand(-90, -30), self._rand(0.25, 0.45),
                               self._rng.choice((WHITE, self._color)),
                               gravity=260)

    def _render(self, surface: pygame.Surface) -> None:
        for i, t in enumerate(self.TIMES):
            a = self._age - t
            if a < 0 or a > 0.18:
                continue
            x, y = self.__spots[i]
            k = 1 - a / 0.18
            pts = [(x + self._rand(-6, 6), y - 75.0)]
            for j in range(1, 9):
                pts.append((x + self._rand(-4, 4), y - 75 + j * 75 / 9))
            pts.append((x, y))
            for p, q in zip(pts, pts[1:]):
                self._seg(surface, p, q, self._color, Blend.ADD, 0.6 * k)
                self._seg(surface, (p[0] + 1, p[1]), (q[0] + 1, q[1]),
                          self._color, Blend.ADD, 0.3 * k)
                self._seg(surface, p, q, WHITE, Blend.SOLID, 1.0)
            r = 6 * k
            self._ring(surface, x, y, r, r * 0.4, WHITE, k)
            self._dot(surface, x, y, WHITE, 3, Blend.ADD, k)


class PsychicEyes(Effect):
    """Violet eyes opening in a circle around the mage."""

    DURATION = 1.8
    FOLLOW = True
    COUNT = 7

    def _step(self, dt: float) -> None:
        for _ in range(self._every(dt, 0.04)):
            a = self._rand(0, 2 * math.pi)
            self._emit(math.cos(a) * 16, -12 + math.sin(a) * 7,
                       -math.sin(a) * 15, -8, 0.7, self._color)

    def _render(self, surface: pygame.Surface) -> None:
        close = self.DURATION - 0.35
        for i in range(self.COUNT):
            start = i * 0.07
            if self._age < start:
                continue
            if self._age < start + 0.15:
                h = int(3 * (self._age - start) / 0.15)
            elif self._age > close:
                h = int(3 * max(0.0, (self.DURATION - self._age) / 0.35))
            else:
                h = 2 if int(self._age * 10 + i) % 17 else 1
            a = i * 2 * math.pi / self.COUNT + self._age * 0.6
            self._eye(surface, math.cos(a) * 21, -12 + math.sin(a) * 9,
                      min(2, h))

    def _eye(self, surface: pygame.Surface, x: float, y: float,
             h: int) -> None:
        self._ring(surface, x, y, 4.5, 2.5, self._color, 0.35)
        if h <= 0:
            self._seg(surface, (x - 2, y), (x + 2, y), self._color,
                      Blend.SOLID)
            return
        for r in range(-h, h + 1):
            w = 3 - abs(r) if h == 2 else 2 - abs(r)
            for c in range(-w, w + 1):
                self._dot(surface, x + c, y + r, (245, 240, 255), 1,
                          Blend.SOLID)
        self._dot(surface, x + 1, y, self._color, 1, Blend.SOLID)
        self._dot(surface, x, y, self._color, 1, Blend.SOLID)
        if h == 2:
            self._dot(surface, x, y - 1, self._color, 1, Blend.SOLID)
            self._dot(surface, x + 1, y + 1, shade(self._color, 0.7), 1,
                      Blend.SOLID)
        self._dot(surface, x + 1, y, (30, 10, 45), 1, Blend.SOLID)


class GravityWell(Effect):
    """Pink gravity zone where the sword hits the ground."""

    DURATION = 1.8
    CX = 11.0

    def _step(self, dt: float) -> None:
        for _ in range(self._every(dt, 0.02)):
            a = self._rand(0, 2 * math.pi)
            self._emit(self.CX + math.cos(a) * 22, math.sin(a) * 8,
                       -math.cos(a) * 34, -math.sin(a) * 12 - 4, 0.6,
                       self._color)
            if self._rng.random() < 0.5:
                self._emit(self.CX + self._rand(-18, 18), -36, 0, 130, 0.27,
                           mix(self._color, WHITE, 0.5))

    def _render(self, surface: pygame.Surface) -> None:
        k = self._fade(0.1, 0.4)
        pulse = math.sin(self._age * 10)
        for yy in range(-6, 7):
            for xx in range(-16, 17):
                if (xx / 16) ** 2 + (yy / 6) ** 2 <= 1:
                    self._dot(surface, self.CX + xx, yy, (40, 10, 50), 1,
                              Blend.ALPHA, 0.45 * k)
        self._ring(surface, self.CX, 0, 22 + pulse, 8 + pulse * 0.4,
                   self._color, k)
        self._ring(surface, self.CX, 0, 15, 5.5, shade(self._color, 0.7),
                   k * 0.6)


class TimeStop(Effect):
    """A green clock appears above the berserker and runs backward."""

    DURATION = 2.0
    FOLLOW = True
    CY = -37.0

    def _step(self, dt: float) -> None:
        for _ in range(self._every(dt, 0.05)):
            a = self._rand(0, 2 * math.pi)
            r = self._rand(4, 12)
            self._emit(math.cos(a) * r, self.CY + math.sin(a) * r,
                       math.cos(a) * 8, math.sin(a) * 8 + 4, 1.0,
                       mix(self._color, WHITE, self._rand(0, 0.4)), 2,
                       shape="diamond")
            self._emit(self._rand(-14, 14), self._rand(-24, 0), 0, -6, 0.9,
                       self._color)

    def _render(self, surface: pygame.Surface) -> None:
        k = self._fade(0.2, 0.4)
        cy = self.CY
        self._ring(surface, 0, cy, 10, 10, self._color, k)
        self._ring(surface, 0, cy, 11, 11, shade(self._color, 0.6), k * 0.6)
        for i in range(12):
            a = i * math.pi / 6
            self._dot(surface, math.cos(a) * 7.5, cy + math.sin(a) * 7.5,
                      mix(self._color, WHITE, 0.5), 1, Blend.ADD,
                      k * (1.0 if i % 3 == 0 else 0.5))
        for speed, length in ((7.0, 6.5), (1.5, 4.0)):
            a = -self._age * speed - math.pi / 2
            self._seg(surface, (0, cy), (math.cos(a) * length,
                                         cy + math.sin(a) * length),
                      WHITE, Blend.ADD, k)
        self._dot(surface, 0, cy, WHITE, 1, Blend.SOLID)
        if self._age < 0.5:
            r = self._age * 70
            self._ring(surface, 0, 0, r, r * 0.35,
                       mix(self._color, WHITE, 0.4), 1 - self._age / 0.5)


class ValkyrieAura(Effect):
    """Golden aura around the valkyrie and a shield in front."""

    DURATION = 1.7
    FOLLOW = True

    def _step(self, dt: float) -> None:
        for _ in range(self._every(dt, 0.04)):
            self._emit(self._rand(-12, 12), self._rand(-2, 2), 0,
                       self._rand(-50, -30), 0.7,
                       self._rng.choice((self._color, WHITE)), 2,
                       shape="diamond")

    def _render(self, surface: pygame.Surface) -> None:
        k = self._fade(0.1, 0.4)
        r1 = 11 + math.sin(self._age * 8) * 1.2
        self._ring(surface, 0, 0, r1, r1 * 0.38, self._color, k)
        frac = (self._age * 2) % 1
        r2 = 6 + frac * 20
        self._ring(surface, 0, 0, r2, r2 * 0.38, self._color, k * (1 - frac))
        for y in range(-27, 1):
            x = 11 - ((y + 13) ** 2) / 60
            wave = 0.6 + 0.4 * math.sin(self._age * 20 + y * 0.5)
            self._dot(surface, x, y, self._color, 1, Blend.ADD,
                      k * 0.6 * wave)
            self._dot(surface, x - 1, y, self._color, 1, Blend.ADD,
                      k * 0.25 * wave)


class Bullets(Effect):
    """Three revolver shots with muzzle flash and shell casings."""

    DURATION = 0.8
    SHOTS = (0.0, 0.125, 0.25)
    Y = -10.0

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Remember which shots were fired."""
        super().__init__(owner, scale, color)
        self.__fired: list[bool] = [False] * len(self.SHOTS)

    def _step(self, dt: float) -> None:
        for i, t in enumerate(self.SHOTS):
            if self._age >= t and not self.__fired[i]:
                self.__fired[i] = True
                self._emit(4, self.Y, -25 + self._rand(-8, 8), -70, 0.5,
                           (230, 190, 80), gravity=320, blend=Blend.SOLID)
                self._emit(11, self.Y, 20, -15, 0.4, (170, 170, 170), 2,
                           drag=2, blend=Blend.ALPHA)

    def _render(self, surface: pygame.Surface) -> None:
        for t in self.SHOTS:
            a = self._age - t
            if a < 0:
                continue
            if a < 0.05:
                self._brush.shape(surface, *self._pos(11, self.Y), WHITE,
                                  "plus", 2, Blend.ADD, 1.0)
                self._dot(surface, 12, self.Y, self._color, 3, Blend.ADD,
                          0.6)
            if a < 0.35:
                x = 11 + 320 * a
                for j in range(1, 7):
                    self._dot(surface, x - j, self.Y, self._color, 1,
                              Blend.ADD, 1 - j / 7)
                self._dot(surface, x, self.Y, (255, 245, 180), 1,
                          Blend.SOLID)


class Slashes(Effect):
    """Two crescent sword slashes in front of the knight."""

    DURATION = 0.5
    SLASHES = ((0.0, -75.0, 60.0), (0.17, 55.0, -85.0))

    def _render(self, surface: pygame.Surface) -> None:
        for t0, a0, a1 in self.SLASHES:
            a = self._age - t0
            if a < 0 or a > 0.24:
                continue
            p = min(1.0, a / 0.1)
            head = a0 + (a1 - a0) * p
            tail = head - (a1 - a0) * 0.65
            if (a1 - a0) * (tail - a0) < 0:
                tail = a0
            fade = 1.0 if a < 0.1 else 1 - (a - 0.1) / 0.14
            for i in range(25):
                f = i / 24
                ang = math.radians(tail + (head - tail) * f)
                thick = 1 + int(2 * f)
                for j in range(thick):
                    r = 13 - j + 1
                    color = WHITE if j == 0 else self._color
                    self._dot(surface, 5 + math.cos(ang) * r,
                              -12 + math.sin(ang) * r, color, 1, Blend.ADD,
                              fade * (0.3 + 0.7 * f))


class Kunai(Effect):
    """Three kunai thrown in a fan from mid-air."""

    DURATION = 0.75
    ANGLES = (14.0, 26.0, 38.0)

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Remember which kunai already landed."""
        super().__init__(owner, scale, color)
        self.__landed: list[bool] = [False] * len(self.ANGLES)

    def _tip(self, i: int, a: float) -> tuple[float, float, float, float]:
        ang = math.radians(self.ANGLES[i])
        d = 230 * a
        return (5 + math.cos(ang) * d, -11 + math.sin(ang) * d,
                math.cos(ang), math.sin(ang))

    def _step(self, dt: float) -> None:
        for i in range(len(self.ANGLES)):
            a = self._age - i * 0.05
            if a >= 0.4 and not self.__landed[i]:
                self.__landed[i] = True
                x, y, _, _ = self._tip(i, 0.4)
                for _ in range(5):
                    self._emit(x, y, self._rand(-40, 20),
                               self._rand(-50, -10), 0.3, WHITE,
                               gravity=200)

    def _render(self, surface: pygame.Surface) -> None:
        for i in range(len(self.ANGLES)):
            a = self._age - i * 0.05
            if a < 0 or a >= 0.4:
                continue
            x, y, cx, cy = self._tip(i, a)
            for j in range(4):
                c = WHITE if j == 0 else (170, 175, 190)
                self._dot(surface, x - cx * j, y - cy * j, c, 1,
                          Blend.SOLID)
            self._dot(surface, x - cx * 4, y - cy * 4, self._color, 1,
                      Blend.SOLID)
            for j in range(5, 11):
                self._dot(surface, x - cx * j, y - cy * j, self._color, 1,
                          Blend.ADD, 0.5 * (1 - (j - 5) / 6))


class Punches(Effect):
    """Rapid impact bursts in front of the monk."""

    DURATION = 0.85

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Choose where every punch lands."""
        super().__init__(owner, scale, color)
        self.__hits: list[tuple[float, float, float]] = [
            (i * 0.055, self._rand(9, 15), self._rand(-15, -6))
            for i in range(12)
        ]
        self.__seen: int = 0

    def _step(self, dt: float) -> None:
        while (self.__seen < len(self.__hits)
               and self._age >= self.__hits[self.__seen][0]):
            _, x, y = self.__hits[self.__seen]
            self.__seen += 1
            for _ in range(3):
                a = self._rand(-1.2, 1.2)
                self._emit(x, y, math.cos(a) * 70, math.sin(a) * 70, 0.15,
                           WHITE)

    def _render(self, surface: pygame.Surface) -> None:
        for t, x, y in self.__hits:
            a = self._age - t
            if a < 0 or a > 0.12:
                continue
            grow = 1 + int(a / 0.04)
            k = 1 - a / 0.12
            self._dot(surface, x, y, WHITE, 1, Blend.ADD, 1.0)
            for d in range(1, grow + 1):
                for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                    self._dot(surface, x + dx, y + dy, self._color, 1,
                              Blend.ADD, k)
            for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
                self._dot(surface, x + dx * grow, y + dy * grow, WHITE, 1,
                          Blend.ADD, k * 0.5)


class MagicArrow(Effect):
    """A glowing arrow with a sparkle trail."""

    DURATION = 0.9
    SPEED = 250.0
    TRAVEL = 0.4
    Y = -11.0

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Remember whether the arrow already burst."""
        super().__init__(owner, scale, color)
        self.__burst: bool = False

    def _x(self) -> float:
        return 8 + self.SPEED * min(self._age, self.TRAVEL)

    def _step(self, dt: float) -> None:
        x = self._x()
        if self._age < self.TRAVEL:
            for _ in range(self._every(dt, 0.015)):
                self._emit(x - 3, self.Y + self._rand(-1.5, 1.5), -10,
                           self._rand(-8, 8), 0.4,
                           mix(self._color, WHITE, self._rand(0, 0.5)), 2,
                           shape="diamond")
        elif not self.__burst:
            self.__burst = True
            for i in range(16):
                a = i * math.pi / 8
                self._emit(x, self.Y, math.cos(a) * 60, math.sin(a) * 60,
                           0.35, self._color, drag=4)

    def _render(self, surface: pygame.Surface) -> None:
        if self._age >= self.TRAVEL:
            return
        x = self._x()
        y = self.Y
        for j in range(7):
            self._dot(surface, x - j, y, mix(self._color, WHITE, 0.4), 1,
                      Blend.ADD)
        self._dot(surface, x + 1, y, WHITE, 1, Blend.SOLID)
        self._dot(surface, x, y - 1, self._color, 1, Blend.SOLID)
        self._dot(surface, x, y + 1, self._color, 1, Blend.SOLID)
        self._dot(surface, x - 6, y - 1, self._color, 1, Blend.SOLID)
        self._dot(surface, x - 6, y + 1, self._color, 1, Blend.SOLID)
        self._dot(surface, x - 2, y, self._color, 3, Blend.ADD, 0.3)


class LightBarrage(Effect):
    """A burst of light orbs and a shimmering beam from the wand."""

    DURATION = 1.1
    COLORS = ((255, 255, 255), (255, 250, 190), (255, 190, 230))

    def _step(self, dt: float) -> None:
        if self._age > 0.75:
            return
        for _ in range(self._every(dt, 0.03)):
            a = math.radians(self._rand(-16, 16))
            v = self._rand(150, 200)
            color = self._rng.choice(self.COLORS)
            self._emit(9, -14, math.cos(a) * v, math.sin(a) * v, 0.55,
                       color, 2)
            self._emit(9, -14, math.cos(a) * v * 0.8, math.sin(a) * v * 0.8,
                       0.5, self._color)

    def _render(self, surface: pygame.Surface) -> None:
        if not 0.08 < self._age < 0.7:
            return
        width = 1 + int(self._age * 30) % 2
        for x in range(9, 64):
            k = 0.5 * (1 - (x - 9) / 55)
            self._dot(surface, x, -14, self._color, width, Blend.ADD, k)


class DemonImpact(Effect):
    """Shockwave and cracks where the demon lands."""

    DURATION = 0.9
    CX = 4.0

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Burst of dark debris at the impact."""
        super().__init__(owner, scale, color)
        for _ in range(26):
            a = self._rand(math.pi, 2 * math.pi)
            v = self._rand(40, 100)
            dark = self._rng.random() < 0.5
            self._emit(self.CX, 0, math.cos(a) * v, math.sin(a) * v * 0.7,
                       self._rand(0.4, 0.7),
                       (70, 20, 50) if dark else self._color,
                       size=2 if dark else 1, gravity=170,
                       blend=Blend.SOLID if dark else Blend.ADD)

    def _render(self, surface: pygame.Surface) -> None:
        a = self._age
        k = max(0.0, 1 - a / 0.7)
        for lag, color in ((0.0, self._color), (0.08, (120, 20, 80))):
            t = a - lag
            if 0 < t < 0.6:
                r = 3 + t * 60
                self._ring(surface, self.CX, 0, r, r * 0.35, color,
                           1 - t / 0.6)
        for deg in (-165, -125, -20, 15, 160):
            ang = math.radians(deg)
            end = (self.CX + math.cos(ang) * 11, math.sin(ang) * 4)
            self._seg(surface, (self.CX, 0), end, (40, 10, 30),
                      Blend.ALPHA, k)


class RustLines(Effect):
    """Random lines of Rust code pouring out of an open mouth."""

    DURATION = 2.0
    EMIT = 1.1
    LIFE = 0.9
    MOUTH = (4.0, -11.0)
    LINES = (
        "fn main() {", "let mut drone = Drone::new();",
        "impl Planner for Graph {", "unsafe { *ptr = 42; }", ".unwrap()",
        "Box<dyn Error>", "match zone { Some(z) => z, None => panic!() }",
        "#[derive(Debug, Clone)]", "&'a mut self", "Result<(), String>",
        "cargo run --release", "error[E0382]: borrow of moved value",
        "Option<Vec<Rc<RefCell<Node>>>>", "println!(\"blazingly fast\");",
        "use std::collections::HashMap;", "loop { break 'outer; }",
        "#![forbid(unsafe_code)]", "let _ = tx.send(drone)?;",
    )
    COLORS = ((222, 99, 52), (255, 255, 255), (247, 168, 115),
              (255, 214, 102))

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Prepare the font; lines are spawned over time."""
        super().__init__(owner, scale, color)
        self.__font: pygame.font.Font = pygame.font.Font(None, 8 + 5 * scale)
        self.__lines: list[list[float]] = []
        self.__images: list[pygame.Surface] = []

    def _step(self, dt: float) -> None:
        if self._age < self.EMIT:
            for _ in range(self._every(dt, 0.07)):
                text = self._rng.choice(self.LINES)
                color = self._rng.choice(self.COLORS)
                x, y = self._owner.anchor()
                s = self._scale
                x += self.MOUTH[0] * self._facing * s
                y += (self.MOUTH[1] + self._rand(-4, 4)) * s
                a = math.radians(self._rand(-40, 25))
                v = self._rand(60, 120) * s
                self.__lines.append([x, y, math.cos(a) * v * self._facing,
                                     math.sin(a) * v, 0.0])
                self.__images.append(self._text(text, color))
        keep: list[int] = []
        for i, line in enumerate(self.__lines):
            line[0] += line[2] * dt
            line[1] += line[3] * dt
            line[4] += dt
            if line[4] < self.LIFE:
                keep.append(i)
        self.__lines = [self.__lines[i] for i in keep]
        self.__images = [self.__images[i] for i in keep]

    def _text(self, text: str, color: Color) -> pygame.Surface:
        """Rendered line with a dark drop shadow."""
        front = self.__font.render(text, True, color)
        back = self.__font.render(text, True, (20, 16, 24))
        d = max(1, self._scale // 2)
        out = pygame.Surface((front.get_width() + d, front.get_height() + d),
                             pygame.SRCALPHA)
        out.blit(back, (d, d))
        out.blit(front, (0, 0))
        return out

    def _render(self, surface: pygame.Surface) -> None:
        for (x, y, _, _, age), img in zip(self.__lines, self.__images):
            img.set_alpha(int(255 * (1 - age / self.LIFE)))
            left = x if self._facing > 0 else x - img.get_width()
            surface.blit(img, (int(left), int(y - img.get_height() / 2)))


class Hearts(Effect):
    """Pixel hearts floating up above a blushing head."""

    DURATION = 1.8
    EMIT = 1.2
    HEAD = (0.0, -34.0)
    BIG = (".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..",
           "...X...")
    SMALL = (".X.X.", "XXXXX", ".XXX.", "..X..")
    COLORS = ((255, 70, 110), (255, 120, 160), (235, 40, 80))

    def __init__(self, owner: Owner, scale: int, color: Color) -> None:
        """Pop a first heart; more follow over time."""
        super().__init__(owner, scale, color)
        self.__hearts: list[list[float]] = []
        self._spawn_heart()

    def _spawn_heart(self) -> None:
        """Add a heart: [x, y, speed, phase, age, life, color]."""
        self.__hearts.append([
            self.HEAD[0] + self._rand(-12, 12),
            self.HEAD[1] + self._rand(-2, 3),
            self._rand(9, 16), self._rand(0, 2 * math.pi), 0.0,
            self._rand(0.9, 1.3),
            float(self._rng.randrange(len(self.COLORS))),
        ])

    def _step(self, dt: float) -> None:
        if self._age < self.EMIT:
            for _ in range(self._every(dt, 0.22)):
                self._spawn_heart()
        for h in self.__hearts:
            h[1] -= h[2] * dt
            h[4] += dt
        self.__hearts = [h for h in self.__hearts if h[4] < h[5]]

    def _render(self, surface: pygame.Surface) -> None:
        for x, y, _, phase, age, life, color in self.__hearts:
            k = age / life
            small = age < 0.1 or k > 0.75
            shape = self.SMALL if small else self.BIG
            half = len(shape[0]) // 2
            wx = x + math.sin(phase + age * 6) * 2
            fill = self.COLORS[int(color)]
            for row, line in enumerate(shape):
                for col, c in enumerate(line):
                    if c == "X":
                        self._dot(surface, wx + col - half, y + row - half,
                                  fill, 1, Blend.SOLID)
            if not small:
                self._dot(surface, wx - 2, y - 2, WHITE, 1, Blend.SOLID)


EFFECTS: dict[EffectKind, type[Effect]] = {
    EffectKind.ICE: IceWave,
    EffectKind.FIRE: Fireball,
    EffectKind.WIND: Tornadoes,
    EffectKind.NATURE: Bloom,
    EffectKind.STONE: Rockfall,
    EffectKind.LIGHTNING: Lightning,
    EffectKind.PSYCHIC: PsychicEyes,
    EffectKind.GRAVITY: GravityWell,
    EffectKind.TIME: TimeStop,
    EffectKind.VALKYRIE: ValkyrieAura,
    EffectKind.BULLETS: Bullets,
    EffectKind.SLASH: Slashes,
    EffectKind.KUNAI: Kunai,
    EffectKind.PUNCH: Punches,
    EffectKind.ARROW: MagicArrow,
    EffectKind.LIGHT: LightBarrage,
    EffectKind.DEMON: DemonImpact,
    EffectKind.RUST: RustLines,
    EffectKind.HEARTS: Hearts,
}


def make_effect(kind: EffectKind, owner: Owner, scale: int,
                color: Color) -> Effect:
    """Create the effect of a given kind for a character."""
    return EFFECTS[kind](owner, scale, color)
