"""This module defines the renderer object and related methods"""

import os

import pygame
from pygame.math import Vector2

import asset_loader
import colors
import settings

from side import Side
from sprite import Sprite


class Renderer:
    """The default software renderer of the game"""

    def __init__(self, world):
        self.SCREEN = pygame.display.set_mode(settings.SCREEN_SIZE)
        self.world = world

        current_directory = os.path.dirname(os.path.realpath(__file__))
        wall_texture_folder_path = os.path.join(
            current_directory, "assets/textures/surfaces")

        sprite_texture_folder_path = os.path.join(
            current_directory, "assets/textures/objects")

        self.WALL_TEXTURES = asset_loader.get_textures(
            wall_texture_folder_path, settings.WALL_TEXTURES)

        self.SPRITE_TEXTURES = asset_loader.get_textures(
            sprite_texture_folder_path, settings.SPRITE_TEXTURES)

        # The map is static, so find sprite centres once when loading it.
        self.sprites = [
            Sprite(tile, Vector2(x + 0.5, y + 0.5))
            for x, column in enumerate(world.tiles)
            for y, tile in enumerate(column)
            if 11 <= tile <= 20
        ]

        self.sky_texture = pygame.image.load(
            os.path.join(current_directory, "assets/textures/skies/sky1.png"))

        # Reuse an existing stone texture as the floor. Match the screen's
        # pixel format so packed colours can be copied without conversion.
        floor_texture = pygame.image.load(
            os.path.join(wall_texture_folder_path, settings.FLOOR_TEXTURE)
        ).convert(self.SCREEN)
        self._floor_width, self._floor_height = floor_texture.get_size()
        with pygame.PixelArray(floor_texture) as pixels:
            self._floor_colours = [
                [pixels[x, y] for x in range(self._floor_width)]
                for y in range(self._floor_height)
            ]

        # init the z buffer to the size of the screen. This is faster than using append() and clear()
        self._wall_z_buffer = [None] * settings.SCREEN_WIDTH

    def _darken(self, surface):
        "This method takes in a surface and drops its brightness in half"

        # we create a new rectangle with the same dimensions as the texture
        darkened_surface = pygame.Surface(surface.get_size())

        # we set the brightness of this surface to 128/half (255 is max)
        darkened_surface.set_alpha(128)

        # Apply the darken mask to the original surface from its origin (x:0, y:0)
        surface.blit(darkened_surface, (0, 0))

    def _draw_ui(self, player, fps):
        if(__debug__):
            start_position = Vector2(10, 5)
            self._draw_debug(player, fps, start_position)

    def _draw_debug_text(self, font, text, position):

        text = font.render(text, True, colors.YELLOW)

        self.SCREEN.blit(text, (position.x, position.y))
        position.y = position.y + 35

    def _draw_debug(self, player, fps, start_position):
        basicfont = pygame.font.SysFont(None, 48)

        fps_text = f'fps: {fps}'
        player_x_text = f'x: {player.position.x:.2f}'
        player_y_text = f'y: {player.position.y:.2f}'
        player_rotation_text = f'rotation: {player.get_rotation_degrees():.0f}'

        self._draw_debug_text(basicfont, fps_text, start_position)
        self._draw_debug_text(basicfont, player_x_text, start_position)
        self._draw_debug_text(basicfont, player_y_text, start_position)
        self._draw_debug_text(basicfont, player_rotation_text, start_position)

    def _draw_floor(self, player):
        """Draw the ground plane one horizontal screen row at a time."""
        width, height = self.SCREEN.get_size()
        horizon = height / 2
        left_ray = player.ray_direction(-1)
        # Match the wall rays, which advance by 2 / width along the plane.
        ray_step = player.camera_plane * (2 / width)
        texture_width = self._floor_width
        texture_height = self._floor_height
        colours = self._floor_colours

        with pygame.PixelArray(self.SCREEN) as screen_pixels:
            for row in range(int(horizon), height):
                pixels_below_horizon = row + 0.5 - horizon
                if pixels_below_horizon <= 0:
                    # The horizon ray is parallel to the floor.
                    screen_pixels[:, row] = colors.FLOOR_GRAY
                    continue

                # Walls project to height / depth pixels. The eye is halfway
                # up a unit wall, so its base is height / (2 * depth) below
                # the horizon. Solve for depth to find where this row hits
                # the floor. All columns on the row share that depth.
                depth = horizon / pixels_below_horizon
                floor_x = player.position.x + left_ray.x * depth
                floor_y = player.position.y + left_ray.y * depth
                step_x = ray_step.x * depth
                step_y = ray_step.y * depth

                # Wrap the texture once per map unit. World y points up,
                # while rows in the texture run down.
                row_colours = []
                for column in range(width):
                    world_x = floor_x + column * step_x
                    world_y = floor_y + column * step_y
                    texture_x = int((world_x % 1) * texture_width)
                    texture_y = texture_height - 1 - int((world_y % 1) * texture_height)
                    row_colours.append(colours[texture_y][texture_x])
                screen_pixels[:, row] = row_colours

    def _draw_wall_line(self, x, start, height, image_slice, side=Side.TopOrBottom):
        # figure out the position and size of the vertical line we want to draw on screen
        scale_rect = pygame.Rect(x, start, 1, height)

        # put the area of the image we want into the space we want to put on screen
        scaled = pygame.transform.scale(image_slice, scale_rect.size)

        # draw the scaled line where we want to on the screen.
        if (side == Side.LeftOrRight):
            self._darken(scaled)

        self.SCREEN.blit(scaled, scale_rect)

    def _get_wall_texture_slice(self, ray_direction, wall_x_percentage_across, texture, side):
        # wall x will be somewhere between 0 and 1 (eg, 25% across will be 0.25)
        # figure out how many pixels across the texture to be in x
        # we cast to an int to floor the value as we cannot start drawing at a non integral
        # x value
        texture_x = int(wall_x_percentage_across * texture.get_width())

        # get the width of the texture where column 1 = 0, col 2 = 1 and so on.
        zero_indexed_width = texture.get_width() - 1

        # if side is left/right and we are travelling right, we have hit a LEFT side
        # draw the texture from right to left (NOT left to right as normal)
        # as otherwise we will draw the texture backwards like we are behind it.
        if side == Side.LeftOrRight and ray_direction.x > 0:
            texture_x = zero_indexed_width - texture_x

        # if side is top/bottom and we are travelling down, we have hit a TOP side.
        # draw the texture from right to left (NOT left to right as normal)
        # as otherwise we will draw the texture backwards like we are behind it.
        if side == Side.TopOrBottom and ray_direction.y < 0:
            texture_x = zero_indexed_width - texture_x

        # get the part of the image we want to draw from the texture
        image_location = pygame.Rect(texture_x, 0, 1, texture.get_height())
        image_slice = texture.subsurface(image_location)

        return image_slice

    def _draw_walls(self, player):
        """Cast one ray per screen column and draw the nearest wall."""
        for x in range(settings.SCREEN_WIDTH):
            # Convert the pixel column to a position on the camera plane.
            camera_x = 2 * x / settings.SCREEN_WIDTH - 1
            direction = player.ray_direction(camera_x)
            hit = self.world.cast(player.position, direction)
            if hit is None:
                self._wall_z_buffer[x] = float("inf")
                continue

            # Store the depth so a sprite can be hidden behind just the
            # columns where a wall is closer to the player.
            self._wall_z_buffer[x] = hit.distance
            # Use forward depth to avoid fisheye distortion. A wall one
            # unit ahead fills the screen, two units ahead fills half.
            # Clamp very close hits to limit the size of the scaled strip.
            height = max(1, int(settings.SCREEN_HEIGHT / max(hit.distance, 0.01)))
            # Centre each strip on the horizon because the camera is
            # halfway between the floor and the top of the wall.
            top = (settings.SCREEN_HEIGHT - height) / 2

            # Tile IDs start at 1 because 0 means empty space. Scale one
            # texture column at a time to avoid drawing pixels in Python.
            texture = self.WALL_TEXTURES[hit.tile - 1]
            strip = self._get_wall_texture_slice(
                direction, hit.texture_u, texture, hit.side)
            self._draw_wall_line(x, top, height, strip, hit.side)

    def _draw_sprites(self, player):
        """Draw distant sprites first so nearer ones can overlap them."""
        visible = []
        for sprite in self.sprites:
            projection = sprite.project(player)
            if projection is None:
                continue

            depth, camera_x = projection
            texture = self.SPRITE_TEXTURES[sprite.sprite_index - 11]
            # Like walls, sprites are one map unit tall. Keep the artwork's
            # proportions and centre it on the horizon even when partly clipped.
            height = max(1, round(settings.SCREEN_HEIGHT / depth))
            width = max(1, round(height * texture.get_width() / texture.get_height()))
            centre_x = round((1 + camera_x) * settings.HALF_SCREEN_WIDTH)
            rect = pygame.Rect(0, 0, width, height)
            rect.center = centre_x, settings.HALF_SCREEN_HEIGHT
            if rect.colliderect(self.SCREEN.get_rect()):
                visible.append((depth, rect, texture))

        visible.sort(key=lambda item: item[0], reverse=True)
        for depth, rect, texture in visible:
            self._draw_sprite_columns(depth, rect, texture)

    def _draw_sprite_columns(self, depth, rect, texture):
        """Clip against the screen and draw only columns in front of walls."""
        clipped = rect.clip(self.SCREEN.get_rect())
        scaled = None
        x = clipped.left
        while x < clipped.right:
            if self._wall_z_buffer[x] <= depth:
                x += 1
                continue

            # Blit neighbouring visible columns together. A fully hidden
            # sprite never needs to be scaled.
            if scaled is None:
                scaled = pygame.transform.scale(texture, rect.size)
            start = x
            while x < clipped.right and self._wall_z_buffer[x] > depth:
                x += 1
            source = pygame.Rect(start - rect.left, clipped.top - rect.top,
                                 x - start, clipped.height)
            self.SCREEN.blit(scaled, (start, clipped.top), source)

    def _draw_sky(self, player):
        sky_texture = self.sky_texture
        # Show half the panorama at a time.
        sky_texture_window_width = sky_texture.get_width() / 2
        portion = player.get_rotation_degrees() / 360

        x_start_pos = portion * sky_texture_window_width

        # get the part of the image we want to draw from the texture
        image_location = pygame.Rect(x_start_pos, 0, sky_texture_window_width, sky_texture.get_height())
        sky_texture_slice = sky_texture.subsurface(image_location)

        # scale that slice so it will fit the top half of the screen
        sky_texture_slice_scaled = pygame.transform.scale(
            sky_texture_slice, (int(settings.SCREEN_WIDTH),
                          int(settings.HALF_SCREEN_HEIGHT)))

        #the sky texture scaled slice should be draw from the top left (x = 0, y = 0)
        self.SCREEN.blit(sky_texture_slice_scaled, (0, 0))

    def render(self, player, fps):
        """This method draws everything to the screen"""
        self._draw_floor(player)
        self._draw_sky(player)
        self._draw_walls(player)
        self._draw_sprites(player)
        self._draw_ui(player, fps)

        # Go ahead and update the screen with what we've drawn.
        # This MUST happen after all the other drawing commands.
        pygame.display.update()
