"""Grounded rain for the outdoor view; does not own weather or game state."""

from functools import lru_cache
from math import cos, floor, sin
from random import Random

import pygame as pg

from .settings import TILE
from .world import COBBLE, DIRT, PATH, PIER, PIER2, SAND, SAND2, WATER

# Distant mist lives behind actors; the two nearer layers are drawn after
# lighting. Each layer has its own depth, exposure time, spread and palette.
# (rain count, storm count, speed, tail length, camera parallax, RGB, opacity)
_LAYERS = (
    (84, 112, 365, 10, .24, (126, 174, 195), 107),
    (71, 103, 610, 15, .45, (161, 201, 224), 154),
    (31, 46, 840, 24, .71, (186, 217, 240), 184),
)
_WET_TILE = frozenset((PATH, COBBLE, DIRT, SAND, SAND2, PIER, PIER2))


def _seeds(layer, n):
    rnd = Random(4601 + 13*layer)  # local art only: never advance the game's RNG
    return tuple((rnd.random(), rnd.random(), rnd.uniform(.83, 1.16),
                  rnd.choice((-2, 0, 3)), rnd.choice((0, 1, 1, 2))) for _ in range(n))


_SEEDS = tuple(_seeds(i, data[1]) for i, data in enumerate(_LAYERS))


def wind(t, storm):
    """Displacement and matching fall slope; a gust bends every depth coherently."""
    base, swell, flutter = (-.27, .145, .05) if storm else (-.17, .105, .027)
    a, b = t * .61 + .8, t * 1.43 + .36
    return (base*t - swell*cos(a)/.61 - flutter*cos(b)/1.43,
            base + swell*sin(a) + flutter*sin(b))


@lru_cache(maxsize=192)
def _streak(layer, length, slant, shade, dark):
    """A pixel tail with a soft lead-in and a bright, short bead."""
    _, _, _, _, _, color, opacity = _LAYERS[layer]
    r, g, b = color
    if dark:
        # These render over the night grade. Avoid bright neon lines.
        r, g, b = r-12, g-7, b-4
        opacity = int(opacity * (1.23 if layer == 0 else .84))
    opacity = opacity * (10 + shade) // 12
    s = pg.Surface((abs(slant) + 4, length + 3), pg.SRCALPHA)
    tip = 1 if slant <= 0 else slant + 1
    tail = tip - slant
    p0 = (tail, 1)
    p1 = (round(tail + slant*.28), round(length*.28))
    p2 = (round(tail + slant*.70), round(length*.70))
    p3 = (tip, length)
    pg.draw.line(s, (r, g, b, opacity*2//5), p0, p1)
    pg.draw.line(s, (r, g, b, opacity*3//4), p1, p2)
    pg.draw.line(s, (min(255, r+20), min(255, g+19), min(255, b+15), opacity), p2, p3)
    if layer == 2:
        pg.draw.line(s, (r, g, b, opacity*2//5), (p2[0]+1, p2[1]), (tip+1, length))
    return s, tip


def streaks(surf, at, cam, *, storm=False, dark=False, foreground=False, quiet=False, safe=()):
    """Only blit small, bounded sprites. Safe rects are already in screen space."""
    w, h = surf.get_size()
    border = 42
    sw, sh = w + 2*border, h + 2*border
    screen = surf.get_rect()
    area_scale = min(1., w*h / (1280*720))
    t = 0. if quiet else at
    drift, slope = wind(t, storm)
    sprites = []
    indices = ((1,) if quiet else (1, 2)) if foreground else (0,)
    for i in indices:
        n, storm_n, speed, length, par, _, _ = _LAYERS[i]
        n = storm_n if storm else n
        if quiet:
            n = max(1, n//3)
        n = int(n * area_scale)
        speed *= 1.18 if storm else 1.
        fall, blow = t*speed, drift*speed
        x_cam, y_cam = par*cam.x, par*cam.y
        for j in range(n):
            rx, ry, k, dv, shade = _SEEDS[i][j]
            x = int((rx*sw + blow*k - x_cam) % sw) - border
            y = int((ry*sh + fall*k - y_cam) % sh) - border
            ln = length + dv + (3 if storm else 0)
            if quiet:
                ln = max(4, ln*2//3)
                shade = 0
            img, tip = _streak(i, ln, round(slope*ln), shade, dark)
            rect = img.get_rect(topleft=(x-tip, y-ln))
            if not rect.colliderect(screen) or (safe and rect.collidelist(safe) >= 0):
                continue
            sprites.append((img, rect))
    if sprites:
        surf.blits(sprites, doreturn=False)


@lru_cache(maxsize=12)
def _puddle(kind, shape):
    # Faceted, broken specular edges rather than a uniformly coloured dot.
    s = pg.Surface((38, 18), pg.SRCALPHA)
    a = ((6, 9), (10, 5), (23, 4), (30, 6), (34, 9), (28, 12), (12, 13))
    b = ((5, 9), (13, 5), (26, 6), (31, 5), (34, 9), (28, 11), (13, 12))
    c = ((4, 10), (8, 6), (16, 6), (21, 4), (32, 7), (34, 10), (27, 12), (11, 13))
    pts = (a, b, c)[shape]
    dark, blue, glint = (
        ((38, 71, 92, 92), (95, 145, 163, 77), (163, 200, 211, 86))
        if kind == 0 else
        ((61, 54, 53, 88), (113, 130, 140, 80), (177, 198, 208, 93))
    )
    pg.draw.polygon(s, dark, [(x, y+1) for x, y in pts])
    pg.draw.polygon(s, blue, pts)
    pg.draw.lines(s, glint, False, pts[1:4], 1)
    pg.draw.line(s, (144, 175, 190, 56), (17, 10), (27, 9))
    return s


@lru_cache(maxsize=24)
def _impact(stage, water):
    """Crown/drop at contact, then an elliptical capillary ripple."""
    s = pg.Surface((38, 22), pg.SRCALPHA)
    x, y = 19, 12
    c = (175, 225, 243) if water else (185, 213, 223)
    radius = 3 + (2 if water else 1)*stage
    alpha = max(24, (183 if water else 144) - 16*stage)
    ry = max(2, int(radius * .29))
    pg.draw.ellipse(s, c + (alpha,), (x-radius, y-ry, radius*2, 2*ry+1), 1)
    pg.draw.line(s, (113, 164, 188, alpha//2),
                 (x-radius+2, y+ry+1), (x+radius-2, y+ry+1))
    if stage < 3:
        dx, dy = (2 + stage, 3 + stage)
        pg.draw.line(s, c + (alpha,), (x-dx-1, y-dy), (x-dx, y-dy+1))
        pg.draw.line(s, c + (alpha,), (x+dx, y-dy-1), (x+dx+1, y-dy))
        if stage == 0:
            pg.draw.line(s, (220, 240, 243, alpha), (x, y-4), (x, y-2))
    return s


def _hash(gx, gy):
    h = (gx*73856093) ^ (gy*19349663) ^ 0x6B317255
    h = (h ^ (h >> 16)) * 0x45D9F3B
    return (h ^ (h >> 16)) & 0xffffffff


def ground(surf, area, cam, at, *, storm=False, quiet=False):
    """Stamp puddles on flats and water ripples into their world-space tiles.

    Run after the static ground but before crops, props, entities and prompts so
    a roof can hide a ground splash without a separate collision pass.
    """
    fx, fy = floor(cam.x), floor(cam.y)
    sw, sh = surf.get_size()
    left, top = max(0, fx//TILE), max(0, fy//TILE)
    right = min(area.w, (fx + sw - 1)//TILE + 1)
    bottom = min(area.h, (fy + sh - 1)//TILE + 1)
    tiles = area.grid
    draw = []
    for gy in range(top, bottom):
        row = tiles[gy]
        for gx in range(left, right):
            terrain = row[gx]
            water = terrain == WATER
            if not water and terrain not in _WET_TILE:
                continue
            h = _hash(gx, gy)
            x = gx*TILE - fx + 18 + (h >> 4) % 13
            y = gy*TILE - fy + 13 + (h >> 12) % 23
            wet = not water and h % 6 < (4 if storm else 3)
            if wet:
                draw.append((_puddle(int(terrain in (PIER, PIER2, DIRT, SAND, SAND2)), (h >> 8) % 3),
                             (x-19, y-10)))
            if not quiet and (water or wet):
                period = 2.7 + ((h >> 16) % 9) * .21
                if storm:
                    period *= .72
                phase = (at + ((h >> 7) % 2048) / 430.) % period
                if phase < (.62 if water else .44):
                    stage = min(7, int(phase * (13 if water else 18)))
                    draw.append((_impact(stage, water), (x-19, y-12)))
    if draw:
        surf.blits(draw, doreturn=False)
