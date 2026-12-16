"""Local farms: browse cached previews, then explicitly open one farm."""
from datetime import datetime
from math import sin

import pygame as pg

from . import assets, savegame
from .character_images import portrait
from .player_profiles import model_key, display_name
from .farm_hud import SEASONS
from .farm_save_check import SaveCheck
from .title_valley import can_use_slots, landscape, petals, sprig
from .ui_kit import ellipsize
from .wood import bevel, button, dim, font, panel, text, CREAM, INK, LEAF, RED

# Keep confirmation out of every card: double-clicking a card cannot accept.
_CANCEL = pg.Rect(395, 553, 230, 54)
_ACCEPT = pg.Rect(655, 553, 230, 54)
_BACK = pg.Rect(655, 553, 230, 54)
_INSPECT = pg.Rect(395, 553, 230, 54)
_COPY = pg.Rect(465, 481, 350, 49)
_LOCKED = {"corrupt": "无法读取，原文件已保留。", "future": "请更新游戏后再读取这个存档。"}


def _row(action, label, rect, **extra):
    return dict(kind="button", action=action, label=label, hit=rect, **extra)


class FarmSlots:
    def __init__(self, menu):
        self.menu = menu
        self.check = SaveCheck(self)

    def open(self, selected=None):
        if not can_use_slots(self.menu.g):
            return
        self.active = savegame.active_slot()
        self.check.opened = False
        self.copying = False
        self.cards = [savegame.slot_info(n, prefer_backup=(
            n == self.active and self.menu.g.save_recovered)) for n in savegame.SLOT_IDS]
        self.source = self.cards[savegame.SLOT_IDS.index(self.active)]
        self.menu.sel = savegame.SLOT_IDS.index(selected or self.active)
        self.menu.page = "slots"
        self.menu.notice_until = 0

    def _can_copy(self, target):
        return (target["status"] == "empty" and target["id"] != self.active
                and self.source["status"] in ("valid", "backup")
                and not self.menu.g.load_failed and can_use_slots(self.menu.g))

    def rows(self):
        if self.check.opened and self.menu.page == "slot_confirm":
            return self.check.rows()
        if self.menu.page == "slot_confirm":
            primary = "新建" if self.target["status"] == "empty" else "打开"
            if self.copying:
                primary = "复制"
            rows = [_row("cancel", "取消    Esc", _CANCEL),
                    _row("accept", primary + "    Y", _ACCEPT)]
            if not self.copying and self._can_copy(self.target):
                kind = "备份" if self.source["status"] == "backup" else "存档"
                rows.append(_row("copy", f"从{kind} {self.active:02} 复制", _COPY))
            return rows
        rows = []
        for i, card in enumerate(self.cards):
            n, state = card["id"], card["status"]
            label = {"empty": "新建农场", "valid": "继续农场", "backup": "从备份恢复",
                     "corrupt": "存档受保护", "future": "版本较新"}[state]
            can_copy = self._can_copy(card)
            if can_copy:
                label = "新建或复制"
            if n == self.active and self.menu.g.started and state == "valid":
                label = "返回农场"
            rows.append(_row(f"slot_{n}", label, pg.Rect(162 + i * 326, 147, 304, 379),
                             card=card, can_copy=can_copy))
        return rows + [_row("inspect", "检查存档", _INSPECT), _row("back", "返回    Esc", _BACK)]

    def choose(self, row):
        menu = self.menu
        if row["action"] == "back" or not can_use_slots(menu.g):
            menu.page, menu.sel = "main", 0
            return
        if row["action"] == "inspect":
            self.check.open()
            return
        info = row["card"]
        state = info["status"]
        if state in _LOCKED:
            menu._notice(_LOCKED[state])
            menu.g.audio.play("error")
            return
        self.copying = False
        self.target = info
        if info["id"] == self.active and state == "valid" and not menu.g.load_failed:
            self._open_target()
        else:
            menu.page, menu.sel = "slot_confirm", 0

    def confirm(self, event):
        if self.check.opened:
            self.check.handle(event)
            return
        menu = self.menu
        rows = self.rows()
        if event.type == pg.KEYDOWN:
            if event.key in (pg.K_LEFT, pg.K_a, pg.K_RIGHT, pg.K_d):
                sel = int(event.key in (pg.K_RIGHT, pg.K_d))
            elif event.key in (pg.K_UP, pg.K_w, pg.K_DOWN, pg.K_s) and len(rows) == 3:
                sel = 0 if menu.sel == 2 else 2
            else:
                sel = menu.sel
            if menu.sel != sel:
                menu.sel = sel
                menu.g.audio.play("ui_move")
                return
            if event.key not in (pg.K_y, pg.K_n, pg.K_ESCAPE, pg.K_RETURN, pg.K_SPACE):
                return
            action = "accept" if event.key == pg.K_y else "cancel"
            if event.key in (pg.K_RETURN, pg.K_SPACE) and menu.sel < len(rows):
                action = rows[menu.sel]["action"]
        elif event.type in (pg.MOUSEBUTTONDOWN, pg.MOUSEMOTION):
            if event.type == pg.MOUSEBUTTONDOWN and event.button != 1:
                return
            for i, row in enumerate(rows):
                if row["hit"].collidepoint(event.pos):
                    menu.sel = i
                    break
            else:
                return
            if event.type == pg.MOUSEMOTION:
                return
            action = row["action"]
        else:
            return
        menu.g.audio.play("ui_move" if action == "cancel" else "ui_select")
        if action == "copy":
            # The preview and final approval use different hitboxes; double
            # clicking "copy" never creates a file.
            self.copying, menu.sel = True, 0
        elif action == "accept":
            if self.copying:
                self._copy_target()
            else:
                self._open_target()
        elif self.copying:
            self.copying, menu.sel = False, 0
        else:
            menu.page = "slots"
            menu.sel = savegame.SLOT_IDS.index(self.target["id"])

    def _copy_target(self):
        menu, n = self.menu, self.target["id"]
        if not self._can_copy(self.target):
            menu.page, menu.sel = "main", 0
            return
        ok = savegame.copy_to_empty(self.source, n)
        self.open(n)
        if ok:
            menu._notice(f"已复制到存档 {n:02}。仍在使用存档 {self.active:02}。")
        else:
            menu._notice("未能复制，请检查存档是否有变化或磁盘空间是否充足。")
            menu.g.audio.play("error")

    def _open_target(self):
        menu, target = self.menu, self.target
        n = target["id"]
        if not can_use_slots(menu.g):
            menu.page, menu.sel = "main", 0
            return
        if menu.g.switch_slot(n, create=target["status"] == "empty"):
            menu.page, menu.sel = "main", 0
            menu.notice_until = 0
        else:
            self.open(n)
            menu._notice(menu.g.save_error)
            menu.g.audio.play("error")

    def draw(self, s):
        menu = self.menu
        s.blit(landscape(), (0, 0))
        petals(s, menu.motion_t)
        dim(s, 115)
        confirm = menu.page == "slot_confirm"
        if confirm and self.check.opened:
            box = self.check.draw(s)
        elif confirm:
            box = panel(s, (356, 177, 568, 458))
            self._draw_confirmation(s)
        else:
            box = panel(s, (128, 85, 1024, 550))
            panel(s, (472, 51, 336, 66), "green")
            text(s, "选择农场存档", (640, 83), 26, CREAM, "center", True)
        for x, sign in ((box.left + 28, 1), (box.right - 28, -1)):
            sprig(s, x, box.top + 27, sign)
        for i, row in enumerate(self.rows()):
            sel = menu.sel == i
            if "card" in row:
                lift = round(5 * menu.focus.get(row["action"], 0.0))
                _draw_card(s, row, self.active, sel, menu.motion_t, lift)
            else:
                button(s, row["hit"], row["label"], sel, 20)
        note = "方向键选择    回车打开    Esc 返回"
        if confirm and self.check.opened:
            note = self.check.note()
        elif confirm:
            note = "方向键选择    回车确定    Esc 取消"
        elif menu.notice_until > menu.t:
            note = menu.notice
        panel(s, (268, 654, 744, 47), "dark")
        text(s, note, (640, 677), 18, CREAM, "center")

    def _draw_confirmation(self, s):
        state, n = self.target["status"], self.target["id"]
        caption = {"empty": "新建农场", "backup": "恢复备份", "valid": "切换农场"}[state]
        panel(s, (472, 143, 336, 66), "green")
        if self.copying:
            label = "备份" if self.source["status"] == "backup" else "存档"
            text(s, f"复制{label}  {self.active:02}  到  {n:02}", (640, 175), 24, CREAM, "center", True)
            _draw_farm(s, self.source, 640, 142)
            text(s, "在空存档中保留这份进度？", (640, 460), 24, LEAF, "center", True)
            text(s, "仅复制已保存的内容，不会切换或覆盖原存档。", (640, 505), 18, INK, "center")
            return
        offer = self._can_copy(self.target)
        title = f"空存档  {n:02}" if offer else f"{caption}  ·  存档 {n:02}"
        text(s, title, (640, 175), 24, CREAM, "center", True)
        if state == "empty":
            for i in range(2):
                player = self.menu.g.players[i]
                pic = portrait(model_key(player), 105)
                x = 640 + (i*2-1)*92
                s.blit(pic, pic.get_rect(center=(x, 307)))
                name = display_name(player)
                text(s, ellipsize(font(18, True), name, 160), (x, 383), 18, INK, "center", True)
        else:
            _draw_farm(s, self.target, 640, 142)
        question = {"empty": "一起开垦新农场？", "valid": "打开这座农场？",
                    "backup": "主存档不可用，从备份恢复？"}[state]
        if offer:
            text(s, "从头开始，还是沿用已有进度？", (640, 421), 23, LEAF, "center", True)
            note = ("新建前会保存当前农场。复制只使用已存进度。"
                    if self.menu.g.started else "新建从春季第一天开始，复制保留原有进度。")
            text(s, note, (640, 455), 18, INK, "center")
        else:
            text(s, question, (640, 460), 24, LEAF, "center", True)
            note = (f"将先保存存档 {self.active:02}，保存失败则不切换。"
                    if self.menu.g.started else "其他存档的进度不会改变。")
            text(s, note, (640, 505), 18, INK, "center")


def _draw_card(s, row, active, selected, t, lift):
    info = row["card"]
    state, number = info["status"], info["id"]
    r = row["hit"].move(0, -lift)
    x, y = r.centerx, r.top
    locked = state in _LOCKED
    bevel(s, r.move(0, 5), "#633a22", 6)
    if selected:
        bevel(s, r.inflate(8, 8), "#bc6e25", 6)
        bevel(s, r.inflate(4, 4), "#fff3a3", 6)
    panel(s, r)
    head = pg.Rect(r.x + 21, y + 19, r.width - 42, 47)
    panel(s, head, "green" if active == number and not locked else "dark")
    suffix = "  ·  当前" if active == number and state != "empty" else ""
    text(s, f"存档 {number:02}{suffix}", head.center, 20, CREAM, "center", True)
    if state in ("valid", "backup"):
        _draw_farm(s, info, x, y)
    else:
        item = "wood" if locked else ("carrot", "strawberry", "sunflower")[(number-1) % 3]
        image = pg.transform.scale(assets.item_icon(item), (92, 92))
        offset = round(3 * sin(t*2 + number)) if selected else 0
        shadow = assets.hud.soft_shadow(79, 14, 88)
        s.blit(shadow, shadow.get_rect(center=(x, y + 193)))
        s.blit(image, image.get_rect(center=(x, y + 147 + offset)))
        title = {"future": "需要新版游戏", "corrupt": "暂时无法读取", "empty": "空存档"}[state]
        text(s, title, (x, y + 233), 23, RED if locked else LEAF, "center", True)
        note = "保留原文件，不会覆盖" if locked else "从春天的第一天开始"
        if row["can_copy"]:
            note = f"可以复制存档 {active:02} 的进度"
        text(s, note, (x, y + 274), 17, INK, "center")
    base = pg.Rect(r.x + 27, y + 302, r.width - 54, 52)
    if locked:
        panel(s, base, "dark")
        text(s, row["label"], base.center, 18, CREAM, "center", True)
    else:
        button(s, base, row["label"], selected, 20)


def _draw_farm(s, info, x, y):
    players = info["players"] or [{"avatar": i, "name": f"P{i+1}"} for i in range(2)]
    for i, entry in enumerate(players):
        px = x + (2*i-1)*63
        pic = portrait(model_key(entry), 70)
        s.blit(pic, pic.get_rect(center=(px, y + 111)))
        name = display_name(entry)
        text(s, ellipsize(font(17, True), name, 116), (px, y + 162), 17, INK, "center", True)
    pg.draw.line(s, "#d59659", (x-122, y+185), (x+122, y+185), 2)
    date = f"第 {info['year']} 年    {SEASONS[info['season']]} {info['day']} 日"
    for dy, icon, value in (
            (207, assets.hud.season_icon(info["season"], 26), date),
            (241, assets.hud.coin_icon(23), f"{info['gold']:,} 金币")):
        s.blit(icon, icon.get_rect(center=(x - 98, y + dy)))
        text(s, ellipsize(font(18, True), value[:30], 185), (x + 108, y + dy),
             18, INK, "midright", True)
    try:
        stamp = datetime.fromtimestamp(info["mtime"]).strftime("%Y-%m-%d   %H:%M")
    except (OSError, ValueError, OverflowError):
        stamp = "保存日期未知"
    text(s, stamp, (x, y + 278), 16, LEAF, "center")
