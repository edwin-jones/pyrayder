"""Translate keyboard input into movement and rotation."""

import pygame

import settings


class KeyboardInputHandler:
    """Handle quit requests and translate held keys into player controls."""

    def handle_input(self, player, world, seconds):
        """Apply one frame of input and return False on Escape or window close."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

        pressed = pygame.key.get_pressed()
        if pressed[pygame.K_ESCAPE]:
            return False

        # Each pressed key counts as 1, so opposite keys cancel each other out.
        forward = pressed[pygame.K_UP] - pressed[pygame.K_DOWN]
        sideways = pressed[pygame.K_d] - pressed[pygame.K_a]
        turn = pressed[pygame.K_LEFT] - pressed[pygame.K_RIGHT]

        # Speeds are per second. Scale by elapsed time so a higher frame
        # rate gives smaller steps and the same overall speed.
        if forward or sideways:
            distance = settings.MOVE_SPEED * seconds
            player.move(world, forward * distance, sideways * distance)
        if turn:
            player.rotate(turn * settings.ROTATION_SPEED * seconds)
        return True
