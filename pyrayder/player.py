"""Player movement and camera geometry."""

import math


class Player:
    """The player's position and view on the 2D map.

    Direction points straight ahead and has length one. The camera plane
    points to the right, perpendicular to direction. Its length sets half
    the view width one map unit ahead of the player.
    """

    def __init__(self, position, direction, camera_plane):
        self.position = position.copy()
        self.direction = direction.normalize()
        self.camera_plane = camera_plane.copy()

    def ray_direction(self, camera_x):
        """Return the ray through a point on the camera plane.

        At the centre (camera_x = 0) we look straight ahead. Subtracting
        the plane vector gives the left edge (-1), adding it the right (+1).
        """
        return self.direction + self.camera_plane * camera_x

    def move(self, world, forward, sideways):
        """Move by the requested distances in map units if the destination is clear."""
        # Use a unit vector for strafing so changing the field of view
        # doesn't change how quickly the player moves sideways.
        displacement = self.direction * forward + self.camera_plane.normalize() * sideways
        destination = self.position + displacement
        if world.can_stand(destination):
            self.position = destination

    def rotate(self, degrees):
        """Rotate the view and its perpendicular camera plane together."""
        self.direction = self.direction.rotate(degrees)
        self.camera_plane = self.camera_plane.rotate(degrees)

    def get_rotation(self):
        """Return the heading in radians, measured from the positive x-axis."""
        return math.atan2(self.direction.y, self.direction.x)

    def get_rotation_degrees(self):
        """Wrap the heading into [0, 360) so it can index the sky panorama."""
        return math.degrees(self.get_rotation()) % 360
