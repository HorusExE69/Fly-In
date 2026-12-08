import sys

from parsing import MapParser, ParseError


def main() -> None:
    """Parse the map given as argument and show its content."""
    if len(sys.argv) != 2:
        print("Usage: python3 main.py <map_file>")
        sys.exit(1)
    try:
        data = MapParser().parse(sys.argv[1])
    except (ParseError, OSError) as e:
        print(f"Error: {e}")
        sys.exit(1)
    print(f"{data.nb_drones} drones, {len(data.zones)} zones")


if __name__ == "__main__":
    main()