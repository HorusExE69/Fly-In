import sys

from parsing import MapParser, ParseError
from graph import Graph
from simulation import Simulation


def main() -> None:
    """Parse the map, plan the drones and print each turn."""
    if len(sys.argv) != 2:
        print("Usage: python3 main.py <map_file>")
        sys.exit(1)
    try:
        data = MapParser().parse(sys.argv[1])
    except (ParseError, OSError) as e:
        print(f"Error: {e}")
        sys.exit(1)

    graph = Graph(data)

    if not graph.is_reachable():
        print("Error: no path from start to end")
        sys.exit(1)

    for line in Simulation(graph).run():
        print(line)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError) as e:
        print(f"Error: {e}")
        sys.exit(1)
