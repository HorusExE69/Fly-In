from models import Zone


class Layout:
    def __init__(
        self, zones: list[Zone],
        size: tuple[int, int],
        margin: int
    ) -> None:
        self.__min_x: int = min(z.x for z in zones)
        self.__max_x: int = max(z.x for z in zones)
        self.__min_y: int = min(z.y for z in zones)
        self.__max_y: int = max(z.y for z in zones)
        self.__span_x: int = max(1, self.__max_x - self.__min_x)
        self.__span_y: int = max(1, self.__max_y - self.__min_y)
        self.__cell: float = min((size[0] - 2*margin) / self.__span_x,
                                 (size[1] - 2*margin) / self.__span_y)
        self.__offset_x: float = (size[0] - self.__span_x * self.__cell) / 2
        self.__offset_y: float = (size[1] - self.__span_y * self.__cell) / 2
        self.__scale: int = max(1, min(3, int(self.__cell / 40)))

    def to_screen(self, zone: Zone) -> tuple[float, float]:
        x = self.__offset_x + (zone.x - self.__min_x) * self.__cell
        y = self.__offset_y + (zone.y - self.__min_y) * self.__cell
        return (x, y)

    # Getters

    @property
    def cell(self) -> float:
        return self.__cell

    @property
    def scale(self) -> int:
        return self.__scale
