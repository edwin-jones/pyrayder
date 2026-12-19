# inspiration lovingly taken from here http://lodev.org/cgtutor/raycasting.html
# and here https://www.essentialmath.com/GDC2012/GDC2012_JMV_Rotations.pdf (see 2D vec rotations)
# and here https://github.com/Mekire/pygame-raycasting-experiment

import math

import pygame

import settings


class Game:
    """primary game engine class"""

    def __init__(self, world, renderer, player, input_handler):
        self._world = world
        self._renderer = renderer
        self._player = player
        self._input_handler = input_handler
        self._running = True

    def run(self):
        """Run the game with this method"""
        clock = pygame.time.Clock()

        while self._running:

            # Limit movement after a stall so we cannot jump through a wall.
            seconds = min(clock.tick(settings.TARGET_FPS) / 1000, 0.1)
            self._running = self._input_handler.handle_input(
                self._player, self._world, seconds)
            if self._running:
                self._renderer.render(self._player, math.floor(clock.get_fps()))

        pygame.quit()
