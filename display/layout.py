from models import Zone


class Layout:
    
    MAX_SCALE = 2
    
    def __init__(
        self, zones: list[Zone],
        size: tuple[int, int],
    ) -> None:
        self.__min_x: int = min(z.x for z in zones)
        self.__max_x: int = max(z.x for z in zones)
        self.__min_y: int = min(z.y for z in zones)
        self.__max_y: int = max(z.y for z in zones)
        self.__span_x: int = max(1, self.__max_x - self.__min_x)
        self.__span_y: int = max(1, self.__max_y - self.__min_y)

        self.__scale: int = 1

        for s in range(self.MAX_SCALE, 0, -1) :
            if self._cell_x(s, size) >= 75 * s:
                self.__scale = s
                break

        side, top, bottom = self._margins(self.__scale)
        self.__cell_x: float = min(self._cell_x(self.__scale, size),
                                   120 * self.__scale)
        self.__cell_y: float = min(self._cell_y(self.__scale, size),
                                   2 * self.__cell_x)
        self.__offset_x: float = side + (size[0] - 2 * side
                                         - self.__span_x * self.__cell_x) / 2
        self.__offset_y: float = top + (size[1] - top - bottom
                                        - self.__span_y * self.__cell_y) / 2

    @staticmethod
    def _margins(scale: int) -> tuple[int, int, int]:
        return 40 * scale + 10, 70 * scale + 10, 15 * scale + 10
    
    def _cell_x(self, scale: int, size: tuple[int, int]) -> float:
        side, _, _ = self._margins(scale)
        return (size[0] - 2 * side) / self.__span_x

    def _cell_y(self, scale: int, size: tuple[int, int]) -> float:
        _, top, bottom = self._margins(scale)
        return (size[1] - top - bottom) / self.__span_y

    def to_screen(self, zone: Zone) -> tuple[float, float]:
        x = self.__offset_x + (zone.x - self.__min_x) * self.__cell_x
        y = self.__offset_y + (zone.y - self.__min_y) * self.__cell_y
        return (x, y)

    # Getters

    @property
    def cell(self) -> float:
        return min(self.__cell_x, self.__cell_y)

    @property
    def scale(self) -> int:
        return self.__scale
