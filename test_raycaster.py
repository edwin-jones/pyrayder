"""Run from the repository root with python -m unittest."""

import sys
import unittest
from pathlib import Path

from pygame.math import Vector2

sys.path.insert(0, str(Path(__file__).parent / "pyrayder"))
import settings
from player import Player
from world import World
from side import Side


class RaycasterTests(unittest.TestCase):
    def setUp(self):
        self.world = World(((1, 1, 1), (2, 0, 3), (4, 4, 4)))
        self.player = Player(Vector2(1.5, 1.5), Vector2(1, 0), Vector2(0, -0.66))

    def test_starting_view(self):
        world = World(settings.MAP)
        player = Player(settings.PLAYER_START_POSITION, settings.PLAYER_START_DIRECTION,
                        settings.PLAYER_START_CAMERA_PLANE)
        for depth in (6, 6, 2, 2):
            hit = world.cast(player.position, player.ray_direction(0))
            self.assertEqual(hit.distance, depth)
            player.rotate(90)

    def test_cardinal_directions(self):
        for tile in (4, 3, 1, 2):
            hit = self.world.cast(self.player.position, self.player.direction)
            self.assertEqual(hit.tile, tile)
            self.assertEqual(hit.distance, 0.5)
            self.assertEqual(hit.texture_u, 0.5)
            self.player.rotate(90)

    def test_oblique_ray_keeps_wall_depth(self):
        hit = self.world.cast(self.player.position, self.player.ray_direction(1))
        self.assertEqual(hit.side, Side.LeftOrRight)
        self.assertEqual(hit.distance, 0.5)
        self.assertAlmostEqual(hit.texture_u, 0.17)

    def test_open_boundary(self):
        world = World(((0,),))
        for dx in (-1, 1):
            self.assertIsNone(world.cast(Vector2(0.5, 0.5), Vector2(dx, 0)))

    def test_sprite_does_not_block_ray(self):
        world = World(((0,), (11,), (1,)))
        hit = world.cast(Vector2(0.5, 0.5), Vector2(1, 0))
        self.assertEqual(hit.distance, 1.5)

    def test_movement_and_strafing_check_destination(self):
        self.player.move(self.world, 0.1, 0.1)
        self.assertEqual(self.player.position, Vector2(1.6, 1.4))
        self.player.move(self.world, 0.3, 0)
        self.player.move(self.world, 0, 0.3)
        self.assertEqual(self.player.position, Vector2(1.6, 1.4))
