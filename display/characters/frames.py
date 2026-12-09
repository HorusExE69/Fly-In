"""Animation frames of the characters, loaded from the PNG sheets."""

from enum import Enum

import pygame

from display.assets import AssetLibrary
from display.characters.spec import CharacterSpec


class AnimState(Enum):
    """Animation a character can play (value = sheet row name)."""

    IDLE = "idle"
    WALK = "walk"
    RUN = "run"
    ATTACK = "attack"


class Animation:
    """A list of frames (both facings) played at a given speed."""

    def __init__(self, right: list[pygame.Surface],
                 left: list[pygame.Surface], fps: float, loop: bool,
                 event: int | None = None) -> None:
        """Store the frames and their timing.

        Args:
            right: Frames for a character facing right.
            left: The same frames mirrored.
            fps: Frames per second.
            loop: Restart at the end instead of stopping.
            event: Frame index that triggers the attack effect.
        """
        self.__right: list[pygame.Surface] = right
        self.__left: list[pygame.Surface] = left
        self.__fps: float = fps
        self.__loop: bool = loop
        self.__event: int | None = event

    @property
    def fps(self) -> float:
        """Base playback speed."""
        return self.__fps

    @property
    def loop(self) -> bool:
        """True if the animation repeats."""
        return self.__loop

    @property
    def event(self) -> int | None:
        """Frame index of the attack effect, if any."""
        return self.__event

    def __len__(self) -> int:
        """Number of frames."""
        return len(self.__right)

    def duration(self) -> float:
        """Length of one play, in seconds."""
        return len(self.__right) / self.__fps

    def index(self, time: float, speed: float = 1.0) -> int:
        """Frame index shown after `time` seconds."""
        i = int(time * self.__fps * speed)
        if self.__loop:
            return i % len(self.__right)
        return min(i, len(self.__right) - 1)

    def frame(self, index: int, facing: int) -> pygame.Surface:
        """Frame surface for a facing (1 = right, -1 = left)."""
        frames = self.__right if facing >= 0 else self.__left
        return frames[index]


class CharacterFrames:
    """All animations of one character at one scale."""

    __cache: dict[tuple[str, int], "CharacterFrames"] = {}

    def __init__(self, spec: CharacterSpec, scale: int,
                 library: AssetLibrary | None = None) -> None:
        """Load the character's sheet and build its animations."""
        lib = library or AssetLibrary.default()
        name = f"character/{spec.key}"
        self.__spec: CharacterSpec = spec
        self.__scale: int = scale
        self.__anchor: tuple[int, int] = lib.anchor(name, scale)
        self.__anims: dict[AnimState, Animation] = {}
        for state in AnimState:
            info = lib.anim(name, state.value)
            self.__anims[state] = Animation(
                lib.frames(name, state.value, scale),
                lib.frames(name, state.value, scale, flip=True),
                info.fps, info.loop, info.event,
            )

    @classmethod
    def get(cls, spec: CharacterSpec, scale: int) -> "CharacterFrames":
        """Cached frames for a spec and a scale."""
        key = (spec.key, scale)
        if key not in cls.__cache:
            cls.__cache[key] = CharacterFrames(spec, scale)
        return cls.__cache[key]

    @property
    def spec(self) -> CharacterSpec:
        """The character these frames belong to."""
        return self.__spec

    @property
    def scale(self) -> int:
        """Screen pixels per art pixel."""
        return self.__scale

    @property
    def anchor(self) -> tuple[int, int]:
        """Feet position inside a frame, in screen pixels."""
        return self.__anchor

    def animation(self, state: AnimState) -> Animation:
        """Animation for a state."""
        return self.__anims[state]
