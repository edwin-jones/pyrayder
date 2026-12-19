"""This module defines the renderer object and related methods"""

import os

import numpy as np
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
        self.display = pygame.display.set_mode(settings.DISPLAY_SIZE)
        # Match formats so Pygame can scale straight into the display.
        self.SCREEN = pygame.Surface(settings.SCREEN_SIZE).convert(self.display)
        # Reuse the font across frames when the debug overlay is enabled.
        self._debug_font = pygame.font.SysFont(None, 48) if __debug__ else None
        self.world = world

        current_directory = os.path.dirname(os.path.realpath(__file__))
        wall_texture_folder_path = os.path.join(
            current_directory, "assets/textures/surfaces")

        sprite_texture_folder_path = os.path.join(
            current_directory, "assets/textures/objects")

        self.WALL_TEXTURES = asset_loader.get_textures(
            wall_texture_folder_path, settings.WALL_TEXTURES)
        # Wall shading depends only on the side hit. Darken a copy of each
        # texture once instead of allocating and blending a mask per ray.
        # Keep both sets of one-pixel strips as subsurfaces so rays can
        # reuse them without cutting out each column again.
        self._wall_strips = []
        for texture in self.WALL_TEXTURES:
            shaded = texture.copy()
            self._darken(shaded)
            self._wall_strips.append(tuple(
                [surface.subsurface((x, 0, 1, surface.get_height()))
                 for x in range(surface.get_width())]
                for surface in (texture, shaded)
            ))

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
        # Pygame's pixel arrays are indexed [x, y]. Transpose the texture
        # so the floor sampler can work in contiguous [row, column] blocks.
        self._floor_pixels = pygame.surfarray.array2d(floor_texture).T.copy()
        self._floor_uses_bitmask = all(
            size & (size - 1) == 0 for size in floor_texture.get_size()
        )
        width, height = self.SCREEN.get_size()
        self._floor_columns = np.arange(width, dtype=np.float32)
        horizon = height / 2
        rows = np.arange(height // 2, height, dtype=np.float32) + 0.5
        # Each row's depth depends only on its pixel centre and the horizon,
        # so camera movement and turning can reuse these values.
        # A ray on the horizon is parallel to the floor. Leave it grey.
        self._floor_depths = horizon / (rows[rows > horizon] - horizon)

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

        self.display.blit(text, (position.x, position.y))
        position.y = position.y + 35

    def _draw_debug(self, player, fps, start_position):
        basicfont = self._debug_font

        fps_text = f'fps: {fps}'
        player_x_text = f'x: {player.position.x:.2f}'
        player_y_text = f'y: {player.position.y:.2f}'
        player_rotation_text = f'rotation: {player.get_rotation_degrees():.0f}'

        self._draw_debug_text(basicfont, fps_text, start_position)
        self._draw_debug_text(basicfont, player_x_text, start_position)
        self._draw_debug_text(basicfont, player_y_text, start_position)
        self._draw_debug_text(basicfont, player_rotation_text, start_position)

    def _draw_floor(self, player):
        """Draw blocks of floor rows using the depth of each row."""
        width, height = self.SCREEN.get_size()
        left_ray = player.ray_direction(-1)
        # Match the wall rays, which advance by 2 / width along the plane.
        ray_step = player.camera_plane * (2 / width)
        ray_x = left_ray.x + self._floor_columns * ray_step.x
        ray_y = left_ray.y + self._floor_columns * ray_step.y
        texture_height, texture_width = self._floor_pixels.shape
        first_row = height - len(self._floor_depths)

        # A unit wall projects to height / depth pixels. Its base is halfway
        # down that strip, so floor depth = half_height / pixels_below_horizon.
        # Each row has one depth. NumPy samples all its columns together.
        pixels = pygame.surfarray.pixels2d(self.SCREEN)
        try:
            if first_row > height // 2:
                pixels[:, height // 2] = self.SCREEN.map_rgb(colors.FLOOR_GRAY)
            # Work in blocks to keep the temporary arrays small. A contiguous
            # block of screen rows is also cheaper to write than one column.
            for start in range(0, len(self._floor_depths), 32):
                # Give depths a column axis so NumPy pairs every row depth
                # with every column ray. Their product is the world offset.
                depth = self._floor_depths[start:start + 32, None]
                world_x = player.position.x + ray_x * depth
                world_y = player.position.y + ray_y * depth

                # Wrap once per map unit. Flip y because texture rows run down.
                tx = np.floor(world_x * texture_width).astype(np.int32)
                ty = np.floor(world_y * texture_height).astype(np.int32)
                if self._floor_uses_bitmask:
                    # A power-of-two size wraps by keeping the low bits.
                    tx &= texture_width - 1
                    ty &= texture_height - 1
                else:
                    tx %= texture_width
                    ty %= texture_height
                top = first_row + start
                pixels.T[top:top + len(depth)] = self._floor_pixels[texture_height - 1 - ty, tx]
        finally:
            del pixels  # Release the surface lock before drawing walls.

    def _get_wall_texture_column(self, direction, hit, width):
        """Select a texture column and keep opposite wall faces oriented."""
        column = int(hit.texture_u * width)
        # Flip the left face when travelling right, and the top face when
        # travelling down, so the texture faces the player.
        if ((hit.side == Side.LeftOrRight and direction.x > 0)
                or (hit.side == Side.TopOrBottom and direction.y < 0)):
            column = width - 1 - column
        return column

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

            # Tile IDs start at 1 because 0 means empty space.
            # Door panels keep their original brightness on either axis.
            shaded = hit.tile <= 8 and hit.side == Side.LeftOrRight
            strips = self._wall_strips[hit.tile - 1][shaded]
            column = self._get_wall_texture_column(direction, hit, len(strips))
            strip = strips[column]

            scaled = pygame.transform.scale(strip, (1, height))
            self.SCREEN.blit(scaled, (x, top))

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
            # A sprite almost exactly beside the camera can project billions
            # of pixels off-screen. Cull it before making a 32-bit Pygame Rect.
            left = centre_x - width // 2
            if left >= settings.SCREEN_WIDTH or left + width <= 0:
                continue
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
                scaled = self._scale_visible_sprite(texture, rect, clipped)
            start = x
            while x < clipped.right and self._wall_z_buffer[x] > depth:
                x += 1
            source = pygame.Rect(start - clipped.left, 0,
                                 x - start, clipped.height)
            self.SCREEN.blit(scaled, (start, clipped.top), source)

    @staticmethod
    def _scale_visible_sprite(texture, rect, clipped):
        """Scale only the on-screen part of a sprite, keeping its texture aligned."""
        # Pygame's scaler is faster for fully visible and lightly clipped
        # sprites. Use clipped sampling once at least half would be discarded.
        if rect.width * rect.height < 2 * clipped.width * clipped.height:
            scaled = pygame.transform.scale(texture, rect.size)
            return scaled.subsurface(clipped.move(-rect.left, -rect.top))

        # Map visible pixels back to the original texture using their offset
        # in the full sprite. A close sprite can cover many screens' worth
        # of pixels, but this scratch surface is at most one screen.
        source_x = (np.arange(clipped.left, clipped.right, dtype=np.int64) - rect.left)
        source_y = (np.arange(clipped.top, clipped.bottom, dtype=np.int64) - rect.top)
        # Integer division selects one texel per pixel for nearest-neighbour scaling.
        source_x = source_x * texture.get_width() // rect.width
        source_y = source_y * texture.get_height() // rect.height
        texture_pixels = pygame.surfarray.pixels2d(texture)
        try:
            # Copy packed pixels in row order, including their alpha channel.
            samples = texture_pixels[source_x[None, :], source_y[:, None]]
        finally:
            del texture_pixels

        scaled = pygame.Surface(clipped.size, texture.get_flags() & pygame.SRCALPHA,
                                texture.get_bitsize(), texture.get_masks())
        pygame.surfarray.blit_array(scaled, samples.T)
        return scaled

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
        # Scale straight into the existing display surface to avoid a
        # full-size allocation. Draw debug text afterwards so it stays sharp.
        pygame.transform.scale(self.SCREEN, self.display.get_size(), self.display)
        self._draw_ui(player, fps)

        # Go ahead and update the screen with what we've drawn.
        # This MUST happen after all the other drawing commands.
        pygame.display.update()
