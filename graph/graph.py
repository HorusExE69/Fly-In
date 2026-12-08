from models import Connection, Zone
from parsing import MapData

class Graph:
    def __init__(self, data: MapData) -> None:
        if data.start is None or data.end is None:
            raise ValueError("map has no start or end")
        self.__zones: dict[str,Zone] = data.zones.copy()
        self.__start: Zone = data.start
        self.__end: Zone = data.end
        self.__nb_drones: int = data.nb_drones
        self.__adjacency: dict[str, list[Connection]] = {}
        
        for name in self.__zones:
            self.__adjacency[name] = []
        
        for conn in data.connections:
            self.__adjacency[conn.zone_a.name].append(conn)
            self.__adjacency[conn.zone_b.name].append(conn)
            
    # Getters
    
    @property
    def zones(self) -> dict[str,Zone]:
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