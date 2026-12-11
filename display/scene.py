from pygame import Surface
from random import Random
from math import pi, cos, sin

from graph import Graph
from display.layout import Layout
from display.background import Background
from display.buildings import BuildingSprite, kind_for_zone, Role
from display.colors import parse_color
from display.actor import CharacterSprite
from display.characters import random_spec
from display.effects import Effect
from models import Drone, Zone, Connection


class Scene:
    def __init__(
        self,
        graph: Graph,
        size: tuple[int, int],
        drones: list[Drone]
    ) -> None:
        zones = list(graph.zones.values())
        self.__layout = Layout(zones, size)
        self.__background = Background(self.__layout, zones, size,
                                        graph.connections)
        
        self.__buildings: list[BuildingSprite] = []
        for z in zones:
            kind = kind_for_zone(z.zone_type, z.name)
            color = parse_color(z.color, (90, 170, 90))
            if z is graph.start:
                role = Role.START
            elif z is graph.end:
                role = Role.END
            else:
                role = Role.NONE
            
            pos = self.__layout.to_screen(z)
            self.__buildings.append(BuildingSprite(kind, color, pos, self.__layout.scale, role))
            
        rng = Random()
        self.__drones = drones
        self.__sprites: list[CharacterSprite] = []
        start = self.__layout.to_screen(graph.start)
        for _ in drones:
            self.__sprites.append(
                CharacterSprite(random_spec(rng), self.__layout.scale, start)
            )
            
        self.__turn: int = 0
        self.__clock: float = 0.0
        self.__turn_time: float = 1.0
        
        self.__effects: list[Effect] = []
        
        for sprite, target in zip(self.__sprites, self._targets()):
            sprite.place(target)
        
    
    def _pos(self, item: Zone | Connection) -> tuple[float, float]:
        if isinstance(item, Zone):
            return self.__layout.to_screen(item)
        ax, ay = self.__layout.to_screen(item.zone_a)
        bx, by = self.__layout.to_screen(item.zone_b)
        return ((ax + bx) / 2, (ay + by) / 2)
        
    def _item(self, drone: Drone) -> Zone | Connection:
        return drone.plan[min(self.__turn, len(drone.plan) - 1)]
    
    def _spread(self, center: tuple[float, float], k: int,
                n: int) -> tuple[float, float]:
        if n == 1:
            return center
        r = self.__layout.cell * 0.3
        a = 2 * pi * k / n
        return (center[0] + cos(a) * r,
                center[1] + sin(a) * r * 0.4)
                
    def _targets(self) -> list[tuple[float, float]]:
        groups: dict[str, list[int]] = {}
        for i, drone in enumerate(self.__drones):
            item = self._item(drone)
            key = item.name if isinstance(item, Zone) else item.name()
            groups.setdefault(key, []).append(i)
        targets: list[tuple[float, float]] = [(0.0, 0.0)] * len(self.__drones)
        for members in groups.values():
            for k, i in enumerate(members):
                center = self._pos(self._item(self.__drones[i]))
                targets[i] = self._spread(center, k, len(members))
        return targets
        
    def update(self, dt: float) -> None:
        for b in self.__buildings:
            b.update(dt)
        self.__clock += dt
        if self.__clock >= self.__turn_time:
            self.__clock -= self.__turn_time
            self.__turn += 1
            for sprite, target in zip(self.__sprites, self._targets()):
                sprite.move_to(target, self.__turn_time)
        for s in self.__sprites:
            self.__effects += s.update(dt)
        for e in self.__effects:
            e.update(dt)
        self.__effects = [e for e in self.__effects if e.alive]
        
                        
    def draw(self, screen: Surface) -> None:
        self.__background.draw(screen)
        for s in self.__sprites:
            s.draw_shadow(screen)
        things: list[BuildingSprite | CharacterSprite] = [
            *self.__buildings, *self.__sprites]
        for t in sorted(things, key=lambda t: t.pos[1]):
            t.draw(screen)
        for e in self.__effects:
            e.draw(screen)
    
    def click(self, point: tuple[int, int]) -> None:
        for s in sorted(self.__sprites, key=lambda s: s.pos[1], reverse=True):
            if s.contains(point):
                s.attack()
                return
                
    # Getters
    
    @property
    def turn(self) -> int:
        return self.__turn

    @property
    def last_turn(self) -> int:
        return max(d.arrival_turn() for d in self.__drones)

    def delivered(self) -> int:
        return sum(1 for d in self.__drones if d.arrival_turn() <= self.__turn)

    @property
    def turn_time(self) -> float:
        return self.__turn_time

    # Setter turn_time
    
    @turn_time.setter
    def turn_time(self, value: float) -> None:
        self.__turn_time = max(0.2, min(3.0, value))