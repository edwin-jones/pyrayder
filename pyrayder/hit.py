"""The result of a ray hitting a wall."""

from dataclasses import dataclass

from side import Side


@dataclass(frozen=True)
class Hit:
    """The wall face a ray reached and the information needed to draw its strip."""

    tile: int
    side: Side
    distance: float
    texture_u: float  # Fraction across the wall face
