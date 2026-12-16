"""Two simultaneous hotbar/backpack editors. Keyboard bindings are live.

Cursor, pick and scroll are local to each pane. A pick is a reference, never
a removed stack: cancellation cannot lose items. Inventory owns all swaps.
"""
import math
from dataclasses import dataclass
from functools import lru_cache

import pygame

from . import assets, fishing, wood
from . import ui_kit as K
from .character_images import portrait
from .player_profiles import model_key, short_name
from .crops import CROPS
from .farm_hud import ACCENT, TINT, binding, draw_balance, inset, quantity
from .inventory import HOTBAR_SIZE as HOT, Inventory
from .settings import P1_KEYS, P2_KEYS, SCREEN_W
from .systems.shop_system import unit_sell_value
from .inventory_locator import ALL, CATEGORIES, category, positions
from .local_text import item_name

CELL = 46
STRIDE = 53
PANE_H = 540
PANE_W = 598
ROWS = 3
CLOSE = pygame.Rect(SCREEN_W - 245, 650, 213, 49)
DRAG_THRESHOLD = 5
EDGE_WAIT = .44
EDGE_REPEAT = .15
UNDO_KEYS = (pygame.K_F1, pygame.K_F2)
TOOL_TIPS = {
    "hoe": "朝空地挥一下，把草坪变成田。",
    "watering_can": "给耕地浇水，睡一觉作物就会长大。",
    "axe": "同一棵树砍三下获得木材，可交给木木换金币。",
    "fishing_rod": "朝水面甩竿，看好浮漂。",
    "pickaxe": "开矿破石，也能铲掉作物。",
    "sword": "进矿洞时随身带着。",
}


@lru_cache(256)
def _icon(entry, size):
    return pygame.transform.scale(assets.hotbar_icon(entry), (size, size))


@dataclass(frozen=True)
class _Stack:
    inv: Inventory
    position: tuple
    entry: tuple


@dataclass
class _Drag:
    pane: int
    pick: _Stack
    origin: tuple
    pointer: tuple
    moving: bool = False
    edge: int = 0
    edge_time: float = 0.0

    @property
    def source(self):
        return self.pick.position

    @property
    def entry(self):
        return self.pick.entry

    def move(self, pos):
        self.pointer = pos
        dx, dy = pos[0] - self.origin[0], pos[1] - self.origin[1]
        self.moving |= dx * dx + dy * dy >= DRAG_THRESHOLD**2


class _Pane:
    """One player's arrange pane. Drawing and pointer events use the same grid."""

    def __init__(self, game, pi, keys):
        self.g = game
        self.pi = pi
        self.keys = keys
        self.cursor = ("hot", 0)
        self._pick = None
        self._undo = None
        self.feedback = ""
        self.feedback_time = 0.0
        self.bp_top = 0
        self.find = ALL
        self.pointer_preview = False
        self.x = 32 + pi * 618
        self.y0 = 95
        self.bounds = pygame.Rect(self.x, self.y0, PANE_W, PANE_H)

    @property
    def player(self):
        return self.g.players[self.pi]

    @property
    def inv(self):
        return self.player.inv

    @property
    def held(self):
        return self._pick.position if self._pick else None

    def cancel_pick(self):
        self._pick = None

    def _ref(self, position):
        return _Stack(self.inv, position, self._entry(position))

    def _same_stack(self, ref):
        return ref.inv is self.inv and ref.entry is not None and self._entry(ref.position) == ref.entry

    def flash(self, line):
        self.feedback, self.feedback_time = line, 2.2

    def undo_rect(self):
        return pygame.Rect(self.x+487, self.y0+24, 75, 36)

    def undo_key_free(self):
        key = UNDO_KEYS[self.pi]
        return key not in P1_KEYS.values() and key not in P2_KEYS.values()

    def undo(self):
        undo, self._undo = self._undo, None
        if undo is None:
            return
        if not all(self._same_stack(ref) for ref in undo):
            self.flash("物品已变化，不能撤回")
            return
        self.cancel_pick()
        source, target = (ref.position for ref in undo)
        self._move_slots(source, target)
        self.cursor = source
        self.pointer_preview = False
        if source[0] == "bp":
            row = source[1]//HOT
            self._scroll_to(min(row, max(self.bp_top, row - ROWS + 1)))
        self.flash("已撤回这次交换")
        self.g.audio.play("ui_move")

    def _entry(self, position):
        region, i = position
        entries = self.inv.hotbar() if region == "hot" else self.inv.backpack()
        return entries[i] if 0 <= i < len(entries) else None

    def _activate(self, target):
        if self._pick and not self._same_stack(self._pick):
            self.cancel_pick()
            self.flash("拿起的物品已变化，已取消")
            return
        if not self._entry(target):
            return
        if self._pick is None:
            self._pick = self._ref(target)
        elif self.held == target:
            self.cancel_pick()
        else:
            self._swap(self.held, target)
            self.cancel_pick()
        self.g.audio.play("ui_select")

    def _move_slots(self, source, target):
        src, dst = (i + (HOT if region == "bp" else 0) for region, i in (source, target))
        self.inv.move_slot(src, dst)

    def _swap(self, source, target):
        a, b = self._ref(source), self._ref(target)
        if a.entry is None or b.entry is None or source == target:
            return
        self._move_slots(source, target)
        self._undo = (_Stack(a.inv, source, b.entry), _Stack(b.inv, target, a.entry))
        self.flash("已交换，可撤回")

    def finder_rect(self, index):
        """Category tags and the adjacent next-match button, per player."""
        if index == len(CATEGORIES):
            return pygame.Rect(self.x+477, self.y0+408, 84, 27)
        return pygame.Rect(self.x+37+index*55, self.y0+408, 50, 27)

    def _locate(self, kind, groups):
        """Focus a real grid cell, never equip, swap or take anything."""
        hits = groups[kind]
        if not hits:
            return
        advance = self.find == kind
        self.find = kind
        self.pointer_preview = False
        if advance or kind != ALL:
            i = hits.index(self.cursor) + 1 if advance and self.cursor in hits else 0
            self.cursor = hits[i % len(hits)]
            if self.cursor[0] == "bp":
                row = self.cursor[1] // HOT
                self.bp_top = min(row, max(self.bp_top, row - ROWS + 1))
        self.g.audio.play("ui_move")

    def handle_key(self, key, *, paging=False):
        if key == UNDO_KEYS[self.pi] and self.undo_key_free():
            self.undo()
            return True
        if paging and key in (self.keys["up"], self.keys["down"]):
            self.pointer_preview = False
            self._page_cursor(1 if key == self.keys["down"] else -1)
            return True
        if key == self.keys["action"]:
            self.pointer_preview = False
            self._activate(self.cursor)
            return True
        if key in (self.keys["left"], self.keys["right"], self.keys["up"], self.keys["down"]):
            self.pointer_preview = False
            self._move_cursor(key)
            return True
        if key in (self.keys["prev"], self.keys["next"], self.keys["emote"]):
            groups = positions(self.inv.hotbar(), self.inv.backpack())
            available = [name for name in CATEGORIES if groups[name]]
            kind = self.find if self.find in available else ALL
            if key != self.keys["emote"] and available:
                step = 1 if key == self.keys["next"] else -1
                kind = available[(available.index(kind) + step) % len(available)]
            self._locate(kind, groups)
            return True
        return False

    def slot_rect(self, region, i):
        row, col = divmod(i, HOT)
        top = 143 if region == "hot" else 247 + (row - self.bp_top) * STRIDE
        return pygame.Rect(self.x + 37 + col * STRIDE, self.y0 + top, CELL, CELL)

    def _slot_at(self, pos, hot, bp):
        if not self.bounds.collidepoint(pos):
            return None
        start = self.bp_top * HOT
        visible = range(start, min(start + ROWS * HOT, len(bp)))
        for region, indices in (("hot", range(len(hot))), ("bp", visible)):
            for i in indices:
                if self.slot_rect(region, i).collidepoint(pos):
                    return region, i
        return None

    def drop_target(self, pos, source):
        hot, bp = self.inv.hotbar(), self.inv.backpack()
        target = self._slot_at(pos, hot, bp)
        if target:
            return target
        # Storage is packed rather than sparse: an empty cell can place a
        # stack at the end of its own region, never create invisible gaps.
        region = source[0]
        entries = hot if region == "hot" else bp
        first = 0 if region == "hot" else self.bp_top * HOT
        last = HOT if region == "hot" else first + HOT * ROWS
        if entries and any(self.slot_rect(region, i).collidepoint(pos)
                           for i in range(max(first, len(entries)), last)):
            return region, len(entries) - 1
        return None

    def click(self, pos):
        if not self.bounds.collidepoint(pos):
            return False
        if self.undo_rect().collidepoint(pos):
            self.undo()
            return True
        if self._scroll_hit(pos):
            self.pointer_preview = False
            return True
        hot, bp = self.inv.hotbar(), self.inv.backpack()
        for i, kind in enumerate((*CATEGORIES, self.find)):
            if self.finder_rect(i).collidepoint(pos):
                self._locate(kind, positions(hot, bp))
                return True
        target = self._slot_at(pos, hot, bp)
        if not target:
            return False
        self.cursor = target
        self._activate(target)
        return True

    def _clamp(self, hot, bp):
        """Inventory persists between openings, but stacks may disappear."""
        self.bp_top = max(0, min(self.bp_top, math.ceil(len(bp) / HOT) - ROWS))
        region, i = self.cursor
        if region == "bp" and bp:
            row = min(max(i // HOT, self.bp_top), self.bp_top + ROWS - 1)
            self.cursor = ("bp", min(row * HOT + i % HOT, len(bp) - 1))
        else:
            self.cursor = ("hot", min(i, max(0, len(hot) - 1)))
        if self._pick and not self._same_stack(self._pick):
            self.cancel_pick()
            self.flash("拿起的物品已变化，已取消")

    def scroll_rect(self):
        return pygame.Rect(self.x+565, self.y0+247, 18, (ROWS-1)*STRIDE+CELL)

    def _max_scroll(self):
        return max(0, math.ceil(len(self.inv.backpack()) / HOT) - ROWS)

    def _scroll_to(self, row):
        before = self.bp_top
        self.bp_top = row
        self._clamp(self.inv.hotbar(), self.inv.backpack())
        return self.bp_top != before

    def _scroll_hit(self, pos):
        track = self.scroll_rect()
        if not track.collidepoint(pos):
            return False
        last = self._max_scroll()
        if last:
            y = pos[1] - track.top
            if y < 16 or y >= track.h-16:
                self._scroll_to(self.bp_top + (-1 if y < 16 else 1))
            else:
                self._scroll_to(round(last * (y-16) / max(1, track.h-33)))
        return True

    def _page_cursor(self, step):
        region, i = self.cursor
        bag = len(self.inv.backpack())
        if not bag or (region == "hot" and step < 0):
            return
        if region == "hot":
            self.cursor = ("bp", min(bag-1, self.bp_top*HOT + i))
            return
        row, col = divmod(i, HOT)
        row += step * ROWS
        if row < 0:
            self.cursor = ("hot", col)
            return
        row = min(row, (bag-1)//HOT)
        self.cursor = ("bp", min(bag-1, row*HOT + col))
        self._scroll_to(self.bp_top + step * ROWS)

    def visible(self, position):
        region, i = position
        return region == "hot" or self.bp_top <= i//HOT < self.bp_top + ROWS

    def edge_step(self, pointer):
        """The held stack stays in its real slot while this pane scrolls."""
        last = self._max_scroll()
        if not last or not self.bounds.collidepoint(pointer):
            return 0
        first = self.slot_rect("bp", self.bp_top*HOT)
        final = self.slot_rect("bp", (self.bp_top+ROWS-1)*HOT + HOT-1)
        x, y = pointer
        if not first.left <= x < final.right:
            return 0
        if self.bp_top and first.top-9 <= y <= first.top+10:
            return -1
        if self.bp_top < last and final.bottom-10 <= y <= final.bottom+7:
            return 1
        return 0

    def wheel(self, pos, dy):
        if not self.bounds.collidepoint(pos):
            return False
        self._scroll_to(self.bp_top - dy)
        return True

    def _move_cursor(self, key):
        keys = self.keys
        region, i = self.cursor
        n = len(self.inv.backpack())
        if region == "hot":
            if key in (keys["left"], keys["right"]):
                step = 1 if key == keys["right"] else -1
                self.cursor = ("hot", (i + step) % max(1, len(self.inv.hotbar())))
            elif key == keys["down"] and n:
                self.cursor = ("bp", min(n - 1, self.bp_top * HOT + i))
            return
        if not n or (key == keys["up"] and i < HOT):
            self.cursor = ("hot", i % HOT)
            return
        # At the bottom, holding Down must not drift right to the last stack.
        if key == keys["down"] and (i // HOT + 1) * HOT >= n:
            return
        step = {keys["left"]: -1, keys["right"]: 1, keys["up"]: -HOT, keys["down"]: HOT}
        i = max(0, min(n - 1, i + step[key]))
        self.cursor = ("bp", i)
        row = i // HOT
        self.bp_top = min(row, max(self.bp_top, row - ROWS + 1))

    @staticmethod
    def _label(entry):
        key = entry[1]
        return fishing.display_name(key) if key in fishing.FISH_DATA else Inventory.label(entry)

    def _entry_info(self, entry):
        """Underlying label and detail; localise the label at display time."""
        kind, key = entry
        label = self._label(entry)
        if kind == "tool":
            return label, TOOL_TIPS.get(key, "工具")
        count = self.inv.count(key)
        price = unit_sell_value(self.player, key)
        detail = f"× {count:,}"
        if key.startswith("seed:") and key[5:] in CROPS:
            detail += f"     浇水 {CROPS[key[5:]]['grow']} 天后成熟"
        elif price > 0:
            detail += f"     单价 {price:,} G     合计 {price * count:,} G"
        return label, detail

    def _slot(self, surf, entry, position, hover, lift):
        r = self.slot_rect(*position)
        held = self.held == position
        chosen = self.cursor == position
        hovered = position == hover
        accent = ACCENT[self.pi]
        if chosen or held:
            wood.bevel(surf, r.inflate(6, 6), wood.LEAF if held else accent)
        fill = "#f2c37e" if entry else "#f5d598"
        if held:
            fill = "#d5ee97"
        elif chosen or hovered:
            fill = "#fff5c3"
        inset(surf, r, fill, accent if hovered else "#98552b" if entry else "#dfac66")
        if not entry:
            return
        icon = _icon(entry, 34)
        if held:
            shadow = pygame.Rect(0, 0, 26 - lift, 5)
            shadow.midbottom = r.centerx, r.bottom - 4
            pygame.draw.ellipse(surf, "#adc36c", shadow)
        surf.blit(icon, icon.get_rect(center=r.center).move(0, -2-lift if held else 0))
        if entry[0] == "item":
            quantity(surf, self.inv.count(entry[1]), r)
        if self.find != ALL and category(entry) == self.find:
            # A little leaf marks hits, including those outside the active row.
            x, y = r.right - 9, r.top + 8
            pygame.draw.circle(surf, wood.LEAF, (x, y), 6)
            pygame.draw.polygon(surf, "#efffaa", [(x-3, y+2), (x-2, y-2), (x+3, y-3),
                                                  (x+2, y+1), (x-1, y+3)])
        if position == ("hot", self.inv.selected):
            wood.bevel(surf, (r.x + 6, r.bottom - 6, 15, 4), accent, 1)
        if chosen:
            x, y = r.midtop
            pygame.draw.polygon(surf, wood.INK, [(x-8, y-11), (x+8, y-11), (x, y-2)])
            pygame.draw.polygon(surf, "#ffcc41", [(x-5, y-10), (x+5, y-10), (x, y-5)])

    def _finder(self, surf, groups, pointer):
        """Grey out empty categories, but leave all physical slots usable."""
        for i, name in enumerate((*CATEGORIES, "下一件")):
            r = self.finder_rect(i)
            active = name == self.find
            enabled = bool(groups.get(name, groups[self.find]))
            hovered = enabled and r.collidepoint(pointer)
            rim = wood.LEAF if active else "#bd894f" if enabled else "#e9c789"
            if active:
                face = "#588445" if hovered else "#48713e"
            else:
                face = "#fff6d4" if hovered else "#f9dfa6" if enabled else "#f5d9a0"
            wood.bevel(surf, r, rim, 4)
            wood.bevel(surf, r.inflate(-4, -4), face, 2)
            color = wood.CREAM if active else wood.INK if enabled else "#9c7a52"
            wood.text(surf, name, r.center, 15, color, "center", active or hovered)
            if name == "下一件":
                x, y = r.right - 12, r.centery
                pygame.draw.polygon(surf, color, [(x-2, y-4), (x+2, y), (x-2, y+4)])

    def _selection(self, surf, x, y, hover, hits):
        entry = self._entry(hover or self.cursor)
        if not entry:
            return
        label, detail = self._entry_info(entry)
        label = item_name(entry[1], label)
        if entry[0] == "tool":
            tier = self.player.tool_tiers.get(entry[1], 0)
            if tier:
                label += f"  Lv.{tier}"
        inset(surf, (x, y, 536, 72), wood.CREAM, "#b67438")
        inset(surf, (x+12, y+10, 52, 52), TINT[self.pi])
        surf.blit(_icon(entry, 42), (x+17, y+15))
        # If a large total won't fit, keep both amounts on separate lines
        # rather than cutting the most significant part out of the sale.
        wrapped = wood.font(16).size(detail)[0] > 438 and "     " in detail
        title_y = y + (15 if wrapped else 21)
        width = 438
        if self.find != ALL:
            target = hover or self.cursor
            total = len(hits)
            rank = f"{hits.index(target)+1} / {total}" if target in hits else f"共 {total} 格"
            stamp = wood.text(surf, f"定位 · {self.find}  {rank}", (x+516, title_y), 15,
                              wood.LEAF, "midright", True)
            width -= stamp.width + 12
        wood.text(surf, K.ellipsize(wood.font(19, True), label, width),
                  (x+77, title_y), 19, wood.INK, "midleft", True)
        lines = detail.rsplit("     ", 1) if wrapped else [detail]
        for i, line in enumerate(lines):
            size = 15 if wrapped else 16
            wood.text(surf, K.ellipsize(wood.font(size), line, 438),
                      (x+77, y+(36+i*18 if wrapped else 48)), size, "#71472c", "midleft")

    def _header(self, surf, lift):
        x, y = self.x, self.y0
        owner = self.g.players[self.pi]
        inset(surf, (x+36, y+22, 74, 74), TINT[self.pi])
        # Leave room above the ears throughout the idle bounce.
        pygame.draw.ellipse(surf, "#d6a75c", (x+48+lift, y+84, 51-2*lift, 6))
        surf.blit(portrait(model_key(owner), 64), (x+41, y+28-lift))
        label = short_name(owner, 128, 22)
        title = wood.text(surf, label, (x+125, y+42), 22, wood.INK, "midleft", True)
        wood.bevel(surf, (title.right+11, y+32, 40, 24), ACCENT[self.pi])
        wood.text(surf, f"P{self.pi+1}", (title.right+31, y+43), 16, wood.CREAM, "center", True)
        labels = [binding(self.keys[a]) for a in ("up", "left", "down", "right")]
        moves = "方向键" if labels == ["UP", "LEFT", "DOWN", "RIGHT"] else " ".join(labels)
        action = binding(self.keys["action"])
        prev, nxt, jump = (binding(self.keys[a]) for a in ("prev", "next", "emote"))
        cycle = "逗号/句号" if (prev, nxt) == (",", ".") else f"{prev}/{nxt}"
        jump = "斜杠" if jump == "/" else jump
        hint = f"{moves} 移动  ·  {action} {'交换' if self.held else '拿起'}  ·  {cycle} 分类  ·  {jump} 下一个"
        wood.text(surf, K.ellipsize(wood.font(16), hint, 425),
                  (x+126, y+76), 16, "#734023", "midleft")
        entry = self._entry(self.held) if self.held else self.inv.selected_entry()
        if entry:
            kind = "green" if self.held else "dark"
            wood.panel(surf, (x+314, y+24, 167, 36), kind)
            surf.blit(_icon(entry, 22), (x+325, y+31))
            status = "拿起" if self.held else "装备"
            label = item_name(entry[1], self._label(entry))
            line = K.ellipsize(wood.font(15), f"{status} · {label}", 116)
            wood.text(surf, line, (x+352, y+42), 15, wood.CREAM, "midleft")

    def _draw_undo(self, surf, pointer):
        r = self.undo_rect()
        label = f"撤回 {binding(UNDO_KEYS[self.pi])}" if self.undo_key_free() else "撤回"
        if self._undo:
            wood.panel(surf, r, "active" if r.collidepoint(pointer) else "green")
            color = wood.INK if r.collidepoint(pointer) else wood.CREAM
        else:
            inset(surf, r, "#f4d99f", "#d5a365")
            color = "#89653e"
        wood.text(surf, label, r.center, 14, color, "center", True)
        if self.feedback_time > 0:
            wood.text(surf, self.feedback, (r.right, self.y0+96), 13, wood.LEAF,
                      "midright")

    def draw(self, surf, elapsed, pointer):
        x, y = self.x, self.y0
        hot, bp = self.inv.hotbar(), self.inv.backpack()
        self._clamp(hot, bp)
        hover = self._slot_at(pointer, hot, bp) if self.pointer_preview else None
        lift = round(1.5 * (1 + math.sin(3 * elapsed + self.pi * math.pi)))
        if getattr(self.g, "reduce_motion", False):
            lift = 0
        groups = positions(hot, bp)
        if not groups[self.find]:
            self.find = ALL
        wood.panel(surf, self.bounds)
        self._header(surf, lift)
        self._draw_undo(surf, pointer)
        rows = math.ceil(len(bp) / HOT)
        count = f"共 {len(bp)} 种"
        if rows > ROWS:
            count = f"第 {self.bp_top+1}–{self.bp_top+ROWS} 行    {count}"
            r = self.scroll_rect()
            self.g.ui.draw_scrollbar(surf, r.x+5, r.y+17, r.h-34, rows, ROWS, self.bp_top,
                                     track=K.WELL_LINE, thumb_col=K.WOOD)
            for step, cy in ((-1, r.top+7), (1, r.bottom-7)):
                active = 0 <= self.bp_top + step <= rows - ROWS
                cx = r.centerx
                pygame.draw.polygon(surf, ACCENT[self.pi] if active else "#b78d5e",
                                    [(cx-5, cy-3*step), (cx+5, cy-3*step), (cx, cy+4*step)])
        for title, caption, top in (("快捷栏", f"{len(hot)} / {HOT}", y+116),
                                    ("随身物品", count, y+220)):
            label = wood.text(surf, title, (x+37, top), 18, wood.INK, "midleft", True)
            end = wood.text(surf, caption, (x+560, top), 16, ACCENT[self.pi], "midright", True)
            pygame.draw.line(surf, "#ddb06d", (label.right+12, top), (end.left-12, top), 2)
        for i in range(HOT):
            self._slot(surf, hot[i] if i < len(hot) else None, ("hot", i), hover, lift)
        for i in range(self.bp_top * HOT, (self.bp_top + ROWS) * HOT):
            self._slot(surf, bp[i] if i < len(bp) else None, ("bp", i), hover, lift)
        self._finder(surf, groups, pointer)
        self._selection(surf, x+31, y+440, hover, groups[self.find])


class InventoryScreen:
    """Shared screen. Either keyboard or the pointer can close it."""

    def __init__(self, game, player=None, player_index=0, on_close=None):
        self.g = game
        self.on_close = on_close
        self.pi = player_index  # Core compatibility; both panes stay live
        self.panes = [_Pane(game, 0, P1_KEYS), _Pane(game, 1, P2_KEYS)]
        self._bg = None
        self.drag = None
        self._undo_down = set()
        self.pointer = (-1, -1)
        self.elapsed = 0.0

    def handle_event(self, e):
        if hasattr(e, "pos"):
            self.pointer = e.pos
        if e.type == pygame.MOUSEMOTION:
            if self.drag:
                self.drag.move(e.pos)
            for pane in self.panes:
                pane.pointer_preview = pane.bounds.collidepoint(e.pos)
        elif e.type == pygame.WINDOWFOCUSLOST:
            self.drag = None
            self._undo_down.clear()
            for pane in self.panes:
                pane.pointer_preview = False
        elif e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 1 and CLOSE.collidepoint(e.pos):
                self._back()
                return
            if e.button == 3 and self.drag:
                self.drag = None
                return
            for pane in self.panes:
                if e.button == 3 and pane.bounds.collidepoint(e.pos):
                    pane.cancel_pick()
                    return
                if e.button == 1 and pane.bounds.collidepoint(e.pos):
                    target = pane._slot_at(e.pos, pane.inv.hotbar(), pane.inv.backpack())
                    if target:
                        self.drag = _Drag(pane.pi, pane._ref(target), e.pos, e.pos)
                    else:
                        pane.click(e.pos)
                    return
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag:
            drag, self.drag = self.drag, None
            drag.move(e.pos)
            pane = self.panes[drag.pane]
            if not pane._same_stack(drag.pick):
                pane.flash("拖动的物品已变化，已取消")
                return
            if not drag.moving:
                pane.click(e.pos)
                return
            target = pane.drop_target(e.pos, drag.source)
            if target and target != drag.source:
                pane._swap(drag.source, target)
                pane.cancel_pick()
                pane.cursor = target
                self.g.audio.play("ui_select")
        elif e.type == pygame.MOUSEWHEEL:
            pos = self.drag.pointer if self.drag else getattr(e, "pos", pygame.mouse.get_pos())
            for pane in self.panes:
                if pane.wheel(pos, e.y):
                    return
        elif e.type == pygame.KEYUP:
            self._undo_down.discard(e.key)
        elif e.type == pygame.KEYDOWN:
            if e.key in UNDO_KEYS and self.panes[UNDO_KEYS.index(e.key)].undo_key_free():
                if e.key in self._undo_down or getattr(e, "repeat", False):
                    return
                if getattr(e, "scancode", 0):
                    self._undo_down.add(e.key)
            close = e.key == pygame.K_ESCAPE or (e.key == pygame.K_i and not any(
                e.key in pane.keys.values() for pane in self.panes))
            if getattr(e, "repeat", False) and e.key in (
                    pygame.K_ESCAPE, pygame.K_i, P1_KEYS["action"], P2_KEYS["action"]):
                return
            if close:
                self._back()
                return
            paging = bool(getattr(e, "mod", 0) & pygame.KMOD_SHIFT) and e.key not in (
                pygame.K_LSHIFT, pygame.K_RSHIFT)
            for pane in self.panes:
                if pane.handle_key(e.key, paging=paging):
                    if self.drag and self.drag.pane == pane.pi:
                        self.drag = None
                    return

    def _back(self):
        if self.drag:
            self.drag = None
            return
        if any(p.held for p in self.panes):
            for pane in self.panes:
                pane.cancel_pick()
            return
        self._bg = None
        self._undo_down.clear()
        for pane in self.panes:
            pane.pointer_preview = False
            pane.find = ALL
            pane._undo, pane.feedback_time = None, 0.0
        if self.on_close:
            self.on_close()
        else:
            self.g.state = "play"

    def update(self, dt):
        self.elapsed += dt
        for pane in self.panes:
            pane.feedback_time = max(0.0, pane.feedback_time - dt)
        drag = self.drag
        if not drag or not drag.moving:
            return
        pane = self.panes[drag.pane]
        direction = pane.edge_step(drag.pointer)
        if direction != drag.edge:
            drag.edge, drag.edge_time = direction, EDGE_WAIT
        if direction:
            drag.edge_time -= dt
            if drag.edge_time <= 0:
                pane._scroll_to(pane.bp_top + direction)
                drag.edge_time = EDGE_REPEAT

    def draw(self, surf):
        if self._bg is None:
            self.g.draw_world()
            self._bg = self.g.screen.copy()
            wood.dim(self._bg, 147)
        surf.blit(self._bg, (0, 0))
        pointer = self.pointer
        wood.panel(surf, (32, 24, 232, 48), "green")
        wood.text(surf, "双人背包", (148, 48), 24, wood.CREAM, "center", True)
        wood.panel(surf, (987, 26, 261, 44), "dark")
        wood.text(surf, "金币", (1006, 48), 15, wood.CREAM, "midleft")
        draw_balance(self.g, surf, (1055, 34, 174, 28))
        for pane in self.panes:
            pane.draw(surf, self.elapsed, pointer)
        wood.panel(surf, (32, 650, 985, 49), "dark")
        note = "拖拽可贴边翻页  ·  Shift + 各自上下键跳页  ·  右键取消  ·  Esc 返回"
        if self.drag and self.drag.edge:
            note = "向上翻页 · 松开鼠标即可放下" if self.drag.edge < 0 else "向下翻页 · 松开鼠标即可放下"
        wood.text(surf, note, (524, 673), 17, wood.CREAM, "center")
        title = "放回物品" if any(p.held for p in self.panes) else "返回游戏"
        wood.button(surf, CLOSE, title, CLOSE.collidepoint(pointer), 19)
        if self.drag and self.drag.moving:
            drag = self.drag
            pane = self.panes[drag.pane]
            src = pane.slot_rect(*drag.source)
            if pane.visible(drag.source):
                pygame.draw.rect(surf, wood.LEAF, src.inflate(4, 4), 2, border_radius=4)
            if drag.edge:
                track = pane.scroll_rect()
                y = track.top-6 if drag.edge < 0 else track.bottom+3
                edge = pygame.Rect(pane.x+38, y, STRIDE*HOT-7, 3)
                pygame.draw.rect(surf, wood.LEAF, edge, border_radius=2)
            target = pane.drop_target(pointer, drag.source)
            if target:
                r = pane.slot_rect(*target)
                pygame.draw.rect(surf, wood.LEAF, r.inflate(7, 7), 3, border_radius=4)
            ghost = pygame.Rect(0, 0, 47, 47)
            ghost.center = pointer[0] + 13, pointer[1] + 12
            ghost.clamp_ip(surf.get_rect().inflate(-4, -4))
            wood.bevel(surf, ghost, "#fff2b3" if target else "#e9ba81", 3)
            icon = _icon(drag.entry, 34)
            surf.blit(icon, icon.get_rect(center=ghost.center))
