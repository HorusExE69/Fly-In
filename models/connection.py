from models.zone import Zone


class Connection:
    def __init__(self,
                 zone_a: Zone,
                 zone_b: Zone,
                 max_lc: int = 1
                 ) -> None:
        self.__zone_a: Zone = zone_a
        self.__zone_b: Zone = zone_b
        self.__max_link_capacity: int = max_lc

    def key(self) -> tuple[str, str]:
        a, b = self.__zone_a.name, self.__zone_b.name
        return (a, b) if a < b else (b, a)

    def other(self, zone: Zone) -> Zone:
        if zone.name == self.__zone_a.name:
            return self.__zone_b
        elif zone.name == self.__zone_b.name:
            return self.__zone_a
        else:
            raise ValueError("Zone not part of this connection.")

    def name(self) -> str:
        return f"{self.__zone_a.name}-{self.__zone_b.name}"

    def connects(self, zone: Zone) -> bool:
        return (zone.name == self.__zone_a.name or
                zone.name == self.__zone_b.name)

    # Getters

    @property
    def zone_a(self) -> Zone:
        return self.__zone_a

    @property
    def zone_b(self) -> Zone:
        return self.__zone_b

    @property
    def max_link_capacity(self) -> int:
        return self.__max_link_capacity
