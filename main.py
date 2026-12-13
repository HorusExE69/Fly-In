from sys import argv, exit

from parsing import MapParser, ParseError
from graph import Graph
from simulation import Simulation
from display import Game


def main() -> None:
    """Parse the map, plan the drones and print each turn."""

    args = [a for a in argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print("Usage: python3 main.py <map_file> [--no-visual]")
        exit(1)

    try:
        data = MapParser().parse(args[0])
    except (ParseError, OSError) as e:
        print(f"Error: {e}")
        exit(1)

    graph = Graph(data)

    if not graph.is_reachable():
        print("Error: no path from start to end")
        exit(1)

    sim = Simulation(graph)
    lines = sim.run()
    for line in lines:
        print(line)
    if "--no-visual" not in argv:
        Game(graph, sim.drones, lines).run()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError) as e:
        print(f"Error: {e}")
        exit(1)
