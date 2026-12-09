import sys
import pygame

from parsing import MapParser, ParseError
from graph import Graph
from simulation import Simulation
from display.background import Background
from display.layout import Layout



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
        
    layout = Layout(list(graph.zones.values()), (1280, 800), 80)
    bg = Background(layout, list(graph.zones.values()), (1280, 800))
    screen = pygame.Surface((1280, 800))
    bg.draw(screen)
    pygame.image.save(screen, "test.png")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError) as e:
        print(f"Error: {e}")
        sys.exit(1)
