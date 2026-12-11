from warnings import filterwarnings
from os import environ
environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'

filterwarnings(
    "ignore",
    message=".*pkg_resources is deprecated as an API.*",
    category=UserWarning
)

import pygame

from display.game import Game

__all__ = ["Game"]