"""Inventory / hotbar-arrange screen (press I) -- CO-OP edition.

Owner: "UI & Rendering" chat. Both players arrange their own 10 locked hotbar
slots AT THE SAME TIME in two side-by-side panes:

    P1 (left pane):    WASD moves the cursor, SPACE picks / places
    P2 (right pane): arrows move the cursor, ENTER picks / places
    (key maps follow P1_KEYS / P2_KEYS, so rebinding carries over)
    mouse:            click slots in either pane; wheel scrolls the pane
                      under the pointer.  I or ESC drops held picks, then closes.

Each pane keeps its own cursor, held pick and backpack scroll. The screen only
RENDERS and routes intent; the actual reordering lives in inventory.py (Core):

    inv.hotbar()        -> list of <=10 entries already shown on the hotbar
    inv.backpack()      -> entries not on the hotbar
    inv.move_slot(a, b) -> reorder within the hotbar
    inv.stow(slot)      -> move hotbar[slot] into the backpack
    inv.equip(bp, slot) -> put backpack[bp] into hotbar slot

Until Core adds those methods a pane still renders and lets you browse; a
status line shows that arranging is inactive. Nothing here mutates Core state
directly (rule: read from self.* / call methods, never poke inventory data).
"""
import math
import pygame

from . import assets, wood
from .farm_hud import inset, ACCENT
from .character_images import HEROES, portrait
from .ui import key_label
from .valley import item_name, NAMES
from . import ui_kit as K
from .settings import (SCREEN_W, SCREEN_H, GOLD, UI_BG, UI_BORDER, WHITE,
                       P1_KEYS, P2_KEYS)

HOT = 10                      # locked hotbar slot count
CELL = 46
STRIDE = 53
PANE_H = 540
PANE_W = 598


class _Pane:
    """One player's arrange pane: own cursor, pick, scroll and click rects."""

    def __init__(self, game, pi, y0, keys, tag):
        self.g = game
        self.pi = pi
        self.y0 = y0
        self.keys = keys              # that player's (rebindable) key map
        self.tag = tag                # "P1" / "P2"
        self.cursor = ("hot", 0)      # ("hot", i) or ("bp", i)
        self.held = None              # picked-up source, same shape as cursor
        self.bp_top = 0               # backpack scroll (row index)
        self.vis_rows = 3             # refreshed each draw (for cursor-follow)
        self._hot_rects = []
        self._bp_rects = []
        self.cols = HOT
        self.x = 32 + pi * 618
        self.y0 = 95

    # ---- player / inventory access ----
    @property
    def player(self):
        players = getattr(self.g, "players", None)
        if players and self.pi < len(players):
            return players[self.pi]
        return None

    @property
    def inv(self):
        p = self.player
        return p.inv if p is not None else None

    def _hotbar(self):
        inv = self.inv
        return list(inv.hotbar())[:HOT] if inv else []

    def _backpack(self):
        inv = self.inv
        if not inv:
            return []
        fn = getattr(inv, "backpack", None)
        if callable(fn):
            try:
                return list(fn())
            except Exception:
                pass
        return list(inv.hotbar())[HOT:]      # fallback: overflow beyond 10

    def _api(self, name):
        fn = getattr(self.inv, name, None)
        return fn if callable(fn) else None

    @property
    def can_arrange(self):
        return self._api("move_slot") is not None

    # ---- intent ----
    def _activate(self, target):
        if target is None:
            return
        if self.held is None:
            if target[0] == 'hot' and target[1] >= len(self._hotbar()):
                return
            self.held = target
            return
        if self.held == target:
            self.held = None
            return
        hk, hi = self.held
        tk, ti = target
        if hk == "hot" and tk == "hot":
            f = self._api("move_slot")
            if f:
                f(hi, ti)
        elif hk == "bp" and tk == "hot":
            f = self._api("equip")
            if f:
                f(hi, ti)
        elif hk == "hot" and tk == "bp":
            f = self._api("stow")
            if f:
                f(hi)
        elif hk == "bp" and tk == "bp":
            self.held = target           # reselect a different backpack item
            return
        self.held = None

    # ---- input (returns True when the event was this pane's) ----
    def handle_key(self, k):
        K = self.keys
        if k == K["action"]:
            self._activate(self.cursor)
            return True
        if k in (K["left"], K["right"], K["up"], K["down"]):
            self._move_cursor(k)
            return True
        return False

    def click(self, pos):
        for rect, i in self._hot_rects:
            if rect.collidepoint(pos):
                self.cursor = ("hot", i)
                self._activate(("hot", i))
                return True
        for rect, i in self._bp_rects:
            if rect.collidepoint(pos):
                self.cursor = ("bp", i)
                self._activate(("bp", i))
                return True
        return False

    def wheel(self, pos, dy):
        if pygame.Rect(self.x, self.y0, PANE_W, PANE_H).collidepoint(pos):
            self.bp_top = max(0, self.bp_top - dy)
            return True
        return False

    def _move_cursor(self, k):
        K = self.keys
        region, i = self.cursor
        n = len(self._backpack())
        cols = self.cols
        if region == "hot":
            if k == K["left"]:
                self.cursor = ("hot", (i - 1) % HOT)
            elif k == K["right"]:
                self.cursor = ("hot", (i + 1) % HOT)
            elif k == K["down"] and n:
                self.cursor = ("bp", min(n - 1, self.bp_top * cols))
        else:
            if k == K["left"]:
                self.cursor = ("bp", max(0, i - 1))
            elif k == K["right"]:
                self.cursor = ("bp", min(n - 1, i + 1)) if n else ("hot", 0)
            elif k == K["down"]:
                self.cursor = ("bp", min(n - 1, i + cols)) if n else self.cursor
            elif k == K["up"]:
                if i - cols < 0:
                    self.cursor = ("hot", 0)
                else:
                    self.cursor = ("bp", i - cols)
            # keep the keyboard cursor on a visible backpack row
            if self.cursor[0] == "bp" and cols:
                row = self.cursor[1] // cols
                if row < self.bp_top:
                    self.bp_top = row
                elif row >= self.bp_top + self.vis_rows:
                    self.bp_top = row - self.vis_rows + 1

    # ---- item names ----
    def _cursor_entry(self):
        region, i = self.cursor
        lst = self._hotbar() if region == "hot" else self._backpack()
        return lst[i] if 0 <= i < len(lst) else None

    def _entry_info(self, entry):
        """(full name, detail) for a slot: 'Blueberry', 'x4  -  sells 50g'."""
        kind, name = entry[0], entry[1]
        if kind == "tool":
            try:
                from .inventory import Inventory
                lab = Inventory.label(entry)
            except Exception:
                lab = str(name).replace("_", " ").title()
            tier = (getattr(self.player, "tool_tiers", None) or {}).get(name, 0)
            return lab, (f"tier {tier}" if tier else "tool")
        name = str(name)
        try:
            from .systems import shop_system as SS
        except Exception:                       # pragma: no cover
            SS = None
        if name.startswith("seed:"):
            lab = name.split(":", 1)[1].replace("_", " ").title() + " Seeds"
        else:
            lab = None
            try:
                from . import fishing
                if name in fishing.FISH_DATA:
                    lab = fishing.display_name(name)
            except Exception:
                lab = None
            if lab is None:
                try:
                    lab = SS.item_label(name) if SS else name.replace("_", " ").title()
                except Exception:
                    lab = name.replace("_", " ").title()
        qty = self.inv.count(name) if self.inv is not None else 0
        price = 0
        try:
            price = SS.sell_value(name) if SS else 0
        except Exception:
            price = 0
        detail = f"x{qty}" + (f"  -  sells {price}g each" if price else "")
        return lab, detail

    def _slot(self, surf, x, y, entry, position):
        r = pygame.Rect(x, y, CELL, CELL)
        held = self.held == position
        chosen = self.cursor == position
        if chosen or held:
            wood.bevel(surf, r.inflate(6,6), ACCENT[self.pi] if chosen else "#4c7e2b")
        fill = "#fff4b3" if chosen else "#c0e479" if held else "#edb86f" if entry else "#f5ce8b"
        inset(surf, r, fill, "#8b4d29" if entry or chosen else "#cf8c45")
        if entry:
            icon = pygame.transform.scale(assets.hotbar_icon(entry),(34,34))
            surf.blit(icon,icon.get_rect(center=r.center))
            if entry[0] == "item":
                count = str(self.inv.count(entry[1]))
                badge = pygame.Rect(0,0,max(16,len(count)*9+4),16)
                badge.bottomright = r.bottomright
                pygame.draw.rect(surf,wood.INK,badge)
                wood.text(surf,count,badge.center,14,wood.CREAM,"center")
        if chosen:
            x,y=r.midtop
            pygame.draw.polygon(surf,wood.INK,[(x-8,y-11),(x+8,y-11),(x,y-2)])
            pygame.draw.polygon(surf,"#ffcc41",[(x-5,y-10),(x+5,y-10),(x,y-5)])
        return r

    def _selection(self, surf, x, y):
        from .systems.shop_system import unit_sell_value
        from .crops import CROPS
        entry=self._cursor_entry()
        rect=wood.panel(surf,(x,y,536,75),"paper")
        if not entry:
            wood.text(surf,"空位",rect.center,18,"#91613a","center")
            return
        kind, key=entry
        label, _ = self._entry_info(entry)
        label = item_name(key,label)
        if kind=="tool":
            detail = {"hoe":"朝空地挥一下，把草坪变成田。",
                      "watering_can":"给耕地浇水，作物睡一觉就会长大。",
                      "axe":"砍树收集木材，交给木木换金币。",
                      "fishing_rod":"朝水面甩竿，看好浮漂。",
                      "pickaxe":"开矿破石，也能铲掉作物。",
                      "sword":"进矿洞时随身带着。"}[key]
            tier=self.player.tool_tiers.get(key,0)
            if tier:
                label+=f"  Lv.{tier}"
        else:
            detail=f"持有 {self.inv.count(key)} 份"
            if key.startswith("seed:") and key[5:] in CROPS:
                detail+=f"     浇水 {CROPS[key[5:]]['grow']} 天后成熟"
            elif unit_sell_value(self.player,key)>0:
                detail+=f"     今日卖价 {unit_sell_value(self.player,key)} G / 份"
        s=pygame.transform.scale(assets.hotbar_icon(entry),(42,42))
        surf.blit(s,(x+17,y+15))
        wood.text(surf,K.ellipsize(wood.font(19,True),label,395),(x+73,y+26),19,wood.INK,"midleft",True)
        wood.text(surf,detail,(x+73,y+50),16,"#71472c","midleft")

    def draw(self, surf):
        x, y = self.x, self.y0
        accent = ACCENT[self.pi]
        wood.panel(surf,(x,y,PANE_W,PANE_H))
        offset = x+37
        face = portrait(HEROES[self.g.skin(self.pi)], 86)
        pygame.draw.ellipse(surf,"#d6a75c",(x+38,y+88,67,9))
        surf.blit(face,(x+27,y+7))
        wood.text(surf,NAMES[self.g.skin(self.pi)],(x+126,y+39),26,wood.INK,"midleft",True)
        wood.text(surf,self.tag,(x+195,y+40),20,accent,"midleft",True)
        labels=[key_label(self.keys[a]) for a in ("up","left","down","right")]
        moves="方向键" if labels==["UP","LEFT","DOWN","RIGHT"] else " ".join(labels)
        action=key_label(self.keys["action"])
        action={"RETURN":"回车","SPACE":"空格"}.get(action,action)
        hint=K.ellipsize(wood.font(16),f"{moves} 移动    {action} 拿起或放下",410)
        wood.text(surf,hint,(x+126,y+74),16,"#734023","midleft")
        if self.held:
            wood.panel(surf,(x+413,y+23,150,36),"green")
            wood.text(surf,"选择交换位置",(x+488,y+41),16,wood.CREAM,"center")
        hot = self._hotbar()
        bp = self._backpack()
        wood.text(surf,"快捷栏",(offset,y+116),18,wood.INK,"midleft",True)
        wood.text(surf,f"{len(hot)} / {HOT}",(x+560,y+116),16,accent,"midright")
        self._hot_rects = []
        for i in range(HOT):
            rect=self._slot(surf,offset+i*STRIDE,y+143,hot[i] if i<len(hot) else None,("hot",i))
            self._hot_rects.append((rect,i))
        wood.text(surf,"随身物品",(offset,y+220),18,wood.INK,"midleft",True)
        wood.text(surf,f"共 {len(bp)} 种",(x+560,y+220),16,accent,"midright")
        rows=math.ceil(len(bp)/self.cols)
        self.bp_top=min(self.bp_top,max(0,rows-self.vis_rows))
        self._bp_rects = []
        for row in range(self.vis_rows):
            for col in range(self.cols):
                i=(self.bp_top+row)*self.cols+col
                rect=self._slot(surf,offset+col*STRIDE,y+247+row*STRIDE,
                                bp[i] if i<len(bp) else None,("bp",i))
                if i<len(bp):
                    self._bp_rects.append((rect,i))
        if rows>self.vis_rows:
            self.g.ui.draw_scrollbar(surf,x+568,y+247,151,rows,self.vis_rows,self.bp_top,
                                     track=K.WELL_LINE,thumb_col=K.WOOD)
        if not bp:
            msg=("背包空空，先去薅两根胡萝卜。" if not self.pi else "家里没余粮，肚子倒是很有余量。")
        else:
            msg="把随身物品换到快捷栏，就能直接使用。"
        wood.text(surf,msg,(x+37,y+421),16,"#844422","midleft")
        self._selection(surf,x+31,y+440)


class InventoryScreen:
    """Both players' panes, live at the same time. Constructor signature is kept
    compatible with Core's lazy `_open_inventory` (player/player_index unused
    now -- the screen always shows everyone)."""

    def __init__(self, game, player=None, player_index=0, on_close=None):
        self.g = game
        self.on_close = on_close
        self.pi = player_index        # kept for Core back-compat; panes are fixed
        self.panes = [_Pane(game, 0, 0, P1_KEYS, "P1"),
                      _Pane(game, 1, PANE_H, P2_KEYS, "P2")]

    # ---- input ----
    def handle_event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for pane in self.panes:
                if pane.click(e.pos):
                    return
            return
        if e.type == pygame.MOUSEWHEEL:
            pos = pygame.mouse.get_pos()
            for pane in self.panes:
                if pane.wheel(pos, e.y):
                    return
            return
        if e.type != pygame.KEYDOWN:
            return
        k = e.key
        if k in (pygame.K_ESCAPE, pygame.K_i):
            holding = [p for p in self.panes if p.held is not None]
            if holding:
                for p in holding:
                    p.held = None     # first press just drops the picks
            else:
                self._close()
            return
        for pane in self.panes:       # disjoint key maps; first taker wins
            if pane.handle_key(k):
                return

    def _close(self):
        self._bg = None
        if self.on_close:
            self.on_close()
        else:
            self.g.state = "play"

    def update(self, dt):
        pass

    # ---- draw ----
    def draw(self, surf):
        if getattr(self, "_bg", None) is None:
            self.g.draw_world()
            self._bg = self.g.screen.copy()
            wood.dim(self._bg,147)
        surf.blit(self._bg,(0,0))
        wood.panel(surf,(466,18,348,70),"wood")
        wood.text(surf,"双人背包",(640,53),29,wood.INK,"center",True)
        for pane in self.panes:
            pane.draw(surf)
        wood.panel(surf,(294,651,692,46),"dark")
        note = ("再次选择同一格取消     I / Esc 放回物品" if any(p.held for p in self.panes)
                else "鼠标点击可交换位置     滚轮翻页     I / Esc 返回农场")
        wood.text(surf,note,(640,674),18,wood.CREAM,"center")
