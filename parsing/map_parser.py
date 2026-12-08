from parsing.map_data import MapData
from parsing.errors import ParseError
from models.zone import Zone, ZoneType
from models.connection import Connection

class MapParser:
    
    def __init__(self):
        self.data: MapData = MapData()
        self.actual_line: tuple[int, str] | None = None
    
    def _parse_zone(self) -> Zone:
        """Build a Zone from 'name x y [tag=value ...]'.

        Returns:
            The parsed zone.

        Raises:
            ParseError: If the line is not a valid zone definition.
        """
        if self.actual_line is None:
            raise ParseError(None, "no line to parse")
        l_nb, text = self.actual_line
        content: list[str] = text.split()

        if len(content) < 3:
            raise ParseError(l_nb, "zone needs at least: <name> <x> <y>")
        if len(content) > 6:
            raise ParseError(l_nb, "too many values for a zone")

        name = content[0]
        if "-" in name:
            raise ParseError(l_nb, f"zone name '{name}' can't contain '-'")
        try:
            x = int(content[1])
        except ValueError:
            raise ParseError(l_nb, f"x must be an integer, got '{content[1]}'")
        try:
            y = int(content[2])
        except ValueError:
            raise ParseError(l_nb, f"y must be an integer, got '{content[2]}'")

        meta = self._parse_metadata(
            l_nb, content[3:], {"zone", "color", "max_drones"}
        )

        z_type = ZoneType.NORMAL
        if "zone" in meta:
            try:
                z_type = Zone.str_to_zonetype(meta["zone"])
            except ValueError:
                raise ParseError(
                    l_nb,
                    f"unknown zone type '{meta['zone']}' (expected normal, "
                    "blocked, restricted or priority)"
                )
        color = meta.get("color")
        max_drones = 1
        if "max_drones" in meta:
            max_drones = self._positive_int(
                l_nb, "max_drones", meta["max_drones"]
            )

        return Zone(name, x, y, z_type, color, max_drones)

    def _parse_connection(self) -> Connection:
        if self.actual_line is None:
            raise ParseError(None, "no line to parse")
        l_nb, text = self.actual_line
        content: list[str] = text.split()

        if len(content) < 1:
            raise ParseError(l_nb, "connection needs: <zone1>-<zone2>")
        if len(content) > 2:
            raise ParseError(
                l_nb,
                "too many values for a connection "
                "(expected <zone1>-<zone2> [metadata])"
            )

        z1, sep, z2 = content[0].partition('-')
        if not z1 or not sep or not z2:
            raise ParseError(
                l_nb,
                f"bad connection '{content[0]}' (expected <zone1>-<zone2>)"
            )

        if z1 == z2:
            raise ParseError(
                l_nb, f"connection '{content[0]}' links a zone to itself"
            )

        try:
            zone1 = self.data.zones[z1]
        except KeyError:
            raise ParseError(
                l_nb, f"unknown zone '{z1}' (must be defined before use)"
            )
        try:
            zone2 = self.data.zones[z2]
        except KeyError:
            raise ParseError(
                l_nb, f"unknown zone '{z2}' (must be defined before use)"
            )

        meta = self._parse_metadata(
            l_nb, content[1:], {"max_link_capacity"}
        )
    
        mlc: int = 1
    
        if "max_link_capacity" in meta:
            mlc = self._positive_int(
                l_nb, "max_link_capacity", meta["max_link_capacity"]
            )

        return Connection(zone1, zone2, mlc)

    @staticmethod
    def _parse_metadata(
        l_nb: int, tags: list[str], allowed: set[str]
    ) -> dict[str, str]:
        """Turn ['[zone=normal', 'color=red]'] into a dict.

        Used for zones and connections: each one gives its allowed keys.

        Args:
            l_nb: Line number, for error messages.
            tags: The tokens after the main fields (may be empty).
            allowed: Keys accepted for this kind of line.

        Returns:
            A dict like {'zone': 'normal', 'color': 'red'}.

        Raises:
            ParseError: On missing brackets, bad tag, unknown or
                duplicate key.
        """
        meta: dict[str, str] = {}
        if not tags:
            return meta
        if not tags[0].startswith("[") or not tags[-1].endswith("]"):
            raise ParseError(l_nb, "metadata must be inside [...]")
        tags = tags.copy()
        tags[0] = tags[0][1:]
        tags[-1] = tags[-1][:-1]

        for tag in tags:
            key, sep, value = tag.partition("=")
            if not sep or not key or not value:
                raise ParseError(l_nb, f"bad tag '{tag}' (expected key=value)")
            if key not in allowed:
                raise ParseError(
                    l_nb,
                    f"unknown tag '{key}' (expected "
                    f"{', '.join(sorted(allowed))})"
                )
            if key in meta:
                raise ParseError(l_nb, f"duplicate tag '{key}'")
            meta[key] = value
        return meta

    @staticmethod
    def _positive_int(l_nb: int, field: str, value: str) -> int:
        """Convert a capacity value, refusing non-integers and values <= 0."""
        try:
            number = int(value)
        except ValueError:
            number = 0
        if number <= 0:
            raise ParseError(
                l_nb, f"{field} must be a positive integer, got '{value}'"
            )
        return number

    
    def parse(self, path) -> MapData:
        with open(path, "r", encoding="utf-8") as fd:
            for l_nb, line in enumerate(fd, start=1):
                line = line.split("#", 1)[0].strip()
                if not line:
                    continue
                key, sep, rest = line.partition(":")
                if not sep:
                    raise ParseError(l_nb, f"missing ':' in '{line}'")
                self.actual_line = (l_nb, rest)
                value = rest.strip()
                if not self.data.nb_drones:
                    if key.strip() != "nb_drones":
                        raise ParseError(l_nb, "first line must be 'nb_drones: <number>'")
                    try:
                        nb = int(value)
                    except ValueError:
                        raise ParseError(
                            l_nb,
                            f"nb_drones must be an integer, got '{value}'"
                        )
                    if nb <= 0:
                        raise ParseError(
                            l_nb, f"nb_drones must be positive, got {nb}"
                        )
                    self.data.nb_drones = nb
                    continue
                match key.strip():
                    case "nb_drones":
                        raise ParseError(l_nb, "duplicate nb_drones")
                    case "start_hub":
                        if self.data.start is not None:
                            raise ParseError(
                                l_nb,
                                "duplicate start_hub "
                                f"(already defined: '{self.data.start.name}')"
                            )
                        self.data.start = self._parse_zone()
                        self.data.start.max_capacity = self.data.nb_drones
                        self._add_zone(l_nb, self.data.start)
                    case "end_hub":
                        if self.data.end is not None:
                            raise ParseError(
                                l_nb,
                                "duplicate end_hub "
                                f"(already defined: '{self.data.end.name}')"
                            )
                        self.data.end = self._parse_zone()
                        self.data.end.max_capacity = self.data.nb_drones
                        self._add_zone(l_nb, self.data.end)
                    case "hub":
                        self._add_zone(l_nb, self._parse_zone())
                    case "connection":
                        try:
                            self.data.add_connection(self._parse_connection())
                        except ValueError as e:
                            raise ParseError(l_nb, str(e))
                    case other:
                        raise ParseError(
                            l_nb,
                            f"unknown key '{other}' (expected nb_drones, "
                            "start_hub, end_hub, hub or connection)"
                        )
        missing = []
        if not self.data.nb_drones:
            missing.append("nb_drones")
        if self.data.start is None:
            missing.append("start_hub")
        if self.data.end is None:
            missing.append("end_hub")
        if missing:
            raise ParseError(None, f"missing {', '.join(missing)} in the map")
        return self.data

    def _add_zone(self, l_nb: int, zone: Zone) -> None:
        """Add a zone to the map, turning duplicates into a ParseError."""
        try:
            self.data.add_zone(zone)
        except ValueError as e:
            raise ParseError(l_nb, str(e))
    
    