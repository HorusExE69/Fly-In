from enum import Enum


class ZoneType(Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class Zone:
    def __init__(self,
                 name: str,
                 x: int,
                 y: int,
                 z_type: ZoneType = ZoneType.NORMAL,
                 color: str | None = None,
                 max_capacity: int = 1
                 ) -> None:
        self.__name: str = name
        self.__x: int = x
        self.__y: int = y
        self.__type: ZoneType = z_type
        self.__color: str | None = color
        self.__max_capacity: int = max_capacity

    def can_enter(self) -> bool:
        return self.__type != ZoneType.BLOCKED

    def entry_cost(self) -> int:
        if self.__type == ZoneType.RESTRICTED:
            return 2
        else:
            return 1

    def is_priority(self) -> bool:
        return self.__type == ZoneType.PRIORITY

    @staticmethod
    def str_to_zonetype(zt: str) -> ZoneType:
        match zt.upper():
            case "NORMAL":
                return ZoneType.NORMAL
            case "BLOCKED":
                return ZoneType.BLOCKED
            case "RESTRICTED":
                return ZoneType.RESTRICTED
            case "PRIORITY":
                return ZoneType.PRIORITY
            case _:
                raise ValueError("Bad zone type")

    # Getters

    @property
    def name(self) -> str:
        return self.__name

    @property
    def zone_type(self) -> ZoneType:
        return self.__type
        
    @property
    def color(self) -> str | None:
        return self.__color

    @property
    def x(self) -> int:
        return self.__x

    @property
    def y(self) -> int:
        return self.__y

    @property
    def max_capacity(self) -> int:
        return self.__max_capacity

    # Setters

    @max_capacity.setter
    def max_capacity(self, value: int) -> None:
        if value <= 0:
            raise ValueError(
                "The max capacity can't be null or equal to zero"
            )
        self.__max_capacity = value
