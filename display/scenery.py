"""Small helpers for background sprites and tiled textures."""

import random

import pygame

from display.assets import AssetLibrary


class AnimatedSprite:
    """A looping sheet animation placed at a screen position."""

    def __init__(self, name: str, anim: str, pos: tuple[float, float],
                 scale: int, library: AssetLibrary | None = None,
                 offset: float = 0.0) -> None:
        """Load the frames of one animation.

        Args:
            name: Sheet name, like "ambient/butterfly".
            anim: Row name, like "orange".
            pos: Anchor position on the screen.
            scale: Screen pixels per art pixel.
            library: Where to load the sheets from.
            offset: Start time, so copies do not move in sync.
        """
        lib = library or AssetLibrary.default()
        self.__frames: list[pygame.Surface] = lib.frames(name, anim, scale)
        self.__fps: float = lib.anim(name, anim).fps
        self.__anchor: tuple[int, int] = lib.anchor(name, scale)
        self.__time: float = offset
        self.pos: tuple[float, float] = pos

    def update(self, dt: float) -> None:
        """Advance the animation."""
        self.__time += dt

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the current frame."""
        i = int(self.__time * self.__fps) % len(self.__frames)
        surface.blit(self.__frames[i],
                     (int(self.pos[0] - self.__anchor[0]),
                      int(self.pos[1] - self.__anchor[1])))


def tile_surface(size: tuple[int, int], tiles: list[pygame.Surface],
                 rng: random.Random | None = None,
                 weights: list[float] | None = None) -> pygame.Surface:
    """Cover a new surface with tiles picked at random.

    Args:
        size: Surface size in screen pixels.
        tiles: Same-size tile variants (already scaled).
        rng: Random source, for a stable layout.
        weights: Relative chance of each tile (default: equal).

    Returns:
        The tiled surface.
    """
    pick = rng or random.Random(0)
    out = pygame.Surface(size)
    tw, th = tiles[0].get_size()
    for y in range(0, size[1], th):
        for x in range(0, size[0], tw):
            tile = pick.choices(tiles, weights)[0]
            out.blit(tile, (x, y))
    return out
