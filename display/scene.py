from pygame import Surface
from random import Random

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
        
    
    def _pos(self, item: Zone | Connection) -> tuple[float, float]:
        if isinstance(item, Zone):
            return self.__layout.to_screen(item)
        ax, ay = self.__layout.to_screen(item.zone_a)
        bx, by = self.__layout.to_screen(item.zone_b)
        return ((ax + bx) / 2, (ay + by) / 2)
        
    def update(self, dt: float) -> None:
        for b in self.__buildings:
            b.update(dt)
        self.__clock += dt
        if self.__clock >= self.__turn_time:
            self.__clock -= self.__turn_time
            self.__turn += 1
            for drone, sprite in zip(self.__drones, self.__sprites):
                if self.__turn < len(drone.plan):
                    target = self._pos(drone.plan[self.__turn])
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