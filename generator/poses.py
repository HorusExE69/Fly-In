"""Body poses for every animation frame of a character."""

import math
from dataclasses import dataclass, replace

from display.characters.spec import AttackStyle, CharacterSpec, WeaponKind


@dataclass(frozen=True)
class Pose:
    """Position of every body part for one frame.

    Angles are in degrees, for a character facing right:
    0 points forward, 90 points down, -90 points up.

    Attributes:
        body_dy: Upper body vertical offset (breathing, bobbing).
        lift: Whole body vertical offset (negative = up).
        shift: Whole body horizontal offset.
        lean: Head forward offset.
        leg_front: (dx, dy) offset of the front foot.
        leg_back: (dx, dy) offset of the back foot.
        arm_front: Front arm angle.
        arm_back: Back arm angle.
        weapon: Weapon angle.
        blink: Eyes closed.
        wings: Wing spread from 0 (folded) to 1 (open).
        glow: Weapon glow, or bow draw amount, from 0 to 1.
        armor: Stone armor coverage from 0 to 1.
        flutter: Cape and scarf wind strength from 0 to 3.
    """

    body_dy: int = 0
    lift: int = 0
    shift: int = 0
    lean: int = 0
    leg_front: tuple[int, int] = (0, 0)
    leg_back: tuple[int, int] = (0, 0)
    arm_front: float = 70.0
    arm_back: float = 100.0
    weapon: float = -80.0
    blink: bool = False
    wings: float = 0.0
    glow: float = 0.0
    armor: float = 0.0
    flutter: int = 0


REST_WEAPON: dict[WeaponKind, float] = {
    WeaponKind.STAFF: -78.0,
    WeaponKind.SWORD: 25.0,
    WeaponKind.GREATSWORD: 35.0,
    WeaponKind.CLOCK_SWORD: 35.0,
    WeaponKind.AXE: -72.0,
    WeaponKind.REVOLVER: 80.0,
    WeaponKind.KUNAI: 60.0,
    WeaponKind.FISTS: 0.0,
    WeaponKind.BOW: 0.0,
    WeaponKind.WAND: -50.0,
    WeaponKind.TRIDENT: -78.0,
}

REST_ARM: dict[WeaponKind, float] = {
    WeaponKind.BOW: 0.0,
    WeaponKind.STAFF: 45.0,
    WeaponKind.AXE: 45.0,
    WeaponKind.TRIDENT: 45.0,
    WeaponKind.WAND: 45.0,
}

WALK_DX = (0, 1, 2, 1, 0, -1, -2, -1)
RUN_DX = (0, 2, 3, 2, 0, -2, -3, -2)


@dataclass(frozen=True)
class AttackPlan:
    """Frames of an attack and when its effect starts."""

    poses: list[Pose]
    event: int
    fps: float


class PoseLibrary:
    """Builds the pose lists of one character."""

    def __init__(self, spec: CharacterSpec) -> None:
        """Remember the spec: weapon and floating change the poses."""
        self.__spec: CharacterSpec = spec
        self.__rest: float = REST_WEAPON[spec.weapon]
        self.__magic: bool = spec.weapon in (WeaponKind.STAFF,
                                             WeaponKind.WAND)

    def _base(self) -> Pose:
        """Neutral standing pose."""
        return Pose(weapon=self.__rest,
                    arm_front=REST_ARM.get(self.__spec.weapon, 70.0))

    def _float(self, pose: Pose, i: int, n: int) -> Pose:
        """Hovering characters bob in the air with dangling legs."""
        if not self.__spec.floating:
            return pose
        bob = int(round(math.sin(2 * math.pi * i / n) * 1.0))
        return replace(pose, lift=pose.lift - 3 + bob,
                       leg_front=(0, -1), leg_back=(-1, 0),
                       wings=0.5 + 0.5 * math.sin(4 * math.pi * i / n))

    def idle(self) -> list[Pose]:
        """8 frames of breathing, with one blink."""
        frames: list[Pose] = []
        base = self._base()
        for i in range(8):
            breath = 1 if i in (3, 4, 5) else 0
            glow = 0.3 + 0.3 * math.sin(2 * math.pi * i / 8)
            pose = replace(
                base, body_dy=breath, blink=(i == 6),
                arm_front=base.arm_front + breath * 4,
                arm_back=base.arm_back + breath * 4,
                glow=glow if self.__magic else 0.0,
                flutter=1 if i >= 4 else 0,
            )
            frames.append(self._float(pose, i, 8))
        return frames

    def walk(self) -> list[Pose]:
        """8 frames of a calm walk."""
        return self._stride(WALK_DX, -1, 12.0, 0, 6.0)

    def run(self) -> list[Pose]:
        """8 frames of a run: longer steps, lean, arms pumping."""
        return self._stride(RUN_DX, -2, 16.0, 1, 18.0)

    def _stride(self, dxs: tuple[int, ...], foot_up: int, swing: float,
                lean: int, tilt: float) -> list[Pose]:
        """Shared walk/run cycle."""
        frames: list[Pose] = []
        base = self._base()
        running = lean > 0
        for i, dxf in enumerate(dxs):
            front_up = foot_up if i in (1, 2) else 0
            back_up = foot_up if i in (5, 6) else 0
            if running:
                body = 1 if i in (1, 5) else 0
                lift = -1 if i in (3, 7) else 0
            else:
                body = 1 if i in (2, 6) else 0
                lift = 0
            arm_base = 55.0 if running else base.arm_front
            if self.__spec.weapon == WeaponKind.BOW:
                arm_base = 20.0
            pose = replace(
                base, body_dy=body, lift=lift, lean=lean,
                leg_front=(dxf, front_up), leg_back=(-dxf, back_up),
                arm_front=arm_base + swing * dxf / 2,
                arm_back=arm_base + 30 - swing * dxf / 2,
                weapon=self.__rest + tilt + 3 * dxf,
                glow=0.4 if self.__magic else 0.0,
                flutter=2 + (1 if running else 0) * (i % 2),
            )
            frames.append(self._float(pose, i, 8))
        return frames

    def attack(self) -> AttackPlan:
        """Frames of the attack matching the spec's attack style."""
        builders = {
            AttackStyle.CAST_FORWARD: self._cast_forward,
            AttackStyle.CAST_UP: self._cast_up,
            AttackStyle.SPIN: self._spin,
            AttackStyle.PLANT: self._plant,
            AttackStyle.FLEX: self._flex,
            AttackStyle.SLAM: self._slam,
            AttackStyle.RAISE: self._raise,
            AttackStyle.GUARD: self._guard,
            AttackStyle.SHOOT: self._shoot,
            AttackStyle.SLASH2: self._slash2,
            AttackStyle.DODGE: self._dodge,
            AttackStyle.FLURRY: self._flurry,
            AttackStyle.DRAW_BOW: self._draw_bow,
            AttackStyle.BARRAGE: self._barrage,
            AttackStyle.DIVE: self._dive,
        }
        plan = builders[self.__spec.attack]()
        poses = [self._float(p, i, len(plan.poses))
                 for i, p in enumerate(plan.poses)]
        return AttackPlan(poses, plan.event, plan.fps)

    def _keys(self, keys: list[dict[str, float]]) -> list[Pose]:
        """Build poses from small dicts of changed fields."""
        base = self._base()
        out: list[Pose] = []
        for k in keys:
            pose = replace(
                base,
                body_dy=int(k.get("body", 0)),
                lift=int(k.get("lift", 0)),
                lean=int(k.get("lean", 0)),
                arm_front=k.get("arm", base.arm_front),
                arm_back=k.get("back", base.arm_back),
                weapon=k.get("weapon", base.weapon),
                glow=k.get("glow", 0.0),
                wings=k.get("wings", 0.0),
                armor=k.get("armor", 0.0),
                flutter=int(k.get("flutter", 1)),
                leg_front=(int(k.get("lfx", 0)), int(k.get("lfy", 0))),
                leg_back=(int(k.get("lbx", 0)), int(k.get("lby", 0))),
            )
            out.append(pose)
        return out

    def _cast_forward(self) -> AttackPlan:
        r = self.__rest
        return AttackPlan(self._keys([
            {"weapon": r, "glow": 0.3},
            {"arm": 120, "weapon": -120, "body": 1, "glow": 0.5},
            {"arm": 140, "weapon": -140, "body": 1, "glow": 0.8},
            {"arm": 30, "weapon": -20, "lean": 1, "glow": 1, "lfx": 1},
            {"arm": 0, "weapon": 0, "lean": 2, "glow": 1, "lfx": 2},
            {"arm": 0, "weapon": 0, "lean": 2, "glow": 0.9, "lfx": 2},
            {"arm": 5, "weapon": -10, "lean": 1, "glow": 0.7, "lfx": 1},
            {"arm": 30, "weapon": -45, "glow": 0.5},
            {"arm": 55, "weapon": -70, "glow": 0.3},
            {"weapon": r, "glow": 0.3},
        ]), 4, 13.0)

    def _cast_up(self) -> AttackPlan:
        r = self.__rest
        return AttackPlan(self._keys([
            {"weapon": r, "glow": 0.3},
            {"body": 1, "arm": 90, "weapon": -70, "glow": 0.5},
            {"arm": -20, "weapon": -95, "glow": 0.8, "lift": -1},
            {"arm": -60, "weapon": -90, "glow": 1, "lift": -1},
            {"arm": -65, "weapon": -90, "glow": 1, "lift": -1},
            {"arm": -65, "weapon": -90, "glow": 1},
            {"arm": -60, "weapon": -90, "glow": 1},
            {"arm": -60, "weapon": -90, "glow": 0.9},
            {"arm": -20, "weapon": -88, "glow": 0.6},
            {"arm": 40, "weapon": -84, "glow": 0.4},
            {"weapon": r, "glow": 0.3},
        ]), 3, 12.0)

    def _spin(self) -> AttackPlan:
        keys: list[dict[str, float]] = [{"glow": 0.4}]
        for i in range(10):
            keys.append({"arm": 20 + 15 * (i % 2), "weapon": -90 + 72 * i,
                         "glow": 1, "body": i % 2, "flutter": 3})
        keys.append({"glow": 0.4})
        return AttackPlan(self._keys(keys), 2, 14.0)

    def _plant(self) -> AttackPlan:
        r = self.__rest
        return AttackPlan(self._keys([
            {"weapon": r, "glow": 0.3},
            {"arm": -10, "weapon": -95, "glow": 0.6, "lift": -1},
            {"arm": -30, "weapon": -95, "glow": 0.9, "lift": -1},
            {"arm": 50, "weapon": 95, "body": 2, "glow": 1, "lean": 1},
            {"arm": 50, "weapon": 95, "body": 2, "glow": 1, "lean": 1},
            {"arm": 50, "weapon": 95, "body": 1, "glow": 1, "lean": 1},
            {"arm": 50, "weapon": 95, "body": 1, "glow": 0.8},
            {"arm": 50, "weapon": 95, "body": 1, "glow": 0.6},
            {"arm": 60, "weapon": -40, "glow": 0.4},
            {"weapon": r, "glow": 0.3},
        ]), 3, 11.0)

    def _flex(self) -> AttackPlan:
        armor = [0, 0.15, 0.3, 0.5, 0.7, 0.85, 1, 1, 1, 1, 1, 0.75,
                 0.45, 0.15, 0]
        keys: list[dict[str, float]] = []
        for i, a in enumerate(armor):
            flexing = 2 <= i <= 11
            keys.append({
                "armor": a, "body": 1 if flexing else 0,
                "arm": -40 if flexing else 70,
                "back": -30 if flexing else 100,
                "weapon": -60 if flexing else self.__rest,
                "glow": a, "lfx": 1 if flexing else 0,
                "lbx": -1 if flexing else 0,
            })
        return AttackPlan(self._keys(keys), 1, 12.0)

    def _slam(self) -> AttackPlan:
        r = self.__rest
        return AttackPlan(self._keys([
            {"weapon": r},
            {"arm": -60, "weapon": -110, "body": 1},
            {"arm": -100, "weapon": -160, "lift": -2, "glow": 0.5},
            {"arm": -110, "weapon": -175, "lift": -3, "glow": 0.8},
            {"arm": 40, "weapon": 80, "body": 2, "lean": 2, "glow": 1,
             "lfx": 2, "lbx": -1},
            {"arm": 45, "weapon": 82, "body": 2, "lean": 2, "glow": 1,
             "lfx": 2, "lbx": -1},
            {"arm": 45, "weapon": 82, "body": 2, "lean": 2, "glow": 1,
             "lfx": 2, "lbx": -1},
            {"arm": 45, "weapon": 82, "body": 1, "lean": 1, "glow": 0.8,
             "lfx": 2, "lbx": -1},
            {"arm": 45, "weapon": 82, "body": 1, "lean": 1, "glow": 0.6,
             "lfx": 1},
            {"arm": 10, "weapon": -60, "glow": 0.3},
            {"weapon": r},
        ]), 4, 11.0)

    def _raise(self) -> AttackPlan:
        r = self.__rest
        keys: list[dict[str, float]] = [
            {"weapon": r},
            {"arm": 20, "weapon": -110, "body": 1},
            {"arm": -60, "weapon": -95, "glow": 0.6},
            {"arm": -85, "weapon": -90, "glow": 1, "lift": -1},
        ]
        for _ in range(6):
            keys.append({"arm": -85, "weapon": -90, "glow": 1})
        keys += [{"arm": -30, "weapon": -100, "glow": 0.5},
                 {"weapon": r}]
        return AttackPlan(self._keys(keys), 3, 10.0)

    def _guard(self) -> AttackPlan:
        r = self.__rest
        keys: list[dict[str, float]] = [
            {"weapon": r},
            {"arm": 30, "weapon": -100, "body": 1},
            {"arm": 0, "weapon": -88, "body": 1, "lean": 1, "glow": 1,
             "lfx": 2, "lbx": -1},
        ]
        for _ in range(6):
            keys.append({"arm": 0, "weapon": -88, "body": 1, "lean": 1,
                         "glow": 1, "lfx": 2, "lbx": -1, "flutter": 3})
        keys += [{"arm": 40, "weapon": -100}, {"weapon": r}]
        return AttackPlan(self._keys(keys), 2, 10.0)

    def _shoot(self) -> AttackPlan:
        aim = {"arm": 0.0, "weapon": 0.0, "lean": 1}
        kick = {"arm": -12.0, "weapon": -25.0, "lean": 0}
        return AttackPlan(self._keys([
            {},
            {"arm": 45, "weapon": 30},
            aim, kick, aim, kick, aim, kick, aim,
            {"arm": 50, "weapon": 60},
            {},
        ]), 3, 16.0)

    def _slash2(self) -> AttackPlan:
        r = self.__rest
        return AttackPlan(self._keys([
            {"weapon": r},
            {"arm": 130, "weapon": -130, "body": 1},
            {"arm": 40, "weapon": 40, "lean": 2, "lfx": 2},
            {"arm": 60, "weapon": 70, "lean": 2, "lfx": 2},
            {"arm": -40, "weapon": -60, "lean": 1, "lfx": 1},
            {"arm": -60, "weapon": -90, "lean": 1, "lfx": 1},
            {"arm": -40, "weapon": -80},
            {"arm": 20, "weapon": -60},
            {"weapon": r},
        ]), 2, 14.0)

    def _dodge(self) -> AttackPlan:
        return AttackPlan(self._keys([
            {"body": 1, "lfx": 1, "lbx": -1},
            {"body": 2, "lfx": 1, "lbx": -1},
            {"lfy": -2, "lby": -2, "lfx": -1, "lbx": -2, "arm": 120,
             "weapon": 150},
            {"lfy": -3, "lby": -3, "lfx": -1, "lbx": -2, "arm": 130,
             "weapon": 160},
            {"lfy": -3, "lby": -3, "lfx": -1, "lbx": -2, "arm": 10,
             "weapon": 15, "lean": 1},
            {"lfy": -3, "lby": -3, "lfx": -1, "lbx": -2, "arm": -5,
             "weapon": 10, "lean": 1},
            {"lfy": -2, "lby": -2, "arm": 20, "weapon": 40},
            {"lfy": -1, "lby": -1, "arm": 50, "weapon": 50},
            {"body": 2, "lfx": 1, "lbx": -1},
            {"body": 1},
            {},
        ]), 4, 9.0)

    def _flurry(self) -> AttackPlan:
        keys: list[dict[str, float]] = [{"body": 1, "lfx": 1, "lbx": -1}]
        for i in range(10):
            front = i % 2 == 0
            keys.append({
                "arm": 0 if front else 80, "back": 70 if front else -5,
                "lean": 1 + (i % 2), "lfx": 2, "lbx": -1,
                "body": i % 2,
            })
        keys.append({})
        return AttackPlan(self._keys(keys), 1, 18.0)

    def _draw_bow(self) -> AttackPlan:
        return AttackPlan(self._keys([
            {"arm": 0, "weapon": 0},
            {"arm": -5, "weapon": -5, "glow": 0.2, "back": 10},
            {"arm": -5, "weapon": -5, "glow": 0.5, "back": 0},
            {"arm": -5, "weapon": -5, "glow": 0.8, "back": -10},
            {"arm": -5, "weapon": -5, "glow": 1, "back": -10},
            {"arm": -5, "weapon": -5, "glow": 1, "back": -10},
            {"arm": -10, "weapon": -10, "glow": 0, "lean": -1,
             "back": 140},
            {"arm": -5, "weapon": -5, "back": 120},
            {"arm": 0, "weapon": 0},
        ]), 6, 12.0)

    def _barrage(self) -> AttackPlan:
        keys: list[dict[str, float]] = [{"glow": 0.5}]
        for i in range(10):
            keys.append({"arm": 0 if i % 2 else -15,
                         "weapon": -15 if i % 2 else -40,
                         "glow": 1, "lean": 1})
        keys.append({"glow": 0.5})
        return AttackPlan(self._keys(keys), 1, 14.0)

    def _dive(self) -> AttackPlan:
        r = self.__rest
        keys: list[dict[str, float]] = [
            {"weapon": r},
            {"body": 2, "weapon": r, "wings": 0.4, "lfx": 1, "lbx": -1},
        ]
        for i in range(4):
            keys.append({"wings": 1.0 if i % 2 == 0 else 0.55,
                         "lfy": -2, "lby": -1, "arm": -40,
                         "weapon": -120, "glow": 0.6})
        keys += [
            {"wings": 0.8, "arm": 30, "weapon": 45, "lean": 2,
             "lfy": -2, "lby": -2, "glow": 1},
            {"wings": 0.7, "arm": 40, "weapon": 60, "lean": 2,
             "lfy": -2, "lby": -2, "glow": 1},
            {"wings": 0.6, "arm": 50, "weapon": 70, "lean": 2,
             "lfy": -1, "lby": -1, "glow": 1},
            {"wings": 0.9, "arm": 55, "weapon": 85, "body": 2, "lean": 1,
             "glow": 1, "lfx": 2, "lbx": -1},
            {"wings": 0.6, "arm": 55, "weapon": 85, "body": 1,
             "glow": 0.6, "lfx": 1},
            {"wings": 0.3, "arm": 60, "weapon": -30},
            {"wings": 0.1, "weapon": r},
            {"weapon": r},
        ]
        return AttackPlan(self._keys(keys), 9, 12.0)
