"""Buildings standing on the zones, loaded from the PNG sheets.

A building is drawn as stacked layers sharing one anchor:
plate (tinted with the zone color), start/end ring, building, flag.
"""

import zlib
from enum import Enum

import pygame

from display.assets import AssetLibrary
from display.colors import Color, shade
from models import ZoneType


class BuildingKind(Enum):
    """Building drawn for a zone (value = asset name)."""

    SALOON = "saloon"
    BANK = "bank"
    FLOATING_ISLAND = "floating_island"
    MYSTIC_FOREST = "mystic_forest"
    CASTLE = "castle"
    WINDMILL = "windmill"
    TAVERN = "tavern"
    RUINS = "ruins"


NORMAL_KINDS: tuple[BuildingKind, ...] = (
    BuildingKind.SALOON, BuildingKind.BANK, BuildingKind.WINDMILL,
    BuildingKind.TAVERN, BuildingKind.RUINS,
)


class Role(Enum):
    """Special marker for the start and end hubs."""

    NONE = "none"
    START = "start"
    END = "end"


def kind_for_zone(zone_type: ZoneType, name: str = "") -> BuildingKind:
    """Pick the building matching a zone.

    priority -> castle, restricted -> floating island (hard to reach,
    2 turns), blocked -> mystic forest (nobody gets through). Normal
    zones get one of NORMAL_KINDS, chosen from the zone name so the
    same map always looks the same.
    """
    match zone_type:
        case ZoneType.PRIORITY:
            return BuildingKind.CASTLE
        case ZoneType.RESTRICTED:
            return BuildingKind.FLOATING_ISLAND
        case ZoneType.BLOCKED:
            return BuildingKind.MYSTIC_FOREST
        case _:
            index = zlib.crc32(name.encode()) % len(NORMAL_KINDS)
            return NORMAL_KINDS[index]


class BuildingSprite:
    """An animated building standing at a screen position."""

    def __init__(self, kind: BuildingKind, color: Color,
                 pos: tuple[float, float], scale: int,
                 role: Role = Role.NONE,
                 library: AssetLibrary | None = None) -> None:
        """Place a building with its ground center at pos.

        Args:
            kind: Building type.
            color: Zone color, used to tint the ground plate.
            pos: Ground center on the screen.
            scale: Screen pixels per art pixel.
            role: Start/end marker.
            library: Where to load the sheets from.
        """
        lib = library or AssetLibrary.default()
        if kind == BuildingKind.MYSTIC_FOREST:
            color = shade(color, 0.6)
        name = f"building/{kind.value}"
        self.__kind: BuildingKind = kind
        self.__pos: tuple[float, float] = pos
        self.__time: float = 0.0
        self.__anchor: tuple[int, int] = lib.anchor(name, scale)
        self.__layers: list[tuple[list[pygame.Surface], float]] = [
            (lib.frames("building/plate", "idle", scale, color), 0.0),
        ]
        if role != Role.NONE:
            ring = f"building/ring_{role.value}"
            self.__layers.append((lib.frames(ring, "idle", scale),
                                  lib.anim(ring, "idle").fps))
        self.__layers.append((lib.frames(name, "idle", scale),
                              lib.anim(name, "idle").fps))
        if role != Role.NONE:
            flag = f"building/flag_{role.value}"
            self.__layers.append((lib.frames(flag, "idle", scale),
                                  lib.anim(flag, "idle").fps))
        first = self.__layers[0][0][0]
        self.__size: tuple[int, int] = first.get_size()

    @property
    def kind(self) -> BuildingKind:
        """Building type."""
        return self.__kind

    @property
    def pos(self) -> tuple[float, float]:
        """Ground center on the screen."""
        return self.__pos

    def update(self, dt: float) -> None:
        """Advance the animation."""
        self.__time += dt

    def rect(self) -> pygame.Rect:
        """Screen rectangle covered by the sprite."""
        return pygame.Rect(int(self.__pos[0] - self.__anchor[0]),
                           int(self.__pos[1] - self.__anchor[1]),
                           *self.__size)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw every layer at its current frame."""
        top_left = self.rect().topleft
        for frames, fps in self.__layers:
            i = int(self.__time * fps) % len(frames)
            surface.blit(frames[i], top_left)
