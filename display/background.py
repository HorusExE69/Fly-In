from random import Random
from math import dist
from pygame import Surface
from display.assets import AssetLibrary
from display.scenery import tile_surface
from display.layout import Layout
from models import Zone


class Background:
    def __init__(
        self,
        layout: Layout,
        zones: list[Zone],
        size: tuple[int, int]
    ) -> None:
        lib = AssetLibrary.default()
        grass = lib.frames("ground/grass", "variants", layout.scale)
        self.__surface = tile_surface(size, grass, Random(1),
                                      [8, 8, 8, 8, 1, 1])

        rng = Random(1)
        names = list(lib.sheet("scenery/deco").anims)
        ax, ay = lib.anchor("scenery/deco", layout.scale)
        centers = [layout.to_screen(z) for z in zones]

        for _ in range(40):
            x, y = rng.uniform(0, size[0]), rng.uniform(0, size[1])
            if any(dist((x, y), c) < layout.cell * 0.7 for c in centers):
                continue
            name = rng.choice(names)
            img = lib.frames(
                "scenery/deco", name, layout.scale)[0]
            self.__surface.blit(img, (x - ax, y - ay))

    def draw(self, screen: Surface) -> None:
        screen.blit(self.__surface, (0, 0))
