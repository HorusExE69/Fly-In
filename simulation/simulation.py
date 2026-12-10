from graph import Graph
from simulation.reservations import ReservationTable
from simulation.planner import Planner
from models import Drone


class Simulation:
    def __init__(self, graph: Graph) -> None:
        self.__table = ReservationTable(graph.start.name, graph.end.name)
        self.__planner = Planner(graph, self.__table)
        self.__drones = [Drone(i) for i in range(1, graph.nb_drones + 1)]

    def run(self) -> list[str]:
        for d in self.__drones:
            self.__planner.plan_drone(d)

        last = max(d.arrival_turn() for d in self.__drones)
        lines: list[str] = []

        for t in range(1, last + 1):
            moves: list[str] = []
            for d in self.__drones:
                m = d.move_at(t)
                if m is not None:
                    moves.append(m)
            lines.append(" ".join(moves))

        return lines
        
    # Getters
        
    @property
    def drones(self) -> list[Drone]:
        return self.__drones
