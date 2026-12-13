import pygame

from graph import Graph
from models import Drone
from display.scene import Scene


class Game:
    def __init__(
        self,
        graph: Graph,
        drones: list[Drone],
        lines: list[str]
    ) -> None:
        pygame.init()
        w, h = pygame.display.get_desktop_sizes()[0]
        self.__size = (w, h - 80)
        self.__screen = pygame.display.set_mode(self.__size)
        pygame.display.set_caption("Fly-In")
        self.__clock = pygame.time.Clock()
        self.__font = pygame.font.Font(None, 28)
        self.__scene = Scene(graph, self.__size, drones)
        self.__lines = lines
        self.__paused = False
        self.__nb_drones = len(drones)

    def _text(self, text: str, pos: tuple[int, int],
              color: tuple[int, int, int]) -> None:
        img = self.__font.render(text, True, color)
        self.__screen.blit(img, pos)

    def _hud(self) -> None:
        scene = self.__scene
        band = pygame.Surface((self.__size[0], 90))
        band.fill((0, 0, 0))
        band.set_alpha(150)
        self.__screen.blit(band, (0, 0))
        if scene.turn > scene.last_turn:
            status = "Terminé !"
        else:
            status = f"Tour {scene.turn} / {scene.last_turn}"
        info = (
            f"{status}      Livrés {scene.delivered()} / {self.__nb_drones}"
            f"      Vitesse {scene.turn_time:.1f} s/tour"
        )
        self._text(info, (16, 8), (255, 255, 255))
        t = scene.turn
        if 1 <= t <= len(self.__lines):
            self._text(self.__lines[t - 1], (16, 36), (255, 214, 102))
        self._text(
            "[Espace] pause  [Haut/Bas] vitesse  "
            "[Clic] attaque  [Echap] quitter",
            (16, 62),
            (180, 180, 180)
        )
        if self.__paused:
            self._text("PAUSE", (self.__size[0] - 110, 8), (255, 90, 90))

    def run(self) -> None:
        running = True
        while (running):
            dt = self.__clock.tick(60) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.__scene.click(event.pos)
                if event.type == pygame.KEYDOWN:
                    match event.key:
                        case pygame.K_ESCAPE:
                            running = False
                        case pygame.K_SPACE:
                            self.__paused = not self.__paused
                        case pygame.K_UP:
                            self.__scene.turn_time /= 1.5
                        case pygame.K_DOWN:
                            self.__scene.turn_time *= 1.5
            if not self.__paused:
                self.__scene.update(dt)
            self.__scene.draw(self.__screen)
            self._hud()
            pygame.display.flip()
        pygame.quit()
