"""Map objects drawn as flat images facing the camera."""

from dataclasses import dataclass

from pygame.math import Vector2


@dataclass
class Sprite:
    """A texture ID and the centre of its tile in world coordinates."""

    sprite_index: int
    map_position: Vector2

    def project(self, player):
        """Return forward depth and horizontal camera coordinate, or None behind us."""
        offset = self.map_position - player.position

        # The wall buffer measures distance along the viewing direction.
        # Moving sideways at constant depth should leave a sprite the same size.
        depth = offset.dot(player.direction)
        if depth <= 0:
            return None

        # Invert Player.ray_direction(). At this depth the sprite lies at
        # depth * (direction + camera_x * camera_plane) relative to us.
        # Dotting with the perpendicular plane removes the forward component.
        # A sprite 2 units right and 3 units ahead projects to 2/3 units
        # right on the plane. At 6 units ahead it projects to 2/6, half as
        # far from the centre. The plane's half-width sets where the edge is.
        plane = player.camera_plane
        camera_x = offset.dot(plane) / (depth * plane.length_squared())
        return depth, camera_x
