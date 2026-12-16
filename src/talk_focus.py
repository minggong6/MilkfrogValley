"""Single local target for each player's prompt and the actual talk key."""
import math
from functools import lru_cache
from typing import NamedTuple

import pygame as pg

from .settings import AREA_COOP, AREA_FARM, TILE
from .wood import CREAM, INK, bevel, font, panel, text

# Walking over a tile boundary should not make a conversation disappear.
# The 0.25 tile exit margin is 12 px on the logical canvas.
_ENTER = 1.50
_LEAVE = 1.75
_SWITCH = .20


class Target(NamedTuple):
    kind: str
    key: str
    tile: tuple


def _available(g):
    if g.net_mode:
        return ()
    return (tuple(Target("guest", key, (x, y)) for key, x, y in g._guest_positions()) +
            tuple(Target("village", v.key, (x, y)) for v, x, y in g._locals()))


def _pick(g, idx, options):
    """Prefer a deliberate facing action, otherwise hold the nearest speaker."""
    p = g.players[idx]
    facing = p.target_tile()
    previous = g._talk_focus.get(idx)
    best, score = None, float("inf")
    for target in options:
        if target.tile == facing:
            best = target
            break
        x, y = target.tile
        distance = math.hypot(p.x / TILE - x - .5, p.y / TILE - y - .5)
        held = previous == target
        if distance > (_LEAVE if held else _ENTER):
            continue
        rank = distance - (_SWITCH if held else 0)
        if rank < score:
            best, score = target, rank
    g._talk_focus[idx] = best
    return best


def quick_key_free(g):
    # E is the default P1 tool cycle, not an override for P2's rebound action.
    return not any(code == pg.K_e and (idx or action != "next")
                   for idx, p in enumerate(g.players) for action, code in p.keys.items())


def _busy(g, idx, p, tile):
    """Incidental proximity must not steal an explicit field action."""
    area = g.world.area
    cell = (area.name, *tile)
    here = int(p.x // TILE), int(p.y // TILE)
    if cell in g.world.tilled or cell in g.world.crops or tile in area.rocks or tile in area.trees:
        return True
    if area.name == AREA_FARM:
        from .world import DIRT, GRASS, GRASS2, PATH
        if tile in g.world.farm_objects:
            return True
        # A hoe aimed at bare farmland must still prepare the next plot.
        if (p.inv and p.inv.selected_entry() == ("tool", "hoe")
                and area.tile(*tile) in (DIRT, GRASS, GRASS2, PATH) and not area.is_solid(*tile)):
            return True
    if area.is_water(*tile) or g._gift_target(idx):
        return True
    forage = g.forage_spawns.get(area.name, {})
    if tile in forage or here in forage:
        return True
    if any(abs(n.x - p.x) < TILE * 1.1 and abs(n.y - p.y) < TILE * 1.1 for n in g.npcs):
        return True
    for field in ("shop", "quest_board", "restoration_board", "mist_gate", "swing", "lookout", "bench"):
        spot = getattr(area, field, None)
        if spot and max(abs(here[0] - spot[0]), abs(here[1] - spot[1])) <= 1:
            return True
    return False


def _keys(g, idx, target):
    p = g.players[idx]
    if getattr(p, "sitting", None):
        return ()
    action = p.keys["action"]
    quick = (pg.K_e,) if idx == 0 and quick_key_free(g) else ()
    tile = p.target_tile()
    if g.world.area.name == AREA_COOP:
        # Reserve the action key for collecting and petting. E still talks.
        collector = getattr(g.world.area, "collector", None)
        near_collector = collector and max(abs(p.x // TILE - collector[0]),
                                           abs(p.y // TILE - collector[1])) <= 1
        if near_collector or any(max(abs(a.x-p.x), abs(a.y-p.y)) < TILE*1.1
                                 for a in g.animals):
            return quick
    if p.inv and p.inv.selected_entry() == ("tool", "fishing_rod"):
        line = g.fishing.get(idx)
        if (line and line.state != "idle") or g.world.area.is_water(*tile):
            return ()
    if target.tile != tile and _busy(g, idx, p, tile):
        return quick
    return quick + (action,)


def target_for(g, idx, kind, *, shortcut=False):
    target = _pick(g, idx, _available(g))
    if target and target.kind == kind:
        key = pg.K_e if shortcut else g.players[idx].keys["action"]
        if key in _keys(g, idx, target):
            return target.key
    return None


def prompts(g, *, by_tile=False):
    """Each avatar shows only keys that currently resolve to this speaker."""
    from .farmbook import keyname

    if g.state != "play" or g.net_mode:
        return {}
    labels = {}
    options = _available(g)
    for idx in range(len(g.players)):
        target = _pick(g, idx, options)
        if target:
            keys = _keys(g, idx, target)
            if keys:
                caption = " / ".join(keyname(k) for k in keys)
                label_id = target if by_tile else (target.kind, target.key)
                labels.setdefault(label_id, []).append((idx, f"P{idx+1}  {caption}"))
    return {k: tuple(parts) for k, parts in labels.items()}


@lru_cache(maxsize=64)
def _plate(name, bindings, encore):
    # Fixed anchors; only contents change, never the position of a key on hop.
    from .farm_hud import ACCENT, TINT

    normal = font(15)
    width = normal.size(name)[0] + 30
    badges = []
    if bindings:
        for idx, label in bindings:
            badges.append((idx, label, font(14, True).size(label)[0] + 14))
        width += sum(w + 7 for _, _, w in badges) + normal.size("搭话")[0] + 7
    s = pg.Surface((max(88, width), 40 if bindings else 34), pg.SRCALPHA)
    panel(s, s.get_rect(), "dark" if bindings else "active" if encore else "paper")
    if not bindings:
        text(s, name, s.get_rect().center, 15, INK, "center")
        return s
    x = text(s, name, (15, 20), 15, CREAM, "midleft").right + 7
    for idx, label, w in badges:
        bevel(s, (x, 9, w, 22), TINT[idx])
        text(s, label, (x+w//2, 20), 14, ACCENT[idx], "center", True)
        x += w + 7
    text(s, "搭话", (x, 20), 15, CREAM, "midleft")
    return s


def draw_plate(s, name, anchor, bindings, encore=False, *, avoid=None):
    plate = _plate(name, bindings, encore)
    rect = plate.get_rect(midbottom=anchor).clamp(s.get_rect())
    if avoid and rect.colliderect(avoid):
        rect.right = avoid.left - 5
    s.blit(plate, rect)
    return rect
