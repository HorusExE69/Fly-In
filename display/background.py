from random import Random
from math import dist
from pygame import Surface, SRCALPHA, draw, transform, BLEND_RGBA_MULT
from display.assets import AssetLibrary
from display.scenery import tile_surface
from display.layout import Layout
from models import Zone, Connection


class Background:
    def __init__(
        self,
        layout: Layout,
        zones: list[Zone],
        size: tuple[int, int],
        connections: list[Connection]
    ) -> None:
        self.__lib = AssetLibrary.default()
        self.__mask: Surface = Surface(size, SRCALPHA)
        grass = self.__lib.frames("ground/grass", "variants", layout.scale)
        self.__surface = tile_surface(size, grass, Random(1),
                                      [8, 8, 8, 8, 1, 1])
        
        self._paint_paths(layout, connections, size)

        rng = Random(1)
        names = list(self.__lib.sheet("scenery/deco").anims)
        ax, ay = self.__lib.anchor("scenery/deco", layout.scale)
        centers = [layout.to_screen(z) for z in zones]

        for _ in range(40):
            x, y = rng.uniform(0, size[0]), rng.uniform(0, size[1])
            if any(dist((x, y), c) < layout.cell * 0.7 for c in centers):
                continue
            if self.__mask.get_at((int(x), int(y))).a > 0:
                continue
            name = rng.choice(names)
            img = self.__lib.frames(
                "scenery/deco", name, layout.scale)[0]
            self.__surface.blit(img, (x - ax, y - ay))

    def draw(self, screen: Surface) -> None:
        screen.blit(self.__surface, (0, 0))
    
    def _paint_paths(
        self,
        layout: Layout,
        connections: list[Connection],
        size: tuple[int, int]
    ) -> None:
        s = layout.scale
        small = (size[0] // s, size[1] // s)
        
        mask = Surface(small, SRCALPHA)
        for conn in connections:
            ax, ay = layout.to_screen(conn.zone_a)
            bx, by = layout.to_screen(conn.zone_b)
            a, b = (ax / s, ay / s), (bx / s, by / s)
            draw.line(mask, (255, 255, 255, 255), a, b, 8)
            draw.circle(mask, (255, 255, 255, 255), a, 4)
            draw.circle(mask, (255, 255, 255, 255), b, 4)
        mask = transform.scale(mask, size)
        
        dirt = self.__lib.frames("ground/dirt", "idle", s)
        paint = tile_surface(size, dirt).convert_alpha()
        
        paint.blit(mask, (0, 0), special_flags=BLEND_RGBA_MULT)
        
        self.__surface.blit(paint,  (0, 0))
        self.__mask = mask
