"""Interaction & decorative props: beds/bins/stalls/signposts, the full temple
set (Buddha, chedi, naga, etc.), farm decor and coop barn fittings.

Owner: shared by "World, Areas & Build" (placement) and "Temple/Farm" content
chats. To add a new prop: write a ``*_sprite()`` here and register it in the
``prop_sprite`` dispatcher at the bottom (the one shared seam in this file).
"""
import math
import pygame
from ..settings import TILE
from ._base import _cache, _surf, _dk, _lt, _shade


def bed_sprite():
    if "bed" in _cache:
        return _cache["bed"]
    s = _surf()
    pygame.draw.rect(s, (110, 74, 50), (5, 8, TILE - 10, TILE - 14), border_radius=5)
    pygame.draw.rect(s, (238, 238, 246), (8, 11, TILE - 16, 13), border_radius=3)  # pillow
    pygame.draw.rect(s, (196, 78, 88), (8, 24, TILE - 16, TILE - 34), border_radius=3)  # blanket
    pygame.draw.rect(s, (170, 60, 70), (8, 30, TILE - 16, 4))                          # fold
    _cache["bed"] = s
    return s


def bin_sprite():
    if "bin" in _cache:
        return _cache["bin"]
    s = _surf()
    pygame.draw.rect(s, (104, 72, 44), (7, 17, TILE - 14, TILE - 24), border_radius=4)
    pygame.draw.rect(s, (140, 98, 58), (5, 11, TILE - 10, 9), border_radius=3)   # open lid
    pygame.draw.line(s, (78, 54, 34), (TILE // 2, 21), (TILE // 2, TILE - 9), 2)
    pygame.draw.circle(s, (240, 205, 80), (TILE // 2, 13), 5)                    # coin hint
    pygame.draw.circle(s, (180, 150, 50), (TILE // 2, 13), 5, 1)
    _cache["bin"] = s
    return s


def stall_sprite():
    if "stall" in _cache:
        return _cache["stall"]
    h = TILE + 18
    s = _surf((TILE, h))
    pygame.draw.rect(s, (110, 80, 55), (5, 14, 5, h - 18))          # posts
    pygame.draw.rect(s, (110, 80, 55), (TILE - 10, 14, 5, h - 18))
    pygame.draw.rect(s, (150, 110, 72), (2, h - 18, TILE - 4, 16), border_radius=3)  # counter
    pygame.draw.rect(s, (190, 150, 95), (4, h - 16, TILE - 8, 6))                    # goods
    for i in range(0, TILE - 4, 12):                                # striped awning
        c = (208, 70, 70) if (i // 12) % 2 == 0 else (236, 236, 236)
        pygame.draw.rect(s, c, (2 + i, 2, 12, 16))
    pygame.draw.polygon(s, (150, 40, 40), [(2, 18), (TILE - 2, 18), (TILE - 6, 22), (6, 22)])
    _cache["stall"] = s
    return s


def signpost_sprite():
    if "sign" in _cache:
        return _cache["sign"]
    s = _surf()
    pygame.draw.rect(s, (120, 85, 55), (TILE // 2 - 3, 18, 6, TILE - 20))   # post
    pygame.draw.rect(s, (168, 126, 82), (5, 10, TILE - 10, 18), border_radius=3)  # board
    pygame.draw.rect(s, (110, 80, 52), (5, 10, TILE - 10, 18), 2, border_radius=3)
    _cache["sign"] = s
    return s


def buddha_sprite():
    if "buddha" in _cache:
        return _cache["buddha"]
    s = _surf((TILE, TILE * 2))
    ox, oy = TILE // 2, TILE * 2
    gold, gdk, glt = (228, 190, 96), (188, 150, 64), (244, 222, 150)
    # lotus pedestal
    pygame.draw.rect(s, (170, 120, 150), (6, oy - 16, TILE - 12, 12), border_radius=4)
    for i in range(5):
        pygame.draw.polygon(s, (206, 150, 180),
                            [(8 + i * 8, oy - 6), (12 + i * 8, oy - 16), (16 + i * 8, oy - 6)])
    # crossed-legs base
    pygame.draw.ellipse(s, gold, (8, oy - 34, TILE - 16, 22))
    pygame.draw.ellipse(s, gdk, (8, oy - 34, TILE - 16, 22), 2)
    # body / robe
    pygame.draw.polygon(s, gold, [(ox - 12, oy - 28), (ox + 12, oy - 28),
                                  (ox + 9, oy - 54), (ox - 9, oy - 54)])
    pygame.draw.polygon(s, gdk, [(ox - 12, oy - 28), (ox + 12, oy - 28),
                                 (ox + 9, oy - 54), (ox - 9, oy - 54)], 1)
    pygame.draw.line(s, gdk, (ox, oy - 52), (ox - 7, oy - 30), 1)         # robe fold
    # head + ushnisha (top knot) + halo
    pygame.draw.circle(s, glt, (ox, oy - 64), 18)                          # halo glow
    pygame.draw.circle(s, gold, (ox, oy - 60), 9)
    pygame.draw.circle(s, gdk, (ox, oy - 60), 9, 1)
    pygame.draw.circle(s, gold, (ox, oy - 71), 3)                          # flame finial
    pygame.draw.circle(s, (120, 86, 60), (ox - 3, oy - 61), 1)            # eyes (serene)
    pygame.draw.circle(s, (120, 86, 60), (ox + 3, oy - 61), 1)
    _cache["buddha"] = s
    return s


def incense_sprite():
    if "incense" in _cache:
        return _cache["incense"]
    s = _surf()
    pygame.draw.rect(s, (160, 96, 70), (TILE // 2 - 8, TILE - 16, 16, 10), border_radius=3)  # pot
    pygame.draw.ellipse(s, (120, 70, 50), (TILE // 2 - 8, TILE - 18, 16, 6))
    for dx in (-4, 0, 4):                                                  # sticks
        pygame.draw.line(s, (120, 80, 60), (TILE // 2 + dx, TILE - 14), (TILE // 2 + dx, TILE - 30), 1)
        pygame.draw.circle(s, (240, 120, 60), (TILE // 2 + dx, TILE - 30), 1)
    _cache["incense"] = s
    return s


def candle_sprite():
    if "candle" in _cache:
        return _cache["candle"]
    s = _surf()
    pygame.draw.rect(s, (240, 232, 210), (TILE // 2 - 4, TILE - 24, 8, 18), border_radius=2)  # candle
    pygame.draw.rect(s, (210, 200, 178), (TILE // 2 - 6, TILE - 8, 12, 5), border_radius=2)   # holder
    pygame.draw.polygon(s, (250, 200, 90), [(TILE // 2, TILE - 32), (TILE // 2 - 3, TILE - 25),
                                            (TILE // 2 + 3, TILE - 25)])                       # flame
    pygame.draw.polygon(s, (250, 240, 180), [(TILE // 2, TILE - 29), (TILE // 2 - 1, TILE - 25),
                                             (TILE // 2 + 1, TILE - 25)])
    _cache["candle"] = s
    return s


def lotus_sprite():
    if "lotus" in _cache:
        return _cache["lotus"]
    s = _surf()
    cx, cy = TILE // 2, TILE - 12
    pygame.draw.ellipse(s, (120, 170, 150), (cx - 12, cy + 2, 24, 8))      # leaf pad
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        pygame.draw.polygon(s, (244, 180, 200),
                            [(cx, cy), (cx + math.cos(a) * 5 - 3, cy - 10 + math.sin(a) * 2),
                             (cx + math.cos(a) * 5 + 3, cy - 10 + math.sin(a) * 2)])
    pygame.draw.circle(s, (250, 220, 180), (cx, cy - 4), 3)                # bright centre
    _cache["lotus"] = s
    return s


def bell_sprite():
    if "bell" in _cache:
        return _cache["bell"]
    s = _surf()
    cx = TILE // 2
    pygame.draw.rect(s, (120, 90, 60), (cx - 14, TILE - 36, 28, 4))        # frame beam
    pygame.draw.rect(s, (120, 90, 60), (cx - 12, TILE - 36, 3, 8))
    pygame.draw.rect(s, (120, 90, 60), (cx + 9, TILE - 36, 3, 8))
    pygame.draw.polygon(s, (196, 150, 70), [(cx - 9, TILE - 12), (cx + 9, TILE - 12),
                                            (cx + 7, TILE - 28), (cx - 7, TILE - 28)])  # bell body
    pygame.draw.ellipse(s, (170, 126, 56), (cx - 9, TILE - 14, 18, 6))
    pygame.draw.circle(s, (150, 110, 50), (cx, TILE - 28), 3)              # crown
    _cache["bell"] = s
    return s


def temple_gate_sprite():
    if "temple_gate" in _cache:
        return _cache["temple_gate"]
    s = _surf((TILE, TILE + 16))
    h = TILE + 16
    red, rdk, gold = (190, 74, 62), (150, 52, 44), (224, 168, 78)
    pygame.draw.rect(s, red, (6, 14, 6, h - 16))                           # pillars
    pygame.draw.rect(s, red, (TILE - 12, 14, 6, h - 16))
    pygame.draw.rect(s, gold, (2, 8, TILE - 4, 8), border_radius=2)        # lintel
    pygame.draw.polygon(s, red, [(0, 8), (TILE, 8), (TILE - 6, 0), (6, 0)])  # upturned roof
    pygame.draw.polygon(s, rdk, [(0, 8), (TILE, 8), (TILE - 6, 0), (6, 0)], 1)
    _cache["temple_gate"] = s
    return s


def donation_box_sprite():
    if "donation_box" in _cache:
        return _cache["donation_box"]
    s = _surf()
    wood, wdk, gold = (150, 104, 60), (110, 76, 44), (240, 205, 90)
    pygame.draw.rect(s, wood, (8, TILE - 26, TILE - 16, 20), border_radius=3)     # box body
    pygame.draw.rect(s, wdk, (8, TILE - 26, TILE - 16, 20), 2, border_radius=3)
    pygame.draw.rect(s, wdk, (TILE // 2 - 7, TILE - 23, 14, 3), border_radius=1)   # coin slot
    pygame.draw.line(s, (90, 62, 36), (8, TILE - 16), (TILE - 8, TILE - 16), 1)    # plank seam
    pygame.draw.circle(s, gold, (TILE // 2, TILE - 30), 4)                          # coin going in
    pygame.draw.circle(s, (200, 160, 60), (TILE // 2, TILE - 30), 4, 1)
    pygame.draw.line(s, (210, 170, 70), (TILE // 2 - 6, TILE - 12), (TILE // 2 - 6, TILE - 9), 1)
    _cache["donation_box"] = s
    return s


def chedi_sprite():
    if "chedi" in _cache:
        return _cache["chedi"]
    s = _surf((TILE, TILE * 2)); cx, oy = TILE // 2, TILE * 2
    gold, gdk, glt = (236, 198, 96), (196, 158, 64), (250, 228, 150)
    pygame.draw.rect(s, gold, (cx - 16, oy - 16, 32, 14), border_radius=2)        # square base
    pygame.draw.rect(s, gdk, (cx - 16, oy - 16, 32, 14), 1, border_radius=2)
    pygame.draw.rect(s, gold, (cx - 12, oy - 26, 24, 12), border_radius=2)        # 2nd tier
    pygame.draw.polygon(s, glt, [(cx - 13, oy - 26), (cx + 13, oy - 26),          # bell dome
                                 (cx + 8, oy - 46), (cx - 8, oy - 46)])
    pygame.draw.polygon(s, gdk, [(cx - 13, oy - 26), (cx + 13, oy - 26),
                                 (cx + 8, oy - 46), (cx - 8, oy - 46)], 1)
    for i, rr in enumerate((7, 5, 3)):                                            # spire rings
        pygame.draw.circle(s, gold, (cx, oy - 48 - i * 6), rr)
    pygame.draw.line(s, glt, (cx, oy - 66), (cx, oy - 78), 2)                     # finial
    pygame.draw.circle(s, (255, 244, 196), (cx, oy - 79), 2)
    _cache["chedi"] = s
    return s


def naga_sprite():
    if "naga" in _cache:
        return _cache["naga"]
    s = _surf()
    green, gdk, gold = (96, 168, 120), (60, 120, 84), (226, 190, 96)
    pts = [(6, TILE - 6), (10, TILE - 18), (20, TILE - 22), (24, TILE - 12)]      # arching body
    pygame.draw.lines(s, green, False, pts, 5)
    pygame.draw.lines(s, gdk, False, pts, 1)
    head = (28, TILE - 12)                                                        # raised head
    pygame.draw.circle(s, green, head, 6)
    pygame.draw.circle(s, gdk, head, 6, 1)
    pygame.draw.polygon(s, gold, [(head[0] + 2, head[1] - 6), (head[0] + 7, head[1] - 12),
                                  (head[0] + 4, head[1] - 4)])                    # crest
    pygame.draw.circle(s, (40, 30, 30), (head[0] + 2, head[1] - 1), 1)           # eye
    pygame.draw.line(s, (210, 80, 80), (head[0] + 5, head[1] + 2), (head[0] + 9, head[1] + 3), 1)
    _cache["naga"] = s
    return s


def tung_sprite():
    if "tung" in _cache:
        return _cache["tung"]
    s = _surf((TILE, TILE + 20)); cx = TILE // 2
    pygame.draw.rect(s, (120, 90, 60), (cx - 14, 2, 28, 3))                        # cross bar
    for dx, col in ((-8, (208, 92, 96)), (0, (236, 206, 110)), (8, (96, 150, 200))):
        x = cx + dx
        for k in range(5):                                                        # tasselled banner
            yy = 6 + k * 11
            w = 7 - k
            pygame.draw.rect(s, col, (x - w // 2, yy, w, 9))
            pygame.draw.rect(s, _dk(col, 0.7), (x - w // 2, yy, w, 9), 1)
        pygame.draw.line(s, _dk(col, 0.7), (x, 61), (x, 67), 1)
    _cache["tung"] = s
    return s


def bodhi_sprite():
    if "bodhi" in _cache:
        return _cache["bodhi"]
    s = _surf((TILE, TILE * 2)); cx, oy = TILE // 2, TILE * 2
    pygame.draw.rect(s, (120, 92, 64), (cx - 4, oy - 30, 8, 28))                   # trunk
    pygame.draw.line(s, (100, 76, 52), (cx, oy - 24), (cx - 10, oy - 34), 2)
    pygame.draw.line(s, (100, 76, 52), (cx, oy - 24), (cx + 10, oy - 34), 2)
    for dx, dy, r in ((0, -44, 18), (-13, -36, 12), (13, -36, 12), (0, -30, 13)):  # heart-leaf canopy
        pygame.draw.circle(s, (86, 162, 96), (cx + dx, oy + dy), r)
    for dx, dy, r in ((-6, -48, 7), (8, -44, 7), (0, -52, 6)):
        pygame.draw.circle(s, (120, 196, 120), (cx + dx, oy + dy), r)
    _cache["bodhi"] = s
    return s


def chatra_sprite():
    if "chatra" in _cache:
        return _cache["chatra"]
    s = _surf((TILE, TILE + 24)); cx = TILE // 2
    gold, gdk = (236, 200, 96), (196, 158, 64)
    pygame.draw.line(s, (150, 120, 70), (cx, 18), (cx, TILE + 22), 2)              # pole
    for i, (yy, w) in enumerate(((20, 9), (28, 13), (37, 17))):                    # tiered canopy
        pygame.draw.polygon(s, gold, [(cx - w, yy + 6), (cx + w, yy + 6), (cx, yy - 4)])
        pygame.draw.polygon(s, gdk, [(cx - w, yy + 6), (cx + w, yy + 6), (cx, yy - 4)], 1)
    pygame.draw.circle(s, (250, 228, 150), (cx, 14), 2)                            # finial
    _cache["chatra"] = s
    return s


def offering_bowl_sprite():
    if "offering_bowl" in _cache:
        return _cache["offering_bowl"]
    s = _surf(); cx = TILE // 2
    pygame.draw.rect(s, (180, 140, 80), (cx - 6, TILE - 10, 12, 5), border_radius=2)   # pedestal
    pygame.draw.ellipse(s, (210, 178, 110), (cx - 10, TILE - 22, 20, 14))             # gold bowl
    pygame.draw.ellipse(s, (170, 136, 70), (cx - 10, TILE - 22, 20, 14), 1)
    pygame.draw.circle(s, (228, 96, 110), (cx - 3, TILE - 17), 3)                      # fruit
    pygame.draw.circle(s, (236, 196, 96), (cx + 3, TILE - 16), 3)
    pygame.draw.circle(s, (150, 196, 120), (cx, TILE - 20), 2)
    _cache["offering_bowl"] = s
    return s


def collector_sprite():
    if "collector" in _cache:
        return _cache["collector"]
    s = _surf((TILE, TILE + 10)); cx = TILE // 2; oy = TILE + 10
    body, dk, steel = (150, 156, 168), (104, 110, 124), (196, 202, 214)
    pygame.draw.polygon(s, steel, [(8, oy - 30), (TILE - 8, oy - 30),                  # funnel hopper
                                   (TILE - 16, oy - 16), (16, oy - 16)])
    pygame.draw.polygon(s, dk, [(8, oy - 30), (TILE - 8, oy - 30),
                                (TILE - 16, oy - 16), (16, oy - 16)], 1)
    pygame.draw.rect(s, body, (14, oy - 18, TILE - 28, 14), border_radius=2)           # collection box
    pygame.draw.rect(s, dk, (14, oy - 18, TILE - 28, 14), 1, border_radius=2)
    pygame.draw.circle(s, (250, 246, 232), (cx - 4, oy - 11), 3)                       # egg
    pygame.draw.rect(s, (244, 246, 250), (cx + 2, oy - 14, 5, 8), border_radius=1)     # milk
    pygame.draw.rect(s, (120, 170, 215), (cx + 2, oy - 14, 5, 3), border_radius=1)
    pygame.draw.rect(s, (210, 170, 70), (cx - 10, oy - 34, 20, 5), border_radius=2)    # gold rim chute
    _cache["collector"] = s
    return s


def scarecrow_sprite():
    """A patched, floppy-hatted field scarecrow on a wooden post."""
    if "scarecrow" in _cache:
        return _cache["scarecrow"]
    s = _surf((TILE, TILE + 16))
    cx = TILE // 2
    oy = TILE + 16
    pygame.draw.ellipse(s, (68, 48, 36, 70), (10, 57, 28, 8))
    wood_o, wood_d, wood_m, wood_l = (78, 50, 32), (112, 76, 46), (152, 106, 62), (190, 142, 90)
    shirt_o, shirt_d, shirt_m = (84, 38, 42), (140, 60, 58), (188, 88, 80)
    shirt_l, shirt_h = (228, 126, 108), (246, 168, 142)
    plaid = (244, 204, 160)
    straw_o, straw_d, straw_m = (146, 106, 52), (190, 146, 74), (224, 182, 98)
    straw_l, straw_h = (246, 212, 132), (255, 236, 174)
    head_o, head_d, head_m = (108, 78, 46), (166, 128, 80), (210, 172, 112)
    head_l, head_h = (236, 204, 146), (252, 228, 178)
    # wooden post and arm bar
    pygame.draw.rect(s, wood_o, (21, 23, 7, 40))
    pygame.draw.rect(s, wood_d, (22, 24, 5, 38))
    pygame.draw.line(s, wood_l, (23, 27), (23, 59), 1)
    pygame.draw.line(s, wood_m, (25, 26), (25, 58), 1)
    pygame.draw.rect(s, wood_o, (2, 31, 44, 6), border_radius=2)
    pygame.draw.rect(s, wood_d, (3, 32, 42, 4), border_radius=2)
    pygame.draw.line(s, wood_l, (6, 32), (40, 32), 1)
    # sleeves
    for sx in (4, 28):
        pygame.draw.rect(s, shirt_o, (sx, 30, 16, 10), border_radius=4)
        pygame.draw.rect(s, shirt_m, (sx + 1, 31, 14, 8), border_radius=3)
        pygame.draw.line(s, shirt_l, (sx + 3, 33), (sx + 13, 33), 1)
        pygame.draw.line(s, shirt_d, (sx + 2, 38), (sx + 12, 38), 1)
        pygame.draw.line(s, plaid, (sx + 6, 31), (sx + 6, 39), 1)
        pygame.draw.line(s, plaid, (sx + 12, 31), (sx + 12, 39), 1)
    # ragged shirt hanging from the shoulders
    body = [(14, 28), (34, 28), (36, 42), (33, 47), (29, 44), (26, 48),
            (22, 45), (18, 48), (14, 44), (12, 42)]
    pygame.draw.polygon(s, shirt_m, body)
    pygame.draw.line(s, shirt_l, (16, 30), (13, 41), 2)
    pygame.draw.polygon(s, shirt_d, [(31, 30), (35, 30), (36, 42), (33, 46),
                                     (30, 44), (32, 38)])
    for x in (19, 24, 29):
        pygame.draw.line(s, plaid, (x, 29), (x, 43), 1)
    for y in (34, 39, 43):
        pygame.draw.line(s, plaid, (14, y), (34, y), 1)
    pygame.draw.polygon(s, shirt_o, body, 2)
    # blue patch with cream stitches
    pygame.draw.rect(s, (78, 108, 150), (27, 36, 7, 7), border_radius=1)
    pygame.draw.rect(s, (126, 160, 198), (28, 37, 5, 5), border_radius=1)
    for x, y in ((27, 35), (33, 35), (27, 43), (33, 43)):
        s.set_at((x, y), (244, 226, 184))
    # a rope belt and knot
    pygame.draw.line(s, (152, 110, 58), (13, 41), (35, 41), 2)
    pygame.draw.line(s, (214, 174, 104), (14, 40), (34, 40), 1)
    pygame.draw.circle(s, (152, 110, 58), (31, 42), 2)
    pygame.draw.line(s, (152, 110, 58), (31, 43), (34, 48), 1)
    # straw at the cuffs, waist and neck
    for sx, direction in ((4, -1), (44, 1)):
        for k in range(4):
            y0 = 32 + k * 2
            x1 = max(0, min(47, sx + direction * (4 + (k % 2))))
            pygame.draw.line(s, straw_o, (sx, y0), (x1, y0 + 2), 2)
            pygame.draw.line(s, straw_m, (sx, y0), (x1, y0 + 2), 1)
        pygame.draw.line(s, straw_l, (sx + direction * 2, 33), (sx + direction * 3, 36), 1)
    for x, x2 in ((18, 15), (22, 21), (26, 27), (30, 33)):
        pygame.draw.line(s, straw_o, (x, 46), (x2, 51), 2)
        pygame.draw.line(s, straw_m, (x, 46), (x2, 51), 1)
    for k, (x1, y1, x2, y2) in enumerate(((17, 25, 15, 28), (21, 27, 20, 30),
                                          (27, 27, 28, 30), (31, 25, 33, 28))):
        pygame.draw.line(s, straw_o, (x1, y1), (x2, y2), 2)
        pygame.draw.line(s, straw_m, (x1, y1), (x2, y2), 1)
    # burlap head
    pygame.draw.ellipse(s, head_o, (14, 10, 20, 19))
    pygame.draw.ellipse(s, head_m, (15, 11, 18, 17))
    pygame.draw.ellipse(s, head_l, (17, 12, 9, 5))
    pygame.draw.ellipse(s, head_d, (22, 21, 10, 6))
    # button eyes, carrot nose and stitched smile
    for i, ex in enumerate((20, 28)):
        pygame.draw.circle(s, (52, 40, 44), (ex, 19), 3)
        pygame.draw.circle(s, (72, 58, 62) if i == 0 else (122, 78, 48), (ex, 19), 2)
        s.set_at((ex, 19), (248, 232, 196))
        s.set_at((ex - 1, 18), (248, 232, 196))
    pygame.draw.polygon(s, (126, 76, 38), [(24, 20), (22, 25), (26, 25)])
    pygame.draw.polygon(s, (236, 150, 72), [(24, 21), (23, 24), (25, 24)])
    pygame.draw.lines(s, (94, 62, 42), False, [(19, 25), (24, 28), (29, 25)], 1)
    for x in (20, 22, 26, 28):
        pygame.draw.line(s, (94, 62, 42), (x, 26), (x, 27), 1)
    s.set_at((17, 23), (230, 156, 136))
    s.set_at((31, 23), (230, 156, 136))
    # floppy straw hat
    brim = pygame.Rect(7, 10, 34, 9)
    pygame.draw.ellipse(s, straw_o, brim)
    pygame.draw.ellipse(s, straw_m, (8, 11, 32, 7))
    pygame.draw.arc(s, straw_h, (9, 11, 28, 7), 0.2, 2.8, 1)
    cap = [(15, 13), (14, 7), (18, 2), (24, 1), (29, 3), (32, 8), (33, 13)]
    pygame.draw.polygon(s, straw_m, cap)
    pygame.draw.polygon(s, straw_o, cap, 2)
    pygame.draw.polygon(s, straw_l, [(17, 11), (16, 7), (19, 4), (24, 3),
                                     (28, 5), (30, 9), (31, 11)])
    for x in (19, 23, 27):
        pygame.draw.line(s, straw_d, (x, 5), (x - 1, 11), 1)
    pygame.draw.line(s, straw_h, (21, 2), (25, 1), 1)
    pygame.draw.rect(s, (150, 60, 60), (15, 9, 18, 3), border_radius=1)
    pygame.draw.line(s, (212, 110, 100), (16, 10), (31, 10), 1)
    for x, y in ((31, 10), (32, 9), (31, 8), (30, 9)):
        s.set_at((x, y), (250, 226, 140))
    s.set_at((31, 9), (200, 122, 68))
    for x1, y1, x2, y2 in ((12, 12, 10, 15), (35, 12, 37, 15), (15, 6, 12, 5),
                           (30, 3, 33, 2)):
        pygame.draw.line(s, straw_l, (x1, y1), (x2, y2), 1)
    _cache["scarecrow"] = s
    return s


def flowerbed_sprite():
    if "flowerbed" in _cache:
        return _cache["flowerbed"]
    s = _surf()
    pygame.draw.rect(s, (150, 110, 72), (4, TILE - 18, TILE - 8, 14), border_radius=3)  # soil bed
    pygame.draw.rect(s, (118, 84, 54), (4, TILE - 18, TILE - 8, 14), 1, border_radius=3)
    cols = [(238, 120, 140), (244, 206, 96), (170, 140, 224), (236, 150, 200)]
    spots = [(11, TILE - 14), (20, TILE - 9), (29, TILE - 14), (37, TILE - 10), (15, TILE - 6)]
    for i, (fx, fy) in enumerate(spots):
        c = cols[i % len(cols)]
        for a in range(0, 360, 72):
            rad = math.radians(a)
            pygame.draw.circle(s, c, (fx + int(math.cos(rad) * 2), fy + int(math.sin(rad) * 2)), 2)
        pygame.draw.circle(s, (255, 244, 200), (fx, fy), 1)
    _cache["flowerbed"] = s
    return s


def windmill_sprite():
    if "windmill" in _cache:
        return _cache["windmill"]
    s = _surf((TILE, TILE * 2)); cx, oy = TILE // 2, TILE * 2
    pygame.draw.polygon(s, (208, 196, 170), [(cx - 9, oy - 4), (cx + 9, oy - 4),        # tapered tower
                                             (cx + 6, oy - 40), (cx - 6, oy - 40)])
    pygame.draw.polygon(s, (150, 138, 116), [(cx - 9, oy - 4), (cx + 9, oy - 4),
                                             (cx + 6, oy - 40), (cx - 6, oy - 40)], 1)
    pygame.draw.polygon(s, (150, 80, 70), [(cx - 8, oy - 40), (cx + 8, oy - 40), (cx, oy - 50)])  # cap
    hub = (cx, oy - 42)
    for a in (0, 90, 180, 270):                                                        # 4 sail blades
        rad = math.radians(a)
        ex, ey = cx + int(math.cos(rad) * 16), (oy - 42) + int(math.sin(rad) * 16)
        pygame.draw.line(s, (120, 92, 64), hub, (ex, ey), 2)
        px, py = int(math.cos(rad + 1.57) * 4), int(math.sin(rad + 1.57) * 4)
        pygame.draw.polygon(s, (236, 232, 220), [hub, (ex, ey), (ex + px, ey + py)])
    pygame.draw.circle(s, (90, 70, 50), hub, 2)
    _cache["windmill"] = s
    return s


def phra_pratan_sprite():
    """Large principal Buddha (phra pratan) on a tiered altar -- 3 tiles wide."""
    if "phra_pratan" in _cache:
        return _cache["phra_pratan"]
    W = TILE * 3
    # surface is 4 tiles tall so the head, halo and flame finial have headroom and
    # are never clipped at the top edge (figure is bottom-anchored to oy)
    s = _surf((W, TILE * 4)); cx, oy = W // 2, TILE * 4
    gold, gdk, glt = (232, 196, 104), (190, 156, 70), (248, 228, 156)
    stone, stone2 = (210, 198, 172), (226, 214, 188)
    # tiered altar dais
    pygame.draw.rect(s, stone, (16, oy - 24, W - 32, 20), border_radius=3)
    pygame.draw.rect(s, gdk, (16, oy - 24, W - 32, 20), 1, border_radius=3)
    pygame.draw.rect(s, stone2, (30, oy - 40, W - 60, 18), border_radius=3)
    # lotus throne
    pygame.draw.rect(s, gold, (40, oy - 56, W - 80, 18), border_radius=4)
    for i in range(7):
        px = 44 + i * ((W - 88) // 6)
        pygame.draw.polygon(s, glt, [(px, oy - 40), (px + 6, oy - 56), (px + 12, oy - 40)])
    # crossed legs / lap
    pygame.draw.ellipse(s, gold, (cx - 38, oy - 76, 76, 30))
    pygame.draw.ellipse(s, gdk, (cx - 38, oy - 76, 76, 30), 1)
    pygame.draw.line(s, gdk, (cx, oy - 70), (cx, oy - 52), 1)
    # hands resting in lap (meditation mudra)
    pygame.draw.ellipse(s, glt, (cx - 14, oy - 70, 28, 12))
    # robed body
    pygame.draw.polygon(s, gold, [(cx - 30, oy - 70), (cx + 30, oy - 70),
                                  (cx + 20, oy - 118), (cx - 20, oy - 118)])
    pygame.draw.polygon(s, gdk, [(cx - 30, oy - 70), (cx + 30, oy - 70),
                                 (cx + 20, oy - 118), (cx - 20, oy - 118)], 1)
    pygame.draw.line(s, gdk, (cx - 16, oy - 110), (cx - 24, oy - 74), 1)   # robe sash
    pygame.draw.line(s, gdk, (cx + 6, oy - 116), (cx + 18, oy - 74), 1)
    # halo, head + ushnisha + flame finial
    pygame.draw.circle(s, glt, (cx, oy - 132), 30)
    pygame.draw.circle(s, gdk, (cx, oy - 132), 30, 1)
    pygame.draw.circle(s, gold, (cx, oy - 128), 17)
    pygame.draw.circle(s, gdk, (cx, oy - 128), 17, 1)
    pygame.draw.circle(s, gold, (cx, oy - 146), 6)                          # top knot
    pygame.draw.polygon(s, glt, [(cx, oy - 160), (cx - 3, oy - 150), (cx + 3, oy - 150)])  # flame
    pygame.draw.circle(s, (120, 90, 60), (cx - 6, oy - 130), 1)             # serene eyes
    pygame.draw.circle(s, (120, 90, 60), (cx + 6, oy - 130), 1)
    pygame.draw.arc(s, (150, 110, 80), (cx - 7, oy - 126, 14, 8), 3.4, 6.0, 1)  # gentle smile
    _cache["phra_pratan"] = s
    return s


def pillar_sprite():
    """Lacquered temple column with a gold base and capital."""
    if "pillar" in _cache:
        return _cache["pillar"]
    s = _surf((TILE, TILE * 2)); cx, oy = TILE // 2, TILE * 2
    red, rdk, gold = (176, 64, 56), (132, 46, 40), (224, 180, 86)
    pygame.draw.rect(s, gold, (cx - 11, oy - 8, 22, 8), border_radius=2)        # base
    pygame.draw.rect(s, red, (cx - 8, oy - 64, 16, 58), border_radius=2)        # shaft
    pygame.draw.rect(s, rdk, (cx - 8, oy - 64, 16, 58), 1, border_radius=2)
    pygame.draw.line(s, rdk, (cx, oy - 60), (cx, oy - 10), 1)
    pygame.draw.rect(s, gold, (cx - 12, oy - 72, 24, 10), border_radius=2)      # capital
    pygame.draw.polygon(s, gold, [(cx - 12, oy - 72), (cx + 12, oy - 72),       # kanok flare
                                  (cx + 7, oy - 82), (cx - 7, oy - 82)])
    pygame.draw.polygon(s, _dk(gold, 0.8), [(cx - 12, oy - 72), (cx + 12, oy - 72),
                                            (cx + 7, oy - 82), (cx - 7, oy - 82)], 1)
    _cache["pillar"] = s
    return s


def haybale_sprite():
    if "haybale" in _cache:
        return _cache["haybale"]
    s = _surf(); straw, sdk = (226, 196, 110), (196, 162, 78)
    pygame.draw.rect(s, straw, (6, TILE - 26, TILE - 12, 22), border_radius=5)
    pygame.draw.rect(s, sdk, (6, TILE - 26, TILE - 12, 22), 1, border_radius=5)
    for bx in (16, TILE - 18):                                                  # binding twine
        pygame.draw.line(s, sdk, (bx, TILE - 25), (bx, TILE - 5), 2)
    for hx in range(10, TILE - 10, 6):                                          # straw texture
        pygame.draw.line(s, (236, 214, 140), (hx, TILE - 22), (hx + 2, TILE - 9), 1)
    _cache["haybale"] = s
    return s


def trough_sprite():
    if "trough" in _cache:
        return _cache["trough"]
    s = _surf(); wood, wdk = (150, 110, 70), (112, 80, 50)
    pygame.draw.rect(s, wood, (5, TILE - 18, TILE - 10, 12), border_radius=2)
    pygame.draw.rect(s, wdk, (5, TILE - 18, TILE - 10, 12), 2, border_radius=2)
    pygame.draw.rect(s, (120, 184, 214), (9, TILE - 16, TILE - 18, 5), border_radius=1)  # water
    pygame.draw.line(s, (170, 214, 232), (12, TILE - 14), (TILE - 14, TILE - 14), 1)
    _cache["trough"] = s
    return s


# --------------------------------------------------------------------------
# Beach decor (World/Chat 5).  Reference: classic top-down beach scenes -- palms,
# striped parasol, sandcastle, starfish, scallop shells, driftwood, beach ball,
# message-in-a-bottle, surfboard and a little crab.
# --------------------------------------------------------------------------

def palm_sprite():
    """A lush, slightly leaning coconut palm (two tiles tall, bottom anchored)."""
    if "palm" in _cache:
        return _cache["palm"]
    s = _surf((TILE, TILE * 2))
    pygame.draw.ellipse(s, (52, 72, 48, 70), (8, 89, 32, 7))
    # curved, tapering trunk
    centre = [(22, 94), (23, 86), (25, 77), (27, 68), (29, 59),
              (31, 50), (33, 42), (34, 35), (35, 28)]
    widths = [13, 12, 11, 10, 10, 9, 8, 7, 6]
    bark_o, bark_d, bark_m = (66, 44, 30), (104, 72, 46), (146, 102, 64)
    bark_l, bark_h = (184, 134, 84), (216, 172, 112)
    for i in range(len(centre) - 1):
        a, b = centre[i], centre[i + 1]
        pygame.draw.line(s, bark_o, a, b, widths[i] + 3)
        pygame.draw.circle(s, bark_o, a, (widths[i] + 3) // 2)
    for i in range(len(centre) - 1):
        a, b = centre[i], centre[i + 1]
        pygame.draw.line(s, bark_m, a, b, widths[i])
        pygame.draw.circle(s, bark_m, a, widths[i] // 2)
    for i in range(1, len(centre)):
        x, y = centre[i]
        w = widths[i]
        pygame.draw.line(s, bark_l, (x - w // 3, y - 1), (x - w // 3, y + 3), 2)
        pygame.draw.line(s, bark_d, (x + w // 4, y - 2), (x + w // 4, y + 3), 1)
    for y in (84, 76, 68, 60, 52, 44, 36):
        x = 22 + (y - 94) * (35 - 22) / (28 - 94)
        half = 4 if y > 45 else 3
        pygame.draw.line(s, bark_d, (int(x - half), y), (int(x + half), y + 1), 1)
        pygame.draw.line(s, bark_h, (int(x - half + 1), y - 1), (int(x + 2), y), 1)
    for (x1, y1, x2, y2) in ((25, 74, 27, 78), (29, 58, 31, 63), (31, 48, 33, 53),
                             (22, 88, 21, 92)):
        pygame.draw.line(s, bark_d, (x1, y1), (x2, y2), 1)
    crown = (35, 28)
    leaf_specs = [
        # back leaves: (control, tip, half width, fill)
        ((29, 1), (15, 5), 5.2, (48, 112, 66)),
        ((34, 0), (27, 2), 4.7, (48, 112, 66)),
        ((43, 2), (46, 10), 5.0, (52, 120, 70)),
        ((17, 14), (3, 25), 6.0, (62, 138, 80)),
        ((48, 18), (45, 35), 6.0, (62, 138, 80)),
        ((21, 33), (7, 43), 5.8, (78, 154, 88)),
        ((42, 37), (35, 50), 5.8, (78, 154, 88)),
    ]
    leaf_o, leaf_v = (30, 74, 48), (128, 190, 112)
    leaf_l, leaf_hi = (164, 220, 140), (206, 234, 164)

    def draw_leaf(ctrl, tip, half_w, fill):
        n = 12
        pts = []
        for i in range(n + 1):
            t = i / n
            x = (1 - t) ** 2 * crown[0] + 2 * (1 - t) * t * ctrl[0] + t * t * tip[0]
            y = (1 - t) ** 2 * crown[1] + 2 * (1 - t) * t * ctrl[1] + t * t * tip[1]
            pts.append((x, y))
        upper, lower = [], []
        for i, (x, y) in enumerate(pts):
            if i == 0:
                tx, ty = pts[1][0] - x, pts[1][1] - y
            elif i == n:
                tx, ty = x - pts[i - 1][0], y - pts[i - 1][1]
            else:
                tx, ty = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
            length = math.hypot(tx, ty) or 1.0
            nx, ny = -ty / length, tx / length
            t = i / n
            hw = max(0.6, half_w * (math.sin(math.pi * t) ** 0.68))
            upper.append((x + nx * hw, y + ny * hw))
            lower.append((x - nx * hw, y - ny * hw))
        poly = [(int(round(x)), int(round(y))) for x, y in upper + lower[::-1]]
        pygame.draw.polygon(s, fill, poly)
        pygame.draw.polygon(s, leaf_o, poly, 2)
        spine = [(int(round(x)), int(round(y))) for x, y in pts]
        pygame.draw.lines(s, leaf_o, False, spine, 2)
        pygame.draw.lines(s, leaf_l, False, spine, 1)
        # a few short side veins give the broad fronds some feather structure
        for i in (3, 5, 7, 9):
            x, y = spine[i]
            if i < n:
                nx = upper[i][0] - x
                ny = upper[i][1] - y
                pm = (int(x + nx * 0.62), int(y + ny * 0.62))
                pygame.draw.line(s, leaf_hi if i % 2 else leaf_v, (x, y), pm, 1)

    for ctrl, tip, hw, fill in leaf_specs[:3]:
        draw_leaf(ctrl, tip, hw, fill)
    for ctrl, tip, hw, fill in leaf_specs[3:]:
        draw_leaf(ctrl, tip, hw, fill)
    # coconuts hanging in front of the crown
    coco_o, coco_d, coco_m, coco_l = (72, 46, 30), (104, 66, 40), (146, 94, 52), (194, 142, 86)
    for cx0, cy0, r in ((30, 30, 4), (37, 31, 4), (33, 35, 3)):
        pygame.draw.circle(s, coco_o, (cx0, cy0), r + 1)
        pygame.draw.circle(s, coco_m, (cx0, cy0), r)
        pygame.draw.circle(s, coco_l, (cx0 - 1, cy0 - 1), max(1, r - 2))
        pygame.draw.arc(s, coco_d, (cx0 - r, cy0 - r, r * 2, r * 3), 2.6, 5.3, 1)
    pygame.draw.circle(s, leaf_o, crown, 4)
    _cache["palm"] = s
    return s


def parasol_sprite():
    """A proper red-and-cream striped beach umbrella on a white pole."""
    if "parasol" in _cache:
        return _cache["parasol"]
    h = TILE + 26
    s = _surf((TILE, h))
    cx = TILE // 2
    pygame.draw.ellipse(s, (76, 58, 40, 66), (17, 68, 14, 5))
    # pole and a little sand mound where it meets the beach
    pole_o, pole, pole_l, pole_d = (92, 86, 78), (228, 220, 204), (252, 248, 238), (172, 164, 150)
    pygame.draw.line(s, pole_o, (cx, 20), (cx, 70), 5)
    pygame.draw.line(s, pole, (cx, 20), (cx, 70), 3)
    pygame.draw.line(s, pole_l, (cx - 1, 22), (cx - 1, 69), 1)
    pygame.draw.line(s, pole_d, (cx + 1, 22), (cx + 1, 69), 1)
    pygame.draw.ellipse(s, (130, 102, 68, 80), (16, 68, 18, 5))
    pygame.draw.ellipse(s, (204, 170, 114), (18, 67, 14, 4))
    # dome silhouette (half ellipse) and a per-pixel segmented canopy
    cy = 30
    outer = []
    for i in range(25):
        a = math.pi + i * math.pi / 24
        outer.append((int(round(cx + 23 * math.cos(a))),
                      int(round(cy + 26 * math.sin(a)))))
    outer.append((cx - 23, cy))
    pygame.draw.polygon(s, (116, 40, 40), outer)
    apex = (cx, 4)
    ang_left = math.atan2(cy - apex[1], (cx - 22) - apex[0])
    ang_right = math.atan2(cy - apex[1], (cx + 22) - apex[0])
    red = ((224, 84, 82), (248, 138, 126), (176, 50, 58), (255, 168, 150))
    cream = ((250, 240, 216), (255, 252, 238), (208, 188, 156), (255, 255, 244))
    n = 8
    for y in range(4, 31):
        for x in range(TILE):
            if ((x - cx) / 21.0) ** 2 + ((y - cy) / 24.0) ** 2 > 1.0:
                continue
            angle = math.atan2(y - apex[1], x - apex[0])
            t = (ang_left - angle) / (ang_left - ang_right)
            t = max(0.0, min(1.0, t))
            sector = t * n
            idx = int(sector) % n
            frac = sector - math.floor(sector)
            base, light, dark, hi = red if idx % 2 == 0 else cream
            lx, ly = (x - cx) / 21.0, (y - 20) / 18.0
            lum = -0.55 * lx - 0.45 * ly
            c = light if lum > 0.23 else (dark if lum < -0.22 else base)
            if lum > 0.48:
                c = hi
            if frac < 0.036 or frac > 0.964:
                c = dark
            s.set_at((x, y), c)
    # scalloped valance around the rim
    for i in range(8):
        x0 = int(round(2 + i * 5.5))
        c = red if i % 2 == 0 else cream
        pygame.draw.ellipse(s, (116, 40, 40), (x0, 28, 7, 8))
        pygame.draw.ellipse(s, c[0], (x0 + 1, 29, 5, 6))
        pygame.draw.ellipse(s, c[1], (x0 + 2, 30, 2, 3))
    # finial and pole cap
    pygame.draw.line(s, (122, 84, 42), (cx, 0), (cx, 4), 1)
    pygame.draw.circle(s, (84, 64, 42), (cx, 3), 3)
    pygame.draw.circle(s, (246, 210, 104), (cx, 2), 2)
    pygame.draw.circle(s, (255, 240, 170), (cx - 1, 1), 1)
    _cache["parasol"] = s
    return s


def sandcastle_sprite():
    """A detailed little sandcastle with battlements, gate, windows and a pennant."""
    if "sandcastle" in _cache:
        return _cache["sandcastle"]
    s = _surf()
    shadow = (112, 84, 58, 70)
    outline, shade = (132, 96, 62), (176, 138, 88)
    mid, light, hi = (214, 178, 120), (238, 208, 150), (255, 234, 186)
    dark = (154, 116, 72)
    pygame.draw.ellipse(s, shadow, (6, 39, 36, 8))
    pygame.draw.ellipse(s, outline, (3, 34, 42, 12))
    pygame.draw.ellipse(s, mid, (4, 35, 40, 10))
    pygame.draw.ellipse(s, light, (8, 35, 22, 4))
    pygame.draw.ellipse(s, shade, (27, 40, 14, 4))

    def block(x, y, w, h, col=mid, radius=1):
        pygame.draw.rect(s, outline, (x - 1, y - 1, w + 2, h + 2),
                         border_radius=radius + 1)
        pygame.draw.rect(s, col, (x, y, w, h), border_radius=radius)
        if w >= 4:
            pygame.draw.line(s, light, (x + 1, y + 1), (x + w - 2, y + 1), 1)
        if w >= 4 and h >= 6:
            pygame.draw.line(s, dark, (x + 1, y + h - 2), (x + w - 2, y + h - 2), 1)

    # tall rear tower and its battlements
    for mx in (19, 23, 27):
        block(mx, 8, 2, 5, light)
    block(19, 11, 10, 26)
    pygame.draw.rect(s, dark, (23, 15, 2, 4), border_radius=1)
    pygame.draw.rect(s, light, (23, 14, 2, 1))
    # side towers
    for sx0 in (5, 32):
        for mx in (sx0, sx0 + 4, sx0 + 8):
            block(mx, 20, 3, 5, light)
        block(sx0, 23, 11, 15)
        pygame.draw.rect(s, dark, (sx0 + 4, 27, 2, 4), border_radius=1)
        pygame.draw.rect(s, light, (sx0 + 4, 26, 2, 1))
    # front wall with a row of merlons
    for mx in (14, 18, 22, 26, 30):
        block(mx, 20, 3, 5, light)
    block(14, 24, 20, 14)
    # arched gate (a dark hollow with a lighter sand rim)
    pygame.draw.rect(s, outline, (19, 27, 10, 12), border_radius=5)
    pygame.draw.rect(s, (104, 74, 48), (21, 29, 6, 10), border_radius=4)
    pygame.draw.rect(s, dark, (21, 34, 6, 5), border_radius=1)
    pygame.draw.line(s, light, (21, 30), (21, 33), 1)
    # little windows on the side towers
    for wx in (8, 35):
        pygame.draw.rect(s, (112, 80, 52), (wx, 31, 3, 4), border_radius=1)
        pygame.draw.rect(s, light, (wx, 30, 3, 1))
    # flag pole and pennant
    pygame.draw.line(s, (112, 76, 46), (24, 2), (24, 10), 2)
    pygame.draw.polygon(s, (198, 66, 66), [(25, 3), (34, 6), (25, 9)])
    pygame.draw.line(s, (248, 150, 126), (25, 4), (32, 6), 1)
    # carved sand texture and sparkling grains
    for y, xs in ((17, (21, 27)), (22, (7, 35)), (30, (15, 30)), (34, (16, 31))):
        for x in xs:
            pygame.draw.line(s, dark, (x, y), (x + 2, y), 1)
            s.set_at((min(46, x + 3), y - 1), hi)
    for x, y in ((17, 26), (18, 36), (27, 36), (29, 26), (9, 24), (38, 24)):
        s.set_at((x, y), light)
    for x, y in ((12, 35), (28, 22), (21, 13), (34, 34)):
        s.set_at((x, y), dark)
    # a tiny pink shell pressed into the sand at the foot
    pygame.draw.circle(s, (194, 130, 140), (36, 40), 3)
    pygame.draw.circle(s, (250, 214, 208), (36, 39), 2)
    pygame.draw.line(s, (214, 160, 160), (35, 41), (37, 40), 1)
    _cache["sandcastle"] = s
    return s


def starfish_sprite():
    """A plump, bumpy orange starfish resting on the sand."""
    if "starfish" in _cache:
        return _cache["starfish"]
    s = _surf()
    pygame.draw.ellipse(s, (76, 55, 38, 70), (10, 36, 28, 8))
    cx, cy = 24, 25
    arms = []
    for i in range(5):
        ang = math.radians(-90 + i * 72)
        arms.append((cx + math.cos(ang) * 16.5, cy + math.sin(ang) * 16.5))
    outline, dark = (112, 56, 42), (198, 106, 60)
    base, light, cream = (242, 150, 84), (255, 198, 122), (255, 230, 172)
    for tip in arms:                                       # thick outline silhouette
        pygame.draw.line(s, outline, (cx, cy), tip, 12)
        pygame.draw.circle(s, outline, tip, 5)
    pygame.draw.circle(s, outline, (cx, cy), 10)
    for tip in arms:                                       # shadowed right-hand arms
        col = dark if tip[0] > cx + 2 and tip[1] > cy - 4 else base
        pygame.draw.line(s, col, (cx, cy), tip, 9)
        pygame.draw.circle(s, col, tip, 4)
    pygame.draw.circle(s, base, (cx, cy), 8)
    for tip in arms:                                       # top-left highlights
        hx, hy = tip[0] - 1, tip[1] - 2
        pygame.draw.line(s, light, (cx - 1, cy - 2), (hx, hy), 2)
        pygame.draw.circle(s, light, (hx, hy), 1)
    pygame.draw.circle(s, dark, (cx, cy), 4, 1)
    pygame.draw.circle(s, light, (cx - 2, cy - 3), 2)
    for tip in arms:                                       # raised starfish bumps
        for t in (0.34, 0.57, 0.79):
            bx, by = int(cx + (tip[0] - cx) * t), int(cy + (tip[1] - cy) * t)
            col = cream if by < cy + 8 else (255, 206, 134)
            pygame.draw.circle(s, col, (bx, by), 1)
    for pt in ((cx - 6, cy + 3), (cx + 5, cy + 5), (cx + 1, cy - 7)):
        pygame.draw.circle(s, cream, pt, 1)
    _cache["starfish"] = s
    return s


def seashell_sprite():
    """A pink-and-cream ridged scallop shell, fanning open toward the sky."""
    if "seashell" in _cache:
        return _cache["seashell"]
    s = _surf()
    pygame.draw.ellipse(s, (76, 55, 38, 70), (11, 36, 26, 8))
    hinge = (24, 38)
    angles = (-158, -136, -114, -92, -70, -48, -26)
    radii = (17, 19, 21, 22, 21, 19, 17)
    outline, deep = (96, 56, 68), (172, 108, 124)
    base, shade, light, cream = (246, 204, 198), (224, 162, 166), (255, 234, 228), (255, 248, 238)
    tips = []
    for ang, rad in zip(angles, radii):
        rad_a = math.radians(ang)
        tips.append((int(round(hinge[0] + math.cos(rad_a) * rad)),
                     int(round(hinge[1] - 2 + math.sin(rad_a) * rad))))
    for x, y in tips:                                      # outer silhouette of the lobes
        pygame.draw.line(s, outline, (hinge[0], hinge[1] - 2), (x, y), 8)
        pygame.draw.circle(s, outline, (x, y), 4)
    for i, (x, y) in enumerate(tips):                      # scalloped ribs and their shading
        right_side = x > hinge[0] + 2
        col = shade if right_side else base
        if i in (0, 6):
            col = base
        pygame.draw.line(s, col, (hinge[0], hinge[1] - 2), (x, y), 5)
        pygame.draw.circle(s, col, (x, y), 3)
        mx, my = int(hinge[0] + (x - hinge[0]) * 0.68), int(hinge[1] - 2 + (y - (hinge[1] - 2)) * 0.68)
        pygame.draw.line(s, light, (hinge[0], hinge[1] - 4), (mx, my), 1)
    pygame.draw.ellipse(s, base, (18, 28, 12, 12))         # filled centre
    pygame.draw.ellipse(s, outline, (18, 34, 12, 8))       # hinge
    pygame.draw.ellipse(s, shade, (19, 35, 10, 6))
    pygame.draw.line(s, light, (21, 37), (26, 37), 1)
    pygame.draw.circle(s, cream, (21, 31), 2)
    pygame.draw.circle(s, cream, (19, 34), 1)
    pygame.draw.circle(s, (255, 226, 214), (30, 23), 1)
    _cache["seashell"] = s
    return s


def driftwood_sprite():
    """A weathered, sun-bleached log washed up on the shore."""
    if "driftwood" in _cache:
        return _cache["driftwood"]
    s = _surf()
    y = TILE // 2 + 6
    wood, wdk, wl = (170, 156, 138), (138, 124, 108), (200, 188, 170)
    pygame.draw.rect(s, wood, (4, y - 6, TILE - 8, 12), border_radius=6)
    pygame.draw.rect(s, wdk, (4, y - 6, TILE - 8, 12), 1, border_radius=6)
    for gx in range(8, TILE - 10, 7):                                    # grain
        pygame.draw.line(s, wdk, (gx, y - 4), (gx + 4, y + 4), 1)
    pygame.draw.line(s, wl, (8, y - 3), (TILE - 12, y - 3), 1)
    pygame.draw.ellipse(s, _dk(wood, 0.82), (TILE - 13, y - 5, 8, 10))   # cut end rings
    pygame.draw.ellipse(s, wdk, (TILE - 13, y - 5, 8, 10), 1)
    pygame.draw.line(s, wood, (12, y - 5), (6, y - 12), 4)               # broken branch stub
    _cache["driftwood"] = s
    return s


def beach_ball_sprite():
    """A bright striped beach ball."""
    if "beach_ball" in _cache:
        return _cache["beach_ball"]
    s = _surf()
    cx, cy, r = TILE // 2, TILE // 2 + 1, 16
    # soft contact shadow keeps the ball sitting on the warm sand
    pygame.draw.ellipse(s, (54, 43, 38, 64), (9, 35, 30, 8))
    # eight classic gores: four bright colours alternating with cream
    gores = [
        ((226, 76, 82), (252, 150, 140), (176, 48, 58)),      # coral red
        ((242, 232, 208), (255, 251, 236), (190, 178, 156)),  # cream
        ((78, 160, 220), (148, 208, 242), (48, 110, 168)),    # sky blue
        ((242, 232, 208), (255, 251, 236), (190, 178, 156)),
        ((246, 196, 74), (255, 228, 132), (190, 134, 40)),    # sunny yellow
        ((242, 232, 208), (255, 251, 236), (190, 178, 156)),
        ((102, 180, 110), (160, 220, 152), (58, 126, 70)),    # meadow green
        ((242, 232, 208), (255, 251, 236), (190, 178, 156)),
    ]
    outline = (44, 52, 72)
    for y in range(TILE):
        for x in range(TILE):
            dx, dy = x - cx, y - cy
            d2 = dx * dx + dy * dy
            if d2 > (r + 1) * (r + 1):
                continue
            if d2 > r * r:
                s.set_at((x, y), outline)
                continue
            ang = math.atan2(dy, dx)
            a = (ang + math.pi / 2) / (math.pi / 4)
            sector = math.floor(a)
            i = sector % len(gores)
            frac = a - sector
            base, light, dark = gores[i]
            lx, ly = dx / r, dy / r
            lum = -0.52 * lx - 0.68 * ly
            c = base
            if frac < 0.045 or frac > 0.955:            # gore seam
                c = dark
            elif lum > 0.24:
                c = light
            elif lum < -0.36:
                c = dark
            if lx * 0.50 + ly * 0.86 > 0.76:            # shaded lower rim
                c = dark
            s.set_at((x, y), c)
    # curved gloss near the upper-left shoulder
    pygame.draw.ellipse(s, (255, 252, 240), (cx - 9, cy - 10, 8, 5))
    pygame.draw.ellipse(s, (255, 255, 250), (cx - 7, cy - 7, 3, 2))
    # central valve cap
    pygame.draw.circle(s, outline, (cx, cy), 4)
    pygame.draw.circle(s, (246, 242, 226), (cx, cy), 3)
    pygame.draw.circle(s, (176, 164, 142), (cx, cy), 1)
    _cache["beach_ball"] = s
    return s


def message_bottle_sprite():
    """A corked glass bottle with a rolled note inside, lying on the sand."""
    if "message_bottle" in _cache:
        return _cache["message_bottle"]
    s = _surf()
    y = TILE // 2 + 6
    glass, gdk = (150, 200, 176, 230), (110, 162, 140)
    pygame.draw.rect(s, glass, (8, y - 7, TILE - 22, 14), border_radius=6)   # body
    pygame.draw.rect(s, gdk, (8, y - 7, TILE - 22, 14), 1, border_radius=6)
    pygame.draw.rect(s, glass, (TILE - 16, y - 4, 8, 8), border_radius=2)    # neck
    pygame.draw.rect(s, (176, 132, 84), (TILE - 9, y - 4, 5, 8), border_radius=2)  # cork
    pygame.draw.rect(s, (238, 226, 196), (14, y - 4, 12, 8), border_radius=2)  # rolled note
    pygame.draw.line(s, (200, 184, 150), (16, y), (24, y), 1)
    pygame.draw.line(s, (210, 240, 224), (11, y - 5), (11, y + 3), 1)        # glass shine
    _cache["message_bottle"] = s
    return s


def surfboard_sprite():
    """A surfboard stuck upright in the sand."""
    if "surfboard" in _cache:
        return _cache["surfboard"]
    h = TILE + 20
    s = _surf((TILE, h))
    cx = TILE // 2
    board, bdk = (248, 244, 250), (210, 206, 214)
    pts = [(cx, 4), (cx - 9, 28), (cx - 10, h - 18), (cx, h - 6),
           (cx + 10, h - 18), (cx + 9, 28)]
    pygame.draw.polygon(s, board, pts)
    pygame.draw.polygon(s, bdk, pts, 1)
    pygame.draw.line(s, (228, 86, 84), (cx, 8), (cx, h - 10), 3)          # centre stripe
    pygame.draw.line(s, (96, 168, 220), (cx - 5, 16), (cx - 5, h - 22), 2)
    pygame.draw.line(s, (96, 168, 220), (cx + 5, 16), (cx + 5, h - 22), 2)
    pygame.draw.circle(s, bdk, (cx, h - 12), 2)                            # leash plug
    _cache["surfboard"] = s
    return s


def _crab_art(palette, frame=0):
    """Shared, hand-shaded crab drawing.  ``frame`` alternates the legs/claws."""
    outline, dark, mid, light, hi, cream, pupil = palette
    s = _surf()
    cx, cy = TILE // 2, TILE // 2 + 3

    def stroke(a, b, outer=4, inner=2, col=mid, edge=None):
        pygame.draw.line(s, edge or outline, a, b, outer)
        pygame.draw.line(s, col, a, b, inner)

    # soft sand shadow
    pygame.draw.ellipse(s, (46, 36, 32, 72), (8, 37, 32, 7))

    # six jointed walking legs, alternating between two frames
    for sx in (-1, 1):
        for i in range(3):
            nudge = 1 if (i + frame + (0 if sx > 0 else 1)) % 2 else -1
            hip = (cx + sx * 11, 24 + i * 5)
            knee = (cx + sx * (18 + (i == 1)), 22 + i * 6 + nudge)
            foot = (cx + sx * (22 - (i == 2)), 26 + i * 5 + nudge)
            stroke(hip, knee, 4, 2, dark)
            stroke(knee, foot, 3, 1, mid)
            pygame.draw.circle(s, outline, hip, 2)
            pygame.draw.circle(s, dark, hip, 1)
            pygame.draw.circle(s, outline, knee, 2)
            pygame.draw.circle(s, mid, knee, 1)
            pygame.draw.circle(s, outline, foot, 2)
            pygame.draw.circle(s, light, foot, 1)

    # eye stalks rise behind the shell
    eye_y = cy - 15
    for sx in (-1, 1):
        ex = cx + sx * 6
        stroke((cx + sx * 4, cy - 8), (ex, eye_y + 1), 4, 2, dark)

    # rounded shell with a dark rim, under-shade and a lit crown
    pygame.draw.ellipse(s, outline, (cx - 16, cy - 10, 32, 21))
    pygame.draw.ellipse(s, dark, (cx - 15, cy - 9, 30, 19))
    pygame.draw.ellipse(s, mid, (cx - 14, cy - 9, 28, 17))
    pygame.draw.ellipse(s, light, (cx - 12, cy - 8, 20, 10))
    pygame.draw.ellipse(s, hi, (cx - 10, cy - 7, 9, 4))
    pygame.draw.arc(s, dark, (cx - 4, cy + 1, 8, 5), 0.15, 2.95, 1)
    pygame.draw.circle(s, hi, (cx - 9, cy - 5), 1)

    # bright eyes on top of the stalks
    for sx in (-1, 1):
        ex = cx + sx * 6
        pygame.draw.circle(s, outline, (ex, eye_y), 4)
        pygame.draw.circle(s, cream, (ex, eye_y), 3)
        pygame.draw.circle(s, pupil, (ex + 1, eye_y), 2)
        s.set_at((ex + 1, eye_y - 2), (255, 255, 248, 255))
        s.set_at((ex, eye_y - 2), (255, 255, 248, 255))

    # raised pincers, one on each side; the lead claw is a touch larger
    for sx in (-1, 1):
        wrist = (cx + sx * 15, cy - 8)
        shoulder = (cx + sx * 11, cy - 4)
        stroke(shoulder, wrist, 5, 3, mid)
        big = sx > 0
        r = 6 if big else 5
        pygame.draw.circle(s, outline, wrist, r + 1)
        pygame.draw.circle(s, mid, wrist, r)
        pygame.draw.circle(s, light, (wrist[0] - 1, wrist[1] - 2), max(2, r - 3))
        # two separated fingers make a readable pincer notch
        tipx = wrist[0] + sx * (6 if big else 5)
        upper = (tipx, wrist[1] - 4)
        lower = (wrist[0] + sx * (6 if big else 5), wrist[1] + 1)
        stroke((wrist[0] + sx * 2, wrist[1] - 3), upper, 5, 3, light, dark)
        stroke((wrist[0] + sx * 2, wrist[1] + 2), lower, 5, 3, light, dark)
        pygame.draw.circle(s, outline, upper, 2)
        pygame.draw.circle(s, mid, upper, 1)
        pygame.draw.circle(s, outline, lower, 2)
        pygame.draw.circle(s, mid, lower, 1)
    return s


def crab_sprite():
    """A small red shore crab (static beach decoration)."""
    if "crab" in _cache:
        return _cache["crab"]
    red = ((84, 32, 30), (128, 44, 40), (206, 78, 66), (238, 124, 96),
           (255, 196, 160), (250, 248, 232), (26, 30, 32))
    _cache["crab"] = _crab_art(red)
    return _cache["crab"]


def crab(facing=1, frame=0):
    """A small *green* shore crab for the wandering beach critters.

    Core spawns these on ``area.crab_spawns`` tiles and moves them; this is the
    moving-critter art (the static decorative crab is ``crab_sprite``). The
    lead claw is drawn larger, ``frame`` alternates the scuttling legs, and
    ``facing`` (+1 right / -1 left) mirrors the sprite so a crab visibly turns
    around when it changes direction.
    """
    key = ("crab_walk", 1 if facing >= 0 else -1, int(frame) % 2)
    if key in _cache:
        return _cache[key]
    green = ((30, 72, 44), (44, 104, 58), (88, 172, 88), (138, 208, 112),
             (212, 238, 164), (250, 248, 232), (26, 30, 32))
    s = _crab_art(green, int(frame) % 2)
    if facing < 0:
        s = pygame.transform.flip(s, True, False)
    _cache[key] = s
    return s


def beach_towel_sprite():
    """A mint-and-cream striped towel with a fringed edge."""
    return _towel("beach_towel", (246, 238, 216), (72, 170, 168))


def deck_chair_sprite():
    """A striped folding deck/lounge chair, side-on."""
    if "deck_chair" in _cache:
        return _cache["deck_chair"]
    h = TILE + 8
    s = _surf((TILE, h))
    frame, fdk = (180, 142, 96), (140, 104, 66)
    red, white = (228, 120, 96), (244, 240, 230)
    # reclined canvas (a slanted band) + a seat band
    back = [(10, h - 30), (26, h - 40), (30, h - 28), (14, h - 18)]
    seat = [(14, h - 18), (30, h - 28), (40, h - 22), (24, h - 12)]
    pygame.draw.polygon(s, white, back)
    pygame.draw.polygon(s, white, seat)
    for i, quad in enumerate((back, seat)):                  # canvas stripes
        for k in range(1, 4):
            a = (quad[0][0] + (quad[3][0] - quad[0][0]) * k / 4,
                 quad[0][1] + (quad[3][1] - quad[0][1]) * k / 4)
            b = (quad[1][0] + (quad[2][0] - quad[1][0]) * k / 4,
                 quad[1][1] + (quad[2][1] - quad[1][1]) * k / 4)
            pygame.draw.line(s, red, a, b, 2)
    pygame.draw.line(s, fdk, (10, h - 30), (8, h - 6), 3)    # back leg
    pygame.draw.line(s, frame, (30, h - 28), (34, h - 4), 3)  # front leg
    pygame.draw.line(s, frame, (24, h - 12), (40, h - 22), 2)
    _cache["deck_chair"] = s
    return s


def lifebuoy_sprite():
    """A red-and-white life ring hung on a short wooden post."""
    if "lifebuoy" in _cache:
        return _cache["lifebuoy"]
    h = TILE + 18
    s = _surf((TILE, h))
    cx = TILE // 2 - 4
    pygame.draw.rect(s, (150, 112, 72), (cx + 10, 16, 6, h - 20))         # post
    pygame.draw.rect(s, (120, 86, 54), (cx + 10, 16, 6, h - 20), 1)
    ring_c = (cx + 2, 24)
    pygame.draw.circle(s, (232, 84, 80), ring_c, 13)                      # ring
    pygame.draw.circle(s, (244, 244, 248), ring_c, 13, 0)
    pygame.draw.circle(s, (232, 84, 80), ring_c, 13, 5)
    for a in range(0, 360, 90):                                           # white bands
        x = ring_c[0] + int(11 * math.cos(math.radians(a)))
        y = ring_c[1] + int(11 * math.sin(math.radians(a)))
        pygame.draw.circle(s, (244, 244, 248), (x, y), 3)
    pygame.draw.circle(s, (0, 0, 0, 0), ring_c, 7)                        # hollow centre
    s.fill((0, 0, 0, 0), (ring_c[0] - 6, ring_c[1] - 6, 12, 12))
    _cache["lifebuoy"] = s
    return s


def bucket_sprite():
    """A child's sand bucket with a little spade poking out."""
    if "bucket" in _cache:
        return _cache["bucket"]
    s = _surf()
    bx, by = TILE // 2, TILE - 8
    red, rdk = (228, 96, 92), (188, 66, 64)
    pygame.draw.polygon(s, red, [(bx - 9, by - 14), (bx + 9, by - 14),
                                 (bx + 6, by), (bx - 6, by)])              # pail (tapered)
    pygame.draw.polygon(s, rdk, [(bx - 9, by - 14), (bx + 9, by - 14),
                                 (bx + 6, by), (bx - 6, by)], 1)
    pygame.draw.arc(s, (235, 235, 240), (bx - 9, by - 20, 18, 12), 3.3, 6.1, 2)  # handle
    pygame.draw.line(s, (110, 150, 210), (bx + 7, by - 22), (bx + 12, by - 4), 3)   # spade shaft
    pygame.draw.polygon(s, (150, 190, 230), [(bx + 10, by - 6), (bx + 16, by - 8),
                                             (bx + 14, by + 1), (bx + 9, by - 1)])  # spade blade
    _cache["bucket"] = s
    return s


def swim_ring_sprite():
    """A colourful inflatable swim ring lying on the sand."""
    if "swim_ring" in _cache:
        return _cache["swim_ring"]
    s = _surf()
    cx, cy, R = TILE // 2, TILE // 2 + 3, 13
    pink = (240, 120, 150)
    pygame.draw.circle(s, pink, (cx, cy), R)
    white = (246, 246, 250)
    for q in (1, 3):                                     # alternating white quadrants
        a0 = math.radians(q * 90); a1 = math.radians(q * 90 + 90)
        pts = [(cx, cy)]
        for t in range(6):
            a = a0 + (a1 - a0) * t / 5
            pts.append((cx + R * math.cos(a), cy + R * math.sin(a)))
        pygame.draw.polygon(s, white, pts)
    pygame.draw.circle(s, (210, 90, 120), (cx, cy), R, 1)
    pygame.draw.circle(s, (0, 0, 0, 0), (cx, cy), 5)     # transparent inner hole
    pygame.draw.circle(s, (205, 80, 110), (cx, cy), 5, 1)
    _cache["swim_ring"] = s
    return s


def sun_lounger_sprite():
    """A blue padded sun lounger / beach bed."""
    if "sun_lounger" in _cache:
        return _cache["sun_lounger"]
    h = TILE + 6
    s = _surf((TILE, h))
    # palette: warm wooden frame, sky-blue cushion, cream pillow & striped towel
    w_out, w_dk, w_mid, w_lt, w_hi = ((84, 54, 34), (120, 78, 46),
                                      (166, 118, 70), (206, 160, 98), (236, 202, 138))
    b_out, b_dk, b_mid, b_lt, b_hi = ((28, 66, 104), (46, 108, 158),
                                      (78, 154, 208), (126, 194, 232), (188, 224, 244))
    pygame.draw.ellipse(s, (48, 38, 34, 76), (5, h - 9, 38, 8))               # contact shadow
    # legs and the wooden bed frame under the cushions
    for lx in (9, 37):
        pygame.draw.rect(s, w_out, (lx - 1, h - 15, 8, 15), border_radius=2)
        pygame.draw.rect(s, w_dk, (lx, h - 14, 6, 13), border_radius=2)
        pygame.draw.rect(s, w_mid, (lx + 1, h - 13, 2, 11), border_radius=1)
    pygame.draw.rect(s, w_out, (7, h - 24, 36, 9), border_radius=4)
    pygame.draw.rect(s, w_dk, (8, h - 23, 34, 8), border_radius=4)
    pygame.draw.line(s, w_mid, (11, h - 22), (41, h - 22), 1)
    pygame.draw.line(s, w_lt, (12, h - 20), (40, h - 20), 1)
    # backrest frame behind the padded backrest
    back_back = [(3, 15), (16, 12), (26, 32), (14, 40)]
    pygame.draw.polygon(s, w_out, back_back)
    pygame.draw.polygon(s, w_dk, [(5, 17), (15, 15), (23, 31), (14, 37)])
    # raised backrest cushion
    back = [(5, 16), (15, 14), (25, 33), (14, 39)]
    pygame.draw.polygon(s, b_dk, back)
    pygame.draw.polygon(s, b_mid, [(6, 17), (14, 15), (23, 32), (14, 37)])
    pygame.draw.line(s, b_hi, (7, 18), (14, 16), 1)
    pygame.draw.line(s, b_lt, (8, 21), (12, 20), 1)
    pygame.draw.line(s, b_dk, (21, 33), (16, 38), 1)
    for t in (0.34, 0.62):
        x0 = int(9 + (22 - 9) * t)
        y0 = int(20 + (35 - 20) * t)
        x1 = int(16 + (25 - 16) * t)
        y1 = int(18 + (33 - 18) * t)
        pygame.draw.line(s, b_dk, (x0, y0), (x1, y1), 1)
    # seat cushion with a visible padded side
    seat = pygame.Rect(14, h - 26, 32, 13)
    pygame.draw.rect(s, b_out, seat, border_radius=5)
    pygame.draw.rect(s, b_dk, (seat.x + 1, seat.y + 1, seat.w - 2, seat.h - 2),
                     border_radius=4)
    pygame.draw.rect(s, b_mid, (seat.x + 1, seat.y + 1, seat.w - 2, 9),
                     border_radius=4)
    pygame.draw.line(s, b_hi, (seat.x + 3, seat.y + 3), (seat.right - 5, seat.y + 3), 1)
    for sx in (22, 29, 36, 43):
        pygame.draw.line(s, b_dk, (sx, seat.y + 3), (sx, seat.y + 10), 1)
    pygame.draw.line(s, b_lt, (seat.x + 4, seat.y + 8), (seat.right - 6, seat.y + 8), 1)
    pygame.draw.line(s, b_dk, (seat.x + 2, seat.bottom - 2), (seat.right - 4, seat.bottom - 2), 1)
    # plump cream pillow at the head (drawn flat, then tilted to sit on the cushion)
    pill = pygame.Surface((18, 11), pygame.SRCALPHA)
    pygame.draw.rect(pill, (74, 106, 136), (0, 0, 18, 11), border_radius=4)
    pygame.draw.rect(pill, (248, 242, 226), (1, 1, 16, 9), border_radius=3)
    pygame.draw.line(pill, (222, 220, 212), (4, 5), (13, 5), 1)
    pygame.draw.line(pill, (255, 255, 252), (3, 2), (14, 2), 1)
    tilted = pygame.transform.rotate(pill, 18)
    s.blit(tilted, tilted.get_rect(center=(12, 21)))
    # striped towel folded over the foot end
    towel = [(33, h - 26), (43, h - 28), (44, h - 14), (40, h - 7), (35, h - 11), (34, h - 18)]
    pygame.draw.polygon(s, (110, 54, 46), towel)
    pygame.draw.polygon(s, (244, 236, 216), [(34, h - 25), (42, h - 27),
                                             (43, h - 14), (40, h - 9),
                                             (36, h - 12), (35, h - 18)])
    for i, y in enumerate((h - 23, h - 19, h - 15, h - 11)):
        pygame.draw.line(s, (222, 92, 78), (36 + (i % 2), y), (42, y - 2), 1)
    # little sand shadow under the foot of the towel
    pygame.draw.line(s, (122, 98, 72), (34, h - 16), (37, h - 10), 1)
    _cache["sun_lounger"] = s
    return s


def boat_sprite():
    """A little sailboat bobbing on the water."""
    if "boat" in _cache:
        return _cache["boat"]
    h = TILE + 18
    s = _surf((TILE, h))
    cx = TILE // 2
    hull, hdk = (210, 92, 84), (170, 64, 60)
    hull_pts = [(6, h - 16), (TILE - 6, h - 16), (TILE - 12, h - 4), (12, h - 4)]
    pygame.draw.polygon(s, hull, hull_pts)
    pygame.draw.polygon(s, hdk, hull_pts, 1)
    pygame.draw.line(s, (244, 244, 248), (8, h - 14), (TILE - 8, h - 14), 2)  # trim
    pygame.draw.line(s, (140, 100, 64), (cx, h - 16), (cx, 6), 3)             # mast
    pygame.draw.polygon(s, (248, 246, 250), [(cx + 2, 8), (cx + 2, h - 20), (TILE - 8, h - 22)])  # mainsail
    pygame.draw.polygon(s, (210, 214, 224), [(cx + 2, 8), (cx + 2, h - 20), (TILE - 8, h - 22)], 1)
    pygame.draw.polygon(s, (120, 178, 226), [(cx - 2, 12), (cx - 2, h - 20), (10, h - 22)])       # jib
    pygame.draw.polygon(s, (240, 210, 90), [(cx, 6), (cx + 10, 9), (cx, 12)])  # pennant
    _cache["boat"] = s
    return s


def bush_sprite():
    """A small rounded shrub for the dunes/headland."""
    if "bush" in _cache:
        return _cache["bush"]
    s = _surf()
    g, gd, gl = (96, 176, 96), (70, 146, 78), (140, 206, 130)
    base = TILE - 8
    for (dx, dy, r) in ((-8, 0, 9), (8, 0, 9), (0, -4, 11), (0, 2, 9)):
        pygame.draw.circle(s, gd, (TILE // 2 + dx, base + dy), r)
    for (dx, dy, r) in ((-7, -1, 7), (7, -1, 7), (0, -5, 9)):
        pygame.draw.circle(s, g, (TILE // 2 + dx, base + dy), r)
    pygame.draw.circle(s, gl, (TILE // 2 - 2, base - 7), 4)
    pygame.draw.circle(s, (246, 226, 120), (TILE // 2 + 5, base - 3), 2)    # tiny flower
    _cache["bush"] = s
    return s


def _towel(name, base, stripe):
    if name in _cache:
        return _cache[name]
    s = _surf()
    light, dark = _lt(base, 1.18), _dk(base, 0.82)
    edge, fringe = _dk(stripe, 0.76), _lt(base, 1.28)
    tl, tr, bl, br = (12, 10), (44, 12), (5, 36), (38, 40)
    body = [(12, 10), (21, 9), (31, 9), (44, 12), (45, 21), (43, 30),
            (38, 40), (28, 41), (17, 40), (5, 36), (4, 27), (7, 18)]
    sh = _surf()
    pygame.draw.polygon(sh, (64, 48, 38, 58), [(x + 2, y + 3) for x, y in body])
    s.blit(sh, (0, 0))
    pygame.draw.polygon(s, base, body)
    # woven stripes across the cloth (kept just inside the wavy edges)
    for i, t in enumerate((0.14, 0.31, 0.48, 0.65, 0.82)):
        a = (tl[0] + (bl[0] - tl[0]) * t, tl[1] + (bl[1] - tl[1]) * t)
        b = (tr[0] + (br[0] - tr[0]) * t, tr[1] + (br[1] - tr[1]) * t)
        a2, b2 = (a[0] + 2.0, a[1] + 0.4), (b[0] - 2.0, b[1] - 0.4)
        pygame.draw.line(s, stripe, a2, b2, 4 if i % 2 == 0 else 2)
        if i % 2 == 0:
            pygame.draw.line(s, light, (a2[0] + 1, a2[1] - 2),
                             (b2[0] - 1, b2[1] - 2), 1)
    for t in (0.22, 0.39, 0.56, 0.73):
        a = (tl[0] + (bl[0] - tl[0]) * t, tl[1] + (bl[1] - tl[1]) * t)
        b = (tr[0] + (br[0] - tr[0]) * t, tr[1] + (br[1] - tr[1]) * t)
        pygame.draw.line(s, light, (a[0] + 4, a[1] - 1), (b[0] - 4, b[1] - 1), 1)
    # soft edge shading and a lit top border
    pygame.draw.line(s, dark, (18, 38), (36, 39), 2)
    pygame.draw.line(s, dark, (42, 29), (38, 38), 1)
    pygame.draw.line(s, light, (15, 12), (40, 13), 1)
    pygame.draw.polygon(s, edge, body, 2)
    # short fringe threads along both short ends
    for t in (0.16, 0.29, 0.42, 0.55, 0.68, 0.81):
        px = tl[0] + (bl[0] - tl[0]) * t
        py = tl[1] + (bl[1] - tl[1]) * t
        pygame.draw.line(s, fringe, (px, py), (px - 3, py - 0.6), 1)
        qx = tr[0] + (br[0] - tr[0]) * t
        qy = tr[1] + (br[1] - tr[1]) * t
        pygame.draw.line(s, fringe, (qx, qy), (qx + 3, qy + 0.6), 1)
    _cache[name] = s
    return s


def towel_pink_sprite():
    return _towel("towel_pink", (248, 200, 214), (232, 110, 150))


def towel_yellow_sprite():
    return _towel("towel_yellow", (250, 232, 160), (244, 192, 84))


def mist_gate_sprite():
    """The ruined warp gate hidden deep in the forest (-> Mist City): a cracked
    stone arch, one pillar broken, moss creeping over it, with a faint sickly
    green mist shimmering in the opening and dim neon runes.  Eerie-but-pastel,
    2 tiles tall (bottom-anchored)."""
    if "mist_gate" in _cache:
        return _cache["mist_gate"]
    h = TILE * 2
    s = _surf((TILE, h))
    stone, sdk = (152, 154, 164), (112, 114, 126)
    moss, rune = (104, 148, 100), (150, 230, 190)
    # soft mist glow swirling inside the archway (alpha layers)
    pygame.draw.ellipse(s, (140, 200, 170, 80), (8, 20, TILE - 16, h - 36))
    pygame.draw.ellipse(s, (174, 226, 196, 60), (13, 30, TILE - 26, h - 54))
    pygame.draw.ellipse(s, (200, 244, 216, 45), (17, 40, TILE - 34, h - 70))
    # left pillar (intact) and right pillar (snapped shorter)
    pygame.draw.rect(s, stone, (4, 12, 10, h - 16), border_radius=3)
    pygame.draw.rect(s, sdk, (4, 12, 10, h - 16), 1, border_radius=3)
    pygame.draw.rect(s, stone, (TILE - 14, 26, 10, h - 30), border_radius=3)
    pygame.draw.rect(s, sdk, (TILE - 14, 26, 10, h - 30), 1, border_radius=3)
    pygame.draw.polygon(s, sdk, [(TILE - 14, 26), (TILE - 8, 22), (TILE - 4, 26)])  # jagged break
    # broken lintel: only the left half still bridges the arch
    pygame.draw.rect(s, stone, (2, 6, 26, 9), border_radius=3)
    pygame.draw.rect(s, sdk, (2, 6, 26, 9), 1, border_radius=3)
    # the fallen half lies at the foot of the gate
    pygame.draw.rect(s, stone, (TILE - 24, h - 9, 16, 6), border_radius=2)
    pygame.draw.rect(s, sdk, (TILE - 24, h - 9, 16, 6), 1, border_radius=2)
    # cracks + moss reclaiming the stone
    pygame.draw.line(s, sdk, (9, 28), (12, 44), 1)
    pygame.draw.line(s, sdk, (TILE - 9, 38), (TILE - 12, 56), 1)
    for (mx, my, r) in ((6, 14, 3), (11, h - 20, 4), (TILE - 10, 30, 3),
                        (TILE - 18, h - 10, 3), (16, 8, 2)):
        pygame.draw.circle(s, moss, (mx, my), r)
        pygame.draw.circle(s, _dk(moss, 0.8), (mx, my), r, 1)
    # faint neon runes still pulsing on the intact pillar
    for ry in (32, 46, 60, 74):
        pygame.draw.line(s, rune, (7, ry), (11, ry), 1)
    pygame.draw.circle(s, rune, (9, 22), 2, 1)
    _cache["mist_gate"] = s
    return s


# Registry of every prop kind -> sprite factory. SINGLE SOURCE OF TRUTH:
# prop_sprite() dispatches from it and the gallery enumerates it, so adding a
# new prop here is all that's needed for it to render and appear everywhere.
def shore_rock_sprite():
    """A small cluster of coastal rocks + pebbles (about half the size of a mine
    boulder), sitting low in the tile so it grounds at the wet-sand/water edge.
    Grey boulder tones; the lower stones get a darker, damp base."""
    if "shore_rock" in _cache:
        return _cache["shore_rock"]
    s = _surf()
    base, dk, lt, wet = (124, 124, 136), (80, 80, 92), (158, 158, 170), (66, 70, 82)
    # 3 main stones of varying size, clustered toward the bottom of the tile
    for (cx, cy, r) in ((17, 32, 8), (28, 33, 7), (23, 30, 6), (35, 35, 4), (10, 35, 4)):
        pygame.draw.ellipse(s, (0, 0, 0, 70), (cx - r, cy + r - 3, r * 2, r))   # shadow
        pygame.draw.circle(s, dk, (cx, cy + 1), r)
        pygame.draw.circle(s, base, (cx, cy), r)
        pygame.draw.circle(s, lt, (cx - r // 3, cy - r // 3), max(1, r // 3))    # highlight
        pygame.draw.arc(s, wet, (cx - r, cy - r, r * 2, r * 2), 3.5, 6.0, 2)     # damp base
    for (px, py) in ((9, 38), (38, 39), (21, 40), (31, 39), (14, 40)):
        pygame.draw.circle(s, (112, 112, 124), (px, py), 2)                      # pebbles
    _cache["shore_rock"] = s
    return s


def shore_rock_sub_sprite():
    """Submerged version for stones sitting on a water tile: only the top ~45% of
    each rock pokes above the surface, with a white foam ring at the waterline and
    a faint blue wash where it meets the sea -- looks like rocks awash in the surf."""
    if "shore_rock_sub" in _cache:
        return _cache["shore_rock_sub"]
    s = _surf()
    base, dk, lt = (124, 124, 136), (84, 84, 96), (158, 158, 170)
    stones = ((17, 33, 8), (27, 34, 7), (22, 31, 6), (34, 36, 4), (11, 36, 4))
    for (cx, cy, r) in stones:
        cut = cy - r + int(r * 0.95)        # waterline: only the band above shows
        # foam ring + ripple at the waterline around the base
        pygame.draw.ellipse(s, (235, 245, 252, 130), (cx - r - 2, cut - 2, (r + 2) * 2, 6), 1)
        pygame.draw.ellipse(s, (255, 255, 255, 95), (cx - r, cut - 1, r * 2, 4), 1)
        # draw only the cap (clip to the band above the waterline)
        prev = s.get_clip()
        s.set_clip(pygame.Rect(cx - r - 1, cy - r - 1, 2 * r + 2, (cut - (cy - r)) + 1))
        pygame.draw.circle(s, dk, (cx, cy + 1), r)
        pygame.draw.circle(s, base, (cx, cy), r)
        pygame.draw.circle(s, lt, (cx - r // 3, cy - r // 3), max(1, r // 3))
        s.set_clip(prev)
        # faint blue wash on the wet rim where the rock enters the water
        pygame.draw.line(s, (150, 195, 225, 120), (cx - r + 1, cut - 1), (cx + r - 1, cut - 1), 2)
    _cache["shore_rock_sub"] = s
    return s


def cabana_sprite():
    """A striped beach cabana: a canvas roof on two posts with a faint back wall
    and a mat seat inside, open to the front (the sea). Built from the stall
    (posts + striped scalloped awning) and towel (striped mat) techniques."""
    if "cabana" in _cache:
        return _cache["cabana"]
    h = TILE + 18
    s = _surf((TILE, h))
    red, white = (228, 86, 84), (244, 244, 248)        # parasol palette
    frame, frame_d = (150, 118, 86), (120, 92, 64)
    # faint canvas back wall so it reads as a booth (open at the front)
    back = pygame.Surface((TILE - 12, h - 30), pygame.SRCALPHA)
    back.fill((244, 244, 248, 95))
    s.blit(back, (6, 18))
    # two posts (like the stall)
    pygame.draw.rect(s, frame, (5, 16, 5, h - 20))
    pygame.draw.rect(s, frame, (TILE - 10, 16, 5, h - 20))
    pygame.draw.rect(s, frame_d, (5, 16, 2, h - 20))
    pygame.draw.rect(s, frame_d, (TILE - 10, 16, 2, h - 20))
    # striped canvas roof across the top (red/white, like the stall awning)
    for i in range(0, TILE - 4, 12):
        c = red if (i // 12) % 2 == 0 else white
        pygame.draw.rect(s, c, (2 + i, 2, 12, 16))
    # scalloped lower edge of the roof (stall awning trim)
    pygame.draw.polygon(s, (170, 60, 60), [(2, 18), (TILE - 2, 18), (TILE - 6, 22), (6, 22)])
    # a striped mat seat inside (towel logic -- simple horizontal stripes)
    my = h - 18
    base = (250, 232, 160)
    pygame.draw.rect(s, base, (7, my, TILE - 14, 12), border_radius=2)
    for k in range(my + 2, my + 12, 4):
        pygame.draw.line(s, (244, 192, 84), (8, k), (TILE - 8, k), 2)
    pygame.draw.rect(s, _dk(base, 0.8), (7, my, TILE - 14, 12), 1, border_radius=2)
    _cache["cabana"] = s
    return s


PROPS = {"bed": bed_sprite, "bin": bin_sprite, "stall": stall_sprite,
         "sign": signpost_sprite, "buddha": buddha_sprite, "incense": incense_sprite,
         "candle": candle_sprite, "lotus": lotus_sprite, "bell": bell_sprite,
         "temple_gate": temple_gate_sprite, "donation_box": donation_box_sprite,
         "chedi": chedi_sprite, "naga": naga_sprite, "tung": tung_sprite,
         "bodhi": bodhi_sprite, "chatra": chatra_sprite, "offering_bowl": offering_bowl_sprite,
         "collector": collector_sprite, "scarecrow": scarecrow_sprite,
         "flowerbed": flowerbed_sprite, "windmill": windmill_sprite,
         "phra_pratan": phra_pratan_sprite, "pillar": pillar_sprite,
         "haybale": haybale_sprite, "trough": trough_sprite,
         "palm": palm_sprite, "parasol": parasol_sprite, "cabana": cabana_sprite,
         "shore_rock": shore_rock_sprite, "shore_rock_sub": shore_rock_sub_sprite,
         "sandcastle": sandcastle_sprite,
         "starfish": starfish_sprite, "seashell": seashell_sprite,
         "driftwood": driftwood_sprite, "beach_ball": beach_ball_sprite,
         "message_bottle": message_bottle_sprite, "surfboard": surfboard_sprite,
         "crab": crab_sprite, "beach_towel": beach_towel_sprite,
         "deck_chair": deck_chair_sprite, "lifebuoy": lifebuoy_sprite,
         "bucket": bucket_sprite, "swim_ring": swim_ring_sprite,
         "sun_lounger": sun_lounger_sprite, "boat": boat_sprite,
         "bush": bush_sprite, "towel_pink": towel_pink_sprite,
         "towel_yellow": towel_yellow_sprite,
         "mist_gate": mist_gate_sprite}


def register_prop(kind, painter):
    """Extension point: register a new prop sprite. ``painter()`` returns a
    Surface (cache it yourself if it is expensive). The gallery, world render and
    prop_sprite all read PROPS, so the new prop shows up everywhere."""
    PROPS[kind] = painter


def prop_sprite(kind):
    return PROPS.get(kind, signpost_sprite)()
