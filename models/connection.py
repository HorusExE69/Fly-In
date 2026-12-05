from models.zone import Zone

class Connection:
    def __init__(self,
                 zone_a: Zone,
                 zone_b: Zone,
                 cost: int = 1
        ) -> None:
        self.__zone_a: Zone = zone_a
        self.__zone_b: Zone = zone_b
        self.__cost: int = cost

    def key(self) -> tuple[str, str]:
        return tuple(sorted([self.__zone_a.name, self.__zone_b.name]))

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
        return zone.name == self.__zone_a.name or zone.name == self.__zone_b.name

    # Getters

    @property
    def zone_a(self) -> Zone:
        return self.__zone_a

    @property
    def zone_b(self) -> Zone:
        return self.__zone_b

    @property
    def cost(self) -> int:
        return self.__cost