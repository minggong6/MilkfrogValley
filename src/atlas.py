"""Valley overview and tile-level maps. All coordinates on the landscape are half-size."""
from collections import deque
from functools import lru_cache
import math
import random

import pygame as pg

from . import farm_art as art
from . import town_art
from .assets import props, terrain
from .character_images import HEROES, portrait
from .farm_hud import LOCATIONS, location, SEASONS
from .settings import TILE
from .wood import INK, CREAM, panel, text
from .world import TILE_COLORS

D = pg.draw
ORIGIN = (28, 74)
CLOSE = pg.Rect(1188, 17, 62, 48)
BACK = pg.Rect(46, 20, 130, 42)
# Labels sit below their landmarks. The curved paths are illustrative;
# which paths exist and where they lead comes from the area's real exits.
SITES = {
    "meadow": (196, 60), "home": (89, 112), "farm": (211, 147),
    "coop": (325, 93), "beach": (496, 142), "mine": (60, 248),
    "town": (200, 232), "temple": (320, 186), "forest": (435, 232),
    "mistcity": (557, 246),
}
BENDS = {
    ("meadow", "farm"): [(196, 75), (211, 90)],
    ("home", "farm"): [(130, 99), (161, 134)],
    ("farm", "coop"): [(264, 134), (288, 110), (288, 92)],
    ("farm", "beach"): [(283, 134), (302, 115), (378, 115), (381, 118), (465, 118)],
    ("town", "farm"): [(200, 192), (211, 181)],
    ("town", "mine"): [(122, 219), (106, 235)],
    ("town", "temple"): [(240, 219), (285, 173)],
    ("town", "forest"): [(409, 219)],
    ("forest", "mistcity"): [(473, 219), (507, 252), (530, 252)],
}
COLOURS = ("#b73529", "#6a428d")


def exits(area):
    groups = {}
    for w in area.warps:
        groups.setdefault(w["to"], []).append((w["gx"], w["gy"]))
    if area.mist_gate:
        groups["mistcity"] = [area.mist_gate]
    return groups


def route(graph, start, end):
    queue = deque([[start]])
    seen = {start}
    while queue:
        path = queue.popleft()
        if path[-1] == end:
            return path
        for dest in graph.get(path[-1], ()):
            if dest not in seen:
                seen.add(dest)
                queue.append(path + [dest])
    return []


def stamp(s, image, x, y, width):
    h = round(width * image.get_height() / image.get_width())
    scaled = pg.transform.scale(image, (width, h))
    s.blit(scaled, scaled.get_rect(midbottom=(x, y)))


def trail(a, b):
    x, y = SITES[a]
    u, v = SITES[b]
    bends = BENDS.get((a, b))
    if bends is None:
        bends = list(reversed(BENDS.get((b, a), ())))
    return [(x, y-13), *bends, (u, v-13)]


def stroke(s, points, radius, color):
    D.lines(s, color, False, points, radius*2+1)
    for point in points:
        D.circle(s, color, point, radius)


def mountains(s, x, y, h):
    for color, points in (
        ("#576379", [(-1, 0), (-.06, -1), (.13, -.9), (1, 0)]),
        ("#869099", [(-.91, 0), (-.06, -.94), (.48, 0)]),
        ("#a9b5ae", [(-.89, 0), (-.06, -.94), (-.33, -.21)]),
        ("#e4f3df", [(-.43, -.56), (-.06, -.96), (.12, -.85), (.38, -.56),
                     (.11, -.66), (.01, -.53), (-.11, -.71)])):
        D.polygon(s, color, [(x+round(i*h), y+round(j*h)) for i, j in points])


@lru_cache(2)
def landscape(season, edges):
    rng = random.Random(344)
    s = pg.Surface((612, 284))
    grass = art.GRASSES[season]
    s.fill(grass[3])
    for _ in range(320):
        x, y = rng.randrange(612), rng.randrange(284)
        D.ellipse(s, rng.choice(grass[2:5]), (x-23, y-9, 46, 18))
    for _ in range(4200):
        x, y = rng.randrange(612), rng.randrange(284)
        D.line(s, rng.choice(grass[1:]), (x, y), (x+rng.randrange(4), y))
    for _ in range(440):
        x, y = rng.randrange(612), rng.randrange(284)
        if season != "Winter":
            art.blossom(s, x, y, rng.choice(("#fff7d2", "#ffe371", "#ff9e93")))
    s.fill("#94d8e4", (0, 0, 612, 23))
    for x in range(-10, 640, 28):
        mountains(s, x, 27, rng.randint(28, 55))
    for x in (15, 55, 90):
        mountains(s, x, 236, rng.randint(39, 68))

    # Layer banks from turf to shallow water and deepen the middle.
    river = [(366, 0), (357, 26), (382, 51), (382, 72), (399, 90),
             (399, 133), (369, 163), (369, 234), (342, 261), (342, 284)]
    bay = [(485, 75), (534, 88), (547, 114), (540, 132), (562, 146),
           (612, 162), (612, 65), (511, 67)]
    for r, color in ((13, grass[0]), (11, "#e8ba69"), (10, "#fff1ac"),
                     (9, "#9fe8ce"), (7, "#52c6c5"), (5, "#42a9c0")):
        stroke(s, river, r, color)
        stroke(s, [(399, 90), (453, 90), (471, 75), (511, 75)], r, color)
    for dy, color in ((20, "#f4c16e"), (18, "#ffe196"), (5, "#fff3bf"),
                      (2, "#9fe8ce"), (0, "#55c9c9"), (-5, "#42a9c0")):
        D.polygon(s, color, [(x-dy, y+dy) if y > 70 else (x, y) for x, y in bay])
    D.ellipse(s, "#ffe196", (447, 102, 88, 50))
    for _ in range(1000):
        x, y = rng.randrange(330, 612), rng.randrange(284)
        if s.get_at((x, y)) == pg.Color("#42a9c0"):
            D.line(s, "#97e8dd", (x, y), (x+rng.randint(1, 5), y))
    for a, b in edges:
        points = trail(a, b)
        for width, color in ((4, "#bc884b"), (3, "#ffe39a"), (2, "#f3c777")):
            stroke(s, points, width, color)
    for x, y in ((399, 118), (369, 219)):
        D.rect(s, "#764428", (x-16, y-6, 33, 13))
        for i in range(x-15, x+16, 4):
            D.rect(s, "#d58945", (i, y-5, 3, 11))
            D.line(s, "#ffd279", (i, y-4), (i, y+3))
        for i in (x-15, x+14):
            for j in (y-6, y+5):
                D.rect(s, "#613b2c", (i-1, j-1, 4, 4))
                D.rect(s, "#ffcd72", (i, j-1, 2, 2))

    def woods(x, y, w, h, n):
        points = [(rng.randrange(y, y+h), rng.randrange(x, x+w)) for _ in range(n)]
        for ty, tx in sorted(points):
            stamp(s, art.tree(season, rng.randrange(4)), tx, ty, rng.randrange(13, 23))

    for block in [(0, 27, 155, 21, 38), (230, 28, 110, 15, 22), (405, 27, 210, 26, 54),
                  (0, 50, 38, 135, 49), (42, 146, 85, 30, 20), (263, 260, 54, 30, 12),
                  (119, 260, 80, 30, 19), (396, 182, 72, 38, 38), (397, 252, 83, 40, 30),
                  (482, 200, 43, 22, 10), (583, 213, 35, 74, 21), (7, 272, 82, 20, 20)]:
        woods(*block)
    for _ in range(50):
        art.blossom(s, rng.randint(157, 230), rng.randint(39, 67),
                    rng.choice(("#ff8297", "#ffeadb", "#ffe277")))
    stamp(s, art.tree(season, 0), 196, 54, 31)
    stamp(s, art.cottage(False, season == "Winter"), 89, 104, 48)
    stamp(s, art.cottage(True, season == "Winter"), 325, 86, 39)
    for x in range(183, 218, 9):
        for y in range(113, 140, 7):
            D.rect(s, "#995932", (x, y, 8, 6))
            D.rect(s, "#d78a43", (x, y, 8, 4))
            art.blossom(s, x+4, y, "#c5ef54")
    stamp(s, art.windmill(4), 228, 141, 46)
    stamp(s, town_art.facade("Shop", season == "Winter"), 182, 222, 53)
    stamp(s, town_art.facade("Quests", season == "Winter"), 222, 221, 40)
    stamp(s, town_art.facade("Temple", season == "Winter"), 320, 180, 42)
    stamp(s, props.palm_sprite(), 464, 132, 26)
    stamp(s, props.parasol_sprite(), 501, 137, 30)
    stamp(s, props.boat_sprite(), 578, 124, 38)
    for x, y in ((431, 207), (449, 212), (424, 219)):
        D.rect(s, "#774332", (x-2, y-10, 5, 10))
        for j in range(3):
            for offset, color in ((0, "#20564a"), (-3, "#358058"), (-6, "#80ae50")):
                ty, w = y-5-9*j+offset, 15-3*j
                D.polygon(s, color, [(x-w, ty), (x, ty-17), (x+w, ty)])
    stamp(s, props.mist_gate_sprite(), 557, 240, 25)
    D.circle(s, "#45343b", (60, 231), 13)
    D.rect(s, "#45343b", (47, 230, 27, 10))
    for x, y, w, h in ((45, 218, 5, 22), (70, 218, 5, 22), (43, 215, 34, 6)):
        D.rect(s, "#71402a", (x, y, w, h))
        D.rect(s, "#d88c4b", (x+1, y+1, w-2, h-3))
    for x in (47, 72):
        D.circle(s, "#ffce58", (x, 226), 2)
    return pg.transform.scale_by(s, 2)


def label(s, name, rect, selected=False):
    D.rect(s, "#593624", rect.move(0, 3), border_radius=6)
    D.rect(s, INK, rect, border_radius=6)
    D.rect(s, "#ffca54" if selected else "#ffe6a5", rect.inflate(-4, -4), border_radius=5)
    text(s, name, rect.center, 17, INK, "center", True)


def badge(s, g, i, pos):
    x, y = pos
    D.circle(s, INK, pos, 23)
    D.circle(s, COLOURS[i], pos, 21)
    D.circle(s, CREAM, pos, 18)
    s.blit(portrait(HEROES[g.skin(i)], 34), (x-17, y-17))
    D.rect(s, COLOURS[i], (x+7, y+7, 26, 17), border_radius=5)
    text(s, f"P{i+1}", (x+20, y+15), 13, CREAM, "center", True)


def detail_map(area, season):
    """Render actual tiles at a uniform scale, including in-progress mine floors."""
    size = min(824//area.w, 510//area.h)
    s = pg.Surface((area.w*size, area.h*size))
    palette = {".": "#a6ce65", ",": "#94c361", "o": "#e7cb9b", "P": "#f4d284",
               "W": "#4bb8c8", "#": "#675362", "n": "#ffe39b", "N": "#efc47f"}
    for y, row in enumerate(area.grid):
        for x, tile in enumerate(row):
            r = pg.Rect(x*size, y*size, size, size)
            color = pg.Color(palette.get(tile, TILE_COLORS.get(tile, "#9ac764")))
            D.rect(s, color, r)
            D.line(s, color.lerp("#654523", .07), r.bottomleft, r.topleft)
            D.line(s, color.lerp("#654523", .07), r.topleft, r.topright)
    for x, y in area.rocks:
        stamp(s, terrain.rock_sprite(), round((x+.5)*size), (y+1)*size, size)
    for kind, x, y in area.props:
        if kind in props.PROPS and not kind.startswith("cobble") and kind != "temple_gate":
            pic = props.prop_sprite(kind)
            width = round(pic.get_width()*size/TILE)
            stamp(s, pic, x*size+width//2, (y+1)*size, width)
    for x, y in area.trees:
        stamp(s, art.tree(season, 1), round((x+.5)*size), (y+1)*size, size)
    for x, y, w, h, wall, roof, name in area.buildings:
        if name in ("Home", "Coop"):
            pic = art.cottage(name == "Coop", season == "Winter")
        elif name in town_art.NAMES:
            pic = town_art.facade(name, season == "Winter")
        else:
            pic = terrain.building_sprite(w*TILE, h*TILE, wall, roof, name)
        s.blit(pg.transform.scale(pic, (w*size, h*size)), (x*size, y*size))
    counter = town_art.market_counter if area.name == "town" else props.stall_sprite
    for pos, pic in ((area.shop, counter), (area.bed, props.bed_sprite),
                     (area.mist_gate, props.mist_gate_sprite)):
        if pos:
            stamp(s, pic(), round((pos[0]+.5)*size), (pos[1]+1)*size, size)
    if area.ladder:
        x, y = area.ladder
        text(s, "梯", (int((x+.5)*size), int((y+.5)*size)), 16, INK, "center", True)
    return s, size


def mist_detail(s, run):
    from .mistcity.world2d import GROUND_Y
    for i, zone in enumerate(("雾城主街", "旧工厂", "钟楼庭院")):
        label(s, zone, pg.Rect(136+230*i, 151, 176, 44), run and i == run.zone_idx)
        if i < 2:
            text(s, "→", (339+i*230, 173), 25, INK, "center")
    if run:
        w = run.world
        sx = 740/w.level_w
        D.rect(s, "#394758", (85, 245, 740, 215))
        D.rect(s, "#719b8b", (85, 431, 740, 29))
        for r in w.platforms:
            D.rect(s, "#c3d9bc", (85+r.x*sx, 431+(r.y-GROUND_Y)*.4, r.w*sx, 6))
        for i, player in enumerate(run.p2):
            pos = (85+round(player.x*sx), 421+round((player.y-GROUND_Y)*.4))
            D.circle(s, CREAM, pos, 7)
            D.circle(s, COLOURS[i], pos, 5)
    else:
        stamp(s, props.mist_gate_sprite(), 455, 440, 92)
    text(s, "从森林西南的石门进入，靠近后按使用键。", (455, 510), 18, INK, "center")


class Atlas:
    def __init__(self, g):
        self.previous = g.state
        self.groups = {k: exits(area) for k, area in g.world.areas.items()}
        if "mistcity" in self.groups["forest"]:
            self.groups["mistcity"] = {"forest": []}
        edges = {tuple(sorted((a, b))) for a, links in self.groups.items()
                 for b in links if a in SITES and b in SITES}
        self.base = landscape(g.time.season, tuple(sorted(edges)))
        self.labels = {}
        for name, (x, y) in SITES.items():
            r = pg.Rect(0, 0, max(68, 23+len(LOCATIONS[name])*18), 30)
            r.center = (ORIGIN[0]+x*2, ORIGIN[1]+y*2)
            self.labels[name] = r
        self.detail = None
        self.buttons = {}

    def current(self, g):
        return "mistcity" if self.previous == "mistcity" else g.world.current

    def pick(self, pos):
        if self.detail:
            return next((a for a, r in self.buttons.items() if r.collidepoint(pos)), None)
        for name, r in self.labels.items():
            if r.inflate(36, 70).move(0, -26).collidepoint(pos):
                return name
        return None

    def select(self, g, name):
        self.detail = name
        self.buttons = {}
        if name:
            if name in g.world.areas:
                self.tiles, self.scale = detail_map(g.world.areas[name], g.time.season)
            for i, dest in enumerate(self.groups[name]):
                self.buttons[dest] = pg.Rect(920, 205+i*56, 280, 44)
        g.audio.play("ui_move")

    def handle_event(self, g, event):
        key = event.key if event.type == pg.KEYDOWN else None
        click = event.button if event.type == pg.MOUSEBUTTONDOWN else None
        if key in (pg.K_ESCAPE, pg.K_m) or (click == 1 and CLOSE.collidepoint(event.pos)):
            g.state = self.previous
            g.atlas = None
            g.audio.play("ui_move")
        elif key in (pg.K_TAB, pg.K_RETURN) or click == 3:
            self.select(g, None if self.detail else self.current(g))
        elif click == 1:
            if self.detail and BACK.collidepoint(event.pos):
                self.select(g, None)
            elif target := self.pick(event.pos):
                self.select(g, target)

    def draw(self, g):
        s = g.screen
        panel(s, s.get_rect(), "wood")
        panel(s, (14, 60, 1252, 596))
        cur = self.current(g)
        players = g.p_area if g.net_mode and self.previous == "play" else [cur, cur]
        title = LOCATIONS[self.detail] if self.detail else "奶娃谷全景图"
        text(s, title, (640, 38), 27, INK, "center", True)
        if self.detail:
            label(s, "返回全谷", BACK, BACK.collidepoint(pg.mouse.get_pos()))
        else:
            text(s, f"{SEASONS[g.time.season]}  {g.time.day} 日", (46, 38), 18, INK, "midleft", True)
        here = LOCATIONS[cur] if cur == "mistcity" else location(g)
        text(s, "所在位置  " + here, (1162, 38), 18, INK, "midright", True)
        label(s, "×", CLOSE, CLOSE.collidepoint(pg.mouse.get_pos()))
        hover = self.pick(pg.mouse.get_pos())
        if self.detail:
            self.draw_detail(g, players, hover)
            hint = "点击出口名称查看相邻区域      Tab 返回全谷"
        else:
            s.blit(self.base, ORIGIN)
            path = route(self.groups, cur, hover) if hover else []
            for a, b in zip(path, path[1:]):
                points = [(x*2+ORIGIN[0], y*2+ORIGIN[1]) for x, y in trail(a, b)]
                stroke(s, points, 4, "#a84c26")
                stroke(s, points, 2, "#ffe445")
            for name, r in self.labels.items():
                label(s, LOCATIONS[name], r, name in (hover, cur))
                for i, place in enumerate(players):
                    if name == place:
                        dx = (-29, 29)[i] if players[0] == players[1] else 0
                        bob = round(3*math.sin(pg.time.get_ticks()*.005))
                        badge(s, g, i, (r.centerx+dx, r.top-32+bob))
            hint = "点击地名查看区域      Tab 查看当前位置"
            if len(path) > 1:
                hint = "路线    " + "  →  ".join(LOCATIONS[k] for k in path)
        text(s, hint, (44, 681), 18, INK, "midleft", True)
        text(s, "M  /  Esc   关闭地图", (1232, 681), 18, INK, "midright", True)

    def draw_detail(self, g, players, hover):
        s = g.screen
        name = self.detail
        panel(s, (888, 92, 344, 528))
        text(s, "区域出口", (1060, 136), 24, INK, "center", True)
        caption = "查看入口所在区域" if name == "mistcity" else "编号对应图上的位置"
        text(s, caption, (1060, 176), 16, INK, "center")
        dots = []
        if name == "mistcity":
            mist_detail(s, g.mist_run)
        else:
            r = self.tiles.get_rect(center=(455, 356))
            D.rect(s, INK, r.inflate(8, 8))
            s.blit(self.tiles, r)
            for i, player in enumerate(g.players):
                if players[i] == name and player.x >= 0 and player.y >= 0:
                    pos = (r.x+round(player.x/TILE*self.scale), r.y+round(player.y/TILE*self.scale))
                    dots.append((i, pos))
        for j, (dest, button) in enumerate(self.buttons.items(), 1):
            label(s, f"{j}    {LOCATIONS[dest]}", button, dest == hover)
            cells = self.groups[name][dest]
            if cells:
                x, y = (round((sum(axis)/len(cells)+.5)*self.scale) for axis in zip(*cells))
                anchor = (r.x+x, r.y+y)
                pin = pg.Rect(0, 0, 26, 26)
                pin.center = anchor
                if any(pin.inflate(16, 16).collidepoint(p) for _, p in dots):
                    pin.y += 32 if y < r.h/2 else -32
                pin.clamp_ip(r.inflate(-6, -6))
                D.line(s, INK, anchor, pin.center, 2)
                D.circle(s, INK, pin.center, 13)
                D.circle(s, "#ffbc32" if dest == hover else CREAM, pin.center, 11)
                text(s, str(j), pin.center, 15, INK, "center", True)
        for i, pos in dots:
            radius = 4 if len(dots) == 2 and dots[0][1] == dots[1][1] and i == 1 else 8
            D.circle(s, CREAM, pos, radius)
            D.circle(s, COLOURS[i], pos, radius-1)
        for i in range(2):
            badge(s, g, i, (952, 519+i*52))
            text(s, LOCATIONS[players[i]], (1000, 519+i*52), 17, COLOURS[i], "midleft", True)
