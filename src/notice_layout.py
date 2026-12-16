"""One screen-space lane for passive world notices."""
from functools import lru_cache

import pygame as pg

TOP = .095
BOTTOM = .47
GAP = 8


class NoticeLane:
    """Stay in the upper-middle band; use a nearby clear slot or omit a card."""

    def __init__(self, viewport, avoid=()):
        self.viewport = pg.Rect(viewport)
        self.reserved = [pg.Rect(r) for r in avoid if r is not None]
        self.top = viewport.top + round(viewport.height * TOP)
        self.bottom = viewport.top + round(viewport.height * BOTTOM)
        self.next = self.top

    def place(self, width, height):
        view = self.viewport
        ideal = view.centerx - width // 2
        drift = min(160, view.width // 8)
        left = max(view.left + GAP, ideal - drift)
        right = min(view.right - GAP - width, ideal + drift)
        bottom = self.bottom - height
        if right < left or bottom < self.top:
            return None

        # A free slot can begin at the centre or immediately beside/below a
        # blocker. Padding also leaves room for shadows and moving world text.
        head = min(self.next, bottom)
        band = pg.Rect(left, self.top, right - left + width, self.bottom - self.top)
        stops = [r.inflate(2 * GAP, 2 * GAP) for r in self.reserved]
        stops = [r for r in stops if band.colliderect(r)]
        xs = {min(max(ideal, left), right), left, right}
        ys = {self.top, head}
        for r in stops:
            xs.update(x for x in (r.left - width, r.right) if left <= x <= right)
            if self.top <= r.bottom <= bottom:
                ys.add(r.bottom)
        # Prefer continuing the existing stack; move sideways a little before
        # moving far down into the farmers' view. Ties need to be deterministic.
        candidates = sorted(((x, y) for x in xs for y in ys),
                            key=lambda p: (3*abs(p[0]-ideal) + 8*abs(p[1]-head),
                                           abs(p[0]-ideal), p[1], p[0]))
        for x, y in candidates:
            rect = pg.Rect(x, y, width, height)
            if rect.collidelist(stops) == -1:
                self.reserved.append(rect)
                self.next = max(self.next, rect.bottom + GAP)
                return rect
        return None


@lru_cache(100)
def message_card(msg, max_width):
    """Keep the farm's Chinese parchment treatment for short action messages."""
    from .farm_hud import message_text
    from .records import wrap_lines
    from .wood import INK, font, panel, text

    face = font(16)
    lines = wrap_lines(face, message_text(msg), max(42, max_width-40), 2)
    w = 40 + max(face.size(line)[0] for line in lines)
    h = 20 + 20*len(lines)
    card = pg.Surface((w, h), pg.SRCALPHA)
    panel(card, card.get_rect(), "paper")
    for i, line in enumerate(lines):
        text(card, line, (w//2, 20+i*20), 16, INK, "center")
    return card
