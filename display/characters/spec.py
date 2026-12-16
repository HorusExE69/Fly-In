"""Description of a playable character: looks, weapon and attack."""

from dataclasses import dataclass
from enum import Enum, auto

from display.colors import Color


class HeadGear(Enum):
    """What the character wears on its head."""

    WIZARD_HAT = auto()
    FLAME_HAT = auto()
    WIND_HOOD = auto()
    LEAF_CROWN = auto()
    STONE_HOOD = auto()
    GOGGLES = auto()
    PSY_HOOD = auto()
    SPIKY = auto()
    CLOCK_BAND = auto()
    WINGED_HELM = auto()
    COWBOY = auto()
    HELMET = auto()
    MASK = auto()
    BALD = auto()
    FEATHER_HOOD = auto()
    TIARA = auto()
    HORNS = auto()
    PORTRAIT = auto()


class Outfit(Enum):
    """Body clothing style."""

    ROBE = auto()
    ARMOR = auto()
    TUNIC = auto()
    VEST = auto()
    GI = auto()
    DRESS = auto()
    LEATHER = auto()


class WeaponKind(Enum):
    """Item held in the front hand."""

    STAFF = auto()
    SWORD = auto()
    GREATSWORD = auto()
    CLOCK_SWORD = auto()
    AXE = auto()
    REVOLVER = auto()
    KUNAI = auto()
    FISTS = auto()
    BOW = auto()
    WAND = auto()
    TRIDENT = auto()


class Extra(Enum):
    """Accessory drawn on the back or the shoulders."""

    NONE = auto()
    CAPE = auto()
    FUR_CAPE = auto()
    SCARF = auto()
    QUIVER = auto()
    PAULDRONS = auto()
    BAT_WINGS = auto()
    FAIRY_WINGS = auto()


class AttackStyle(Enum):
    """Body movement used by the attack animation."""

    CAST_FORWARD = auto()
    CAST_UP = auto()
    SPIN = auto()
    PLANT = auto()
    FLEX = auto()
    SLAM = auto()
    RAISE = auto()
    GUARD = auto()
    SHOOT = auto()
    SLASH2 = auto()
    DODGE = auto()
    FLURRY = auto()
    DRAW_BOW = auto()
    BARRAGE = auto()
    DIVE = auto()
    SCREAM = auto()
    BLUSH = auto()


class EffectKind(Enum):
    """Visual effect spawned when the attack hits."""

    ICE = auto()
    FIRE = auto()
    WIND = auto()
    NATURE = auto()
    STONE = auto()
    LIGHTNING = auto()
    PSYCHIC = auto()
    GRAVITY = auto()
    TIME = auto()
    VALKYRIE = auto()
    BULLETS = auto()
    SLASH = auto()
    KUNAI = auto()
    PUNCH = auto()
    ARROW = auto()
    LIGHT = auto()
    DEMON = auto()
    RUST = auto()
    HEARTS = auto()


@dataclass(frozen=True)
class CharacterSpec:
    """Everything needed to paint and animate one character.

    Attributes:
        key: Unique id, also used as cache key.
        name: Display name.
        skin, hair, eyes: Body colors.
        outfit: Clothing style.
        main, accent: Clothing colors.
        boots: Boot color.
        headgear: Head item.
        gear_color: Head item main color.
        weapon: Held item.
        weapon_color: Held item main color.
        magic: Glow color of the weapon and of the attack effect.
        extra: Back or shoulder accessory.
        extra_color: Accessory color.
        attack: Attack body movement.
        effect: Attack visual effect.
        floating: True if the character hovers instead of walking.
        portrait: Photo used as the head (path from the project
            root), or None for a pixel art head.
        weight: Relative chance to be picked by random_spec.
    """

    key: str
    name: str
    skin: Color
    hair: Color
    eyes: Color
    outfit: Outfit
    main: Color
    accent: Color
    boots: Color
    headgear: HeadGear
    gear_color: Color
    weapon: WeaponKind
    weapon_color: Color
    magic: Color
    extra: Extra
    extra_color: Color
    attack: AttackStyle
    effect: EffectKind
    floating: bool = False
    portrait: str | None = None
    weight: float = 1.0
