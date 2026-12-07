"""Small pygame widgets: buttons and the promotion dialog."""

from __future__ import annotations

from typing import Callable, Optional

import pygame

BG = (40, 42, 48)
PANEL = (30, 32, 37)
TEXT = (235, 235, 235)
MUTED = (150, 155, 165)
ACCENT = (98, 153, 36)
BUTTON = (62, 66, 75)
BUTTON_HOVER = (80, 85, 96)
BUTTON_DISABLED = (48, 50, 56)


class Button:
    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        on_click: Callable[[], None],
        selected: Callable[[], bool] = lambda: False,
        enabled: Callable[[], bool] = lambda: True,
    ) -> None:
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self.selected = selected
        self.enabled = enabled

    def handle(self, event: pygame.event.Event) -> bool:
        """Run the action on a left click inside the button; True if handled."""
        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
            and self.enabled()
        ):
            self.on_click()
            return True
        return False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        if not self.enabled():
            color, text_color = BUTTON_DISABLED, MUTED
        elif self.selected():
            color, text_color = ACCENT, TEXT
        elif self.rect.collidepoint(pygame.mouse.get_pos()):
            color, text_color = BUTTON_HOVER, TEXT
        else:
            color, text_color = BUTTON, TEXT
        pygame.draw.rect(surface, color, self.rect, border_radius=6)
        img = font.render(self.label, True, text_color)
        surface.blit(img, img.get_rect(center=self.rect.center))


class PromotionDialog:
    """Asks which piece a pawn promotes to: queen, rook, bishop or knight."""

    CHOICES = ("q", "r", "b", "n")

    def __init__(self, center: tuple[int, int], cell: int, white: bool, pieces) -> None:
        self.white = white
        self.pieces = pieces  # PieceSprites
        self.cell = cell
        width = cell * len(self.CHOICES) + 20
        self.rect = pygame.Rect(0, 0, width, cell + 50)
        self.rect.center = center
        self.cells = [
            pygame.Rect(self.rect.x + 10 + i * cell, self.rect.y + 40, cell, cell)
            for i in range(len(self.CHOICES))
        ]

    def choice_at(self, pos: tuple[int, int]) -> Optional[str]:
        for piece, cell in zip(self.CHOICES, self.cells):
            if cell.collidepoint(pos):
                return piece
        return None

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, PANEL, self.rect, border_radius=8)
        pygame.draw.rect(surface, ACCENT, self.rect, width=2, border_radius=8)
        title = font.render("Promote to:", True, TEXT)
        surface.blit(title, title.get_rect(midtop=(self.rect.centerx, self.rect.y + 10)))
        for piece, cell in zip(self.CHOICES, self.cells):
            if cell.collidepoint(pygame.mouse.get_pos()):
                pygame.draw.rect(surface, BUTTON_HOVER, cell, border_radius=6)
            symbol = piece.upper() if self.white else piece
            self.pieces.draw(surface, symbol, cell)
