"""This module contains a type to store calculate distances between the player and walls/objects"""

import settings

from pygame.math import Vector2

"""This type calculates distances between the player and walls/objects"""
class Plotter:

    def _avoid_zero(self, value):
        """use this function to avoid zero if we risk a divide by zero expression."""
        if value == 0:
            return 0.000001
        else:
            return value

    def get_distance_to_side(self, player_pos, map_pos, ray_direction, distance_delta):
        """get length of ray from current position to next x or y-side"""

        # subtract current map square x cord from the total ray x to get the difference/distance in x from the ray origin to the left wall,
        # as if we are moving right the rayPosition.x will be the greater value and we want an absolute/non negative value for the difference.
        # this is the same as the ratio of how far the ray position is across the map grid square in x, 0 = 0% and 1 = 100%.
        # OR subtract ray.x from the NEXT square's X co-ordinate to get the difference/distance in x from the ray origin to the right wall,
        # as if we are moving right the  map x + 1 will be the greater value and we want an absolute/non negative value for the difference.
        # this is the same as the ratio of how far the ray position is across the next map grid square in x, 0 = 0% and 1 = 100%.
        x_ratio = (
            player_pos.x - map_pos.x) if ray_direction.x < 0 else (map_pos.x + 1 - player_pos.x)
        y_ratio = (
            player_pos.y - map_pos.y) if ray_direction.y < 0 else (map_pos.y + 1 - player_pos.y)

        # multiply distance_delta by this ratio to get the true distance we need to go in the direction of the ray to hit the wall.
        distance_to_side = Vector2()
        distance_to_side.x = distance_delta.x * x_ratio
        distance_to_side.y = distance_delta.y * y_ratio

        return distance_to_side
    

    def get_ray_direction(self, x, player):
        """get a vector that represents the direction a ray travels from the player
           through the screen/camera plane at horizontal position / pixel column x"""

        # what percentage of the screen with is the current x value.
        x_ratio = x / settings.SCREEN_WIDTH

        # x-coordinate along camera plane, from -1 through 0 and on to 1
        camera_x = (2 * x_ratio) - 1

        # The current ray is the sum of the player direction and the x-coordinate along camera plane
        return player.direction + player.camera_plane * camera_x


    def get_distance_delta(self, ray_direction):
        """length of ray from one x or y-side to next x or y-side"""
        # see https://gamedev.stackexchange.com/q/45013 for a better explanation.

        # calculate how the ratios of 1 to the x and y components
        # that is what number do you need to multiply x or y by to turn them into 1.
        x_ratio = 1 / self._avoid_zero(ray_direction.x)
        y_ratio = 1 / self._avoid_zero(ray_direction.y)

        # create vectors for where x/y has length 1 using these multipliers.
        scaled_x = ray_direction * x_ratio
        scaled_y = ray_direction * y_ratio

        # the length of these vectors represent how far the ray has to travel to move one unit in x or one unit in y.
        # Remember, we can get the length of a vector with the Pythagorean theorem.
        # a*a + b*b = c*c OR
        # x*x + y*y = length * length SO
        # length = sqrt(x*x + y*y)
        distance_delta = Vector2()
        distance_delta.x = scaled_x.length()
        distance_delta.y = scaled_y.length()

        return distance_delta
