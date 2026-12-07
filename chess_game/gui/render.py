"""Board and piece drawing."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional

import pygame

from ..board import FILES, Move

LIGHT = (240, 217, 181)
DARK = (181, 136, 99)
LAST_MOVE = (205, 210, 106, 150)
SELECTED = (106, 160, 80, 170)
TARGET = (20, 85, 30, 110)
CHECK = (220, 40, 40)

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "pieces"

# Solid chess symbols, kept as a fallback if image assets are unavailable.
GLYPHS = {"K": "♚", "Q": "♛", "R": "♜", "B": "♝", "N": "♞", "P": "♟"}
FONT_CANDIDATES = ("dejavusans", "notosanssymbols2", "freeserif", "segoeuisymbol", "applesymbols", "arialunicodems")


def _glyph_font(size: int) -> Optional[pygame.font.Font]:
    """A font that really contains the chess symbols, or None."""
    for name in FONT_CANDIDATES:
        try:
            path = pygame.font.match_font(name)
        except OSError:
            return None
        if not path:
            continue
        font = pygame.font.Font(path, size)
        if all(m is not None for m in font.metrics("".join(GLYPHS.values()))):
            return font
    return None


def _piece_filename(kind: str, white: bool) -> str:
    """Asset filename (e.g. 'wK.png', 'bP.png') for a piece kind and colour."""
    return f"{'w' if white else 'b'}{kind}.png"


class PieceSprites:
    """Pre-rendered piece images for one square size."""

    def __init__(
        self,
        size: int,
        use_glyphs: bool = True,
        assets_dir: Optional[Path] = ASSETS_DIR,
    ) -> None:
        self.size = size
        self.images: dict[str, pygame.Surface] = {}
        self.uses_assets = False
        self.uses_glyphs = False

        if assets_dir is not None and self._load_assets(Path(assets_dir)):
            self.uses_assets = True
            return

        font = _glyph_font(int(size * 0.82)) if use_glyphs else None
        self.uses_glyphs = font is not None
        for kind in GLYPHS:
            for white in (True, False):
                symbol = kind if white else kind.lower()
                self.images[symbol] = self._glyph(font, kind, white) if font else self._fallback(kind, white)

    def _load_assets(self, assets_dir: Path) -> bool:
        """Load and scale all 12 piece PNGs from assets_dir. Returns False if any are missing."""
        loaded: dict[str, pygame.Surface] = {}
        has_display = pygame.display.get_surface() is not None
        for kind in GLYPHS:
            for white in (True, False):
                path = assets_dir / _piece_filename(kind, white)
                if not path.is_file():
                    return False
                try:
                    img = pygame.image.load(str(path))
                except pygame.error:
                    return False
                if has_display:
                    img = img.convert_alpha()
                if img.get_size() != (self.size, self.size):
                    img = pygame.transform.smoothscale(img, (self.size, self.size))
                symbol = kind if white else kind.lower()
                loaded[symbol] = img
        self.images = loaded
        return True

    def _glyph(self, font: pygame.font.Font, kind: str, white: bool) -> pygame.Surface:
        fill = (250, 250, 250) if white else (25, 25, 25)
        edge = (20, 20, 20) if white else (230, 230, 230)
        glyph = GLYPHS[kind]
        body = font.render(glyph, True, fill)
        outline = font.render(glyph, True, edge)
        w = 2 if white else 1
        surf = pygame.Surface((body.get_width() + 2 * w, body.get_height() + 2 * w), pygame.SRCALPHA)
        for dx in (-w, 0, w):
            for dy in (-w, 0, w):
                if dx or dy:
                    surf.blit(outline, (w + dx, w + dy))
        surf.blit(body, (w, w))
        return surf

    def _fallback(self, kind: str, white: bool) -> pygame.Surface:
        s = self.size
        surf = pygame.Surface((s, s), pygame.SRCALPHA)
        fill = (250, 250, 250) if white else (30, 30, 30)
        edge = (20, 20, 20) if white else (230, 230, 230)
        pygame.draw.circle(surf, fill, (s // 2, s // 2), int(s * 0.38))
        pygame.draw.circle(surf, edge, (s // 2, s // 2), int(s * 0.38), width=2)
        font = pygame.font.Font(None, int(s * 0.55))
        img = font.render(kind, True, edge)
        surf.blit(img, img.get_rect(center=(s // 2, s // 2)))
        return surf

    def draw(self, surface: pygame.Surface, symbol: str, rect: pygame.Rect) -> None:
        img = self.images[symbol]
        surface.blit(img, img.get_rect(center=rect.center))


class BoardView:
    """Maps squares to screen positions and draws the board."""

    def __init__(self, origin: tuple[int, int], square_size: int) -> None:
        self.x, self.y = origin
        self.s = square_size
        self.rect = pygame.Rect(self.x, self.y, 8 * square_size, 8 * square_size)
        self.flipped = False
        self.pieces = PieceSprites(square_size)
        self.coord_font = pygame.font.Font(None, max(14, square_size // 4))

    def square_rect(self, sq: int) -> pygame.Rect:
        f, r = sq & 7, sq >> 3
        col, row = (7 - f, r) if self.flipped else (f, 7 - r)
        return pygame.Rect(self.x + col * self.s, self.y + row * self.s, self.s, self.s)

    def square_at(self, pos: tuple[int, int]) -> Optional[int]:
        if not self.rect.collidepoint(pos):
            return None
        col = (pos[0] - self.x) // self.s
        row = (pos[1] - self.y) // self.s
        f, r = (7 - col, row) if self.flipped else (col, 7 - row)
        return r * 8 + f

    def _overlay(self, surface: pygame.Surface, sq: int, rgba) -> None:
        tint = pygame.Surface((self.s, self.s), pygame.SRCALPHA)
        tint.fill(rgba)
        surface.blit(tint, self.square_rect(sq))

    def draw(
        self,
        surface: pygame.Surface,
        squares: list,
        selected: Optional[int] = None,
        targets: Iterable[int] = (),
        last_move: Optional[Move] = None,
        check_sq: Optional[int] = None,
    ) -> None:
        for sq in range(64):
            light = ((sq & 7) + (sq >> 3)) % 2 == 1
            pygame.draw.rect(surface, LIGHT if light else DARK, self.square_rect(sq))
        if last_move is not None:
            self._overlay(surface, last_move.frm, LAST_MOVE)
            self._overlay(surface, last_move.to, LAST_MOVE)
        if selected is not None:
            self._overlay(surface, selected, SELECTED)
        if check_sq is not None:
            rect = self.square_rect(check_sq)
            glow = pygame.Surface((self.s, self.s), pygame.SRCALPHA)
            for i in range(6, 0, -1):
                pygame.draw.circle(glow, (*CHECK, 40 + 25 * (6 - i)), (self.s // 2, self.s // 2), self.s * i // 12)
            surface.blit(glow, rect)
        self._draw_coordinates(surface)
        for sq, p in enumerate(squares):
            if p is not None:
                self.pieces.draw(surface, p, self.square_rect(sq))
        for sq in targets:
            rect = self.square_rect(sq)
            dot = pygame.Surface((self.s, self.s), pygame.SRCALPHA)
            if squares[sq] is None:
                pygame.draw.circle(dot, TARGET, (self.s // 2, self.s // 2), self.s // 7)
            else:
                pygame.draw.circle(dot, TARGET, (self.s // 2, self.s // 2), self.s // 2 - 2, width=max(3, self.s // 14))
            surface.blit(dot, rect)

    def _draw_coordinates(self, surface: pygame.Surface) -> None:
        for i in range(8):
            # Files along the bottom row, ranks along the left column.
            file_sq = (7 - i if self.flipped else i) + (56 if self.flipped else 0)
            rect = self.square_rect(file_sq)
            color = DARK if ((file_sq & 7) + (file_sq >> 3)) % 2 == 1 else LIGHT
            img = self.coord_font.render(FILES[file_sq & 7], True, color)
            surface.blit(img, img.get_rect(bottomright=(rect.right - 3, rect.bottom - 1)))
            rank_sq = ((7 if self.flipped else 0)) + 8 * (i if self.flipped else 7 - i)
            rect = self.square_rect(rank_sq)
            color = DARK if ((rank_sq & 7) + (rank_sq >> 3)) % 2 == 1 else LIGHT
            img = self.coord_font.render(str((rank_sq >> 3) + 1), True, color)
            surface.blit(img, (rect.x + 3, rect.y + 2))
