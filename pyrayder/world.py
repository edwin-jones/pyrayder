"""Grid traversal in world coordinates, independent of the display."""

from math import floor, inf

from hit import Hit
from side import Side


class World:
    """A grid of unit squares shared by movement checks and camera rays.

    Empty tiles are walkable. Sprites occupy space but let rays pass
    through so we can still draw the walls behind them.
    """

    def __init__(self, tiles):
        self.tiles = tiles  # Indexed by x, then y

    def tile_at(self, x, y):
        """Return the tile ID or None outside the map, including negative indices."""
        if 0 <= x < len(self.tiles) and 0 <= y < len(self.tiles[x]):
            return self.tiles[x][y]
        return None

    def can_stand(self, position, radius=0.15):
        """Keep all four corners of the player's footprint in empty cells."""
        return all(
            self.tile_at(floor(position.x + dx), floor(position.y + dy)) == 0
            for dx in (-radius, radius)
            for dy in (-radius, radius)
        )

    def cast(self, origin, direction):
        """Find the first wall along origin + distance * direction.

        With a unit direction, distance is the length along the ray.
        Camera rays have a forward component of one, so distance is
        already the depth needed for projection. Don't normalize them.
        """
        if direction.x == direction.y == 0:
            raise ValueError("A ray needs a nonzero direction")

        # The integer parts locate the starting cell. The fractional parts
        # tell us how far through that cell the ray starts on each axis.
        x, y = floor(origin.x), floor(origin.y)
        step_x, next_x, delta_x = _axis(origin.x, direction.x)
        step_y, next_y, delta_y = _axis(origin.y, direction.y)

        # Digital differential analyser (DDA). Compare the next vertical
        # grid line (next_x) with the next horizontal one (next_y).
        # Cross the nearer line, enter the neighbouring cell and advance
        # only that axis. The other crossing is still ahead of us.
        while True:
            if next_x < next_y:
                distance = next_x
                next_x += delta_x
                x += step_x
                side = Side.LeftOrRight
            else:
                distance = next_y
                next_y += delta_y
                y += step_y
                side = Side.TopOrBottom

            tile = self.tile_at(x, y)
            if tile is None:
                return None
            if 1 <= tile <= 10:
                # On a vertical face x is fixed, so y tells us where the
                # ray landed along the wall. On a horizontal face use x.
                # Keeping just the fraction turns 10.77 into 77% across.
                if side == Side.LeftOrRight:
                    across = origin.y + distance * direction.y
                else:
                    across = origin.x + distance * direction.x
                return Hit(tile, side, distance, across % 1)


def _axis(position, component):
    """Return step, distance to first boundary and spacing between crossings."""
    # A ray parallel to these grid lines never crosses one.
    if component == 0:
        return 0, inf, inf
    # At x = 3.25 the next boundary is 0.75 units to the right or
    # 0.25 to the left. Subsequent boundaries are one unit apart.
    # Divide each gap by the speed along this axis to express both
    # axes in the same units as the distance in World.cast().
    fraction = position - floor(position)
    if component > 0:
        return 1, (1 - fraction) / component, 1 / component
    return -1, fraction / -component, 1 / -component
