"""This module contains settings and configuration data for the main game"""

import math

from pygame.math import Vector2

import colors
import constants

TARGET_FPS = 60

# Write rows from top to bottom. +y is up, +x is right.
# 0 nothing
# 1-8 walls
# 9 closed door at the tile's mid-y, 10 closed door at its mid-x
# A mid-y door needs wall blocks left and right. A mid-x door needs
# them above and below. Keep the spaces facing each panel walkable.
# 11-20 enemies
MAP = (
    (1,  1,  1,  1,  1,  1,  1,  1,  1, 1),
    (1,  2,  0,  0,  0,  0,  0,  0,  0, 1),
    (1,  0,  0, 11,  0,  3,  0,  0,  0, 1),
    (1, 12,  0,  0,  0, 10,  0,  0,  0, 1),
    (1,  2,  9,  2,  2,  3,  0,  0,  0, 1),
    (1,  0,  0,  0,  5,  6,  0,  0,  0, 1),
    (1,  0,  0,  0,  0, 12,  0,  0,  0, 1),
    (1,  0,  0,  0,  0,  0, 11,  0,  4, 1),
    (1,  3,  3,  0,  0,  0,  0,  0,  4, 1),
    (1,  1,  1,  1,  1,  1,  1,  1,  1, 1),
)

# Convert rows to MAP[x][y] with the origin at the bottom left.
# You can find out how this works here: https://stackoverflow.com/questions/8421337
MAP = tuple(zip(*MAP[::-1]))

# Wall and door texture IDs start at 1, in this order.
WALL_TEXTURES = (
    "eagle.png", "colorstone.png", "purplestone.png", "redbrick.png",
    "greystone.png", "mossy.png", "wood.png", "bluestone.png",
    "zxdoor.png", "zydoor.png",
)

# The floor repeats this texture once per map tile.
FLOOR_TEXTURE = "greystone.png"

# Sprite IDs start at 11, in this order.
SPRITE_TEXTURES = ("demon.png", "doom-guy.png")

# Render half as many pixels on each axis for an exact 2× scale to 1080p.
DISPLAY_SIZE = (1920, 1080)
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 540
HALF_SCREEN_HEIGHT = SCREEN_HEIGHT / 2
HALF_SCREEN_WIDTH = SCREEN_WIDTH / 2

ROTATION_SPEED = 75  # degrees per second
MOVE_SPEED = 1.5  # squares per second

SCREEN_SIZE = (SCREEN_WIDTH, SCREEN_HEIGHT)

PLAYER_START_POSITION = Vector2(3, 3)
PLAYER_START_DIRECTION = Vector2(1, 0)

# The camera plane must be perpendicular to the viewing direction.
# One unit ahead, 0.66 is half the visible width, so the horizontal FOV
# is 2 * atan(0.66 / 1) = 66.85 degrees, rounded to 67. A length of 1 gives 90 degrees.
PLAYER_START_CAMERA_PLANE = Vector2(0, -0.66)

# store the FOV 
FOV = abs(math.atan2(PLAYER_START_CAMERA_PLANE.y, PLAYER_START_DIRECTION.length()) * 2)
FOV_IN_DEGREES = FOV * constants.DEGREES_IN_A_RADIAN

WALL_PALETTE = [colors.BLACK, colors.WHITE, colors.RED, colors.GREEN,
                colors.BLUE, colors.YELLOW, colors.PURPLE, colors.ORANGE]
