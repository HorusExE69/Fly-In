from collections import deque
from heapq import heappop, heappush
from models import Connection, Zone
from parsing import MapData


class Graph:
    def __init__(self, data: MapData) -> None:
        if data.start is None or data.end is None:
            raise ValueError("map has no start or end")
        self.__zones: dict[str, Zone] = data.zones.copy()
        self.__start: Zone = data.start
        self.__end: Zone = data.end
        self.__nb_drones: int = data.nb_drones
        self.__connection: list[Connection] = data.connections
        self.__adjacency: dict[str, list[Connection]] = {}

        for name in self.__zones:
            self.__adjacency[name] = []

        for conn in data.connections:
            self.__adjacency[conn.zone_a.name].append(conn)
            self.__adjacency[conn.zone_b.name].append(conn)

    def neighbors(self, zone: Zone) -> list[tuple[Zone, Connection]]:
        res: list[tuple[Zone, Connection]] = []
        for conn in self.__adjacency[zone.name]:
            neighbor = conn.other(zone)
            if not neighbor.can_enter():
                continue
            res.append((neighbor, conn))
        return res

    def is_reachable(self) -> bool:
        queue = deque([self.__start])
        visited = {self.__start.name}

        while queue:
            zone = queue.popleft()
            if zone.name == self.__end.name:
                return True
            for (voisin, _) in self.neighbors(zone):
                if voisin.name not in visited:
                    visited.add(voisin.name)
                    queue.append(voisin)
        return False

    def shortest_path(self) -> list[Zone] | None:
        dist: dict[str, int] = {self.__start.name: 0}
        prev: dict[str, str] = {}
        heap: list[tuple[int, str]] = [(0, self.__start.name)]

        while heap:
            cost, name = heappop(heap)
            if cost > dist[name]:
                continue
            zone = self.zones[name]
            if name == self.__end.name:
                break
            for (neighbor, _) in self.neighbors(zone):
                new = cost + neighbor.entry_cost()
                if neighbor.name not in dist or new < dist[neighbor.name]:
                    dist[neighbor.name] = new
                    prev[neighbor.name] = name
                    heappush(heap, (new, neighbor.name))

        if self.__end.name not in dist:
            return None

        path: list[Zone] = []
        name = self.__end.name
        while name != self.__start.name:
            path.append(self.zones[name])
            name = prev[name]
        path.append(self.__start)
        path.reverse()
        return path

    # Getters

    @property
    def zones(self) -> dict[str, Zone]:
        return self.__zones

    @property
    def start(self) -> Zone:
        return self.__start

    @property
    def end(self) -> Zone:
        return self.__end

    @property
    def nb_drones(self) -> int:
        return self.__nb_drones

    @property
    def adjacency(self) -> dict[str, list[Connection]]:
        return self.__adjacency
    
    @property
    def connections(self) -> list[Connection]:
        return self.__connection
