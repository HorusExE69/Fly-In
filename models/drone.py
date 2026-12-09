from models.zone import Zone
from models.connection import Connection

class Drone:
    def __init__(self, drone_id: int) -> None:
        self.__plan: list[Zone | Connection] = []
        self.__id: int = drone_id
    
    
    def arrival_turn(self) -> int:
        return len(self.__plan) - 1
    
    
    def move_at(self, turn: int) -> str | None:
        if turn < 1 or turn > self.arrival_turn():
            return
        bef = self.__plan[turn - 1]
        now = self.__plan[turn]
        if now is bef:
            return
        name: str = ""
        if isinstance(now, Zone):
            name = now.name
        else:
            name = now.name()
        return f"{self.label}-{name}"
    
    # Getters
    
    @property
    def plan(self) -> list[Zone | Connection]:
        return self.__plan
    
    
    @property
    def label(self) -> str:
        return f"D{self.__id}"
    
    
    @property
    def id(self) -> int:
        return self.__id
    
    # Setters
    
    @plan.setter
    
    def plan(self, pos: list[Zone | Connection]) -> None:
        self.__plan = list(pos)
        
        
    
    