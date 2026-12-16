"""Read-only health report for the primary, backup and retained copy of each farm."""
from datetime import datetime

import pygame as pg

from . import savegame
from .title_valley import can_use_slots
from .ui_kit import ellipsize
from .wood import CREAM, INK, LEAF, RED, bevel, font, panel, text

_BACK = pg.Rect(399, 559, 224, 54)
_REFRESH = pg.Rect(657, 559, 224, 54)
_ROLES = {"primary": "主存档", "backup": "上次备份", "archive": "异常原件"}
_STATUS = {
    "missing": ("未生成", "#766447"), "valid": ("结构完整", LEAF),
    "corrupt": ("结构异常", RED), "future": ("需要新版", "#895519"),
    "unreadable": ("读取受阻", RED), "archived": ("已留存", "#3e5b67"),
}


def _stamp(mtime):
    try:
        return datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
    except (TypeError, OSError, OverflowError, ValueError):
        return "时间未知"


def _size(n):
    if n is None:
        return "大小未知"
    if n >= 1024 * 1024:
        return f"{n / (1024 * 1024):.1f} MB"
    if n >= 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n} B"


def _slot_summary(files):
    primary, backup = (p["status"] for p in files[:2])
    health = {primary, backup}
    if "future" in health:
        return "此槽需要新版游戏", _STATUS["future"][1]
    if "unreadable" in health:
        return "暂时无法确认此槽", RED
    if primary == "valid":
        return "主存档结构正常", LEAF
    if backup == "valid":
        return "可尝试从备份恢复", LEAF
    if health == {"missing"}:
        return "尚未创建农场", _STATUS["missing"][1]
    return "没有找到可读取的进度", RED


class SaveCheck:
    def __init__(self, owner):
        self.owner = owner
        self.menu = owner.menu
        self.opened = False

    def open(self):
        if not can_use_slots(self.menu.g):
            return
        self.opened = True
        self.menu.page, self.menu.sel = "slot_confirm", 0
        self.refresh()

    def refresh(self):
        self.slots = [savegame.inspect_slot(n) for n in savegame.SLOT_IDS]
        self.last_check = datetime.now().strftime("%H:%M:%S")

    def rows(self):
        return [
            dict(kind="button", action="inspect_back", label="返回    Esc", hit=_BACK),
            dict(kind="button", action="inspect_refresh", label="重新检查", hit=_REFRESH),
        ]

    def handle(self, event):
        menu = self.menu
        if not can_use_slots(menu.g):
            self.opened = False
            menu.page, menu.sel = "main", 0
            return
        if event.type == pg.KEYDOWN:
            if event.key == pg.K_ESCAPE:
                self.owner.open()
                menu.g.audio.play("ui_move")
                return
            if event.key in (pg.K_LEFT, pg.K_UP, pg.K_a, pg.K_w):
                sel = 0
            elif event.key in (pg.K_RIGHT, pg.K_DOWN, pg.K_d, pg.K_s):
                sel = 1
            elif event.key == pg.K_TAB:
                sel = 1 - menu.sel
            elif event.key in (pg.K_RETURN, pg.K_SPACE):
                self._choose(menu.sel)
                return
            else:
                return
        elif event.type == pg.MOUSEMOTION or (event.type == pg.MOUSEBUTTONDOWN and event.button == 1):
            for i, row in enumerate(self.rows()):
                if row["hit"].collidepoint(event.pos):
                    sel = i
                    break
            else:
                return
            if event.type == pg.MOUSEBUTTONDOWN:
                self._choose(sel)
                return
        else:
            return
        if sel != menu.sel:
            menu.sel = sel
            menu.g.audio.play("ui_move")

    def _choose(self, index):
        self.menu.g.audio.play("ui_select" if index else "ui_move")
        if index == 1:
            self.menu.sel = 1
            self.refresh()
        else:
            self.owner.open()

    def draw(self, s):
        box = panel(s, (128, 85, 1024, 550))
        panel(s, (472, 51, 336, 66), "green")
        text(s, "检查农场存档", (640, 83), 26, CREAM, "center", True)
        text(s, "只检查文件结构，不执行读档。", (640, 138), 18, INK, "center")
        for i, slot in enumerate(self.slots):
            n = slot["id"]
            col = pg.Rect(162 + i * 326, 164, 304, 366)
            panel(s, col)
            active = n == self.owner.active
            panel(s, (col.x + 16, col.y + 14, col.w - 32, 40), "green" if active else "dark")
            suffix = "  ·  当前" if active else ""
            text(s, f"存档 {n:02}{suffix}", (col.centerx, col.y + 34), 19, CREAM, "center", True)
            summary, color = _slot_summary(slot["files"])
            text(s, summary, (col.centerx, col.y + 73), 17, color, "center", True)
            for index, info in enumerate(slot["files"]):
                cy = col.y + index * 81 + 94
                self._draw_file(s, pg.Rect(col.x + 17, cy, col.w - 34, 73), info)
        return box

    @staticmethod
    def _draw_file(s, rect, info):
        bevel(s, rect.move(0, 2), "#e2af69", 5)
        bevel(s, rect, "#d4a061", 5)
        bevel(s, rect.inflate(-4, -4), "#fff3d0", 4)
        label, color = _STATUS[info["status"]]
        x, y = rect.x, rect.y
        text(s, _ROLES[info["role"]], (x + 18, y + 24), 18, INK, "midleft", True)
        result = text(s, label, (rect.right - 18, y + 24), 16, color, "midright", True)
        pg.draw.circle(s, color, (result.left - 10, y + 24), 3)
        pg.draw.line(s, "#e3bb7f", (x + 16, y + 41), (rect.right - 16, y + 41))
        detail = ("没有这个文件" if info["status"] == "missing" else
                  f"{_stamp(info['mtime'])}   ·   {_size(info['size'])}")
        text(s, ellipsize(font(14), detail, rect.w - 40),
             (rect.centerx, y + 57), 14, INK, "center")

    def note(self):
        return f"{self.last_check} 已检查    ·    仅查看，不改写存档    ·    Esc 返回"
