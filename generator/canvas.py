"""A tiny pixel art canvas: draw at native resolution, scale later."""

import math
from collections.abc import Sequence

import pygame

from display.colors import Color, mix


class PixelCanvas:
    """Low resolution drawing surface with pixel art primitives.

    Every coordinate is shifted by an origin, so painters can draw in
    their own design space and still fit inside a padded surface.
    """

    def __init__(self, width: int, height: int) -> None:
        """Create a transparent canvas of the given size."""
        self.__surface: pygame.Surface = pygame.Surface(
            (width, height), pygame.SRCALPHA
        )
        self.__width: int = width
        self.__height: int = height
        self.__ox: int = 0
        self.__oy: int = 0

    @property
    def surface(self) -> pygame.Surface:
        """The pygame surface holding the pixels."""
        return self.__surface

    def set_origin(self, x: int, y: int) -> None:
        """Move the design-space origin (0, 0) to canvas pixel (x, y)."""
        self.__ox = x
        self.__oy = y

    def put(self, x: float, y: float, color: Color, alpha: int = 255) -> None:
        """Set one pixel. Alpha below 255 blends with what is there."""
        px = int(round(x)) + self.__ox
        py = int(round(y)) + self.__oy
        if not (0 <= px < self.__width and 0 <= py < self.__height):
            return
        if alpha >= 255:
            self.__surface.set_at((px, py), (*color, 255))
            return
        old = self.__surface.get_at((px, py))
        if old.a == 0:
            self.__surface.set_at((px, py), (*color, alpha))
            return
        blended = mix((old.r, old.g, old.b), color, alpha / 255)
        self.__surface.set_at((px, py), (*blended, max(old.a, alpha)))

    def alpha_at(self, x: int, y: int) -> int:
        """Alpha of a pixel in design space (0 outside the canvas)."""
        px, py = x + self.__ox, y + self.__oy
        if not (0 <= px < self.__width and 0 <= py < self.__height):
            return 0
        return int(self.__surface.get_at((px, py)).a)

    def color_at(self, x: int, y: int) -> Color:
        """RGB of a pixel in design space."""
        px, py = x + self.__ox, y + self.__oy
        if not (0 <= px < self.__width and 0 <= py < self.__height):
            return (0, 0, 0)
        c = self.__surface.get_at((px, py))
        return (c.r, c.g, c.b)

    def rect(self, x: float, y: float, w: int, h: int, color: Color,
             alpha: int = 255) -> None:
        """Fill a w*h rectangle whose top-left corner is (x, y)."""
        x0, y0 = int(round(x)), int(round(y))
        for yy in range(y0, y0 + h):
            for xx in range(x0, x0 + w):
                self.put(xx, yy, color, alpha)

    def hline(self, x0: float, x1: float, y: float, color: Color,
              alpha: int = 255) -> None:
        """Horizontal line from x0 to x1 (both included)."""
        a, b = sorted((int(round(x0)), int(round(x1))))
        for x in range(a, b + 1):
            self.put(x, y, color, alpha)

    def vline(self, x: float, y0: float, y1: float, color: Color,
              alpha: int = 255) -> None:
        """Vertical line from y0 to y1 (both included)."""
        a, b = sorted((int(round(y0)), int(round(y1))))
        for y in range(a, b + 1):
            self.put(x, y, color, alpha)

    def line(self, x0: float, y0: float, x1: float, y1: float,
             color: Color, thick: int = 1, alpha: int = 255) -> None:
        """Bresenham line. Thick lines stamp small squares."""
        ax, ay = int(round(x0)), int(round(y0))
        bx, by = int(round(x1)), int(round(y1))
        dx, dy = abs(bx - ax), -abs(by - ay)
        sx = 1 if ax < bx else -1
        sy = 1 if ay < by else -1
        err = dx + dy
        lo = -(thick // 2)
        while True:
            for oy in range(lo, lo + thick):
                for ox in range(lo, lo + thick):
                    self.put(ax + ox, ay + oy, color, alpha)
            if ax == bx and ay == by:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                ax += sx
            if e2 <= dx:
                err += dx
                ay += sy

    def disc(self, cx: float, cy: float, r: float, color: Color,
             alpha: int = 255) -> None:
        """Filled pixel circle."""
        self.ellipse(cx, cy, r, r, color, alpha)

    def ellipse(self, cx: float, cy: float, rx: float, ry: float,
                color: Color, alpha: int = 255) -> None:
        """Filled pixel ellipse."""
        if rx <= 0 or ry <= 0:
            self.put(cx, cy, color, alpha)
            return
        for yy in range(int(math.floor(-ry)), int(math.ceil(ry)) + 1):
            for xx in range(int(math.floor(-rx)), int(math.ceil(rx)) + 1):
                if (xx / (rx + 0.4)) ** 2 + (yy / (ry + 0.4)) ** 2 <= 1.0:
                    self.put(cx + xx, cy + yy, color, alpha)

    def ring(self, cx: float, cy: float, rx: float, ry: float,
             color: Color, alpha: int = 255) -> None:
        """Ellipse outline, one pixel thick."""
        steps = max(12, int((rx + ry) * 4))
        for i in range(steps):
            a = 2 * math.pi * i / steps
            self.put(cx + math.cos(a) * rx, cy + math.sin(a) * ry,
                     color, alpha)

    def polygon(self, points: Sequence[tuple[float, float]], color: Color,
                alpha: int = 255) -> None:
        """Filled polygon (scanline fill, no anti-aliasing)."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
            cuts: list[float] = []
            n = len(points)
            for i in range(n):
                (x0, y0), (x1, y1) = points[i], points[(i + 1) % n]
                if y0 == y1:
                    continue
                if min(y0, y1) <= y + 0.5 < max(y0, y1):
                    cuts.append(x0 + (y + 0.5 - y0) * (x1 - x0) / (y1 - y0))
            cuts.sort()
            for i in range(0, len(cuts) - 1, 2):
                self.hline(math.ceil(cuts[i] - 0.5),
                           math.floor(cuts[i + 1] - 0.5), y, color, alpha)

    def outline(self, color: Color) -> None:
        """Add a one pixel outline around everything drawn so far."""
        mask = pygame.mask.from_surface(self.__surface, 200)
        kernel = pygame.mask.Mask((3, 3))
        for x, y in ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2)):
            kernel.set_at((x, y), 1)
        grown = mask.convolve(kernel)
        silhouette = grown.to_surface(
            setcolor=(*color, 255), unsetcolor=(0, 0, 0, 0)
        )
        result = pygame.Surface((self.__width, self.__height),
                                pygame.SRCALPHA)
        result.blit(silhouette, (-1, -1))
        result.blit(self.__surface, (0, 0))
        self.__surface = result
