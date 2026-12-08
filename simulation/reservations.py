from models import Connection, Zone

class ReservationTable:
    def __init__(self, start: str, end: str) -> None:
        self.__zones: dict[tuple[str, int], int] = {}
        self.__links: dict[tuple[tuple[str, str], int], int] = {}
        self.__start: str = start
        self.__end: str = end
    
    def zone_free(self, zone: Zone, turn: int) -> bool:
        if zone.name in (self.__start, self.__end):
            return True
        return self.__zones.get((zone.name, turn), 0) < zone.max_capacity
        
    def link_free(self, conn: Connection, turn: int) -> bool:
        return self.__links.get((conn.key(), turn), 0) < conn.max_link_capacity
        
    def reserve_zone(self, zone: Zone, turn: int) -> None:
        key = (zone.name, turn)
        self.__zones[key] = self.__zones.get(key, 0) + 1
        
    def reserve_link(self, conn: Connection, turn: int) -> None:
        key = (conn.key(), turn)
        self.__links[key] = self.__links.get(key, 0) + 1 