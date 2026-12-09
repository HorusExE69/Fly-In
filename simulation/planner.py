from heapq import heappop, heappush
from graph import Graph
from models import Zone, Connection, Drone
from simulation.reservations import ReservationTable

State = tuple[str, int]
Prev = dict[State, tuple[State, Connection | None]]

class Planner:
    
    
    def __init__(self, graph: Graph, table: ReservationTable) -> None:
        self.__graph: Graph = graph
        self.__table: ReservationTable = table
        self.__max_turn: int = graph.nb_drones * 2 * len(graph.zones) + 2
        self.__heap: list[tuple[int, int, int, str]]
        self.__visited: set[State]
        self.__prev: Prev
        self.__counter: int
    
    def plan_drone(self, drone: Drone) -> None:
        end_state, prev = self._search()
        drone.plan = self._build_plan(end_state, prev)
        
        
    def _push(
        self, state: State, new_state: State,
        conn: Connection | None, pen: int
    ) -> None:
        if new_state in self.__visited or new_state in self.__prev:
            return
        self.__prev[new_state] = (state, conn)
        self.__counter += 1
        name, turn = new_state
        heappush(self.__heap, (turn, pen, self.__counter, name))


    def _search(self) -> tuple[State, Prev]:
        self.__heap = [(0, 0, 0, self.__graph.start.name)]
        self.__visited = set()
        self.__prev = {}
        self.__counter = 0
        while self.__heap:
            turn, pen, _, name = heappop(self.__heap)
            state = (name, turn)
            if state in self.__visited:
                continue
            self.__visited.add(state)
            
            if name == self.__graph.end.name:
                return state, self.__prev
            
            zone = self.__graph.zones[name]
            
            if turn + 1 <= self.__max_turn and self.__table.zone_free(zone, turn + 1):
                self._push(state, (name, turn + 1), None, pen)
                
            for (neighbor, conn) in self.__graph.neighbors(zone):
                arr = turn + neighbor.entry_cost()
                if arr > self.__max_turn:
                    continue    
                if not self.__table.link_free(conn, turn + 1):
                    continue
                if not self.__table.zone_free(neighbor, arr):
                    continue
                new_pen = pen + (0 if neighbor.is_priority() else 1)
                self._push(state, (neighbor.name, arr), conn, new_pen)
        raise RuntimeError("no plan found for this drone")

    def _build_plan(self, end_state: State, prev: Prev) -> list[Zone | Connection]:
        steps: list[tuple[State, State, Connection | None]] = []
        cur: State = end_state
        while cur in prev:
            parent, conn = prev[cur]
            steps.append((parent, cur, conn))
            cur = parent
        steps.reverse()
        
        plan: list[Zone | Connection] = [self.__graph.start]
        
        for (parent, cur, conn) in steps:
            p_turn = parent[1]
            name, c_turn = cur
            zone = self.__graph.zones[name]
            
            if conn is None:
                pass          
            elif c_turn - p_turn == 1:
                self.__table.reserve_link(conn, c_turn)
            else:
                self.__table.reserve_link(conn, p_turn + 1)
                plan.append(conn)
            
            self.__table.reserve_zone(zone, c_turn)
            plan.append(zone)
        
        return plan
