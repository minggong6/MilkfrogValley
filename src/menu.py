"""Modern main menu, settings and how-to-play screens (keyboard + mouse)."""
import pygame
from .settings import (SCREEN_W, SCREEN_H, P1_KEYS, P2_KEYS, DEFAULT_P1_KEYS,
                       DEFAULT_P2_KEYS, KEY_ACTIONS)
from .ui import key_label as keyname
from .title_valley import draw_title, draw_options, landscape, title_rows

_CTRL_STEP = 40           # Controls page row pitch (8 actions fit above the footer)
_PAGE_SIZE = {"settings": (560, 424), "controls": (660, 526),
              "online": (600, 444), "help": (720, 490)}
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
        self.trans = 1.0          # fade-in transition 1->0
        self.dragging = None
        self.binding = None       # (keys_dict, action) while waiting for a key press
        self.bind_msg = ""        # "J is reserved" note on the Controls page
        self.bind_msg_t = 0.0
        self.ip_text = ""       # host IP the joiner types on the Online page
        self.editing_ip = False   # True while capturing the IP text field
        self._gallery = None      # lazily-built GalleryScreen (the "gallery" page)
        self.greet = [0,0]
        self.booth = None

    def main_items(self):
        return [(r["label"], r["action"]) for r in title_rows(self)]

    def layout(self):
        rows = []
        if self.page == "main":
            return title_rows(self)
        elif self.page == "settings":
            P = _page_rect("settings")
            inner_l, inner_r = P.x + 40, P.right - 40
            ry = P.y + 58
            tog = pygame.Rect(inner_r - 104, ry + 1, 104, 36)
            rows.append({"kind": "toggle", "label": "Fullscreen", "action": "fullscreen",
                         "hit": pygame.Rect(inner_l, ry, inner_r - inner_l, 38), "ctrl": tog})
            for label, which in (("Master Volume", "master"), ("Sound Effects", "sfx"),
                                 ("Music", "music")):
                ry += 54
                # track ends leaving room for a right-aligned "100%"
                track = pygame.Rect(inner_r - 62 - 200, ry + 15, 200, 8)
                rows.append({"kind": "slider", "label": label, "which": which,
                             "hit": pygame.Rect(inner_l, ry, inner_r - inner_l, 38),
                             "track": track})
            ry += 66
            ctrl_btn = pygame.Rect(P.centerx - 190, ry, 380, 46)
            rows.append({"kind": "button", "label": "Controls (rebind keys)",
                         "action": "controls", "hit": ctrl_btn})
            ry += 62
            back = pygame.Rect(P.centerx - 90, ry, 180, 46)
            rows.append({"kind": "button", "label": "Back", "action": "back", "hit": back})
        elif self.page == "controls":
            P = _page_rect("controls")
            col_w = (P.w - 60 - 40) // 2
            col_x = {"p1": P.x + 30, "p2": P.x + 30 + col_w + 40}
            key_w = 130
            for which, kd in (("p1", P1_KEYS), ("p2", P2_KEYS)):
                for i, (act, label) in enumerate(KEY_ACTIONS):
                    ry = P.y + 118 + i * _CTRL_STEP    # below the PLAYER 1/2 headers
                    hit = pygame.Rect(col_x[which] + col_w - 14 - key_w, ry, key_w, 34)
                    rows.append({"kind": "rebind", "which": which, "act": act,
                                 "label": label, "kd": kd, "hit": hit,
                                 "lx": col_x[which] + 14, "col": (col_x[which], col_w)})
            # buttons follow however many actions exist (Core added 'Emote')
            rrow = P.y + 118 + len(KEY_ACTIONS) * _CTRL_STEP + 14
            # the pair is centred as a group; wide enough for "Reset to Defaults"
            bw1, bw2, gap = 320, 200, 24
            bx = P.centerx - (bw1 + gap + bw2) // 2
            rows.append({"kind": "button", "label": "Reset to Defaults",
                         "action": "resetkeys", "hit": pygame.Rect(bx, rrow, bw1, 46)})
            rows.append({"kind": "button", "label": "Back", "action": "back",
                         "hit": pygame.Rect(bx + bw1 + gap, rrow, bw2, 46)})
        elif self.page == "online":
            P = _page_rect("online")
            w = 440
            x = P.centerx - w // 2
            rows.append({"kind": "button", "label": "Host Game  (you are P1)",
                         "action": "host", "hit": pygame.Rect(x, P.y + 114, w, 52)})
            # the "Host IP" caption sits in the gap above the field, clear of
            # the Host button's selection glow
            rows.append({"kind": "ipfield", "label": "Host IP",
                         "action": "editip", "hit": pygame.Rect(x, P.y + 218, w, 46)})
            rows.append({"kind": "button", "label": "Join Game  (you are P2)",
                         "action": "join", "hit": pygame.Rect(x, P.y + 282, w, 52)})
            rows.append({"kind": "button", "label": "Back", "action": "back",
                         "hit": pygame.Rect(P.centerx - 90, P.y + 354, 180, 46)})
        else:  # help
            P = _page_rect("help")
            back = pygame.Rect(P.centerx - 90, P.bottom - 66, 180, 46)
            rows.append({"kind": "button", "label": "Back", "action": "back", "hit": back})
        return rows

    def _close_gallery(self):
        self.page = "main"; self.sel = 0; self.g.audio.play("ui_move")

    # ---------- update ----------
    def update(self, dt):
        self.t += dt
        self.bind_msg_t = max(0,self.bind_msg_t-dt)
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
        if hasattr(self.g, "save_settings"):
            self.g.save_settings()

    # ---------- input ----------
    def handle_event(self, e):
        if self.page == "booth":
            self.booth.handle_event(e)
            return
        if self.page in ("confirm","help"):
            confirm = self.page == "confirm"
            if e.type == pygame.KEYDOWN:
                if confirm and e.key == pygame.K_y:
                    self.g.new_game()
                elif e.key not in (pygame.K_ESCAPE,pygame.K_RETURN):
                    return
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if confirm and pygame.Rect(395,403,226,55).collidepoint(e.pos):
                    self.g.new_game()
                elif confirm and not pygame.Rect(658,403,226,55).collidepoint(e.pos):
                    return
            else:
                return
            self.page,self.sel = "main",0
            return
        if self.page=="main" and e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
            from .title_valley import THEATRE, PREVIEW
            if not self.g.net_mode and THEATRE.collidepoint(e.pos):
                self.g.open_showcase(True)
                return
            if not self.g.net_mode and PREVIEW.collidepoint(e.pos):
                self.g.begin_demo()
                return
            for i,x in enumerate((308,972)):
                if pygame.Rect(x-105,332,210,233).collidepoint(e.pos):
                    self.greet[i]=self.t+2.4
                    self.g.audio.play("emote")
                    return
        # capturing a new key binding takes priority over everything else
        if self.binding is not None:
            if e.type == pygame.KEYDOWN:
                if e.key in _reserved_keys():
                    # global hotkeys (Journal, Build/Decor, Inventory, F11) can't
                    # become a player action -- they would fight each other
                    self.g.audio.play("error")
                    self.bind_msg = f"{keyname(e.key)} is reserved - pick another key"
                    self.bind_msg_t = 2.5
                    return                    # keep waiting for a valid key
                if e.key != pygame.K_ESCAPE:
                    kd, act = self.binding
                    kd[act] = e.key
                    if hasattr(self.g, "save_settings"):
                        self.g.save_settings()
                    self.g.audio.play("ui_select")
                else:
                    self.g.audio.play("ui_move")
                self.binding = None
            return
        if self.editing_ip:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN:
                    self.editing_ip = False
                    if self.ip_text:
                        self.g.start_client(self.ip_text)
                elif e.key == pygame.K_ESCAPE:
                    self.editing_ip = False
                elif e.key == pygame.K_BACKSPACE:
                    self.ip_text = self.ip_text[:-1]
                else:
                    ch = e.unicode
                    if ch and (ch.isdigit() or ch in ".:") and len(self.ip_text) < 21:
                        self.ip_text += ch
            return
        if self.page == "gallery":
            self._gallery.handle_event(e)
            return
        rows = self.layout()
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_ESCAPE,):
                if self.page == "controls":
                    self.page = "settings"; self.sel = 0; self.g.audio.play("ui_move")
                elif self.page != "main":
                    self.page = "main"; self.sel = 0; self.g.audio.play("ui_move")
                elif self.g.started:
                    self.g.state = "play"
                return
            if self.page=="main" and e.key in (pygame.K_LEFT,pygame.K_RIGHT,pygame.K_a,pygame.K_d):
                delta=-1 if e.key in (pygame.K_LEFT,pygame.K_a) else 1
                self.sel=(self.sel+delta)%len(rows)
                self.g.audio.play("ui_move")
                return
            if e.key in (pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - 1) % len(rows); self.g.audio.play("ui_move")
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % len(rows); self.g.audio.play("ui_move")
            elif e.key in (pygame.K_LEFT, pygame.K_a):
                self._adjust(rows[self.sel], -0.05)
            elif e.key in (pygame.K_RIGHT, pygame.K_d):
                self._adjust(rows[self.sel], +0.05)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._activate(rows[self.sel])
            return

        if e.type == pygame.MOUSEMOTION:
            for i, r in enumerate(rows):
                if r["hit"].collidepoint(e.pos):
                    if self.sel != i:
                        self.sel = i; self.g.audio.play("ui_move")
                    break
            if self.dragging is not None:
                self._drag_to(e.pos)
            return

        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(rows):
                if r["hit"].collidepoint(e.pos):
                    self.sel = i
                    if r["kind"] == "slider":
                        self.dragging = r["which"]
                        self._drag_to(e.pos)
                    else:
                        self._activate(r)
                    return
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.dragging = None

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
        elif row["kind"] == "toggle":
            self._activate(row)

    def _activate(self, row):
        if row["kind"] == "toggle":
            self.g.toggle_fullscreen(); self.g.audio.play("ui_toggle"); return
        if row["kind"] == "slider":
            return
        if row["kind"] == "rebind":
            self.binding = (row["kd"], row["act"])
            self.g.audio.play("ui_select")
            return
        act = row["action"]
        self.g.audio.play("ui_select")
        if act == "online":
            self.page = "online"; self.sel = 0
            return
        if act == "host":
            self.g.start_host()
            return
        if act == "editip":
            self.editing_ip = True
            return
        if act == "join":
            if self.ip_text:
                self.g.start_client(self.ip_text)
            else:
                self.editing_ip = True      # nudge them to type an IP first
            return
        if act == "controls":
            self.page = "controls"; self.sel = 0
            return
        if act == "resetkeys":
            P1_KEYS.update(DEFAULT_P1_KEYS)
            P2_KEYS.update(DEFAULT_P2_KEYS)
            if hasattr(self.g, "save_settings"):
                self.g.save_settings()
            self.g.audio.play("ui_toggle")
            return
        if act == "dance":
            self.g.start_dance()
            return
        if act == "start":
            if self.g.started or getattr(self.g, "has_save", False):
                self.g.begin_play()
            else:
                self.g.new_game()
        elif act == "new":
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
        elif act == "back":
            self.page = "main"; self.sel = 0
        elif act == "quit":
            self.g.running = False

    # ---------- draw ----------
    def draw(self, surf):
        if self.page == "booth":
            self.booth.draw(surf)
        elif self.page == "gallery":
            self._gallery.draw(surf)
        elif self.page == "main":
            draw_title(self, surf)
        elif self.page in ("confirm", "help"):
            from .farmbook import guide, panel_frame as panel
            from .wood import text, button
            surf.blit(landscape(),(0,0))
            if self.page == "help":
                panel(surf,"操作指南")
                guide(surf)
                button(surf,(526,552,228,48),"返回   Esc",True,19)
            else:
                panel(surf,"新建农场")
                text(surf,"新农场会替换当前存档，确定重新开始吗？",(640,320),25,anchor="center")
                button(surf,(395,403,226,55),"新建   Y",False)
                button(surf,(658,403,226,55),"取消   Esc",True)
        else:
            draw_options(self,surf,_page_rect(self.page))

    def _button(self,surf,rect,label,selected,font=None,hover=None):
        from .wood import button
        button(surf,rect,label,selected,18)
