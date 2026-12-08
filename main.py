import sys

from parsing import MapParser, ParseError
from graph import Graph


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
    print(f"{data.nb_drones} drones, {len(data.zones)} zones\n")
    
    graph = Graph(data)
    for name, conns in graph.adjacency.items():
        print(name, "→", [c.name() for c in conns])
        
    for (n, c) in graph.neighbors(graph.start):
        print(n.name, "via", c.name())
        
    if not graph.is_reachable():
        print("Error: no path from start to end")
        sys.exit(1)

    path = graph.shortest_path()
    if path:
        print(" → ".join(z.name for z in path))

if __name__ == "__main__":
    try:
        main()
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)