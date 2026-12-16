"""Pixel paving, woodland trails and timber decks, baked once per seasonal ground."""
import random

import pygame as pg

from .farm_art import GRASSES, blossom
from .settings import TILE, AREA_TOWN, AREA_FOREST, AREA_MEADOW
from .world import GRASS, GRASS2, PATH, COBBLE, PIER, PIER2, SNOW, SNOWPATH, SAND, SAND2

D = pg.draw
SCALE = 3
N = TILE // SCALE
GRASSLAND = (GRASS, GRASS2, SNOW)
BOARDS = (PIER, PIER2)
SIDES = ((0, -1), (1, 0), (0, 1), (-1, 0))


def _edge(x, y, side, along, inset=0):
    if side % 2:
        return (x + (N-1-inset if side == 1 else inset), y+along)
    return (x+along, y + (N-1-inset if side == 2 else inset))


def _pavers(s, x, y, main, winter, rng):
    # Stagger the joints in world coordinates so the tile grid disappears.
    if main:
        base, shade, light = "#c78243", "#d89352", "#ffde9b"
        fills = ("#f4bf72", "#f6c476", "#eeb467", "#f9c780", "#edaf63")
    else:
        base, shade, light = "#d9b685", "#e7c18d", "#fce1b5"
        fills = ("#f4d4a2", "#f6d7a7", "#f1cf9c", "#f5d3a3")
    if winter:
        base, shade, light = ("#99959c", "#afadb2", "#efeeeb") if main else ("#c3cdd2", "#ccd6dc", "#ffffff")
        fills = ("#cec7be", "#dbd1c2", "#dad7ce") if main else ("#e0e8eb", "#e8eef0", "#e4ebef")
    block, height = (11, 6) if main else (19, 11)
    D.rect(s, base, (x, y, N, N))
    for row in range(y//height, (y+N-1)//height+1):
        v = row*height
        offset = (row % 2)*(block//2)
        for col in range((x+offset)//block, (x+N-1+offset)//block+1):
            u = col*block-offset
            h = (col*71137 ^ row*26729) % 10007
            D.rect(s, shade, (u, v, block, height), border_radius=1)
            D.rect(s, fills[h % len(fills)], (u, v, block-1, height-1), border_radius=1)
            D.line(s, light, (u+1, v), (u+block-3, v))
            if h % 3 == 0:
                D.rect(s, light, (u+2+h%4, v+1, 2, 1))
    if rng.random() < .3:
        D.rect(s, shade, (x+rng.randrange(N), y+rng.randrange(N), 2, 1))


def _curb(s, x, y, side, winter):
    colors = ("#9192a1", "#cdced2", "#faf9f3", "#b0b4ba") if winter else (
        "#b47440", "#eeac59", "#ffe4a3", "#d18c49")
    for k, col in enumerate(colors):
        D.line(s, col, _edge(x, y, side, 0, k), _edge(x, y, side, N-1, k))
    for start in (0, 8):
        D.line(s, colors[0], _edge(x, y, side, start, 1), _edge(x, y, side, start, 2))


def _trail(s, x, y, meadow, winter, rng):
    colors = ("#b3c3d0", "#c4d1d9", "#cedce5", "#ecf3f7") if winter else (
        ("#d69d5b", "#eec07c", "#f6cc89", "#ffdf9d") if meadow else
        ("#bf8549", "#e2a35c", "#eeb96d", "#ffd98c"))
    D.rect(s, colors[2], (x, y, N, N))
    for _ in range(14):
        u, v = x+rng.randrange(N), y+rng.randrange(N)
        D.rect(s, rng.choice(colors[1:]), (u, v, rng.randint(1, 5), 1))
    for _ in range(rng.randint(1, 3)):
        u, v = x+rng.randint(1, 10), y+rng.randint(2, 13)
        w = rng.randint(3, 6)
        D.rect(s, colors[0], (u, v, w, 3), border_radius=1)
        D.rect(s, colors[3], (u, v-1, w, 3), border_radius=1)
        D.line(s, colors[1], (u+1, v+1), (u+w-2, v+1))
    if meadow and not winter:
        for _ in range(2):
            D.rect(s, rng.choice(("#ffe9c5", "#ffa993")), (x+rng.randrange(N), y+rng.randrange(N), 2, 1))


def _verge(s, x, y, side, edges, grass, winter, rng):
    # A deeper scallop where two grass-facing edges meet softens right angles.
    for u in range(N):
        corner = (N//2 - u if u < N//2 else u - N//2 + 1)
        neighbour = (3 if u < N//2 else 1) if side % 2 == 0 else (0 if u < N//2 else 2)
        depth = rng.randint(1, 3) + (max(0, corner-4) if neighbour in edges else 0)
        for k in range(depth):
            s.set_at(_edge(x, y, side, u, k), rng.choice(grass[1:4]))
        s.set_at(_edge(x, y, side, u, depth), grass[0])
        if u in (4, 11) and not winter and rng.random() < .4:
            blossom(s, *_edge(x, y, side, u, 1), rng.choice(("#fff5d7", "#fff08c", "#ffb7af")))


def _deck(s, x, y, horizontal, edges, winter, rng):
    def point(a, b):
        return (x+a, y+b) if horizontal else (x+b, y+a)

    for i in range(0, N, 4):
        for k, col in enumerate(("#794229", "#ffcb7e", rng.choice(("#d99151", "#df9d57")), "#c17a42")):
            D.line(s, col, point(i+k, 0), point(i+k, N-1))
        j = rng.randrange(9)
        D.line(s, "#efb86b", point(i+2, j), point(i+2, j+4))
        for j in (2, 13):
            s.set_at(point(i+2, j), "#794229")
    for side in edges:
        if (side % 2 == 0) != horizontal:
            continue
        for k, col in enumerate(("#6c3e29", "#f7faf6" if winter else "#ffcd78", "#97502c")):
            D.line(s, col, _edge(x, y, side, 0, k), _edge(x, y, side, N-1, k))
        if (x//N if horizontal else y//N) % 2 == 0:
            u, v = _edge(x, y, side, 7, 3)
            for rad, col in ((3, "#683420"), (2, "#ffc779"), (1, "#bc703a")):
                D.circle(s, col, (u, v), rad)


def _roundel(s, x, y, winter):
    colors = ("#9393a0", "#e4e6ec", "#b7bbc8", "#faf8eb") if winter else (
        "#b7763e", "#ffe8ae", "#df9953", "#fff0be")
    for r, col in zip((14, 13, 11, 10), colors):
        D.circle(s, col, (x, y), r)
    for dx, dy in SIDES:
        D.polygon(s, colors[2], [(x+dx*10, y+dy*10), (x+dy*3, y+dx*3),
                                 (x-dy*3, y-dx*3)])
    D.circle(s, colors[0], (x, y), 4)
    D.circle(s, colors[1], (x, y), 3)


def surface_details(target, area, season):
    """Paint only existing path, sand and bridge cells. No game RNG or collision changes."""
    s = pg.Surface((area.w*N, area.h*N), pg.SRCALPHA)
    rng = random.Random(847)
    winter = season == "Winter"
    grass = GRASSES[season]
    for gy, row in enumerate(area.grid):
        for gx, kind in enumerate(row):
            if kind not in (PATH, COBBLE, SNOWPATH, SAND, SAND2, *BOARDS):
                continue
            x, y = gx*N, gy*N
            s.set_clip((x, y, N, N))
            near = [area.tile(gx+dx, gy+dy) for dx, dy in SIDES]
            if kind in BOARDS:
                edges = [i for i, t in enumerate(near) if t not in BOARDS]
                _deck(s, x, y, area.name == AREA_FOREST, edges, winter, rng)
                continue
            if kind in (SAND, SAND2):
                if not winter:
                    for _ in range(6):
                        u, v = x+rng.randrange(N), y+rng.randrange(N)
                        D.rect(s, rng.choice(("#e4c98b", "#fff0bd")), (u, v, rng.randint(1, 4), 1))
                continue
            if area.name == AREA_TOWN:
                _pavers(s, x, y, kind == COBBLE, winter, rng)
                if kind == COBBLE:
                    for side, adj in enumerate(near):
                        if adj == PATH:
                            _curb(s, x, y, side, winter)
            else:
                _trail(s, x, y, area.name == AREA_MEADOW, winter, rng)
            edges = [i for i, t in enumerate(near) if t in GRASSLAND]
            for side in edges:
                _verge(s, x, y, side, edges, grass, winter, rng)
    s.set_clip(None)
    if area.name == AREA_TOWN:
        # Detect the 2x2 intersection of the two main streets from the Tiled layer.
        for y in range(1, area.h):
            for x in range(1, area.w):
                if area.tile(x, y) == COBBLE and all(
                        area.tile(x+i, y+j) == COBBLE for i in (-1, 0) for j in (-1, 0, 1, -2)) and all(
                        area.tile(x+i, y+j) == COBBLE for i in (-2, 1) for j in (-1, 0)):
                    _roundel(s, x*N, y*N, winter)
    target.blit(pg.transform.scale_by(s, SCALE), (0, 0))
