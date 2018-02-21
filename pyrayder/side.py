"""This module defines an enum for marking which side of a wall has been hit"""

from enum import Enum

"""This enum is for marking which side of a wall has been hit"""
class Side(Enum):
    LeftOrRight = 0
    TopOrBottom = 1
