"""Closing the game is an explicit save operation, not an ignored teardown error."""

import pygame as pg

from . import savegame
from .title_valley import can_use_slots
from .wood import CREAM, INK, LEAF, RED, bevel, button, dim, panel, text

_CARD = pg.Rect(321, 205, 638, 333)
_TWO = (pg.Rect(392, 448, 211, 48), pg.Rect(677, 448, 211, 48))
_THREE = (pg.Rect(365, 448, 174, 48), pg.Rect(553, 448, 174, 48), pg.Rect(741, 448, 174, 48))
# Move the final buttons out of the last row's footprint: a double-click on
# “不保存…” must never accept the newly presented destructive choice.
_FORCE = tuple(r.move(0, 57) for r in _TWO)


class ExitPrompt:
    def __init__(self, game):
        self.g = game
        self.phase = "ask"
        self.sel = 0
        # Keep the exact screen that asked to quit. Don't advance a cutscene,
        # a shop cursor, or the farm underneath this confirmation.
        self.background = game.screen.copy()
        self.save = bool(game.started and can_use_slots(game) and not game.load_failed)
        self.slot = savegame.active_slot() if self.save else None

    def choices(self):
        if self.phase == "failed":
            return (("cancel", "返回游戏", _THREE[0]), ("try", "重试保存", _THREE[1]),
                    ("ask_force", "不保存…", _THREE[2]))
        if self.phase == "force":
            return (("retry_screen", "返回", _FORCE[0]), ("force", "仍然退出", _FORCE[1]))
        return (("cancel", "取消", _TWO[0]), ("try", "保存并退出" if self.save else "退出游戏", _TWO[1]))

    def handle_event(self, event):
        if event.type == pg.KEYDOWN:
            key = event.key
            if key in (pg.K_LEFT, pg.K_a, pg.K_RIGHT, pg.K_d):
                items = self.choices()
                new = (self.sel + (-1 if key in (pg.K_LEFT, pg.K_a) else 1)) % len(items)
                self._focus(new)
            elif key in (pg.K_ESCAPE, pg.K_n):
                self._activate("retry_screen" if self.phase == "force" else "cancel")
            elif key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE):
                self._activate(self.choices()[self.sel][0])
            elif key == pg.K_y and self.phase != "failed":
                self._activate("force" if self.phase == "force" else "try")
        elif event.type in (pg.MOUSEMOTION, pg.MOUSEBUTTONDOWN):
            pressed = event.type == pg.MOUSEBUTTONDOWN
            if pressed and event.button != 1:
                return
            for idx, (action, _, rect) in enumerate(self.choices()):
                if rect.collidepoint(event.pos):
                    self._focus(idx)
                    if pressed:
                        self._activate(action)
                    break

    def _focus(self, sel):
        if sel != self.sel:
            self.sel = sel
            self.g.audio.play("ui_move")

    def _show(self, phase):
        self.phase, self.sel = phase, 0

    def _activate(self, action):
        g = self.g
        if action == "cancel":
            g.menu.exit_prompt = None
            g.audio.play("ui_move")
        elif action == "ask_force":
            self._show("force")
            g.audio.play("ui_select")
        elif action == "retry_screen":
            self._show("failed")
            g.audio.play("ui_move")
        elif action == "try" and self.save and not g._save():
            self._show("failed")
            g.audio.play("error")
        elif action in ("try", "force"):
            g._exit_handled = True
            g.running = False

    def content(self):
        if self.phase == "failed":
            return ("保存未完成", "农场没有关闭", "原存档未覆盖。可重试，或先返回游戏。",
                    "左右键选择   ·   回车确认   ·   Esc 返回游戏", RED)
        if self.phase == "force":
            return ("不保存并退出", "放弃尚未保存的进度？", "下次会从上次成功保存的位置继续。",
                    "左右键选择   ·   回车确认   ·   Esc 返回", RED)
        g = self.g
        if self.save:
            detail = f"会先将当前进度写入存档 {self.slot:02}。"
            if g.net_mode == "host":
                detail += " 伙伴也会断开联机。"
        elif g.demo:
            detail = "演示进度不会改写本地存档。"
        elif g.net_mode == "client" or getattr(g, "_net_client_session", False):
            detail = "退出房主的农场，不改写自己的存档。"
        else:
            detail = "不会改写现有存档。"
        return ("离开奶娃谷", "现在退出游戏？", detail,
                "左右键选择   ·   回车确认   ·   Esc 取消", LEAF)

    def draw(self, surf):
        surf.blit(self.background, (0, 0))
        dim(surf, 157)
        force = self.phase == "force"
        panel(surf, pg.Rect(_CARD.x, _CARD.y, _CARD.w, _CARD.h+57) if force else _CARD)
        head = pg.Rect(492, 176, 296, 66)
        panel(surf, head, "green" if self.phase == "ask" else "dark")
        title, heading, detail, footer, accent = self.content()
        text(surf, title, head.center, 26, CREAM, "center", True)
        text(surf, heading, (640, 299), 28, INK, "center", True)
        text(surf, detail, (640, 355), 19, accent, "center")
        bevel(surf, (376, 460 if force else 410, 528, 2), "#d19651", 3)
        for i, (_, label, rect) in enumerate(self.choices()):
            button(surf, rect, label, i == self.sel, 19)
        foot_y = 618 if force else 559
        panel(surf, (379, foot_y, 522, 42), "dark")
        text(surf, footer, (640, foot_y+20), 17, CREAM, "center")
