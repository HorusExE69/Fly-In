from dataclasses import dataclass, field

from models.zone import Zone
from models.connection import Connection


@dataclass
class MapData:
    """Parsed content of a map file.

    Attributes:
        nb_drones: Number of drones to route.
        zones: All zones, indexed by name.
        connections: All connections between zones.
        start: The start hub (set once parsed).
        end: The end hub (set once parsed).
    """

    nb_drones: int = 0
    zones: dict[str, Zone] = field(default_factory=dict)
    connections: list[Connection] = field(default_factory=list)
    start: Zone | None = None
    end: Zone | None = None
    _connection_keys: set[tuple[str, str]] = field(
        default_factory=set, repr=False
    )

    def add_zone(self, zone: Zone) -> None:
        """Add a zone, refusing duplicate names.

        Args:
            zone: The zone to add.

        Raises:
            ValueError: If a zone with the same name already exists.
        """
        if zone.name in self.zones:
            raise ValueError(f"duplicate zone name '{zone.name}'")
        self.zones[zone.name] = zone

    def add_connection(self, connection: Connection) -> None:
        """Add a connection, refusing duplicates (a-b and b-a are the same).

        Args:
            connection: The connection to add.

        Raises:
            ValueError: If the same connection already exists.
        """
        key = connection.key()
        if key in self._connection_keys:
            raise ValueError(f"duplicate connection '{connection.name()}'")
        self._connection_keys.add(key)
        self.connections.append(connection)
