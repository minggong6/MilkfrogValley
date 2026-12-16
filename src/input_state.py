"""Movement input from SDL's physical state and window keyboard events."""
import pygame


DIRECTIONS = ("up", "down", "left", "right")


class MovementInput:
    def __init__(self):
        self.focused = True
        self.held = set()

    def handle(self, event, active, bindings):
        kind = event.type
        if kind in (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED):
            self.focused = False
            self.held.clear()
        elif kind == pygame.WINDOWFOCUSGAINED:
            self.focused = True
            self.held.clear()
        elif kind == pygame.KEYUP:
            self.held.discard(event.key)
        elif kind == pygame.KEYDOWN and active and self.focused:
            if any(event.key == keys[direction]
                   for keys in bindings for direction in DIRECTIONS):
                self.held.add(event.key)

    def pressed(self, code, physical):
        return self.focused and (code in self.held or bool(physical[code]))

    def sample(self):
        physical = pygame.key.get_pressed()
        return _MovementSnapshot(self, physical)


class _MovementSnapshot:
    def __init__(self, movement, physical):
        self.movement = movement
        self.physical = physical

    def __getitem__(self, code):
        return self.movement.pressed(code, self.physical)
