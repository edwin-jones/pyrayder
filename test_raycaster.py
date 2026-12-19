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
from sprite import Sprite
from renderer import Renderer
import pygame


class RaycasterTests(unittest.TestCase):
    def setUp(self):
        self.world = World(((1, 1, 1), (2, 0, 3), (4, 4, 4)))
        self.player = Player(Vector2(1.5, 1.5), Vector2(1, 0), Vector2(0, -0.66))

    def test_starting_view(self):
        world = World(settings.MAP)
        player = Player(settings.PLAYER_START_POSITION, settings.PLAYER_START_DIRECTION,
                        settings.PLAYER_START_CAMERA_PLANE)
        for depth in (6, 2, 2, 2):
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

    def test_closed_door_axes_and_depth(self):
        for tile, side in ((9, Side.TopOrBottom), (10, Side.LeftOrRight)):
            world = World(((1, 1, 1), (1, tile, 1), (1, 1, 1)))
            origins_and_rays = (
                ((1.25, 0.5), (0, 1)), ((1.25, 2.5), (0, -1))
            ) if tile == 9 else (
                ((0.5, 1.25), (1, 0)), ((2.5, 1.25), (-1, 0))
            )
            for origin, direction in origins_and_rays:
                with self.subTest(tile=tile, direction=direction):
                    hit = world.cast(Vector2(origin), Vector2(direction))
                    self.assertEqual((hit.tile, hit.side), (tile, side))
                    self.assertEqual(hit.distance, 1)
                    self.assertEqual(hit.texture_u, 0.25)
            self.assertFalse(world.can_stand(Vector2(1.5, 1.5)))

    def test_door_hit_can_have_different_side_from_tile_entry(self):
        world = World(((0, 0, 0), (0, 10, 0), (1, 1, 1)))
        hit = world.cast(Vector2(1.25, 0.5), Vector2(0.25, 1))
        self.assertEqual((hit.tile, hit.side, hit.distance), (10, Side.LeftOrRight, 1))

    def test_ray_that_leaves_before_door_panel_hits_wall_behind(self):
        world = World(((0, 0, 0), (0, 10, 0), (2, 2, 2)))
        hit = world.cast(Vector2(0.5, 1.875), Vector2(1, 0.2))
        self.assertEqual((hit.tile, hit.distance), (2, 1.5))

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

    def test_sprite_matches_wall_ray_across_view(self):
        for angle in (0, 179, 2):
            self.player.rotate(angle)
            for camera_x in (-1, -0.5, 0, 0.5, 1):
                position = self.player.position + 3 * self.player.ray_direction(camera_x)
                depth, projected_x = Sprite(11, position).project(self.player)
                self.assertAlmostEqual(depth, 3)
                self.assertAlmostEqual(projected_x, camera_x)

    def test_sprite_behind_camera(self):
        sprite = Sprite(11, self.player.position - self.player.direction)
        self.assertIsNone(sprite.project(self.player))

    def test_sprite_clipping_preserves_texture_and_wall_occlusion(self):
        # Only the bottom right quarter of this sprite is on screen.
        renderer = Renderer.__new__(Renderer)
        renderer.SCREEN = pygame.Surface((2, 2))
        renderer._wall_z_buffer = [1, 3]
        texture = pygame.Surface((4, 4))
        texture.fill("red")
        texture.fill("green", (2, 2, 2, 2))
        renderer._draw_sprite_columns(2, pygame.Rect(-2, -2, 4, 4), texture)
        self.assertEqual(renderer.SCREEN.get_at((0, 0)), pygame.Color("black"))
        self.assertEqual(renderer.SCREEN.get_at((1, 0)), pygame.Color("green"))

    def test_close_sprite_preserves_alpha(self):
        renderer = Renderer.__new__(Renderer)
        renderer.SCREEN = pygame.Surface((2, 2))
        renderer.SCREEN.fill("blue")
        renderer._wall_z_buffer = [3, 3]
        texture = pygame.Surface((4, 4), pygame.SRCALPHA)
        texture.set_at((1, 1), pygame.Color("red"))
        renderer._draw_sprite_columns(1, pygame.Rect(-2, -2, 8, 8), texture)
        self.assertEqual(renderer.SCREEN.get_at((0, 0)), pygame.Color("red"))

        # A transparent texel stays transparent even when the sprite fills the screen.
        renderer.SCREEN.fill("blue")
        renderer._draw_sprite_columns(1, pygame.Rect(-4, -4, 8, 8), texture)
        self.assertEqual(renderer.SCREEN.get_at((1, 1)), pygame.Color("blue"))
