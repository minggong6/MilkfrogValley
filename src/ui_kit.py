"""Shared "cosy parchment" UI kit: the look of the title menu and the
character creator (cream card, wooden rim, folded ribbon title, gold row
highlight), plus text helpers that keep labels optically centred.

Common panels use the same pixel-art frames as the farm and title screen.
"""
import math
import unicodedata
import pygame
from . import wood

# ---- palette --------------------------------------------------------------
WOOD = (146, 75, 36)
WOOD_DK = (80, 45, 32)
CREAM = (250, 238, 212)
CREAM_HI = (255, 250, 238)
WELL = (249, 210, 143)          # recessed parchment: value boxes, list rows, tracks
WELL_LINE = (198, 137, 70)     # thin rules / well outlines
INK = (74, 44, 36)              # main text on parchment
INK_SOFT = (128, 92, 70)        # secondary text
INK_FAINT = (176, 150, 128)     # placeholders / disabled
SPROUT = (92, 150, 70)          # markers, section heads
LEAF = (122, 182, 92)           # progress fills / ON
GOLD_RIM = (190, 100, 41)       # selection rim
HILITE = (255, 205, 99)        # selection band
WARN = (196, 72, 60)
GOLD_TXT = (170, 116, 30)       # gold amounts on parchment
HEART = (228, 128, 150)
RIBBON = (250, 236, 206)
RIBBON_LINE = (196, 140, 100)
RIBBON_TAIL = (179, 88, 41)
P_COL = [(206, 92, 80), (78, 118, 200)]   # player 1 / player 2 accents

CONTINUE_HINT = "SPACE / RETURN  -  continue"

_CACHE = {}
_FONTS = {}


def font(size, bold=False):
    """Cached consolas font (the game's UI face)."""
    key = (size, bold)
    f = _FONTS.get(key)
    if f is None:
        f = _FONTS[key] = pygame.font.SysFont("consolas", size, bold=bold)
    return f


def fit_font(text, maxw, sizes=(20, 18, 16, 14, 13, 12, 11, 10), bold=False):
    """Largest consolas size in ``sizes`` in which ``text`` fits ``maxw``."""
    for s in sizes:
        f = font(s, bold)
        if f.size(text)[0] <= maxw:
            return f
    return font(sizes[-1], bold)


# ---- text -----------------------------------------------------------------
def blit_text(surf, fnt, text, color, pos, align="center"):
    """Blit ``text`` with its capital letters optically centred on ``pos[1]``
    (the line box has room below for descenders, so centring the rendered
    surface puts letters a little high).  ``align``: pos[0] is the text's
    centre / left / right.  Returns the rect actually covered."""
    t = fnt.render(text, True, color)
    cap = fnt.metrics("H")[0][3]
    y = pos[1] - fnt.get_ascent() + (cap + 1) // 2
    if align == "left":
        x = pos[0]
    elif align == "right":
        x = pos[0] - t.get_width()
    else:
        x = pos[0] - t.get_width() // 2
    surf.blit(t, (x, y))
    return pygame.Rect(x, y, t.get_width(), t.get_height())


def outlined(fnt, text, color, outline=(40, 24, 30), px=2):
    """Text surface with a solid outline: readable on any ground (snow, water)."""
    key = ("ol", id(fnt), text, color, outline, px)
    s = _CACHE.get(key)
    if s is not None:
        return s
    body = fnt.render(text, True, color)
    edge = fnt.render(text, True, outline)
    w, h = body.get_width() + px * 2, body.get_height() + px * 2
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for ox in range(-px, px + 1):
        for oy in range(-px, px + 1):
            if ox or oy:
                s.blit(edge, (px + ox, px + oy))
    s.blit(body, (px, px))
    if len(_CACHE) > 600:
        _CACHE.clear()
    _CACHE[key] = s
    return s


# Punctuation should stay with the surrounding word where space permits.
_NO_LINE_START = frozenset("\u3001\u3002\uff0c\uff0e\uff01\uff1f\uff1a\uff1b\u3009\u300b\u300d\u300f\u3011\uff09\uff3d\u2026")
_NO_LINE_END = frozenset("\u3008\u300a\u300c\u300e\u3010\uff08\uff3b")


def _text_units(text):
    """Keep combining accents and variation selectors attached to their base."""
    units = []
    for ch in text:
        if units and (unicodedata.combining(ch) or unicodedata.category(ch) in ("Mn", "Me")
                      or ch == "\u200d" or units[-1].endswith("\u200d")):
            units[-1] += ch
        else:
            units.append(ch)
    return units


def _fit_prefix(fnt, units, maxw, tail=""):
    lo, hi = 0, len(units)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if fnt.size("".join(units[:mid]) + tail)[0] <= maxw:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _break_word(fnt, word, maxw):
    units = _text_units(word)
    at = 0
    while at < len(units):
        width = max(1, _fit_prefix(fnt, units[at:], maxw))
        end = at + width
        if end < len(units):
            while end > at + 1 and (units[end][0] in _NO_LINE_START
                                    or units[end - 1][0] in _NO_LINE_END):
                end -= 1
        yield "".join(units[at:end])
        at = end


def wrap(fnt, text, maxw):
    """Measured wrap: preserve whole words where possible and break long tokens.

    A single grapheme wider than the box remains intact. Other lines fit the
    given width; explicit newlines and empty paragraphs remain intact.
    """
    if maxw <= 0:
        return ["" for _ in str(text).split("\n")]
    out = []
    for para in str(text).split("\n"):
        cur = ""
        for word in para.split(" "):
            trial = word if not cur else cur + " " + word
            if fnt.size(trial)[0] <= maxw:
                cur = trial
                continue
            if cur:
                out.append(cur)
            if fnt.size(word)[0] <= maxw:
                cur = word
            else:
                parts = list(_break_word(fnt, word, maxw))
                out.extend(parts[:-1])
                cur = parts[-1]
        out.append(cur)
    return out


def ellipsize(fnt, text, maxw):
    """Trim to measured width without splitting an accent or overflowing."""
    if maxw <= 0:
        return ""
    if fnt.size(text)[0] <= maxw:
        return text
    tail = "..." if text.isascii() else "\u2026"
    while tail and fnt.size(tail)[0] > maxw:
        tail = tail[:-1]
    if not tail:
        return ""
    units = _text_units(text)
    count = _fit_prefix(fnt, units, maxw, tail)
    return "".join(units[:count]).rstrip() + tail


# ---- surfaces -------------------------------------------------------------
def card_surface(w, h, radius=18):
    """Parchment card with a wooden rim and a soft drop shadow (cached).
    The returned surface is (w + 8, h + 10); blit it at (x - 4, y - 2)."""
    key = ("card", w, h, radius)
    s = _CACHE.get(key)
    if s is None:
        s = pygame.Surface((w + 8, h + 10), pygame.SRCALPHA)
        wood.bevel(s, (7, 9, w, h), (40, 20, 30, 90), 5)
        wood.panel(s, (4, 2, w, h))
        _CACHE[key] = s
    return s


def draw_card(surf, rect, radius=18):
    rect = pygame.Rect(rect)
    surf.blit(card_surface(rect.w, rect.h, radius), (rect.x - 4, rect.y - 2))
    return rect


def dim(surf, alpha=110, color=(30, 20, 40)):
    """Soft full-screen dim behind a modal."""
    key = ("dim", surf.get_size(), alpha, color)
    s = _CACHE.get(key)
    if s is None:
        s = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        s.fill((*color, alpha))
        _CACHE[key] = s
    surf.blit(s, (0, 0))


def ribbon(surf, fnt, title, center, color=INK):
    """The title screen's folded parchment ribbon, centred on ``center``."""
    tw = fnt.size(title)[0]
    rw, rh = tw + 72, fnt.get_height() + 14
    rib = pygame.Rect(0, 0, rw, rh)
    rib.center = center
    ry = rib.y
    for side in (-1, 1):
        if side < 0:
            pts = [(rib.x - 22, ry + 6), (rib.x + 4, ry + 6), (rib.x + 4, ry + rh + 6),
                   (rib.x - 22, ry + rh + 6), (rib.x - 12, ry + rh // 2 + 6)]
        else:
            pts = [(rib.right + 22, ry + 6), (rib.right - 4, ry + 6),
                   (rib.right - 4, ry + rh + 6), (rib.right + 22, ry + rh + 6),
                   (rib.right + 12, ry + rh // 2 + 6)]
        pygame.draw.polygon(surf, RIBBON_TAIL, pts)
    wood.panel(surf, rib, "wood")
    blit_text(surf, fnt, title, color, rib.center)
    return rib


def modal(surf, rect, title=None, title_font=None, dim_alpha=None):
    """Parchment card + (optional) ribbon title straddling its top edge.
    Leave ~40 px of top padding inside ``rect`` for the ribbon."""
    if dim_alpha:
        dim(surf, dim_alpha)
    rect = draw_card(surf, rect)
    if title:
        f = title_font or font(30, True)
        ribbon(surf, f, title, (rect.centerx, rect.y + 2))
    return rect


def well(surf, rect, hot=False, radius=8):
    """Recessed parchment box (value boxes, list rows, input fields)."""
    wood.bevel(surf,rect,GOLD_RIM if hot else WELL_LINE)
    wood.bevel(surf,pygame.Rect(rect).inflate(-4,-4),CREAM_HI if hot else WELL)


def row_cursor(surf, band, t=0.0):
    """Keyboard highlight behind a row: warm band, pulsing rim, sprout marker."""
    band = pygame.Rect(band)
    pulse = 0.5 + 0.5 * math.sin(t * 5)
    pygame.draw.rect(surf, HILITE, band, border_radius=10)
    rim = tuple(int(a + (b - a) * pulse) for a, b in zip(GOLD_RIM, (240, 192, 104)))
    pygame.draw.rect(surf, rim, band, 2, border_radius=10)
    mx, my = band.x + 5, band.centery
    pygame.draw.polygon(surf, SPROUT, [(mx, my - 5), (mx + 6, my), (mx, my + 5)])


def divider(surf, cx, y, half, heart=True):
    """Thin rule, optionally with a little heart in the middle."""
    gap = 14 if heart else 0
    pygame.draw.line(surf, WELL_LINE, (cx - half, y), (cx - gap, y), 2)
    pygame.draw.line(surf, WELL_LINE, (cx + gap, y), (cx + half, y), 2)
    if heart:
        for dx in (-3, 3):
            pygame.draw.circle(surf, HEART, (cx + dx, y - 2), 4)
        pygame.draw.polygon(surf, HEART, [(cx - 7, y - 1), (cx + 7, y - 1), (cx, y + 6)])


def button(surf, rect, label, selected=False, fnt=None, t=0.0):
    """Parchment button with a wooden rim (the title menu's look, static)."""
    rect = pygame.Rect(rect)
    fnt = fnt or font(18, True)
    wood.bevel(surf,rect.move(0,3),WOOD_DK)
    wood.panel(surf,rect,"active" if selected else "paper")
    blit_text(surf, fnt, label, INK if selected else (110, 78, 60), rect.center)
    return rect


def tabs(surf, rects, labels, active, fnt_sizes=(16, 14, 13, 12, 11, 10), t=0.0, *, font_factory=font):
    """A row of parchment tabs; each label shrinks to fit its own tab (and is
    ellipsized as a last resort) so labels never spill into a neighbour."""
    for i, (r, lab) in enumerate(zip(rects, labels)):
        r = pygame.Rect(r)
        on = i == active
        wood.bevel(surf,r,WOOD)
        wood.bevel(surf,r.inflate(-4,-4),HILITE if on else WELL)
        f = font_factory(fnt_sizes[-1], True)
        for size in fnt_sizes:
            f = font_factory(size, True)
            if f.size(lab)[0] <= r.w - 10:
                break
        blit_text(surf, f, ellipsize(f, lab, r.w - 8), INK if on else INK_SOFT, r.center)


def key_pill(surf, key, label, center, accent=None, fnt=None, alpha=235):
    """The one world-prompt style: cream pill with a wooden rim, the key in a
    small inset box, then the action - e.g. [SPACE] Give.  ``center`` is the
    pill's centre; returns its rect (callers can nudge it clear of others)."""
    fnt = fnt or font(14, True)
    ktxt = fnt.render(str(key), True, CREAM_HI)
    ltxt = fnt.render(str(label), True, INK) if label else None
    kw = ktxt.get_width() + 12
    w = kw + (ltxt.get_width() + 18 if ltxt else 8)
    h = max(24, fnt.get_height() + 10)
    r = pygame.Rect(0, 0, w, h)
    r.center = (int(center[0]), int(center[1]))
    pill = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(pill, (*WOOD, alpha), pill.get_rect(), border_radius=h // 2)
    pygame.draw.rect(pill, (*CREAM, alpha), pill.get_rect().inflate(-4, -4), border_radius=h // 2 - 2)
    surf.blit(pill, r.topleft)
    kbox = pygame.Rect(r.x + 5, r.y + 4, kw, h - 8)
    pygame.draw.rect(surf, accent or WOOD, kbox, border_radius=6)
    blit_text(surf, fnt, str(key), CREAM_HI, kbox.center)
    if ltxt:
        blit_text(surf, fnt, str(label), INK, (kbox.right + 8, r.centery), align="left")
    return r


def continue_hint(surf, center, t=0.0, fnt=None, text=CONTINUE_HINT, color=INK_SOFT):
    """The standard 'press to continue' line; pulses gently but stays legible."""
    fnt = fnt or font(15, True)
    a = int(228 + 27 * math.sin(t * 3))          # gentle: never fades out of reach
    s = fnt.render(text, True, color)
    s.set_alpha(a)
    surf.blit(s, (center[0] - s.get_width() // 2, center[1] - s.get_height() // 2))


def pill(surf, rect, fill, outline=None, radius=None, alpha=255):
    """Rounded pill whose fill and outline share the same radius (no square
    corners poking out)."""
    rect = pygame.Rect(rect)
    radius = rect.h // 2 if radius is None else radius
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (*fill[:3], alpha), s.get_rect(), border_radius=radius)
    if outline:
        pygame.draw.rect(s, (*outline[:3], 255), s.get_rect(), 2, border_radius=radius)
    surf.blit(s, rect.topleft)
    return rect


def spread_rects(rects, pad=2, bounds=None):
    """Nudge overlapping rects apart vertically (in place, in list order: later
    ones move up).  Used for floating texts / tags anchored at similar spots."""
    placed = []
    for r in rects:
        moved = True
        guard = 0
        while moved and guard < 40:
            moved = False
            guard += 1
            for p in placed:
                if r.colliderect(p.inflate(pad * 2, pad * 2)):
                    r.bottom = p.top - pad
                    moved = True
        if bounds is not None and r.top < bounds.top:
            r.top = bounds.top
        placed.append(r)
    return rects
