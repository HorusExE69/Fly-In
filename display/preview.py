"""Sprite gallery: every asset, animated.

Run from the project root:  python3 -m display.preview

Controls:
    tab                 switch page (characters / scenery)
    click a character   attack
    space               everyone attacks
    up / down           walking speed (walk <-> run)
    i                   toggle idle / wander
    esc                 quit
"""

import math
import random

import pygame

from display.actor import CharacterSprite
from display.assets import AssetLibrary
from display.buildings import BuildingKind, BuildingSprite, Role
from display.characters.roster import ROSTER
from display.effects.attacks import Effect
from display.scenery import AnimatedSprite, tile_surface

CHAR_SCALE = 3
BUILDING_SCALE = 2
DECO_SCALE = 3


class Wanderer:
    """A character strolling around inside its gallery cell."""

    def __init__(self, sprite: CharacterSprite, cell: pygame.Rect,
                 rng: random.Random) -> None:
        """Start idle in the middle of the cell."""
        self.__sprite: CharacterSprite = sprite
        self.__cell: pygame.Rect = cell
        self.__rng: random.Random = rng
        self.__wait: float = rng.uniform(0.0, 1.0)

    @property
    def sprite(self) -> CharacterSprite:
        """The character."""
        return self.__sprite

    @property
    def cell(self) -> pygame.Rect:
        """Area the character walks in."""
        return self.__cell

    def update(self, dt: float, speed: float, wander: bool) -> None:
        """Pick a new target when the previous one is reached."""
        s = self.__sprite
        if not wander or s.moving:
            return
        self.__wait -= dt
        if self.__wait > 0:
            return
        c = self.__cell
        target = (self.__rng.uniform(c.left + 40, c.right - 40),
                  self.__rng.uniform(c.bottom - 60, c.bottom - 30))
        s.move_to(target, math.dist(s.pos, target) / (speed * CHAR_SCALE))
        self.__wait = self.__rng.uniform(0.3, 1.2)


class Drifter:
    """Ambient sprite moving on its own (butterfly, bird, leaf, cloud)."""

    def __init__(self, sprite: AnimatedSprite, start: tuple[float, float],
                 velocity: tuple[float, float], wobble: float,
                 bounds: pygame.Rect, phase: float) -> None:
        """Move from start at velocity, wobbling up and down."""
        self.__sprite: AnimatedSprite = sprite
        self.__x: float = start[0]
        self.__y: float = start[1]
        self.__vx: float = velocity[0]
        self.__vy: float = velocity[1]
        self.__wobble: float = wobble
        self.__bounds: pygame.Rect = bounds
        self.__time: float = phase

    def update(self, dt: float) -> None:
        """Move, wrapping around the bounds."""
        self.__time += dt
        self.__x += self.__vx * dt
        self.__y += self.__vy * dt
        b = self.__bounds
        if self.__x > b.right + 80:
            self.__x = b.left - 80
        if self.__x < b.left - 80:
            self.__x = b.right + 80
        if self.__y > b.bottom + 40:
            self.__y = b.top - 40
        wob = math.sin(self.__time * 3) * self.__wobble
        self.__sprite.pos = (self.__x, self.__y + wob)
        self.__sprite.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the sprite."""
        self.__sprite.draw(surface)


class Preview:
    """Window showing the whole sprite set on two pages."""

    WIDTH = 1280
    HEIGHT = 900

    def __init__(self) -> None:
        """Open the window and build every sprite."""
        pygame.init()
        self.__screen: pygame.Surface = pygame.display.set_mode(
            (self.WIDTH, self.HEIGHT))
        pygame.display.set_caption("Fly-In sprites")
        self.__lib: AssetLibrary = AssetLibrary.default()
        self.__font: pygame.font.Font = pygame.font.Font(None, 22)
        self.__clock: pygame.time.Clock = pygame.time.Clock()
        self.__rng: random.Random = random.Random(42)
        self.__page: int = 0
        self.__speed: float = 30.0
        self.__wander: bool = True
        self.__effects: list[Effect] = []
        grass = self.__lib.frames("ground/grass", "variants", CHAR_SCALE)
        self.__ground: pygame.Surface = tile_surface(
            (self.WIDTH, self.HEIGHT), grass, random.Random(3),
            [8, 8, 8, 8, 1, 1])
        self.__walkers: list[Wanderer] = []
        self.__buildings: list[tuple[BuildingSprite, str]] = []
        self.__statics: list[tuple[AnimatedSprite, str]] = []
        self.__swaying: list[AnimatedSprite] = []
        self.__drifters: list[Drifter] = []
        self.__clouds: list[Drifter] = []
        self.__paths: list[tuple[pygame.Surface, pygame.Rect, str]] = []
        self._build_characters()
        self._build_buildings()
        self._build_scenery()

    def _build_characters(self) -> None:
        """One wandering character per gallery cell."""
        cols, cell_w, cell_h = 6, self.WIDTH // 6, 175
        for i, spec in enumerate(ROSTER):
            cell = pygame.Rect((i % cols) * cell_w,
                               10 + (i // cols) * cell_h, cell_w, cell_h)
            sprite = CharacterSprite(spec, CHAR_SCALE,
                                     (cell.centerx, cell.bottom - 45))
            self.__walkers.append(Wanderer(sprite, cell, self.__rng))

    def _build_buildings(self) -> None:
        """The four buildings plus the start and end variants."""
        cell_w = self.WIDTH // 5
        items = [
            (BuildingKind.SALOON, (90, 170, 90), Role.NONE, "Saloon"),
            (BuildingKind.BANK, (230, 200, 80), Role.NONE, "Banque"),
            (BuildingKind.WINDMILL, (150, 190, 90), Role.NONE, "Moulin"),
            (BuildingKind.TAVERN, (200, 140, 90), Role.NONE, "Taverne"),
            (BuildingKind.RUINS, (130, 130, 150), Role.NONE, "Ruines"),
            (BuildingKind.CASTLE, (230, 200, 80), Role.NONE,
             "Chateau (priority)"),
            (BuildingKind.FLOATING_ISLAND, (90, 140, 220), Role.NONE,
             "Ile (restricted)"),
            (BuildingKind.MYSTIC_FOREST, (120, 90, 160), Role.NONE,
             "Foret (blocked)"),
            (BuildingKind.SALOON, (80, 200, 230), Role.START, "start_hub"),
            (BuildingKind.TAVERN, (240, 120, 60), Role.END, "end_hub"),
        ]
        for i, (kind, color, role, label) in enumerate(items):
            pos = (cell_w * (i % 5) + cell_w / 2 - 50,
                   self.HEIGHT - 218 + 168 * (i // 5))
            self.__buildings.append(
                (BuildingSprite(kind, color, pos, BUILDING_SCALE, role),
                 label))

    def _build_scenery(self) -> None:
        """Path swatches, decorations and ambient life (page 2)."""
        lib, rng = self.__lib, self.__rng
        swatches = (("ground/dirt", "chemin terre"),
                    ("ground/cobble", "chemin pave"))
        for i, (name, label) in enumerate(swatches):
            tiles = lib.frames(name, "idle", CHAR_SCALE)
            rect = pygame.Rect(60 + i * 340, 60, 300, 140)
            self.__paths.append((tile_surface(rect.size, tiles), rect,
                                 label))
        decos = lib.sheet("scenery/deco").anims
        for i, name in enumerate(sorted(decos, key=lambda n: decos[n].row)):
            pos = (80 + i * 110, 330)
            self.__statics.append(
                (AnimatedSprite("scenery/deco", name, pos, DECO_SCALE),
                 name))
        sway = [("ambient/tuft", "sway")] + [
            ("ambient/flower", n) for n in ("pink", "yellow", "white")]
        for i in range(24):
            name, anim = sway[i % len(sway)]
            pos = (760 + (i % 8) * 60, 90 + (i // 8) * 55)
            self.__swaying.append(AnimatedSprite(name, anim, pos, DECO_SCALE,
                                                 offset=rng.random()))
        area = pygame.Rect(0, 380, self.WIDTH, 480)
        kinds = [("ambient/butterfly", c, 40.0, 14.0)
                 for c in ("white", "orange", "blue")]
        kinds += [("ambient/bird", "fly", 120.0, 4.0),
                  ("ambient/firefly", "glow", 15.0, 10.0)]
        for i in range(14):
            name, anim, speed, wobble = kinds[i % len(kinds)]
            start = (rng.uniform(0, self.WIDTH), rng.uniform(420, 820))
            vx = speed * rng.choice((-1, 1)) * rng.uniform(0.7, 1.2)
            sprite = AnimatedSprite(name, anim, start, 3,
                                    offset=rng.random())
            self.__drifters.append(Drifter(sprite, start, (vx, 0), wobble,
                                           area, rng.random() * 6))
        for i in range(10):
            anim = ("autumn", "green", "petal")[i % 3]
            start = (rng.uniform(0, self.WIDTH), rng.uniform(380, 860))
            sprite = AnimatedSprite("ambient/leaf", anim, start, 3,
                                    offset=rng.random())
            self.__drifters.append(Drifter(
                sprite, start, (rng.uniform(15, 35), rng.uniform(25, 45)),
                10.0, area, rng.random() * 6))
        for i in range(3):
            start = (rng.uniform(0, self.WIDTH), 450.0 + i * 150)
            sprite = AnimatedSprite("ambient/cloud", "idle", start, 5)
            self.__clouds.append(Drifter(sprite, start, (18, 0), 0.0, area,
                                         0.0))

    def run(self) -> None:
        """Main loop until the window is closed."""
        running = True
        while running:
            dt = min(0.05, self.__clock.tick(60) / 1000)
            for event in pygame.event.get():
                running = self._handle(event) and running
            self._update(dt)
            self._draw()
            pygame.display.flip()
        pygame.quit()

    def _handle(self, event: pygame.event.Event) -> bool:
        """React to one event. Returns False to quit."""
        if event.type == pygame.QUIT:
            return False
        if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.__page == 0):
            for w in reversed(self._sorted()):
                if w.sprite.contains(event.pos):
                    w.sprite.attack()
                    break
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key == pygame.K_TAB:
                self.__page = 1 - self.__page
            elif event.key == pygame.K_SPACE:
                for w in self.__walkers:
                    w.sprite.attack()
            elif event.key == pygame.K_UP:
                self.__speed = min(150.0, self.__speed + 5)
            elif event.key == pygame.K_DOWN:
                self.__speed = max(5.0, self.__speed - 5)
            elif event.key == pygame.K_i:
                self.__wander = not self.__wander
        return True

    def _sorted(self) -> list[Wanderer]:
        """Walkers from back to front."""
        return sorted(self.__walkers, key=lambda w: w.sprite.pos[1])

    def _update(self, dt: float) -> None:
        """Move everyone and update the effects."""
        for w in self.__walkers:
            w.update(dt, self.__speed, self.__wander)
            self.__effects += w.sprite.update(dt)
        for b, _ in self.__buildings:
            b.update(dt)
        for e in self.__effects:
            e.update(dt)
        self.__effects = [e for e in self.__effects if e.alive]
        for s in self.__swaying:
            s.update(dt)
        for d in self.__drifters + self.__clouds:
            d.update(dt)

    def _label(self, text: str, center: tuple[float, float]) -> None:
        """Text with a dark shadow."""
        img = self.__font.render(text, True, (250, 245, 230))
        shadow = self.__font.render(text, True, (20, 20, 30))
        rect = img.get_rect(center=(int(center[0]), int(center[1])))
        self.__screen.blit(shadow, rect.move(2, 2))
        self.__screen.blit(img, rect)

    def _draw(self) -> None:
        """Draw the current page."""
        self.__screen.blit(self.__ground, (0, 0))
        if self.__page == 0:
            self._draw_characters()
        else:
            self._draw_scenery()

    def _draw_characters(self) -> None:
        """Page 1: characters and buildings."""
        screen = self.__screen
        for b, label in self.__buildings:
            b.draw(screen)
            self._label(label, (b.pos[0] + 110, b.pos[1] - 10))
        walkers = self._sorted()
        for w in walkers:
            w.sprite.draw_shadow(screen)
        for w in walkers:
            w.sprite.draw(screen)
        for e in self.__effects:
            e.draw(screen)
        for w in self.__walkers:
            self._label(w.sprite.spec.name,
                        (w.cell.centerx, w.cell.bottom - 12))
        mode = "promenade" if self.__wander else "immobile"
        hud = (f"vitesse {self.__speed:.0f} px/s "
               f"(course a partir de {CharacterSprite.RUN_SPEED:.0f})   "
               f"mode: {mode}   |   clic: attaque   espace: tous   "
               f"haut/bas: vitesse   i: immobile   tab: decor")
        self._label(hud, (self.WIDTH / 2, self.HEIGHT - 14))

    def _draw_scenery(self) -> None:
        """Page 2: paths, decorations and ambient life."""
        screen = self.__screen
        for surf, rect, label in self.__paths:
            screen.blit(surf, rect)
            pygame.draw.rect(screen, (26, 20, 38), rect, 3)
            self._label(label, (rect.centerx, rect.bottom + 16))
        for sprite, label in self.__statics:
            sprite.draw(screen)
            self._label(label, (sprite.pos[0], sprite.pos[1] + 18))
        for s in self.__swaying:
            s.draw(screen)
        self._label("herbe et fleurs qui bougent", (995, 255))
        for d in self.__drifters:
            d.draw(screen)
        for c in self.__clouds:
            c.draw(screen)
        self._label("papillons, oiseaux, lucioles, feuilles, ombres de "
                    "nuages   |   tab: persos",
                    (self.WIDTH / 2, self.HEIGHT - 14))


def main() -> None:
    """Open the gallery."""
    Preview().run()


if __name__ == "__main__":
    main()
