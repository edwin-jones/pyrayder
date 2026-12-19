"""This is the main entry point for the program"""

import pygame

import settings
from world import World

from game import Game
from keyboard_input_handler import KeyboardInputHandler
from player import Player
from renderer import Renderer

if __name__ == "__main__":

    pygame.init()
    world = World(settings.MAP)
    renderer = Renderer(world)

    player = Player(settings.PLAYER_START_POSITION,
                    settings.PLAYER_START_DIRECTION, settings.PLAYER_START_CAMERA_PLANE)

    input_handler = KeyboardInputHandler()

    game = Game(world, renderer, player, input_handler)
    game.run()
