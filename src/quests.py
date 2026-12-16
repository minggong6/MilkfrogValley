"""Town fetch-quests: bring requested goods to the quest board for gold.

Quest generation is pure/data-driven; the QuestMenu UI reads/writes game.gold, game.active_quests and the players' inventories.
"""
import random
import pygame
from .settings import SCREEN_W, SCREEN_H
from .crops import CROPS
from .fishing import FISH
from . import loot
from .local_text import item_name as ui_item



def value(item):
    if item in CROPS:
        return CROPS[item]["sell"]
    if item in FISH:
        return FISH[item]
    return loot.sell_value(item)


def label(item):
    if loot.is_material(item):
        return loot.label(item)
    return item.replace("_", " ").title()


# item id -> short hint telling the player where to find/produce it.
# Pure function of the item, so it never has to be stored in the save.
_ORE = {"copper", "iron", "gold_ore", "iridium_ore"}
_MONSTER_MAT = {"slime_goo", "bat_wing", "bone", "essence", "void_essence"}
_HUNT_MAT = {"meat", "hide", "pelt"}


def _fish_where(item):
    """Location hint for a fish, read from fishing's own data so it always
    matches the catalogue (freshwater vs saltwater, forest-pond-only apex).

    Prefers a public ``fishing.habitat(id)`` helper if Chat 3 adds one; until
    then it derives the answer from the tier + pool tables already in
    fishing.py. Falls back safely to the generic freshwater line if the data
    isn't shaped as expected.
    """
    from . import fishing as fsh
    hb = getattr(fsh, "habitat", None)
    if callable(hb):
        try:
            return hb(item)
        except Exception:
            pass
    g = lambda n: getattr(fsh, n, [])
    fresh_apex = set(g("_FRESH_LEGENDARY")) | set(g("_FRESH_LEVIATHAN"))
    sea_apex = set(g("_SEA_LEGENDARY")) | set(g("_SEA_LEVIATHAN"))
    sea_all = (set(g("_SEA_COMMON")) | set(g("_SEA_UNCOMMON"))
               | set(g("_SEA_RARE")) | sea_apex)
    if item in fresh_apex:
        return "the forest pond only (legendary catch)"
    if item in sea_apex:
        return "the open sea only (legendary catch)"
    if item in sea_all:
        return "fish the Beach (saltwater)"
    return "fish any freshwater pond or the forest pond"


def where(item):
    if item in CROPS:
        return "grow it on the Farm"
    if item in FISH:
        return _fish_where(item)
    if item == "wood":
        return "chop trees (Farm / Forest)"
    if item == "stone":
        return "break rocks in the Mine"
    if item in _ORE:
        return "mine ore in the Mine"
    if item in _MONSTER_MAT:
        return "fight monsters in the Mine"
    if item in _HUNT_MAT:
        return "hunt animals in the Forest"
    # new registry materials we don't know by name yet: hint from their cat
    if loot.is_material(item):
        cat = loot.MATERIALS[item].get("cat")
        if cat == "ore":
            return "mine ore in the Mine"
        if cat == "resource":
            return "gather it (Farm / Forest / Mine)"
        if cat == "mat":
            return "monster drops / hunting"
        if cat in ("gem", "gems", "crystal"):
            return "break rocks deep in the Mine"
        if cat in ("forage", "flower"):
            return "forage in the Forest / Meadow"
        if cat == "artisan":
            return "make it in an artisan machine on the Farm"
        if cat in ("relic", "trophy"):
            return "a rare find -- festivals, bosses & treasure"
    try:
        from .cooking import FOODS
        if item in FOODS:
            return "cook it at the Stove at home"
    except Exception:
        pass
    return "ask around town"


_POOL = None
# never board errands: once-a-year trophies, keepsakes, key items and crafted
# consumables/tools (a quest must ask for something you can go and gather)
QUEST_EXCLUDE = {"golden_egg", "twin_locket", "city_key", "cursed_gear"}
QUEST_EXCLUDE_CATS = {"trophy", "relic", "bomb", "tool", "machine", "farming", "key"}


def _questable(item):
    if item in QUEST_EXCLUDE:
        return False
    if loot.is_material(item) and item not in CROPS and item not in FISH:
        if loot.MATERIALS[item].get("cat") in QUEST_EXCLUDE_CATS:
            return False
    return 0 < value(item) <= 400


def _pool():
    global _POOL
    if _POOL is None:
        # Single source of truth (docs/TASK_no_hardcode.md): the quest pool is
        # derived from the item registries — crops.CROPS, fishing.FISH and
        # loot.MATERIALS — so anything added to a registry becomes questable
        # automatically. value(i) > 0 keeps unsellable placeholders out.
        items = list(CROPS.keys()) + list(FISH.keys()) + list(loot.MATERIALS)
        # cap at 400g so legendary/leviathan fish and iridium-tier loot never
        # become "fetch 3x" board quests (those are trophies, not errands)
        _POOL = [i for i in dict.fromkeys(items) if _questable(i)]
    return _POOL


def generate(rng=random):
    pool = _pool()
    item = rng.choice(pool)
    # artisan goods are ~half the registry (every crop has a jam/juice/pickle);
    # thin them out so the board still mostly asks for things you can gather
    if (loot.is_material(item) and loot.MATERIALS[item].get("cat") == "artisan"
            and rng.random() < 0.6):
        item = rng.choice(pool)
    v = value(item)
    if v <= 10:
        qty = rng.randint(8, 16)
    elif v <= 80:
        qty = rng.randint(4, 8)
    else:
        qty = rng.randint(2, 4)
    reward = int(v * qty * 1.6 + 40)
    q = {"item": item, "qty": qty, "reward": reward}
    who = _requester(item, rng)
    if who:
        q["npc"] = who
    return q


# friendship points a villager gains when you finish THEIR request (half a heart)
QUEST_FRIEND_PTS = 25


def _requester(item, rng=random):
    """A villager who'd ask for this item (someone who loves/likes it when
    possible) -- quests become little favours for your neighbours."""
    try:
        from . import story_data as SD
        names = sorted(SD.VILLAGERS)
        fans = [n for n in names if SD.taste(n, item) in ("love", "like")]
        return rng.choice(fans or names)
    except Exception:
        return None


def requester_name(q):
    who = q.get("npc") if isinstance(q, dict) else None
    if not who:
        return None
    try:
        from . import story_data as SD
        return SD.display(who)
    except Exception:
        return who


def to_dict(q):
    d = {"item": q["item"], "qty": q["qty"], "reward": q["reward"]}
    if q.get("npc"):
        d["npc"] = str(q["npc"])
    return d


# Localize the catalogue hints without changing the public where() API.
_SOURCES = {
    "grow it on the Farm": "农场种植",
    "the forest pond only (legendary catch)": "仅森林池塘 · 传说鱼",
    "the open sea only (legendary catch)": "仅外海 · 传说鱼",
    "fish the Beach (saltwater)": "海滩垂钓",
    "fish any freshwater pond or the forest pond": "淡水池塘或森林池塘垂钓",
    "chop trees (Farm / Forest)": "农场或森林伐木",
    "break rocks in the Mine": "矿洞碎石",
    "mine ore in the Mine": "矿洞采矿",
    "fight monsters in the Mine": "矿洞怪物掉落",
    "hunt animals in the Forest": "森林狩猎",
    "gather it (Farm / Forest / Mine)": "农场、森林或矿洞采集",
    "monster drops / hunting": "怪物掉落或狩猎",
    "break rocks deep in the Mine": "矿洞深处碎石",
    "forage in the Forest / Meadow": "森林或花甸采集",
    "make it in an artisan machine on the Farm": "农场加工机制作",
    "a rare find -- festivals, bosses & treasure": "节日、首领或宝箱",
    "cook it at the Stove at home": "在家中炉灶烹饪",
    "ask around town": "去小镇打听",
}


def _item_title(item):
    return ui_item(item, label(item))


def watch_identity(q):
    if not isinstance(q, dict):
        return None
    item, qty, reward, who = (q.get(k) for k in ("item", "qty", "reward", "npc"))
    if (not isinstance(item, str) or not item or type(qty) is not int or qty <= 0
            or type(reward) is not int or reward < 0 or (who is not None and not isinstance(who, str))):
        return None
    return item, qty, reward, who or None


def restore_watch(active, raw):
    """Malformed or out-of-date display metadata cannot invalidate a save."""
    key = watch_identity(raw)
    return key if key and any(watch_identity(q) == key for q in active) else None


def watched(g):
    key = getattr(g, "quest_watch", None)
    return next((q for q in g.active_quests if watch_identity(q) == key), None) if key else None


def _pin(s, cx, cy, color):
    pygame.draw.polygon(s, color, [(cx-6, cy-8), (cx+6, cy-8), (cx+4, cy-3),
                                   (cx+8, cy+1), (cx-8, cy+1), (cx-4, cy-3)])
    pygame.draw.line(s, color, (cx, cy+1), (cx, cy+7), 2)


def draw_watch(g):
    """One compact local HUD card, reading the same inventory counts as the board."""
    if g.state != "play" or g.net_mode:
        return
    q = watched(g)
    if q is None:
        return
    from .ui.conversation import meter
    from .ui_kit import ellipsize
    from .wood import INK, LEAF, RED, font, panel, text

    r = pygame.Rect(19, 194, 252, 88)
    item, target = q["item"], q["qty"]
    held = g._count_all(item)
    missing = max(0, target-held)

    def paint(s):
        panel(s, r)
        pygame.draw.line(s, "#cc9652", (r.left+14, r.top+33), (r.right-14, r.top+33))
        _pin(s, r.left+20, r.top+20, LEAF)
        title = f"追踪 · {requester_name(q) or '小镇委托'}"
        text(s, ellipsize(font(15, True), title, 133), (r.left+34, r.top+20),
             15, LEAF, "midleft", True)
        status = f"还差 {missing} 份" if missing else "可交付"
        text(s, ellipsize(font(14, True), status, 126), (r.right-15, r.top+20),
             14, RED if missing else LEAF, "midright", True)
        icon = assets_icon(item)
        if icon:
            s.blit(icon, icon.get_rect(center=(r.left+26, r.top+53)))
        text(s, ellipsize(font(16, True), _item_title(item), 115),
             (r.left+47, r.top+51), 16, INK, "midleft", True)
        qty = ellipsize(font(14, True), f"{held:,} / {target:,}", 72)
        text(s, qty, (r.right-15, r.top+52), 14, LEAF, "midright", True)
        meter(s, (r.left+15, r.bottom-22, r.w-30, 9), held, target)

    g.hud_reserve(r)
    if r.collidelist(getattr(g, "_hud_player_rects", ())) != -1:
        g._hud_faded(r, 85, paint)
    else:
        paint(g.screen)


class QuestMenu:
    CAPACITY = 4
    FILTERS = ("全部", "可交付", "进行中", "待接取")
    EMPTY = ("今天的委托都办好啦，明天再来看看吧。", "暂时没有可以交付的委托。",
             "暂时没有需要补货的委托。", "今天的委托都已接取，明天再来看看吧。")

    def __init__(self, game, player):
        self.g = game
        self.p = player
        self.sel = 0
        self.msg = ""
        self.filter = 0
        self._shown = ()

    def _groups(self):
        """A live view, not a second quest list or a reservation of shared items."""
        groups = [[] for _ in self.FILTERS]
        for q in self.g.active_quests:
            row = ("turnin", q)
            groups[0].append(row)
            ready = self.g._count_all(q["item"]) >= q["qty"]
            groups[1 if ready else 2].append(row)
        for q in self.g.quest_offers:
            row = ("accept", q)
            groups[0].append(row)
            groups[3].append(row)
        return groups

    def _rows(self):
        return self._groups()[self.filter]

    @staticmethod
    def _identity(row):
        op, q = row
        return op, q["item"], q["qty"], q["reward"], q.get("npc")

    def _switch(self, index):
        index %= len(self.FILTERS)
        if index == self.filter:
            return
        old = self._rows()
        focus = old[self.sel] if 0 <= self.sel < len(old) else None
        self.filter = index
        rows = self._rows()
        self.sel = rows.index(focus) if focus in rows else 0
        self._shown = ()
        self.msg = ""
        self.g.audio.play("page")

    def _sync(self, rows):
        # LAN snapshots reconstruct quest dicts. Keep the same request, including
        # its villager and operation, or reject a stale click on a replacement.
        if not getattr(self.g, "net_mode", None):
            return True
        keys = tuple(map(self._identity, rows))
        old = self._shown
        self._shown = keys
        if not old or old == keys:
            return True
        if self.sel < len(old) and old[self.sel] in keys:
            self.sel = keys.index(old[self.sel])
            return True
        self.sel = min(self.sel, max(0, len(keys) - 1))
        self.msg = "委托已更新，请重新选择。"
        return False

    def _watch_key(self):
        used = {key for p in self.g.players for key in getattr(p, "keys", {}).values()}
        return next((key for key in (pygame.K_t, pygame.K_F3, pygame.K_F4) if key not in used), None)

    def _toggle_watch(self):
        rows = self._rows()
        if not self._sync(rows) or not rows:
            return
        if getattr(self.g, "net_mode", None):
            self.msg = "委托追踪仅在本地农场可用。"
            return
        kind, q = rows[self.sel % len(rows)]
        if kind != "turnin":
            self.msg = "请先接取这份委托。"
            self.g.audio.play("ui_move")
            return
        key = watch_identity(q)
        same = getattr(self.g, "quest_watch", None) == key
        self.g.quest_watch = None if same else key
        self.msg = "已停止追踪这份委托。" if same else "已追踪，在主画面查看进度。"
        self.g.audio.play("ui_select")

    def _clear_stale_watch(self):
        if getattr(self.g, "quest_watch", None) and not watched(self.g):
            self.g.quest_watch = None

    def _relay(self, op, q):
        if getattr(self.g, "net_mode", None) != "client":
            return False
        net = getattr(self.g, "net", None)
        if not net or not getattr(net, "connected", True) or getattr(net, "error", None):
            self.msg = "未连接房主，暂时无法办理委托。"
            self.g.audio.play("error")
        else:
            net.send({"t": "menu", "m": "quest", "op": op, "q": to_dict(q)})
            action = {"accept": "接取", "turnin": "交付", "cancel": "撤回"}[op]
            self.msg = f"已向房主发送{action}请求"
            self.g.audio.play("ui_move" if op == "cancel" else "ui_select")
        return True

    def move(self, d):
        rows = self._rows()
        self._sync(rows)
        if rows:
            self.sel = (self.sel + d) % len(rows)
            self.msg = ""
            self.g.audio.play("ui_move")

    def confirm(self):
        rows = self._rows()
        if not self._sync(rows):
            return
        if not rows:
            if self.g.active_quests or self.g.quest_offers:
                self._switch(0)
            return
        self.sel %= len(rows)
        kind, q = rows[self.sel]
        if self._relay(kind, q):
            return
        if kind == "accept":
            if len(self.g.active_quests) >= self.CAPACITY:
                self.msg = f"已有 {self.CAPACITY} 份委托，先完成一份吧。"
                self.g.audio.play("ui_move")
                return
            self.g.quest_offers.remove(q)
            self.g.active_quests.append(q)
            self.g.audio.play("ui_select")
            if not self.filter:
                self.sel = len(self.g.active_quests) - 1
            self.msg = f"已接取：{_item_title(q['item'])} × {q['qty']}"
        else:  # turn in
            have = self.g._count_all(q["item"])
            if have < q["qty"]:
                self.msg = f"还差 {q['qty'] - have} 份{_item_title(q['item'])}。"
                self.g.audio.play("ui_move")
                return
            self.g._remove_all(q["item"], q["qty"])
            self.g.gold += q["reward"]
            self.g.active_quests.remove(q)
            self._clear_stale_watch()
            self.g.audio.play("sell")
            self.g._popup(self.p.x, self.p.y - 12, f"+{q['reward']}g", (255, 220, 120))
            self.g.ui.log(f"委托已交付，获得 {q['reward']} G。")
            self.msg = f"已交付，获得 {q['reward']} G。"
            who = q.get("npc")
            friend = getattr(getattr(self.g, "world", None), "friend", None)
            if who and isinstance(friend, dict):
                from .npc import MAX_FRIEND
                before = int(friend.get(who, 0))
                friend[who] = min(MAX_FRIEND, before + QUEST_FRIEND_PTS)
                nm = requester_name(q)
                gain = friend[who] - before
                bond = f"好感 +{gain}" if gain else "好感已满"
                self.msg = f"{nm} 很开心！  +{q['reward']} G    {bond}"
                self.g.ui.log(f"{nm}谢谢你带来的{_item_title(q['item'])}。{bond}")
            # juice + shared event bus (Story domain emits quest_done)
            parts = getattr(self.g, "parts", None)
            if parts is not None:
                parts.sparkle(self.p.x, self.p.y - 10, n=14, color=(255, 222, 130))
                cb = getattr(parts, "coin_burst", None)
                if cb:
                    try:
                        cb(self.p.x, self.p.y - 10)
                    except Exception:
                        pass
            emit = getattr(self.g, "emit", None)
            if emit:
                emit("quest_done", p=self.p, quest=to_dict(q))
        self._shown = ()
        self.sel = min(self.sel, max(0, len(self._rows()) - 1))

    def cancel(self):
        """Abandon the selected accepted quest, returning it to the offer list."""
        rows = self._rows()
        if not self._sync(rows) or not rows:
            return
        self.sel %= len(rows)
        kind, q = rows[self.sel]
        if kind != "turnin":
            self.msg = "请选择一份已接取的委托。"
            self.g.audio.play("ui_move")
            return
        if self._relay("cancel", q):
            return
        self.g.active_quests.remove(q)
        self._clear_stale_watch()
        # Independently rolled errands can be equal. Return exactly one copy.
        self.g.quest_offers.append(q)
        self.g.audio.play("ui_move")
        self._shown = ()
        self.msg = f"已撤回：{_item_title(q['item'])} × {q['qty']}，可以重新接取。"
        self.sel = min(self.sel, max(0, len(self._rows()) - 1))

    def handle_key(self, key):
        from .settings import P1_KEYS, P2_KEYS
        if key in (pygame.K_ESCAPE,):
            self.g.state = "play"
            self.g.audio.play("ui_move")
            return
        if key in (pygame.K_UP, P1_KEYS["up"], P2_KEYS["up"]):
            self.move(-1)
        elif key in (pygame.K_DOWN, P1_KEYS["down"], P2_KEYS["down"]):
            self.move(1)
        elif key in (pygame.K_RETURN, P1_KEYS["action"], P2_KEYS["action"]):
            self.confirm()
        elif key == self._watch_key():
            self._toggle_watch()
        elif key in (pygame.K_x, pygame.K_DELETE, pygame.K_BACKSPACE):
            self.cancel()
        elif key in (pygame.K_LEFT, P1_KEYS["left"], P2_KEYS["left"]):
            self._switch(self.filter - 1)
        elif key in (pygame.K_TAB, pygame.K_RIGHT, P1_KEYS["right"], P2_KEYS["right"]):
            self._switch(self.filter + 1)

    # Draw and input share the same geometry, including the scrolled window.
    VIS = 5
    ROW_H = 87

    def _tabs(self, board):
        return [pygame.Rect(board.x + 268 + i * 117, board.y + 19, 110, 43)
                for i in range(len(self.FILTERS))]

    def _layout(self, total):
        from .ui import scroll_window
        n = max(1, min(self.VIS, total))
        board = pygame.Rect(0, 0, 984, 198 + n * self.ROW_H)
        board.center = SCREEN_W // 2, SCREEN_H // 2 + 12
        # Keep the filter chips under the pointer as the results shrink.
        all_count = len(self.g.active_quests) + len(self.g.quest_offers)
        board.y -= max(0, min(self.VIS, all_count) - n) * self.ROW_H // 2
        close = pygame.Rect(board.right - 66, board.y - 15, 50, 50)
        submit = pygame.Rect(board.right - 237, board.bottom - 98, 201, 51)
        cancel = pygame.Rect(submit.left - 175, submit.y, 161, 51)
        self.sel %= max(1, total)
        start, end = scroll_window(total, self.VIS, self.sel)
        rects = {i: pygame.Rect(board.x + 31, board.y + 76 + (i - start) * self.ROW_H,
                                board.w - 73, self.ROW_H - 6) for i in range(start, end)}
        return board, close, submit, cancel, rects

    @staticmethod
    def _track_button(cancel):
        return pygame.Rect(cancel.left - 165, cancel.y, 151, cancel.h)

    def pointer(self, event):
        if event.type == pygame.MOUSEWHEEL:
            if event.y:
                self.move(-1 if event.y > 0 else 1)
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        rows = self._rows()
        if not self._sync(rows):
            return
        board, close, submit, cancel, rects = self._layout(len(rows))
        for i, tab in enumerate(self._tabs(board)):
            if tab.collidepoint(event.pos):
                self._switch(i)
                return
        if close.collidepoint(event.pos):
            self.handle_key(pygame.K_ESCAPE)
        elif submit.collidepoint(event.pos):
            self.confirm()
        elif rows and rows[self.sel][0] == "turnin" and cancel.collidepoint(event.pos):
            self.cancel()
        elif (rows and rows[self.sel][0] == "turnin" and not getattr(self.g, "net_mode", None)
              and self._track_button(cancel).collidepoint(event.pos)):
            self._toggle_watch()
        else:
            for i, rect in rects.items():
                if rect.collidepoint(event.pos):
                    self.move(i - self.sel)
                    break

    def draw(self, surf):
        from .character_images import portrait
        from .npc import asset_key
        from .ui.conversation import meter
        from .ui_kit import ellipsize
        from .wood import CREAM, INK, LEAF, RED, bevel, button, dim, font, panel, text

        groups = self._groups()
        rows = groups[self.filter]
        tracked = None if getattr(self.g, "net_mode", None) else watched(self.g)
        self._sync(rows)
        board, close, submit, cancel, rects = self._layout(len(rows))
        dim(surf, 136)
        panel(surf, board)
        tag = panel(surf, (board.x + 31, board.y - 23, 222, 63), "green")
        text(surf, "小镇委托板", tag.center, 25, CREAM, "center", True)
        panel(surf, close, "wood")
        text(surf, "×", close.center, 25, INK, "center", True)
        for i, tab in enumerate(self._tabs(board)):
            active = i == self.filter
            panel(surf, tab, "green" if active else "wood")
            text(surf, f"{self.FILTERS[i]}  {len(groups[i])}", tab.center,
                 17, CREAM if active else INK, "center", True)
        wallet = f"{self.g.gold:,} G"
        text(surf, ellipsize(font(18, True), wallet, 165), (board.right - 75, board.y + 41),
             18, RED, "midright", True)
        if not rows:
            text(surf, self.EMPTY[self.filter if groups[0] else 0],
                 (board.centerx, board.y + 119), 21, INK, "center")
        for i, r in rects.items():
            kind, q = rows[i]
            item, qty = q["item"], q["qty"]
            have = self.g._count_all(item)
            accepted = kind == "turnin"
            ready = have >= qty
            panel(surf, r, "active" if i == self.sel else "paper")
            if q.get("npc"):
                face = portrait(asset_key(q["npc"]), 53)
                surf.blit(face, face.get_rect(center=(r.x + 46, r.centery)))
            name = requester_name(q) or "小镇"
            size = 16 if font(16, True).size(name)[0] <= 157 else 14
            text(surf, ellipsize(font(size, True), name, 157),
                 (r.x + 73, r.centery), size, INK, "midleft", True)
            if q is tracked:
                _pin(surf, r.x + 220, r.centery, LEAF)
            icon = assets_icon(item)
            if icon:
                icon = pygame.transform.scale(icon, (36, 36))
                surf.blit(icon, icon.get_rect(center=(r.x + 251, r.centery)))
            title = f"{_item_title(item)} × {qty}"
            text(surf, ellipsize(font(18, True), title, 238),
                 (r.x + 278, r.y + 28), 18, INK, "midleft", True)
            source = where(item)
            text(surf, ellipsize(font(15), _SOURCES.get(source, source), 238),
                 (r.x + 278, r.y + 53), 15, LEAF, "midleft")
            status = self.FILTERS[(1 if ready else 2) if accepted else 3]
            badge = pygame.Rect(r.x + 531, r.y + 24, 80, 33)
            bevel(surf, badge, (LEAF if ready else RED) if accepted else "#89522e")
            text(surf, status, badge.center, 16, CREAM, "center", True)
            text(surf, f"持有  {have} / {qty}", (r.x + 696, r.y + 29), 16, INK, "center")
            meter(surf, (r.x + 634, r.y + 48, 124, 12), have, qty)
            text(surf, f'+{q["reward"]} G', (r.right - 25, r.centery), 20, RED, "midright", True)

        if rows:
            self.g.ui.draw_scrollbar(surf, board.right - 32, board.y + 76,
                                     self.VIS * self.ROW_H - 6, len(rows), self.VIS, min(rects),
                                     track="#b57638", thumb_col=LEAF)
            accepted = rows[self.sel][0] == "turnin"
            if accepted:
                button(surf, cancel, "X  撤回", False, 18)
            _, selected = rows[self.sel]
            item = selected["item"]
            missing = max(0, selected["qty"] - self.g._count_all(item))
            label = "回车  接取" if not accepted else "回车  交付"
            if accepted and missing:
                label = f"还差 {missing} 份"
            button(surf, submit, label, not (accepted and missing), 18)
            stock = "    ".join(f"P{i}  {p.inv.count(item)}" for i, p in enumerate(self.g.players, 1))
            note = f"还差 {missing} 份" if missing else "物品已齐"
            message = f"{_item_title(item)}    {stock}    |    {note}"
            width = (cancel.left if accepted else submit.left) - board.x - 50
            if accepted and not getattr(self.g, "net_mode", None):
                from .farmbook import keyname
                track = self._track_button(cancel)
                key = self._watch_key()
                active = watch_identity(selected) == getattr(self.g, "quest_watch", None)
                label = "停止追踪" if active else "追踪委托"
                caption = f"{keyname(key)}  {label}" if key is not None else label
                if active:
                    panel(surf, track, "green")
                    text(surf, caption, track.center, 16, CREAM, "center", True)
                else:
                    button(surf, track, caption, False, 16)
                width = track.left - board.x - 50
            text(surf, ellipsize(font(17, True), message, width),
                 (board.x + 38, submit.centery - 12), 17, LEAF, "midleft", True)
            detail = self.msg or f"已接 {len(self.g.active_quests)} / {self.CAPACITY}    背包共同计数"
            text(surf, ellipsize(font(16), detail, width),
                 (board.x + 38, submit.centery + 14), 16, INK, "midleft")
        elif groups[0]:
            button(surf, submit, "回车  查看全部", True, 18)
            text(surf, ellipsize(font(17, True), self.msg, submit.left - board.x - 50),
                 (board.x + 38, submit.centery), 17, LEAF, "midleft", True)
        elif self.msg:
            # The last hand-in still needs a receipt after its row disappears.
            text(surf, ellipsize(font(17, True), self.msg, board.w - 76),
                 (board.centerx, submit.centery), 17, LEAF, "center", True)
        hint = "左右键 / Tab  筛选      上下键 / 滚轮  选择      Esc  离开" if rows else "Esc  离开"
        text(surf, hint,
             (board.centerx, board.bottom - 30), 15, INK, "center")


def assets_icon(item):
    from . import assets
    try:
        return assets.item_icon(item)
    except Exception:
        return None
