"""Loads the PNG sprite sheets listed in assets/manifest.json."""

import json
from dataclasses import dataclass
from pathlib import Path

import pygame

from display.colors import Color

ASSETS = Path(__file__).resolve().parent.parent / "assets"


class AssetError(Exception):
    """Raised when the manifest or a sheet is missing or invalid."""


@dataclass(frozen=True)
class AnimInfo:
    """One row of a sheet."""

    row: int
    frames: int
    fps: float
    loop: bool
    event: int | None


@dataclass(frozen=True)
class SheetInfo:
    """One sheet of the manifest."""

    file: str
    width: int
    height: int
    anchor: tuple[int, int]
    anims: dict[str, AnimInfo]
    res: int = 1


def _int(data: dict[str, object], key: str) -> int:
    """Read an integer field of the manifest."""
    value = data.get(key)
    if not isinstance(value, int):
        raise AssetError(f"manifest: '{key}' must be an integer")
    return value


def _pair(data: dict[str, object], key: str) -> tuple[int, int]:
    """Read a [a, b] integer pair of the manifest."""
    value = data.get(key)
    if (not isinstance(value, list) or len(value) != 2
            or not all(isinstance(v, int) for v in value)):
        raise AssetError(f"manifest: '{key}' must be two integers")
    return (int(value[0]), int(value[1]))


class AssetLibrary:
    """Reads the manifest and serves scaled, cached frames.

    Sheets are stored at native pixel size; frames are scaled with
    nearest-neighbour so the pixel art stays crisp at any scale.
    """

    __default: "AssetLibrary | None" = None

    def __init__(self, root: Path = ASSETS) -> None:
        """Load and check the manifest.

        Raises:
            AssetError: If the manifest is missing or malformed.
        """
        self.__root: Path = root
        try:
            with open(root / "manifest.json", encoding="utf-8") as fd:
                raw = json.load(fd)
        except (OSError, json.JSONDecodeError) as e:
            raise AssetError(f"cannot read assets manifest: {e}")
        if not isinstance(raw, dict):
            raise AssetError("manifest: top level must be an object")
        self.__sheets: dict[str, SheetInfo] = {
            name: self._parse(name, data) for name, data in raw.items()
        }
        self.__images: dict[str, pygame.Surface] = {}
        self.__frames: dict[tuple[str, str, int, Color | None, bool],
                            list[pygame.Surface]] = {}

    @classmethod
    def default(cls) -> "AssetLibrary":
        """Shared library reading the project's assets folder."""
        if cls.__default is None:
            cls.__default = AssetLibrary()
        return cls.__default

    @staticmethod
    def _parse(name: str, data: object) -> SheetInfo:
        """Turn one manifest entry into a SheetInfo."""
        if not isinstance(data, dict) or not isinstance(data.get("file"),
                                                        str):
            raise AssetError(f"manifest: bad entry '{name}'")
        anims_raw = data.get("anims")
        if not isinstance(anims_raw, dict):
            raise AssetError(f"manifest: '{name}' has no anims")
        anims: dict[str, AnimInfo] = {}
        for anim, info in anims_raw.items():
            if not isinstance(info, dict):
                raise AssetError(f"manifest: bad anim '{name}/{anim}'")
            fps = info.get("fps", 0)
            event = info.get("event")
            if not isinstance(fps, (int, float)):
                raise AssetError(f"manifest: bad fps in '{name}/{anim}'")
            anims[anim] = AnimInfo(
                _int(info, "row"), _int(info, "frames"), float(fps),
                bool(info.get("loop", True)),
                event if isinstance(event, int) else None,
            )
        w, h = _pair(data, "frame")
        res = data.get("res", 1)
        if not isinstance(res, int) or res < 1:
            raise AssetError(f"manifest: bad res in '{name}'")
        return SheetInfo(str(data["file"]), w, h, _pair(data, "anchor"),
                         anims, res)

    def sheet(self, name: str) -> SheetInfo:
        """Information about a sheet.

        Raises:
            AssetError: If the sheet is not in the manifest.
        """
        if name not in self.__sheets:
            raise AssetError(f"unknown asset '{name}'")
        return self.__sheets[name]

    def names(self, prefix: str = "") -> list[str]:
        """Sheet names starting with prefix."""
        return sorted(n for n in self.__sheets if n.startswith(prefix))

    def _image(self, info: SheetInfo) -> pygame.Surface:
        """Load (once) the PNG of a sheet."""
        if info.file not in self.__images:
            try:
                img = pygame.image.load(str(self.__root / info.file))
            except (pygame.error, FileNotFoundError) as e:
                raise AssetError(f"cannot load {info.file}: {e}")
            if pygame.display.get_surface() is not None:
                img = img.convert_alpha()
            self.__images[info.file] = img
        return self.__images[info.file]

    def frames(self, name: str, anim: str, scale: int = 1,
               tint: Color | None = None,
               flip: bool = False) -> list[pygame.Surface]:
        """Frames of one animation, scaled, tinted and mirrored.

        Args:
            name: Sheet name, like "character/ice_mage".
            anim: Animation (row) name, like "walk".
            scale: Screen pixels per art pixel.
            tint: Color multiplied into the frames (gray sprites).
            flip: Mirror horizontally (face left).

        Returns:
            The list of frame surfaces.
        """
        key = (name, anim, scale, tint, flip)
        if key in self.__frames:
            return self.__frames[key]
        info = self.sheet(name)
        if anim not in info.anims:
            raise AssetError(f"'{name}' has no animation '{anim}'")
        row = info.anims[anim]
        image = self._image(info)
        out: list[pygame.Surface] = []
        for i in range(row.frames):
            rect = pygame.Rect(i * info.width, row.row * info.height,
                               info.width, info.height)
            frame = image.subsurface(rect).copy()
            if tint is not None:
                frame.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
            if flip:
                frame = pygame.transform.flip(frame, True, False)
            if scale != info.res:
                size = (info.width * scale // info.res,
                        info.height * scale // info.res)
                if info.res > 1:
                    frame = pygame.transform.smoothscale(frame, size)
                else:
                    frame = pygame.transform.scale(frame, size)
            out.append(frame)
        self.__frames[key] = out
        return out

    def anim(self, name: str, anim: str) -> AnimInfo:
        """Timing information of one animation."""
        info = self.sheet(name)
        if anim not in info.anims:
            raise AssetError(f"'{name}' has no animation '{anim}'")
        return info.anims[anim]

    def anchor(self, name: str, scale: int = 1) -> tuple[int, int]:
        """Anchor point of a sheet's frames, scaled."""
        ax, ay = self.sheet(name).anchor
        return (ax * scale, ay * scale)
