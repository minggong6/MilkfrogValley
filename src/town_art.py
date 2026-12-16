"""Town storefronts and shrines, painted at the farm's three-pixel scale."""
from functools import lru_cache
import random

import pygame as pg

from .farm_art import INK, window, blossom
from .wood import text

D = pg.draw
GOLD = "#ffc75a"
PALE = "#fff0b1"
BEAM = "#914427"
RED = "#c13b2d"
SNOW = "#eef7f8"
NAMES = {"Shop": "蛙谷商店", "Quests": "委托所", "Temple": "寺院"}


def _beam(s, x, y, w, h, color=BEAM, shine="#df8744"):
    D.rect(s, INK, (x, y, w, h))
    D.rect(s, color, (x+1, y+1, w-2, h-2))
    D.line(s, shine, (x+1, y+1), (x+1 if h>w else x+w-2, y+h-2 if h>w else y+1))


def _roof(s, x, y, w, rows, colors, winter, rng, curved=False):
    for i in range(rows):
        v = y+i*3
        left = x+(rows-1-i)*2
        right = x+w-1-(rows-1-i)*2
        D.rect(s, INK, (left-1, v, right-left+3, 5))
        for u in range(left, right+1, 5):
            width = min(5, right-u+1)
            fill = rng.choice(colors[1:4])
            D.rect(s, colors[0], (u, v+1, width, 3))
            D.rect(s, fill, (u, v+1, width-1, 2))
            D.rect(s, colors[4], (u, v+1, width-1, 1))
            if winter and (i < 2 or (i == 2 and rng.random()<.25)):
                D.rect(s, SNOW, (u, v, width, 3))
                D.rect(s, "#adc7d4", (u, v+2, width, 1))
    _beam(s, x-1, v+3, w+2, 5, colors[0], GOLD if curved else colors[4])
    if curved:
        for end, sign in ((x, 1), (x+w-1, -1)):
            for j in range(8):
                u = end+sign*j
                lift = (8-j)**2//8
                D.line(s, INK, (u, v-lift), (u, v+6-lift))
                D.line(s, colors[1], (u, v+1-lift), (u, v+4-lift))
                s.set_at((u, v+5-lift), GOLD)
            D.circle(s, GOLD, (end, v-8), 1)


def _door(s, cx, bottom, double=False):
    w = 16 if double else 12
    x, y = cx-w//2, bottom-22
    D.rect(s, INK, (x-2, y-2, w+4, 24), border_top_left_radius=6, border_top_right_radius=6)
    D.rect(s, "#b95f32", (x, y, w, 22), border_top_left_radius=4, border_top_right_radius=4)
    for i in range(x+1, x+w, 3):
        D.line(s, "#88432a", (i, y+4), (i, y+21))
    D.rect(s, INK, (x+1, y+3, w-2, 9))
    D.rect(s, GOLD, (x+2, y+4, w-4, 7))
    D.line(s, INK, (x+1, y+7), (x+w-2, y+7))
    D.line(s, INK, (cx, y+3), (cx, y+21 if double else y+11))
    D.circle(s, PALE, (cx+3, y+15), 1)
    _beam(s, x-3, bottom-2, w+6, 4)


def _planter(s, x, y, width, winter):
    _beam(s, x, y, width, 6)
    for i in range(x+2, x+width-1, 3):
        D.circle(s, "#407036", (i, y-1), 3)
        D.circle(s, "#80b340", (i+1, y-2), 2)
        if winter:
            D.circle(s, SNOW, (i, y-3), 2)
        else:
            blossom(s, i, y-3-i%3, ("#ff8a74", PALE, "#fff4db")[(i//3)%3])


def _store(s, shop, winter, rng):
    w = s.get_width()
    mid = w//2
    roof = (("#23495c", "#26737a", "#388e86", "#368583", "#6ec0a2") if shop else
            ("#713631", "#ae422d", "#c45630", "#d66732", "#ffad56"))
    D.rect(s, INK, (4, 22, w-8, 41))
    D.rect(s, "#ffe4a3" if shop else "#f9ce87", (6, 28, w-12, 33))
    for i in range(32, 60, 5):
        D.line(s, "#e2a061", (6, i), (w-7, i))
        D.line(s, "#fff0be", (6, i+1), (w-7, i+1))
    for x in (6, mid-14, mid+10, w-10):
        _beam(s, x, 30, 4, 31)
    _beam(s, 4, 58, w-8, 5)
    _door(s, mid, 62, shop)
    for x in (12, w-26):
        window(s, x, 40)
    if shop:
        for x in (28, w-42):
            window(s, x, 40)
        _beam(s, w-27, 1, 8, 17)
        _beam(s, w-29, 0, 12, 5)
        _roof(s, 2, 6, w-4, 8, roof, winter, rng)
        for x in (7, mid+15):
            for j in range(6):
                u = x+j*6
                c, shade = (("#ec5e3b", "#ac3929") if j%2 == 0 else ("#fff1b3", "#eba75c"))
                D.rect(s, shade, (u, 30, 6, 10), border_bottom_left_radius=2, border_bottom_right_radius=2)
                D.rect(s, c, (u, 30, 6, 7))
                D.line(s, PALE, (u, 31), (u+5, 31))
        for x in (3, w-20):
            _planter(s, x, 57, 17, winter)
        D.polygon(s, INK, [(mid-18, 21), (mid, 3), (mid+18, 21)])
        D.polygon(s, "#ffda7c", [(mid-14, 20), (mid, 6), (mid+14, 20)])
        for side in (-1, 1):
            for j in range(3):
                D.line(s, "#a65522", (mid, 13+j*3), (mid+side*3, 10+j*3), 2)
    else:
        _roof(s, 2, 6, w-4, 8, roof, winter, rng)
        for x in (3, w-18):
            _planter(s, x, 57, 15, winter)
        for r, color in ((11, INK), (10, GOLD), (9, "#ae5130"), (8, PALE)):
            D.circle(s, color, (mid, 12), r)
        for dx, dy in ((0, -6), (6, 0), (0, 6), (-6, 0)):
            D.circle(s, INK, (mid+dx, 12+dy), 1)
        D.lines(s, INK, False, [(mid-4, 10), (mid, 12), (mid+3, 8)], 2)
        D.circle(s, RED, (mid, 12), 1)


def _temple(s, winter, rng):
    roof = ("#343049", "#424965", "#4b5a78", "#526985", "#8599a4")
    for y in (17, 47):
        D.rect(s, INK, (12, y, 56, 29))
        D.rect(s, "#c6452e", (13, y+1, 54, 27))
        for x in (18, 48):
            _beam(s, x, y+6, 14, 16, "#ffb44b", PALE)
            for j in range(3, 14, 3):
                D.line(s, BEAM, (x+j, y+1), (x+j, y+14))
            D.line(s, BEAM, (x, y+11), (x+13, y+11))
    for x in (10, 29, 47, 65):
        _beam(s, x, 44, 5, 30, RED, "#fc7640")
        _beam(s, x-1, 68, 7, 6, "#746171", "#c79d79")
    for x in (2, 64):
        _planter(s, x, 72, 14, winter)
    for y in range(73, 80, 3):
        D.rect(s, "#87656a", (16-(y-73), y, 48+2*(y-73), 3))
        D.line(s, "#edc797", (16-(y-73), y), (63+(y-73), y))
    _door(s, 40, 72, True)
    _roof(s, 9, 4, 62, 5, roof, winter, rng, True)
    _beam(s, 14, 2, 52, 4, BEAM, GOLD)
    _roof(s, 2, 29, 76, 5, roof, winter, rng, True)
    for x in (8, 71):
        D.line(s, INK, (x, 47), (x, 67))
        D.rect(s, GOLD, (x-3, 49, 7, 13))
        D.rect(s, "#ab2927", (x-4, 50, 9, 11), border_radius=3)
        D.rect(s, "#f6542e", (x-3, 51, 6, 9), border_radius=2)
        D.line(s, "#ffa846", (x-2, 52), (x-2, 56))
        D.rect(s, GOLD, (x-1, 62, 3, 4))


@lru_cache(6)
def facade(name, winter=False):
    w, h = {"Shop": (112, 64), "Quests": (80, 64), "Temple": (80, 80)}[name]
    s = pg.Surface((w, h), pg.SRCALPHA)
    rng = random.Random(103)
    if name == "Temple":
        _temple(s, winter, rng)
    else:
        _store(s, name == "Shop", winter, rng)
    y = {"Shop": 21, "Quests": 24, "Temple": 34}[name]
    width = 10+len(NAMES[name])*7
    x = (w-width)//2
    _beam(s, x-1, y-1, width+2, 14, "#854022", "#ffda72")
    D.rect(s, "#653223", (x+1, y+1, width-2, 10))
    D.rect(s, GOLD, (x, y, width, 12), 1)
    for u in (x+2, x+width-3):
        D.circle(s, GOLD, (u, y+6), 1)
    full = pg.transform.scale_by(s, 3)
    text(full, NAMES[name], (w*3//2, y*3+16), 19, PALE, "center", True)
    return full


@lru_cache(2)
def lamp(winter):
    # Match the night light at 1.2 tiles above the post's base.
    s = pg.Surface((16, 32), pg.SRCALPHA)
    _beam(s, 6, 13, 4, 17, "#494356", "#98745d")
    _beam(s, 3, 14, 10, 3)
    D.rect(s, INK, (4, 9, 8, 7))
    D.rect(s, GOLD, (5, 10, 6, 5))
    D.rect(s, "#fff5bf", (6, 10, 3, 4))
    D.polygon(s, INK, [(2, 9), (8, 3), (14, 9)])
    D.polygon(s, SNOW if winter else "#438880", [(4, 8), (8, 4), (12, 8)])
    D.circle(s, GOLD, (8, 3), 1)
    _planter(s, 1, 26, 14, winter)
    return pg.transform.scale_by(s, 3)


@lru_cache(1)
def market_counter():
    s = pg.Surface((16, 16), pg.SRCALPHA)
    _beam(s, 0, 7, 16, 8)
    for x, color in ((3, "#da4431"), (7, GOLD), (12, "#86b540")):
        D.circle(s, INK, (x, 7), 3)
        D.circle(s, color, (x, 7), 2)
        D.line(s, "#50873d", (x, 5), (x+1, 4))
        s.set_at((x-1, 6), PALE)
    D.line(s, GOLD, (1, 10), (14, 10))
    return pg.transform.scale_by(s, 3)
