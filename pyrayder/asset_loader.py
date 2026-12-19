"""This is a helper module to load assets such as textures etc."""

import os
import pygame


def get_textures(texture_folder, filenames=None):
    """A simple way to load game textures from a folder"""

    textures = []

    if filenames is None:
        filenames = sorted(os.listdir(texture_folder))

    for file in filenames:
        if file.endswith(".png"):
            path = os.path.join(texture_folder, file)
            texture = pygame.image.load(path)
            textures.append(texture)

    return textures
