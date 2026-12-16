"""Title, pause and settings navigation for the local and online farm."""
from ipaddress import IPv4Address
from math import exp

import pygame
from .settings import (SCREEN_W, SCREEN_H, P1_KEYS, P2_KEYS, DEFAULT_P1_KEYS,
                       DEFAULT_P2_KEYS, KEY_ACTIONS)
from .farm_slots import FarmSlots
from . import savegame
from .title_valley import (CONFIRM, CANCEL, draw_title, draw_options, draw_confirm,
                           landscape, title_rows, can_use_slots, keyname)

_CTRL_STEP = 40           # Controls page row pitch (8 actions fit above the footer)
_ACTION_LABELS = dict(KEY_ACTIONS)
_PAGE_SIZE = {"settings": (620, 516), "controls": (710, 536), "online": (600, 444)}
_HELP_BACK = pygame.Rect(526, 565, 228, 48)
_BAND_TOP, _BAND_BOT = 60, SCREEN_H - 56


def _page_rect(page):
    pw, ph = _PAGE_SIZE[page]
    py = _BAND_TOP + max(0, (_BAND_BOT - _BAND_TOP - ph) // 2)
    return pygame.Rect(SCREEN_W // 2 - pw // 2, py, pw, ph)


def _reserved_keys():
    """Global single-purpose hotkeys a player action may not be bound to
    (Journal, Build/Decor, Inventory, fullscreen). Esc still cancels."""
    try:
        from .settings import JOURNAL_KEY, BUILD_KEY
    except Exception:                  # pragma: no cover
        JOURNAL_KEY, BUILD_KEY = pygame.K_j, pygame.K_b
    return {*range(pygame.K_1, pygame.K_9+1), pygame.K_TAB, pygame.K_h, pygame.K_f, pygame.K_F5, pygame.K_F6, pygame.K_F8, pygame.K_F9, pygame.K_g, pygame.K_m, pygame.K_i, pygame.K_F11, JOURNAL_KEY, BUILD_KEY}




class Menu:
    def __init__(self, game):
        self.g = game
        self.page = "main"
        self.sel = 0
        self.t = 0.0
        self.focus = {}           # eased lift; row hitboxes stay still
        self.notice = ""
        self.notice_until = 0.0
        self.dragging = None
        self.settings_error = False
        self._held = set()
        self.binding = None       # (keys_dict, action) while waiting for a key press
        self.bind_msg = ""
        self.bind_msg_t = 0.0
        self.ip_text = ""       # host IP the joiner types on the Online page
        self.lan_ip = ""
        self.ip_error = ""
        self.editing_ip = False   # True while capturing the IP text field
        self._gallery = None      # lazily-built GalleryScreen (the "gallery" page)
        self.greet = [0,0]
        self.booth = None
        self.slots = FarmSlots(self)
        self.exit_prompt = None
        self.pointer = None

    @property
    def motion_t(self):
        """Pause decoration only. Notice expiry, clicks and game time still run."""
        return 0.0 if getattr(self.g, "reduce_motion", False) else self.t

    def request_exit(self):
        if self.exit_prompt is None:
            from .exit_prompt import ExitPrompt
            self._finish_drag()
            self.exit_prompt = ExitPrompt(self.g)
            self.g.audio.play("ui_move")

    def main_items(self):
        return [(r["label"], r["action"]) for r in title_rows(self)]

    def layout(self):
        rows = []
        if self.page == "main":
            return title_rows(self)
        elif self.page in ("slots", "slot_confirm"):
            return self.slots.rows()
        elif self.page == "settings":
            P = _page_rect("settings")
            inner_l, inner_r = P.x + 40, P.right - 40
            ry = P.y + 67

            def toggle(action, label, hint, enabled):
                rows.append({"kind": "toggle", "label": label, "action": action,
                             "enabled": enabled, "hint": hint,
                             "hit": pygame.Rect(inner_l, ry, inner_r - inner_l, 38),
                             "ctrl": pygame.Rect(inner_r - 104, ry + 1, 104, 36)})

            toggle("fullscreen", "全屏显示", "F11 快速切换", self.g.fullscreen)
            for label, which in (("主音量", "master"), ("动作音效", "sfx"),
                                 ("背景音乐", "music")):
                ry += 60
                # track ends leaving room for a right-aligned "100%"
                track = pygame.Rect(inner_r - 75 - 265, ry + 14, 265, 10)
                rows.append({"kind": "slider", "label": label, "which": which,
                             "hit": pygame.Rect(inner_l, ry, inner_r - inner_l, 38),
                             "track": track})
            ry += 60
            toggle("reduce_motion", "减少动效", "停用菜单和工具栏动画", getattr(self.g, "reduce_motion", False))
            ry += 73
            ctrl_btn = pygame.Rect(P.centerx - 177, ry, 354, 46)
            rows.append({"kind": "button", "label": "自定义按键",
                         "action": "controls", "hit": ctrl_btn})
            ry += 62
            back = pygame.Rect(P.centerx - 90, ry, 180, 46)
            rows.append({"kind": "button", "label": "返回", "action": "back", "hit": back})
        elif self.page in ("confirm", "reload"):
            action = "读取   Y" if self.page == "reload" else "新建   Y"
            return [{"kind": "button", "action": "cancel", "hit": CANCEL,
                     "label": "取消   Esc"},
                    {"kind": "button", "action": "accept", "hit": CONFIRM, "label": action}]
        elif self.page == "reset_confirm":
            return [{"kind": "button", "action": "cancel_reset", "hit": CANCEL,
                     "label": "保留改动   Esc"},
                    {"kind": "button", "action": "apply_reset", "hit": CONFIRM,
                     "label": "恢复默认    Y"}]
        elif self.page == "controls":
            P = _page_rect("controls")
            col_w = (P.w - 60 - 40) // 2
            col_x = {"p1": P.x + 30, "p2": P.x + 30 + col_w + 40}
            key_w = 130
            for which, kd, defaults in (("p1", P1_KEYS, DEFAULT_P1_KEYS),
                                        ("p2", P2_KEYS, DEFAULT_P2_KEYS)):
                for i, (act, label) in enumerate(KEY_ACTIONS):
                    ry = P.y + 118 + i * _CTRL_STEP    # below the PLAYER 1/2 headers
                    hit = pygame.Rect(col_x[which], ry, col_w, 34)
                    ctrl = pygame.Rect(hit.right - 14 - key_w, ry, key_w, 34)
                    restore = pygame.Rect(ctrl.left - 65, ry, 59, 34)
                    rows.append({"kind": "rebind", "which": which, "act": act,
                                 "label": label, "kd": kd, "default": defaults[act], "hit": hit,
                                 "ctrl": ctrl, "restore": restore})
            # buttons follow however many actions exist (Core added 'Emote')
            rrow = P.y + 118 + len(KEY_ACTIONS) * _CTRL_STEP + 14
            # the pair is centred as a group; wide enough for "Reset to Defaults"
            bw1, bw2, gap = 320, 200, 24
            bx = P.centerx - (bw1 + gap + bw2) // 2
            rows.append({"kind": "button", "label": "恢复默认",
                         "action": "resetkeys", "hit": pygame.Rect(bx, rrow, bw1, 46)})
            rows.append({"kind": "button", "label": "返回", "action": "back",
                         "hit": pygame.Rect(bx + bw1 + gap, rrow, bw2, 46)})
        elif self.page == "online":
            P = _page_rect("online")
            w = 440
            x = P.centerx - w // 2
            rows.append({"kind": "button", "label": "建立农场   P1",
                         "action": "host", "hit": pygame.Rect(x, P.y + 114, w, 52)})
            # the "Host IP" caption sits in the gap above the field, clear of
            # the Host button's selection glow
            rows.append({"kind": "ipfield", "label": "房主 IP 地址",
                         "action": "editip", "hit": pygame.Rect(x, P.y + 218, w, 46)})
            rows.append({"kind": "button", "label": "加入农场   P2",
                         "action": "join", "hit": pygame.Rect(x, P.y + 282, w, 52)})
            rows.append({"kind": "button", "label": "返回", "action": "back",
                         "hit": pygame.Rect(P.centerx - 90, P.y + 354, 180, 46)})
        elif self.page == "help":
            rows.append({"kind": "button", "label": "返回", "action": "back", "hit": _HELP_BACK})
        return rows

    def _return_to(self, page, action):
        # Row numbers change with save status and single/LAN play.
        self.page = page
        self.sel = next((i for i, row in enumerate(self.layout())
                         if row.get("action") == action), 0)

    def _back(self):
        child = self.page
        self._return_to("settings" if child == "controls" else "main", child)

    def _step_vertical(self, rows, delta):
        if self.page == "controls":
            # P1 and P2 each have their own column, including the footer.
            count = len(KEY_ACTIONS)
            if self.sel < 2 * count:
                col, pos = divmod(self.sel, count)
            else:
                col, pos = self.sel - 2 * count, count
            pos = (pos + delta) % (count + 1)
            return col * count + pos if pos < count else 2 * count + col
        if self.page == "main":
            # In the pause panel, down from Save should reach New, not Reload.
            current = rows[self.sel]["hit"]
            levels = sorted({r["hit"].centery for r in rows})
            dest = levels[(levels.index(current.centery) + delta) % len(levels)]
            return min((i for i, r in enumerate(rows) if r["hit"].centery == dest),
                       key=lambda i: abs(rows[i]["hit"].centerx - current.centerx))
        return (self.sel + delta) % len(rows)

    @staticmethod
    def changed_bindings():
        return tuple(sum(keys.get(name) != code for name, code in default.items())
                     for keys, default in ((P1_KEYS, DEFAULT_P1_KEYS), (P2_KEYS, DEFAULT_P2_KEYS)))

    @staticmethod
    def _binding_owner(kd, act, code):
        return next(((p, name) for p, keys in enumerate((P1_KEYS, P2_KEYS), 1)
                     for name, val in keys.items() if val == code and not (keys is kd and name == act)),
                    None)

    def _restore_binding(self, row):
        kd, act, code = row["kd"], row["act"], row["default"]
        if kd[act] == code:
            self.bind_msg = f"「{row['label']}」已经是默认键位。"
        elif owner := self._binding_owner(kd, act, code):
            p, action = owner
            self.bind_msg = f"{keyname(code)} 已被 P{p}「{_ACTION_LABELS.get(action, action)}」占用，请先改开那一项。"
            self.g.audio.play("error")
        else:
            kd[act] = code
            self._persist_settings()
            self.bind_msg = f"P{row['which'][-1]}「{row['label']}」已恢复为 {keyname(code)}。"
            self.g.audio.play("ui_toggle")
        self.bind_msg_t = 3.

    def _close_gallery(self):
        self._return_to("main", "gallery")
        self.g.audio.play("ui_move")

    # ---------- update ----------
    def update(self, dt):
        self.t += dt
        self.bind_msg_t = max(0, self.bind_msg_t - dt)
        if self.page in ("main", "slots") or self.page in _PAGE_SIZE:
            rows = self.layout()
            self.sel %= len(rows)
            if getattr(self.g, "reduce_motion", False):
                self.focus.clear()
                return
            ease = 1.0 - exp(-17 * dt)
            for i, row in enumerate(rows):
                if row["kind"] != "button":
                    continue
                key = row["action"]
                lift = self.focus.get(key, 0.0)
                self.focus[key] = lift + (float(i == self.sel) - lift) * ease
        if self.page == "gallery":
            self._gallery.update(dt)

    def _slider_val(self, which):
        a = self.g.audio
        return {"master": a.master, "sfx": a.sfx_vol, "music": a.music_vol}[which]

    def _set_slider(self, which, v):
        a = self.g.audio
        v = max(0.0, min(1.0, v))
        if which == "master":
            a.set_master(v)
        elif which == "sfx":
            a.set_sfx(v)
        else:
            a.set_music(v)
        if not self.dragging:
            self._persist_settings()

    def _persist_settings(self):
        if hasattr(self.g, "save_settings"):
            self.settings_error = self.g.save_settings() is False

    def _finish_drag(self):
        if self.dragging:
            self.dragging = None
            self._persist_settings()

    def _notice(self, message):
        self.notice, self.notice_until = message, self.t + 3

    def _confirm_event(self, e):
        # Start on Cancel. An affirmative key (Y) or deliberate focus move
        # is required before the keyboard can replace anything on disk.
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                target = int(e.key in (pygame.K_RIGHT, pygame.K_d))
                if self.sel != target:
                    self.sel = target
                    self.g.audio.play("ui_move")
                return
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                accept = self.sel == 1
            elif e.key in (pygame.K_y, pygame.K_n, pygame.K_ESCAPE):
                accept = e.key == pygame.K_y
            else:
                return
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            accept = CONFIRM.collidepoint(e.pos)
            if not accept and not CANCEL.collidepoint(e.pos):
                return
        else:
            return
        loading = self.page == "reload"
        self.page, self.sel = "main", 0
        self.g.audio.play("ui_select" if accept else "ui_move")
        if not accept:
            self._return_to("main", "reload" if loading else "new")
            return
        self.notice_until = 0.0
        if loading:
            if can_use_slots(self.g):
                self._load()
        else:
            self._new_game(confirmed=True)

    def _new_game(self, *, confirmed=False):
        if not can_use_slots(self.g):
            return
        slot = savegame.active_slot()
        status = savegame.slot_info(slot)["status"]
        if (not confirmed and status != "empty") or status in ("future", "corrupt"):
            self.slots.open()
            self._notice("这个存档已受保护，请选择其他空存档。")
            return
        if self.g.new_game(require_empty=status == "empty") is False:
            self._notice(getattr(self.g, "save_error", "") or "新建失败，原进度已保留。")

    def _load(self):
        self.g.quick_load()
        if self.g.state == "menu":
            self._notice(getattr(self.g, "save_error", "") or "暂无可读取的存档，当前进度未改变。")

    def _slot_action(self, action):
        g = self.g
        if not can_use_slots(g):
            return
        if action == "save":
            if not g.started or g.load_failed:
                self._notice("当前存档受保护，暂时不能覆盖。")
            elif g._save():
                self._notice(f"农场已保存至存档 {savegame.active_slot():02}")
            else:
                self._notice(getattr(g, "save_error", "") or "保存失败，原进度已保留。")
        elif g.started:
            self.page, self.sel = "reload", 0
        else:
            self._load()

    @staticmethod
    def _help_player_font(lines, width):
        from .wood import font
        for size in range(17, 8, -1):
            face = font(size)
            if all(face.size(line)[0] <= width for line in lines):
                return face
        return font(9)

    # ---------- input ----------
    def block_repeat(self, e):
        """Accept a single menu command per press, even across screen changes.

        SDL key repeats in pygame-ce can arrive without a repeat flag. Track
        physical keys until release, but leave scrolling and editing enabled.
        """
        if e.type == pygame.KEYUP:
            self._held.discard(e.key)
        elif e.type == pygame.WINDOWFOCUSLOST:
            self._held.clear()
        elif e.type == pygame.KEYDOWN:
            if e.key in self._held:
                return True
            menu_action = self.g.state == "menu" and (self.binding or e.key in (
                    pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_TAB,
                    pygame.K_F5, pygame.K_F6, pygame.K_F8, pygame.K_F9, pygame.K_F11,
                    pygame.K_y, pygame.K_n, pygame.K_p))
            if self.g.state == "menu" and self.page == "controls" and e.key == pygame.K_BACKSPACE:
                menu_action = True
            if self.exit_prompt is not None and e.key in (
                    pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_ESCAPE,
                    pygame.K_y, pygame.K_n):
                menu_action = True
            if self.g.state == "profiles" and e.key in (
                    pygame.K_ESCAPE, pygame.K_TAB, pygame.K_RETURN, pygame.K_KP_ENTER,
                    pygame.K_F1, pygame.K_F2, pygame.K_F11):
                menu_action = True
            quest_action = self.g.state == "quest" and e.key in (
                pygame.K_RETURN, P1_KEYS["action"], P2_KEYS["action"],
                pygame.K_x, pygame.K_DELETE, pygame.K_BACKSPACE)
            # A rebind can make even X a navigation key. Match QuestMenu's
            # priority: holding movement keys may always scroll the list.
            if quest_action and e.key in (pygame.K_UP, pygame.K_DOWN, P1_KEYS["up"],
                                           P1_KEYS["down"], P2_KEYS["up"], P2_KEYS["down"]):
                return False
            shop_action = False
            if self.g.state == "shop":
                from .systems.shop_system import shop_key_command
                shop_action = shop_key_command(e.key) in ("action", "prev")
            inventory_action = self.g.state == "inventory" and e.key in (
                pygame.K_ESCAPE, P1_KEYS["action"], P2_KEYS["action"])
            if menu_action or quest_action or shop_action or inventory_action:
                if getattr(e, "repeat", False):
                    return True
                if getattr(e, "scancode", 0):
                    self._held.add(e.key)
        return False

    def _join(self):
        from .net import PORT
        self.ip_error = ""
        self.editing_ip = True
        self.sel = next(i for i, row in enumerate(self.layout()) if row["kind"] == "ipfield")
        if not self.ip_text:
            return
        # The host displays IP:PORT, but the socket takes just the IPv4 part.
        addr = self.ip_text.removesuffix(f":{PORT}")
        try:
            IPv4Address(addr)
        except ValueError:
            self.ip_error = "请检查房主 IP，例如 192.168.1.10"
            self.g.audio.play("error")
            return
        self.editing_ip = False
        self.page, self.sel = "main", 0
        self.g.start_client(addr)

    def handle_event(self, e):
        if e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            self.pointer = e.pos
        elif e.type in (pygame.KEYDOWN, pygame.WINDOWFOCUSLOST):
            self.pointer = None
        if self.page == "booth":
            self.booth.handle_event(e)
            return
        if self.page == "slot_confirm":
            self.slots.confirm(e)
            return
        if self.page in ("confirm", "reload"):
            self._confirm_event(e)
            return
        if self.page == "main" and e.type == pygame.KEYDOWN and can_use_slots(self.g):
            if e.key in (pygame.K_F5, pygame.K_F6) and self.g.started:
                self._slot_action("save" if e.key == pygame.K_F5 else "reload")
                return
        if self.dragging:
            if e.type == pygame.MOUSEMOTION:
                self._drag_to(e.pos)
                return
            if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                self._drag_to(e.pos)
                self._finish_drag()
                return
            if e.type in (pygame.WINDOWFOCUSLOST, pygame.KEYDOWN):
                self._finish_drag()
        if self.page=="main" and e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
            for i,x in enumerate((308,972)):
                if pygame.Rect(x-105,305,210,264).collidepoint(e.pos):
                    from .title_motion import GREETING_SECONDS
                    if self.greet[i] > self.t:
                        return
                    self.greet[i] = self.t + GREETING_SECONDS
                    self.g.audio.play("emote")
                    return
        # capturing a new key binding takes priority over everything else
        if self.binding is not None and (e.type == pygame.WINDOWFOCUSLOST or
                (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1)):
            self.binding = None
            self.bind_msg_t = 0
        if self.binding is not None:
            if e.type == pygame.KEYDOWN:
                if e.key in _reserved_keys():
                    # global hotkeys (Journal, Build/Decor, Inventory, F11) can't
                    # become a player action -- they would fight each other
                    self.g.audio.play("error")
                    self.bind_msg = f"{keyname(e.key)} 是快捷键，请换一个按键"
                    self.bind_msg_t = 2.5
                    return                    # keep waiting for a valid key
                if e.key != pygame.K_ESCAPE:
                    kd, act = self.binding
                    owner = self._binding_owner(kd, act, e.key)
                    if owner or e.key == pygame.K_UNKNOWN:
                        self.bind_msg = (f"{keyname(e.key)} 已由 P{owner[0]} 使用，请换一个按键"
                                         if owner else "暂不支持这个按键")
                        self.bind_msg_t = 2.5
                        self.g.audio.play("error")
                        return
                    kd[act] = e.key
                    self._persist_settings()
                    self.g.audio.play("ui_select")
                else:
                    self.g.audio.play("ui_move")
                self.binding = None
                self.bind_msg_t = 0
            return
        if self.editing_ip and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.editing_ip = False
            self.ip_error = ""
        if self.editing_ip:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN:
                    self._join()
                elif e.key == pygame.K_ESCAPE:
                    self.editing_ip = False
                    self.ip_error = ""
                elif e.key == pygame.K_BACKSPACE:
                    self.ip_error = ""
                    self.ip_text = self.ip_text[:-1]
                else:
                    ch = getattr(e, "unicode", "")
                    if len(ch) == 1 and ch in "0123456789.:" and len(self.ip_text) < 21:
                        self.ip_error = ""
                        self.ip_text += ch
            return
        if self.page == "gallery":
            self._gallery.handle_event(e)
            return
        rows = self.layout()
        self.sel %= len(rows)
        if e.type == pygame.KEYDOWN:
            if self.page == "reset_confirm":
                if e.key in (pygame.K_ESCAPE, pygame.K_n, pygame.K_y):
                    self._activate(rows[int(e.key == pygame.K_y)])
                elif e.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                    self.sel = int(e.key in (pygame.K_RIGHT, pygame.K_d))
                    self.g.audio.play("ui_move")
                elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    self._activate(rows[self.sel])
                return
            if e.key == pygame.K_ESCAPE:
                if self.page != "main":
                    self._back()
                    self.g.audio.play("ui_move")
                elif self.g.started:
                    self.g.state = "play"
                return
            if self.page in ("main", "slots") and e.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d):
                delta = -1 if e.key in (pygame.K_LEFT, pygame.K_a) else 1
                level = rows[self.sel]["hit"].centery
                band = sorted((i for i, row in enumerate(rows) if row["hit"].centery == level),
                              key=lambda i: rows[i]["hit"].centerx)
                if self.page == "main" and len(band) > 1:
                    self.sel = band[(band.index(self.sel) + delta) % len(band)]
                else:
                    self.sel = (self.sel + delta) % len(rows)
                self.g.audio.play("ui_move")
                return
            if self.page == "controls" and e.key == pygame.K_BACKSPACE:
                row = rows[self.sel]
                if row["kind"] == "rebind":
                    self._restore_binding(row)
                return
            if self.page == "controls" and e.key in (pygame.K_LEFT, pygame.K_a,
                                                       pygame.K_RIGHT, pygame.K_d):
                col = int(e.key in (pygame.K_RIGHT, pygame.K_d))
                count = len(KEY_ACTIONS)
                if self.sel < 2 * count:
                    self.sel = col * count + self.sel % count
                else:
                    self.sel = 2 * count + col
                self.g.audio.play("ui_move")
                return
            if e.key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
                delta = -1 if e.key in (pygame.K_UP, pygame.K_w) else 1
                self.sel = self._step_vertical(rows, delta)
                self.g.audio.play("ui_move")
            elif e.key in (pygame.K_LEFT, pygame.K_a):
                self._adjust(rows[self.sel], -0.05)
            elif e.key in (pygame.K_RIGHT, pygame.K_d):
                self._adjust(rows[self.sel], +0.05)
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate(rows[self.sel])
            return

        if e.type == pygame.MOUSEMOTION:
            for i, r in enumerate(rows):
                if r["hit"].collidepoint(e.pos):
                    if self.sel != i:
                        self.sel = i; self.g.audio.play("ui_move")
                    break
            return

        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(rows):
                if r["hit"].collidepoint(e.pos):
                    self.sel = i
                    if r["kind"] == "slider":
                        if r["track"].inflate(24, 30).collidepoint(e.pos):
                            self.dragging = r["which"]
                            self._drag_to(e.pos)
                    elif (r["kind"] == "rebind" and r["kd"][r["act"]] != r["default"]
                          and r["restore"].collidepoint(e.pos)):
                        self._restore_binding(r)
                    else:
                        self._activate(r)
                    return

    def _drag_to(self, pos):
        for r in self.layout():
            if r.get("kind") == "slider" and r["which"] == self.dragging:
                track = r["track"]
                self._set_slider(self.dragging, (pos[0] - track.x) / track.w)
                return

    def _adjust(self, row, delta):
        if row["kind"] == "slider":
            self._set_slider(row["which"], self._slider_val(row["which"]) + delta)
            self.g.audio.play("ui_move")
        elif row["kind"] == "toggle" and row["enabled"] != (delta > 0):
            self._activate(row)

    def _activate(self, row):
        if row.get("action") == "reduce_motion":
            self.g.reduce_motion = not row["enabled"]
            self.focus.clear()
            self._persist_settings()
            self.g.audio.play("ui_toggle")
            return
        if row["kind"] == "slider":
            return
        if row["kind"] == "rebind":
            self.bind_msg_t = 0
            self.binding = (row["kd"], row["act"])
            self.g.audio.play("ui_select")
            return
        act = row["action"]
        if act == "fullscreen":
            self._toggle_display()
            return
        self.g.audio.play("ui_select")
        if act == "back":
            self._back()
            return
        if act == "profiles":
            self.g.open_profiles()
            return
        if act == "slots":
            self.slots.open()
            return
        if self.page == "slots":
            self.slots.choose(row)
            return
        if act == "online":
            from .net.transport import local_ip
            self.lan_ip = local_ip()
            self.ip_error = ""
            self.page = "online"; self.sel = 0
            return
        if act == "host":
            self.page, self.sel = "main", 0
            self.g.start_host()
            return
        if act == "editip":
            self.editing_ip = True
            return
        if act == "join":
            self._join()
            return
        if act == "controls":
            self.page = "controls"; self.sel = 0
            return
        if act == "resetkeys":
            if any(self.changed_bindings()):
                self.page, self.sel = "reset_confirm", 0
            else:
                self.bind_msg, self.bind_msg_t = "两位玩家都在使用默认按键。", 2.5
            return
        if act in ("cancel_reset", "apply_reset"):
            self._return_to("controls", "resetkeys")
            if act == "apply_reset":
                P1_KEYS.update(DEFAULT_P1_KEYS)
                P2_KEYS.update(DEFAULT_P2_KEYS)
                self._persist_settings()
                self.bind_msg, self.bind_msg_t = "已恢复两位玩家的默认按键。", 2.5
            return
        if act in ("theatre", "preview"):
            self._return_to("main", act)
            if act == "theatre":
                self.g.open_showcase(True)
            else:
                self.g.begin_demo()
            return
        if act == "dance":
            self.g.start_dance()
            return
        if act in ("save", "reload"):
            self._slot_action(act)
        elif act == "start":
            self.notice_until = 0
            if self.g.load_failed and not self.g.started and can_use_slots(self.g):
                self._load()
            elif self.g.started or getattr(self.g, "has_save", False):
                self.g.begin_play()
            else:
                self._new_game()
        elif act == "new":
            if self.g.load_failed:
                self.slots.open()
                self._notice("当前存档受保护，请选择其他空存档。")
            else:
                self.page = "confirm"
                self.sel = 0
        elif act == "leave":
            if hasattr(self.g, "net_leave"):
                self.g.net_leave()
            self.sel = 0
        elif act == "gallery":
            from .booth import PhotoBooth
            self.booth = PhotoBooth(self)
            self.page = "booth"
        elif act == "catalogue":
            # hosted as a menu PAGE so it runs under the existing state=="menu"
            # dispatch (no Core wiring needed) -- ESC returns to the main page
            if getattr(self, "_gallery", None) is None:
                from .gallery import GalleryScreen
                self._gallery = GalleryScreen(self.g, on_close=self._close_gallery)
            self._gallery.tab = 0
            self._gallery.sel = 0
            self.page = "gallery"
        elif act == "settings":
            self.page = "settings"; self.sel = 0
        elif act == "help":
            self.page = "help"; self.sel = 0
        elif act == "quit":
            self.request_exit()

    def _toggle_display(self):
        result = self.g.toggle_fullscreen()
        self.g.audio.play("error" if result is False else "ui_toggle")

    # ---------- draw ----------
    def draw(self, surf):
        if self.page == "booth":
            self.booth.draw(surf)
        elif self.page == "gallery":
            self._gallery.draw(surf)
        elif self.page == "main":
            draw_title(self, surf)
        elif self.page in ("slots", "slot_confirm"):
            self.slots.draw(surf)
        elif self.page in ("confirm", "reload", "reset_confirm"):
            draw_confirm(self, surf)
        elif self.page == "help":
            from .farmbook import guide, panel_frame
            from .wood import button, text, LEAF
            surf.blit(landscape(), (0, 0))
            panel_frame(surf, "操作指南")
            text(surf, "同屏双人   ·   Tab 交换主角，按键不变", (640, 145), 20, LEAF, "center")
            guide(surf, self.g)
            button(surf, _HELP_BACK, "返回   Esc", True, 19)
        else:
            draw_options(self,surf,_page_rect(self.page))

    def _button(self,surf,rect,label,selected,font=None,hover=None):
        from .wood import button
        button(surf,rect,label,selected,18)
