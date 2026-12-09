"""A character walking on the map: movement, animation and attacks."""

import math

import pygame

from display.characters.frames import AnimState, CharacterFrames
from display.characters.motion import attack_motion
from display.characters.spec import AttackStyle, CharacterSpec
from display.effects.attacks import Effect, make_effect

Vec = tuple[float, float]


class CharacterSprite:
    """One animated character standing or moving on the screen.

    The sprite walks below RUN_SPEED (art pixels per second) and runs
    above it, so the animation follows the speed chosen by the user.
    Clicking it (see `contains`) can trigger `attack`.
    """

    RUN_SPEED = 45.0
    TRAIL_STYLES = (AttackStyle.DODGE, AttackStyle.DIVE)

    def __init__(self, spec: CharacterSpec, scale: int, pos: Vec) -> None:
        """Create the sprite idle at pos (feet position on screen)."""
        self.__spec: CharacterSpec = spec
        self.__scale: int = scale
        self.__frames: CharacterFrames = CharacterFrames.get(spec, scale)
        self.__pos: Vec = pos
        self.__facing: int = 1
        self.__time: float = 0.0
        self.__from: Vec = pos
        self.__to: Vec = pos
        self.__move_time: float = 0.0
        self.__move_dur: float = 0.0
        self.__attack_time: float | None = None
        self.__attack_fired: bool = False
        self.__trail: list[tuple[Vec, pygame.Surface, float]] = []
        self.__trail_clock: float = 0.0
        self.__state: AnimState = AnimState.IDLE

    @property
    def spec(self) -> CharacterSpec:
        """The character drawn."""
        return self.__spec

    @property
    def pos(self) -> Vec:
        """Feet position on the screen (without attack jumps)."""
        return self.__pos

    @property
    def facing(self) -> int:
        """1 when facing right, -1 when facing left."""
        return self.__facing

    @property
    def state(self) -> AnimState:
        """Animation currently playing."""
        return self.__state

    @property
    def moving(self) -> bool:
        """True while travelling to a target."""
        return self.__move_time < self.__move_dur

    @property
    def attacking(self) -> bool:
        """True while the attack animation plays."""
        return self.__attack_time is not None

    def speed(self) -> float:
        """Current travel speed in art pixels per second."""
        if not self.moving or self.__move_dur <= 0:
            return 0.0
        dx = self.__to[0] - self.__from[0]
        dy = self.__to[1] - self.__from[1]
        return math.hypot(dx, dy) / self.__move_dur / self.__scale

    def anchor(self) -> Vec:
        """Feet position including attack jumps (used by effects)."""
        dx, dy = self._attack_offset()
        return (self.__pos[0] + dx * self.__facing * self.__scale,
                self.__pos[1] + dy * self.__scale)

    def place(self, pos: Vec) -> None:
        """Teleport to pos and stop moving."""
        self.__pos = pos
        self.__from = pos
        self.__to = pos
        self.__move_dur = 0.0
        self.__move_time = 0.0

    def move_to(self, target: Vec, duration: float) -> None:
        """Travel in a straight line to target in `duration` seconds."""
        self.__from = self.__pos
        self.__to = target
        self.__move_time = 0.0
        self.__move_dur = max(0.0, duration)
        dx = target[0] - self.__pos[0]
        if abs(dx) > 0.5:
            self.__facing = 1 if dx > 0 else -1
        if self.__move_dur == 0.0:
            self.place(target)

    def face(self, direction: int) -> None:
        """Turn left (-1) or right (1)."""
        self.__facing = 1 if direction >= 0 else -1

    def attack(self) -> None:
        """Start the attack animation (ignored if already attacking)."""
        if self.__attack_time is None:
            self.__attack_time = 0.0
            self.__attack_fired = False
            self.__trail.clear()

    def contains(self, point: Vec) -> bool:
        """True if a screen point is on the character's body."""
        s = self.__scale
        x, y = self.anchor()
        body = pygame.Rect(int(x - 9 * s), int(y - 27 * s), 18 * s, 28 * s)
        return body.collidepoint(point)

    def update(self, dt: float) -> list[Effect]:
        """Advance movement and animation.

        Args:
            dt: Elapsed time in seconds.

        Returns:
            Effects started during this frame (attack hits).
        """
        effects: list[Effect] = []
        self.__time += dt
        if self.moving:
            self.__move_time = min(self.__move_dur, self.__move_time + dt)
            t = self.__move_time / self.__move_dur
            self.__pos = (
                self.__from[0] + (self.__to[0] - self.__from[0]) * t,
                self.__from[1] + (self.__to[1] - self.__from[1]) * t,
            )
        if self.__attack_time is not None:
            effects += self._update_attack(dt)
        self._update_trail(dt)
        self._update_state()
        return effects

    def _update_attack(self, dt: float) -> list[Effect]:
        """Advance the attack clock and fire its effect on time."""
        assert self.__attack_time is not None
        anim = self.__frames.animation(AnimState.ATTACK)
        self.__attack_time += dt
        out: list[Effect] = []
        event = anim.event
        if (event is not None and not self.__attack_fired
                and anim.index(self.__attack_time) >= event):
            self.__attack_fired = True
            out.append(make_effect(self.__spec.effect, self,
                                   self.__scale, self.__spec.magic))
        if self.__attack_time >= anim.duration():
            self.__attack_time = None
        return out

    def _update_trail(self, dt: float) -> None:
        """Keep fading after-images during dodge and dive attacks."""
        self.__trail = [(p, img, life - dt) for p, img, life in self.__trail
                        if life - dt > 0]
        if self.__attack_time is None \
                or self.__spec.attack not in self.TRAIL_STYLES:
            return
        self.__trail_clock += dt
        if self.__trail_clock >= 0.045:
            self.__trail_clock = 0.0
            ghost = self._current_frame().copy()
            ghost.fill((*self.__spec.magic, 255),
                       special_flags=pygame.BLEND_RGBA_MULT)
            self.__trail.append((self.anchor(), ghost, 0.25))

    def _update_state(self) -> None:
        """Pick the animation from what the sprite is doing."""
        if self.__attack_time is not None:
            new = AnimState.ATTACK
        elif self.moving:
            fast = self.speed() >= self.RUN_SPEED
            new = AnimState.RUN if fast else AnimState.WALK
        else:
            new = AnimState.IDLE
        if new != self.__state:
            self.__state = new
            if new != AnimState.ATTACK:
                self.__time = 0.0

    def _attack_offset(self) -> Vec:
        """Jump offset of dodge/dive attacks, in art pixels."""
        if self.__attack_time is None:
            return (0.0, 0.0)
        anim = self.__frames.animation(AnimState.ATTACK)
        return attack_motion(self.__spec.attack,
                             self.__attack_time / anim.duration())

    def _play_speed(self) -> float:
        """Walk/run cycles speed up with the travel speed."""
        if self.__state == AnimState.WALK:
            return max(0.7, min(1.6, self.speed() / 25.0))
        if self.__state == AnimState.RUN:
            return max(0.8, min(1.8, self.speed() / 70.0))
        return 1.0

    def _current_frame(self) -> pygame.Surface:
        """Surface of the frame to show now."""
        anim = self.__frames.animation(self.__state)
        if self.__state == AnimState.ATTACK and self.__attack_time is not None:
            index = anim.index(self.__attack_time)
        else:
            index = anim.index(self.__time, self._play_speed())
        return anim.frame(index, self.__facing)

    def draw_shadow(self, surface: pygame.Surface) -> None:
        """Ground shadow; it shrinks when the character jumps."""
        s = self.__scale
        _, dy = self._attack_offset()
        if self.__spec.floating:
            dy -= 3
        k = max(0.45, 1 + dy / 40)
        w, h = int(15 * s * k), max(s, int(4 * s * k))
        shadow = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 80), shadow.get_rect())
        ax, _ = self.anchor()
        surface.blit(shadow, (int(ax - w / 2), int(self.__pos[1] - h / 2)))

    def draw(self, surface: pygame.Surface) -> None:
        """Draw after-images, then the character itself."""
        ax, ay = self.__frames.anchor
        for (x, y), ghost, life in self.__trail:
            ghost.set_alpha(int(110 * life / 0.25))
            surface.blit(ghost, (int(x - ax), int(y - ay)))
        x, y = self.anchor()
        surface.blit(self._current_frame(), (int(x - ax), int(y - ay)))
