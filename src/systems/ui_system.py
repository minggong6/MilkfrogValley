"""Journal screen, HUD extras, transitions and other screen-space UI.

Owner: UI & Rendering (Chat 6). See docs/ARCHITECTURE.md (ownership map) and
src/systems/hooks.py (the hook API this mixin plugs into: define methods named
``_on_reset_*``, ``_on_update_*``, ``_interact_late_*``, ``_on_save_*`` ... and they
are called automatically -- no edits to game.py / save_system / actions_system).
Rules: no ``__init__``; initialise state in an ``_on_reset_*`` hook.

PUBLIC API used by every domain (keep the signature stable):
    self.toast(title, subtitle="", icon=None, color=None, seconds=3.5)
        big notification card (achievements, records, unlocks...). ``icon`` may be
        an item id (drawn with assets.item_icon) or a pygame Surface.

Features here:
  * toasts        -- upper-middle cards with a glowing icon + timer bar
  * journal       -- state "journal" (key settings.JOURNAL_KEY): a book with one
                     tab per ``_journal_tab_*`` hook + the built-in "Guide" tab
  * area cards    -- "~ Farm ~" title card + subtitle after every warp
  * select tags   -- item name pill above a player's head when their hotbar
                     selection changes
"""
import math
import os
import pygame
from ..settings import (SCREEN_W, SCREEN_H, WHITE, GOLD, UI_BG, UI_BORDER, TILE,
                        JOURNAL_KEY, P1_KEYS, P2_KEYS, KEY_ACTIONS)
from ..ui import key_label

try:                                   # single-purpose hotkeys (settings = source of truth)
    from ..settings import BUILD_KEY
except Exception:                      # pragma: no cover
    BUILD_KEY = pygame.K_b

# flavour subtitle per area id (title itself derives from the id). Unknown /
# future areas fall back to a generic line, so new areas work with no edits.
AREA_SUBTITLES = {
    "farm":"种瓜得瓜，种啥吃啥",
    "town":"今天的瓜，现摘现聊",
    "forest":"小心松鼠查岗",
    "beach":"海风包邮，贝壳自取",
    "temple":"心静自然凉",
    "coop":"全村第一个打鸣的部门",
    "home":"窝里躺平，明日再卷",
    "mine":"往下走，别挖穿了",
    "meadow":"花粉过敏的请绕行",
    "mistcity":"能见度低，跟紧队友",
}
_GENERIC_SUB = "来都来了，逛一圈吧"

_CARD_SECS = 2.2
_TOAST_IN = 0.35
_TOAST_OUT = 0.4
_TOAST_TITLE_MAX = 330      # px: title column cap
_TOAST_W = 420              # minimum width shared by the notification cards
# toasts are shown (and their timers run) only while the world is on screen;
# while a panel / cut-scene is open they wait, then slide in when it closes
_TOAST_LIVE_STATES = ("play", "casting", "reeling", "decor")


def _strict():
    return os.environ.get("HD_STRICT_HOOKS") == "1"


def _ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


class UIMixin:
    """Journal screen, HUD extras, transitions and other screen-space UI."""

    def _state_event_dialogue(self, event):
        from ..ui.conversation import DIALOGUE_FOOTER, action_keys, dialogue_controls, focusable

        ui = self.ui
        hit = getattr(ui, "dialogue_hit", None)
        key = event.key if event.type == pygame.KEYDOWN and not getattr(event, "repeat", False) else None
        if key == pygame.K_ESCAPE:
            ui.dialogue_hit = None
            self.state = "play"
            return
        # A page must be displayed before a second queued input can turn it.
        if not hit or hit[0] != str(self.dialogue_text) or ui.dialogue_rendered != ui.dialogue_page:
            return
        advance, step = False, 0
        if key == pygame.K_TAB:
            items = focusable(ui.dialogue_page, ui.dialogue_total)
            i = items.index(ui.dialogue_focus) if ui.dialogue_focus in items else None
            shift = bool(getattr(event, "mod", 0) & pygame.KMOD_SHIFT)
            if i is None:
                ui.dialogue_focus = "close" if shift else "forward"
            else:
                ui.dialogue_focus = items[(i + (-1 if shift else 1)) % len(items)]
            self.audio.play("ui_move")
            return
        if key is not None:
            if key in action_keys(self):
                if ui.dialogue_focus == "close":
                    ui.dialogue_hit = None
                    self.state = "play"
                    return
                if ui.dialogue_focus == "back":
                    step = -1
                else:
                    advance = True
            elif key in (pygame.K_PAGEDOWN, pygame.K_RIGHT):
                step = 1
            elif key in (pygame.K_PAGEUP, pygame.K_LEFT):
                step = -1
        elif event.type == pygame.MOUSEMOTION:
            ui.dialogue_pointer = event.pos
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            box = hit[1]
            back, forward, close = dialogue_controls(box)
            if close.collidepoint(event.pos):
                ui.dialogue_hit = None
                self.state = "play"
                return
            if ui.dialogue_total > 1 and back.collidepoint(event.pos):
                step = -1
            else:
                advance = forward.collidepoint(event.pos) or (
                    box.collidepoint(event.pos) and event.pos[1] < box.bottom - DIALOGUE_FOOTER)
        elif event.type == pygame.MOUSEWHEEL:
            step = (event.y < 0) - (event.y > 0)
        if advance and ui.dialogue_page + 1 == ui.dialogue_total:
            ui.dialogue_hit = None
            self.state = "play"
        elif advance or step:
            page = max(0, min(ui.dialogue_total - 1, ui.dialogue_page + (1 if advance else step)))
            if ui.dialogue_page != page:
                ui.dialogue_page = page
                ui.dialogue_focus = None
                self.audio.play("page")

    def _state_event_quest(self, event):
        if event.type == pygame.KEYDOWN:
            # Holding a navigation key may scroll, never redeem multiple quests.
            if getattr(event, "repeat", False) and event.key not in (
                    pygame.K_UP, pygame.K_DOWN, P1_KEYS["up"], P2_KEYS["up"],
                    P1_KEYS["down"], P2_KEYS["down"]):
                return
            self.on_keydown(event.key)
        elif self.quest:
            self.quest.pointer(event)

    # ================================================================ fonts
    def _ui_font(self, size, bold=True):
        cache = self.__dict__.setdefault("_ui_fonts", {})
        f = cache.get((size, bold))
        if f is None:
            from ..wood import font as wood_font
            f = cache[(size, bold)] = wood_font(size, bold)
        return f

    # ================================================================ toasts
    def _on_reset_ui_toasts(self):
        self.toasts = []            # [title, subtitle, icon, color, ttl, total, card]

    def toast(self, title, subtitle="", icon=None, color=None, seconds=3.5):
        if not hasattr(self, "toasts"):
            self.toasts = []
        self.toasts.append([str(title), str(subtitle or ""), icon,
                            tuple(color or (255, 222, 140))[:3], float(seconds),
                            float(seconds), None])
        self.toasts = self.toasts[-4:]

    def _on_update_ui_toasts(self, dt):
        if getattr(self, "state", "play") not in _TOAST_LIVE_STATES:
            return                          # paused behind a panel (see above)
        for t in self.toasts:
            t[4] -= dt
        self.toasts = [t for t in self.toasts if t[4] > 0]

    def _toast_card(self, t):
        """Render (once) the static part of a toast card."""
        from .. import assets
        from ..hint_translation import display_hint
        title, sub, icon, col = display_hint(t[0]), display_hint(t[1]), t[2], t[3]
        maxt = 330                                  # subtitle column width cap
        # title: never hard-clipped mid-word -- full size when it fits the
        # notification card, else a slightly smaller font, else two
        # word-wrapped lines; '...' only for a single over-long word
        # text Consolas can't draw (Thai, CJK, emoji...) gets a face that can
        # (_toast_text); plain toasts never take that path (pixel-identical)
        tfb = self._toast_text(title, 18, True)
        if tfb is None:
            tlines = self._toast_title_lines(title, _TOAST_TITLE_MAX)
        else:
            tlines = self._toast_title_lines_fb(tfb, _TOAST_TITLE_MAX)
        tsurfs = [f.render(ln, True, col) for f, ln in tlines]
        th = sum(s.get_height() for s in tsurfs) - 2 * (len(tsurfs) - 1)
        ts = tsurfs[0]
        # subtitle word-wrapped to at most two lines
        lines = []
        lh = 16                                     # subtitle line pitch
        sfb = self._toast_text(sub, 14, False)
        if sfb is not None:
            from .. import records
            sf = sfb[0]
            lines = [ln for ln in records.wrap_lines(sf, sfb[1], maxt, 2) if ln]
            lh = max(16, sf.get_linesize() - 2)     # room for Thai marks above/below
            subs = [sf.render(ln, True, (232, 228, 240)) for ln in lines]
        elif sub:
            cur = ""
            for wd in sub.split():
                cand = (cur + " " + wd).strip()
                if self.ui.small.size(cand)[0] <= maxt:
                    cur = cand
                else:
                    if cur:
                        lines.append(cur)
                    cur = wd
            if cur:
                lines.append(cur)
            if len(lines) > 2:
                lines = lines[:2]
                while self.ui.small.size(lines[1] + "...")[0] > maxt and len(lines[1]) > 1:
                    lines[1] = lines[1][:-1]
                lines[1] += "..."
        if sfb is None:
            subs = [self.ui.small.render(ln, True, (232, 228, 240)) for ln in lines]
        ss = subs[0] if subs else None
        w = max(_TOAST_W, max([x.get_width() for x in tsurfs + subs]) + 86)
        sub_y = max(39, 16 + th + 3)                 # 33 = the classic one-line layout
        h = max(48, th + 22) if not subs else sub_y + lh * len(subs) + 19
        card = pygame.Surface((w, h), pygame.SRCALPHA)
        from ..wood import panel
        panel(card,card.get_rect(),"dark")
        # icon inside a glowing medallion
        cy = h // 2
        card.blit(assets.hud.glow(26, col, 120), (36 - 26, cy - 26))
        pygame.draw.circle(card, (24, 20, 32), (36, cy), 17)
        pygame.draw.circle(card, col, (36, cy), 17, 2)
        ic = None
        if isinstance(icon, pygame.Surface):
            ic = icon
        elif isinstance(icon, str) and icon:
            try:
                ic = assets.item_icon(icon)
            except Exception:
                ic = None
        if ic is not None:
            try:
                ic = pygame.transform.smoothscale(ic, (26, 26))
            except Exception:
                ic = pygame.transform.scale(ic, (26, 26))
            card.blit(ic, (36 - 13, cy - 13))
        else:                                        # default: a little star
            pts = []
            for k in range(10):
                a = -math.pi / 2 + k * math.pi / 5
                r = 9 if k % 2 == 0 else 4
                pts.append((36 + math.cos(a) * r, cy + math.sin(a) * r))
            pygame.draw.polygon(card, col, pts)
        ty = 16 if ss else (h - th) // 2
        for s in tsurfs:
            card.blit(s, (62, ty))
            ty += s.get_height() - 2
        for i, line in enumerate(subs):
            card.blit(line, (62, sub_y + i * lh))
        return card

    def _toast_text(self, text, size, bold):
        """(font, text) for toast text Consolas can't draw -- Thai, CJK,
        emoji... -- in the first system face that has it (records.song_face,
        the record player's picker; glyphs no face has are dropped). None when
        Consolas draws it all, so plain toasts keep their own fonts."""
        if any("\u3400" <= ch <= "\u9fff" for ch in text):
            from ..wood import font
            return font(size, bold), text
        if not text or all(ord(c) < 0x7F for c in text):
            return None
        try:
            from .. import records
            if records.consolas_ok(text):
                return None
            face, txt = records.song_face(text, placeholder="")
            return records.song_font(face, size, bold), txt
        except Exception:
            return None

    def _toast_title_lines_fb(self, fb, maxw):
        """_toast_title_lines for a fallback-face title (``fb`` from
        _toast_text): full size, else 16 px, else two lines -- broken mid-word
        when needed (Thai / CJK titles have no spaces)."""
        from .. import records
        big, txt = fb
        if big.size(txt)[0] <= maxw:
            return [(big, txt)]
        mid = self._toast_text(txt, 16, True)
        mid = mid[0] if mid else big
        if mid.size(txt)[0] <= maxw:
            return [(mid, txt)]
        return [(mid, ln) for ln in records.wrap_lines(mid, txt, maxw, 2)]

    def _toast_title_lines(self, title, maxw):
        """[(font, text), ...] -- one or two lines that fit ``maxw`` pixels."""
        big, mid = self._ui_font(18), self._ui_font(16)
        if big.size(title)[0] <= maxw:
            return [(big, title)]
        if mid.size(title)[0] <= maxw:
            return [(mid, title)]
        words, lines, cur = title.split(), [], ""
        for wd in words:
            cand = (cur + " " + wd).strip()
            if mid.size(cand)[0] <= maxw or not cur:
                cur = cand
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        if len(lines) > 2:
            lines = [lines[0], " ".join(lines[1:])]
        out = []
        for ln in lines[:2]:
            if mid.size(ln)[0] > maxw:              # last resort: ellipsis
                while ln and mid.size(ln + "...")[0] > maxw:
                    ln = ln[:-1]
                ln = ln.rstrip() + "..."
            out.append((mid, ln))
        return out or [(big, "")]

    # (kept for compatibility: toasts are no longer painted over modal menus --
    # they wait until the panel closes, so they never cover its contents)
    _TOAST_OVER_STATES = ()

    def _draw_hud_zz_notices(self):
        # The shared lane is laid out after other domains draw/claim their HUD.
        if getattr(self, "state", None) not in _TOAST_LIVE_STATES:
            self._toast_rects_last = []
            self._feed_rects_last = []
            return
        self._ui_draw_toasts()

    def _ui_draw_toasts(self):
        from ..notice_layout import NoticeLane, message_card

        view = self.screen.get_rect()
        reserved = self.hud_reserved()
        for name in ("_hud_player_rects", "_popup_rects_last", "_seltag_last"):
            reserved.extend(getattr(self, name, ()) or ())
        if self.world.current != "home":
            reserved.extend(getattr(self, "_prompt_rects_last", ()) or ())
        area = getattr(self, "_area_card_rect", None)
        if area is not None:
            reserved.append(area)
        lane = NoticeLane(view, reserved)
        self._toast_rects_last = []
        self._feed_rects_last = []
        still = getattr(self, "reduce_motion", False)
        feed = [x for x in reversed(self.ui.messages[-2:]) if x[1] > 0] if self.state == "play" else []

        def draw_message(msg, ttl):
            card = message_card(msg, min(584, view.w-16))
            rect = lane.place(*card.get_size())
            if rect is not None:
                card.set_alpha(round(245 * min(1.0, ttl / .5)))
                self.screen.blit(card, rect)
                self._feed_rects_last.append(rect)

        # A receipt for the action just taken should not disappear under a
        # backlog of taller celebration cards. Give it a slot first.
        if feed:
            draw_message(*feed[0])
        for t in reversed(self.toasts[-3:]):
            if t[6] is None:
                t[6] = self._toast_card(t)
            card = t[6]
            ttl, total = t[4], t[5]
            age = total - ttl
            enter = 1.0 if still else _ease_out(age / _TOAST_IN)
            alpha = round(255 * enter * max(0.0, min(1.0, ttl / _TOAST_OUT)))
            if not alpha:
                continue
            rect = lane.place(*card.get_size())
            if rect is None:
                continue
            card.set_alpha(alpha)
            self.screen.blit(card, rect)
            self._toast_rects_last.append(rect)
            fraction = max(0.0, min(1.0, ttl / max(0.01, total)))
            if alpha > 200 and fraction > 0:
                pygame.draw.rect(self.screen, t[3],
                                 (rect.left+62, rect.bottom-7, int((rect.w-76)*fraction), 2))
        for msg, ttl in feed[1:]:
            draw_message(msg, ttl)

    # ================================================================ area card + select tags
    def _on_reset_ui_card(self):
        self._area_card = None          # [title, subtitle, age]
        self._sel_tags = {}             # player idx -> [label, entry, age]
        self._sel_prev = {}             # player idx -> last selected entry
        self._card_welcome = True       # greet with a title card on the first play frame

    def _on_event_ui_card(self, event, data):
        if event != "warp":
            return
        area = str(data.get("area") or getattr(self.world, "current", "") or "")
        if not area:
            return
        from ..farm_hud import location
        self._area_card = [location(self), AREA_SUBTITLES.get(area,_GENERIC_SUB),0.0]

    def _on_update_ui_card(self, dt):
        if getattr(self, "_card_welcome", False):
            self._card_welcome = False
            if not getattr(self, "_area_card", None):
                area = str(getattr(self.world, "current", "") or "")
                if area:
                    self._on_event_ui_card("warp", {"area":area})
        c = getattr(self, "_area_card", None)
        if c:
            # held while the warp iris is still opening, so the card lands on
            # the new map instead of over the black transition
            if getattr(self, "fade", 0.0) <= 0.3:
                c[2] += dt
            if c[2] >= _CARD_SECS:
                self._area_card = None
        # hotbar selection change -> item-name tag above that player's head
        tags = self._sel_tags
        for idx, p in enumerate(self.players):
            inv = getattr(p, "inv", None)
            if inv is None:
                continue
            try:
                entry = inv.selected_entry()
            except Exception:
                entry = None
            key = tuple(entry) if entry else None
            prev = self._sel_prev.get(idx, key)
            self._sel_prev[idx] = key
            if key != prev and entry:
                try:
                    from ..farm_hud import selected_name
                    label = selected_name(p)
                except Exception:
                    label = str(entry[-1]).replace("_", " ").title()
                tags[idx] = [label, entry, 0.0]
        for idx in list(tags):
            tags[idx][2] += dt
            if tags[idx][2] > 1.6:
                del tags[idx]

    def _draw_hud_ui_seltags(self):
        """Drawn in the HUD pass (after night lighting, so it stays readable);
        skipped in the iso home where world x/y are not screen-projected."""
        from .. import assets
        self._seltag_last = []
        tags = getattr(self, "_sel_tags", None)
        if not tags or self.state != "play" or self.world.current == "home":
            return
        cam = self.cam
        placed = []                                     # [surf, x, y, alpha]
        for idx, (label, entry, age) in tags.items():
            if idx >= len(self.players):
                continue
            p = self.players[idx]
            if getattr(p, "meme_name", None):
                continue
            a = min(1.0, age / 0.12, (1.6 - age) / 0.4)
            if a <= 0:
                continue
            key = ("seltag", label, idx)
            cache = self.__dict__.setdefault("_seltag_cache", {})
            surf = cache.get(key)
            if surf is None:
                from ..wood import panel, text, font
                w, h = font(15).size(label)[0]+50,36
                surf = pygame.Surface((w,h),pygame.SRCALPHA)
                panel(surf,surf.get_rect(),"paper")
                icon = pygame.transform.scale(assets.hotbar_icon(entry),(20,20))
                surf.blit(icon,(10,8))
                text(surf,label,(34,h//2),15,"#502d20","midleft")
                if len(cache) > 64:
                    cache.clear()
                cache[key] = surf
            rise = int(6 * _ease_out(age / 0.25))
            sx = int(p.x - cam.x - surf.get_width() / 2)
            sy = int(p.y - cam.y - 108 - rise)
            placed.append([surf, sx, sy, a, int(p.y - cam.y) + 20])   # + feet y
        # two farmers side by side: push overlapping tags apart horizontally
        if len(placed) == 2:
            (s0, x0, y0, *_), (s1, x1, y1, *_) = placed
            r0 = pygame.Rect(x0, y0, *s0.get_size())
            r1 = pygame.Rect(x1, y1, *s1.get_size())
            if r0.colliderect(r1):
                if r0.centerx <= r1.centerx:
                    left, right = placed[0], placed[1]
                else:
                    left, right = placed[1], placed[0]
                ov = (left[1] + left[0].get_width()) - right[1] + 4
                left[1] -= ov // 2 + ov % 2
                right[1] += ov // 2
        panel_top = SCREEN_H - 134
        panels = (pygame.Rect(0,panel_top,SCREEN_W,134),)
        for tag in placed:
            surf, sx, sy, a, feet = tag
            w, h = surf.get_size()
            sx = max(4, min(SCREEN_W - w - 4, sx))
            if any(pygame.Rect(sx, sy, w, h).colliderect(r) for r in panels):
                sy = panel_top - h - 4
            # a floating text drawn this frame ("Loved by you both!") keeps its
            # spot; the tag steps up above it rather than printing over it
            # (and above reserved world prompts such as an animal's heart row)
            pops = list(getattr(self, "_popup_rects_last", None) or []) + [
                r for r in self.hud_reserved() if r.bottom > 120]
            for _ in range(6):
                hit = next((q for q in pops if pygame.Rect(sx, sy, w, h).colliderect(q)), None)
                if hit is None:
                    break
                sy = hit.top - h - 2
            # never over the top HUD cards (minimap, hotbars, clock). With no
            # free spot the tag is skipped: the item name is on the player
            # panel anyway, and a tag on the hotbar is worse than none
            hud_top = (pygame.Rect(0, 0, 232, 204), pygame.Rect(404, 0, 472, 106),
                       pygame.Rect(SCREEN_W - 298, 0, 298, 118))
            if sy < 0 or any(pygame.Rect(sx, sy, w, h).colliderect(r) for r in hud_top):
                sy = feet                              # under the farmer instead
                if any(pygame.Rect(sx, sy, w, h).colliderect(r) for r in hud_top + panels):
                    continue
            self._seltag_last.append(pygame.Rect(sx, sy, w, h))
            surf.set_alpha(int(255 * a))
            self.screen.blit(surf, (sx, sy))

    def _area_card_surf(self, title, sub):
        from ..wood import text, panel, font
        cache = self.__dict__.setdefault("_card_cache",{})
        if (title,sub) not in cache:
            w=max(212,font(16).size(sub)[0]+40,font(22).size(title)[0]+40)
            surf=pygame.Surface((w,80),pygame.SRCALPHA)
            panel(surf,surf.get_rect(),"paper")
            text(surf,title,(w//2,29),22,"#6c3422","center",True)
            text(surf,sub,(w//2,54),16,"#704626","center")
            if len(cache)>24:
                cache.clear()
            cache[title,sub]=surf
        return cache[title,sub]

    def area_card_rect(self):
        """Screen rect the area title card will occupy this frame (or None).
        Floating texts (drawn before the HUD pass) use it to keep clear."""
        lay = self._area_card_layout()
        return lay[1] if lay else None

    def _area_card_layout(self):
        c = getattr(self, "_area_card", None)
        if not c or self.state != "play" or getattr(self, "fade", 0.0) > 0.3:
            return None
        title, sub, age = c
        a = min(1.0, age / 0.35, (_CARD_SECS - age) / 0.7)
        if a <= 0:
            return None
        surf = self._area_card_surf(title, sub)
        w, h = surf.get_size()
        cx = 14
        cy = 185
        # never cover a farmer who just arrived (Town / Forest spawn at the top
        # edge) nor a HUD bar another domain reserved (egg hunt, boss bar...):
        # step lower on screen until the spot is free
        blockers = self._ui_player_rects() + self.hud_reserved()
        for cand in (cy, 276, 367, 458):
            if not any(pygame.Rect(cx, cand - 14, w, h + 18).colliderect(r) for r in blockers):
                cy = cand
                break
        else:
            a *= 110 / 255
        return surf, pygame.Rect(cx, cy, w, h), a, age

    def _draw_hud_quest_watch(self):
        from ..quests import draw_watch
        draw_watch(self)

    def _draw_hud_ui_card(self):
        lay = self._area_card_layout()
        self._area_card_rect = lay[1] if lay else None
        if not lay:
            return
        surf, rect, a, age = lay
        drop = int((1 - _ease_out(age / 0.45)) * -18)
        surf.set_alpha(int(255 * a))
        self.screen.blit(surf, (rect.x, rect.y + drop))

    # ================================================================ HUD reservations
    def hud_reserve(self, rect):
        """PUBLIC: a domain drawing a fixed screen-space HUD element (egg-hunt
        bar, boss bar, event banner...) calls this every frame it draws it; the
        area title card, toasts and floating texts then keep clear of it."""
        self.__dict__.setdefault("_hud_res_cur", []).append(pygame.Rect(rect))

    def hud_reserved(self):
        """Rects reserved last frame + so far this frame (see hud_reserve)."""
        return (list(self.__dict__.get("_hud_res", ())) +
                list(self.__dict__.get("_hud_res_cur", ())))

    def _on_keydown_ui_controls(self, key):
        from ..farm_hud import controls_key
        return controls_key(self, key)

    def _ui_player_rects(self):
        """Screen rects of the farmers (none in the iso home)."""
        if self.world.current == "home":
            return []
        cam = self.cam
        return [pygame.Rect(int(p.x - cam.x) - 34, int(p.y - cam.y) - 72, 68, 88)
                for p in self.players]

    # ================================================================ journal
    def _on_reset_ui_journal(self):
        self._jr_tabs = None            # gathered on open: [{"title","draw","key"?}]
        self._jr_idx = 0
        self._jr_last_title = "Guide"
        self._jr_flip = 0.0             # page-flip animation 1 -> 0
        self._jr_dir = 1
        self._jr_rects = []
        self._jr_t = 0.0

    def _on_keydown_ui_journal(self, key):
        # never swallow a key a player bound to a real action (e.g. WASD + J for
        # Use, or Emote on J): the binding wins, as in the coop emote hook
        for K in (P1_KEYS, P2_KEYS):
            if any(c == key for c in K.values()):
                return False
        if key == JOURNAL_KEY:
            self.journal_open()
            return True
        return False

    def journal_open(self, title=None):
        """Open the journal (optionally on a tab by title)."""
        self._jr_tabs = self._journal_gather()
        want = title or getattr(self, "_jr_last_title", "Guide")
        self._jr_idx = 0
        for i, t in enumerate(self._jr_tabs):
            if t["title"] == want:
                self._jr_idx = i
                break
        self._jr_flip = 1.0
        self._jr_dir = 1
        self.state = "journal"
        self.audio.play("page")

    def _journal_close(self):
        self.state = "play"
        self._jr_tabs = None
        self.audio.play("page")

    def _journal_gather(self):
        tabs = [{"title": "Guide", "draw": self._journal_draw_guide}]
        for n in self._hook_names("_journal_tab_"):
            d = self._call_hook(n)
            if isinstance(d, dict) and callable(d.get("draw")):
                d = dict(d)
                d["title"] = str(d.get("title") or n.split("_")[-1].title())
                d["_hook"] = n
                tabs.append(d)
        return tabs

    def _journal_tabs(self):
        if not getattr(self, "_jr_tabs", None):
            self._jr_tabs = self._journal_gather()
        return self._jr_tabs

    def _journal_switch(self, step):
        tabs = self._journal_tabs()
        if len(tabs) < 2:
            return
        self._jr_idx = (self._jr_idx + step) % len(tabs)
        self._jr_last_title = tabs[self._jr_idx]["title"]
        self._jr_flip = 1.0
        self._jr_dir = 1 if step > 0 else -1
        self.audio.play("page")

    def _journal_forward_key(self, key):
        tabs = self._journal_tabs()
        tab = tabs[self._jr_idx % len(tabs)]
        fn = tab.get("key")
        if not callable(fn):
            return False
        try:
            return bool(fn(key))
        except Exception:
            if _strict():
                raise
        return False

    def _state_event_journal(self, e):
        tabs = self._journal_tabs()
        if e.type == pygame.KEYDOWN:
            k = e.key
            if k in (pygame.K_ESCAPE, JOURNAL_KEY):
                self._journal_close()
                return
            prev_keys = {pygame.K_q, pygame.K_COMMA, pygame.K_LEFT,
                         P1_KEYS.get("prev"), P2_KEYS.get("prev")}
            next_keys = {pygame.K_e, pygame.K_PERIOD, pygame.K_RIGHT,
                         P1_KEYS.get("next"), P2_KEYS.get("next")}
            # a tab that browses sideways (Achievements grid, Friends) gets the
            # players' left/right MOVE keys first -- P2 moves with the arrows, so
            # the arrows only turn the page when the tab doesn't use them
            side_keys = {pygame.K_LEFT, pygame.K_RIGHT, P1_KEYS.get("left"),
                         P1_KEYS.get("right"), P2_KEYS.get("left"), P2_KEYS.get("right")}
            forwarded = False
            if k in side_keys and k not in (P1_KEYS.get("prev"), P1_KEYS.get("next"),
                                            P2_KEYS.get("prev"), P2_KEYS.get("next")):
                forwarded = True
                if self._journal_forward_key(k):
                    return
            if k in prev_keys:
                self._journal_switch(-1)
            elif k in next_keys:
                self._journal_switch(1)
            elif pygame.K_1 <= k <= pygame.K_9 and (k - pygame.K_1) < len(tabs):
                step = (k - pygame.K_1) - self._jr_idx
                if step:
                    self._journal_switch(step)
            elif not forwarded:
                self._journal_forward_key(k)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for rect, i in self._jr_rects:
                if rect.collidepoint(e.pos) and i != self._jr_idx:
                    self._journal_switch(i - self._jr_idx)
                    return
        elif e.type == pygame.MOUSEWHEEL:
            self._journal_forward_key(pygame.K_UP if e.y > 0 else pygame.K_DOWN)

    def _state_update_journal(self, dt):
        self._jr_t += dt
        if self._jr_flip > 0:
            self._jr_flip = max(0.0, self._jr_flip - dt * 4.5)

    # ---- journal drawing ----
    def _journal_frame(self):
        """The book: cached cover + page background (drawn once)."""
        cache = self.__dict__.setdefault("_jr_cache", {})
        s = cache.get("frame")
        if s is not None:
            return s
        W, H = 1160, 664
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        # leather cover with stitched border
        pygame.draw.rect(s, (60, 36, 30), (0, 8, W, H - 8), border_radius=22)
        pygame.draw.rect(s, (112, 66, 48), (0, 0, W, H - 10), border_radius=22)
        pygame.draw.rect(s, (136, 84, 60), (6, 4, W - 12, 24), border_radius=16)
        for x in range(26, W - 26, 14):                               # stitching
            pygame.draw.line(s, (206, 164, 112), (x, 8), (x + 7, 8), 2)
        for y in range(26, H - 40, 14):
            pygame.draw.line(s, (206, 164, 112), (12, y), (12, y + 7), 2)
            pygame.draw.line(s, (206, 164, 112), (W - 13, y), (W - 13, y + 7), 2)
        # gold corner guards
        for cx, cy in ((22, 20), (W - 22, 20), (22, H - 32), (W - 22, H - 32)):
            pygame.draw.circle(s, (230, 190, 100), (cx, cy), 8)
            pygame.draw.circle(s, (160, 118, 52), (cx, cy), 8, 2)
        # page block: one cream parchment page (per the journal-tab contract:
        # tabs draw ui_kit INK text on it) + a paper edge under it. No centre
        # gutter -- tabs lay out across the full width.
        from .. import ui_kit as K
        px, py, pw, ph = 26, 84, W - 52, H - 130
        pygame.draw.rect(s, (206, 186, 150), (px - 4, py - 4, pw + 8, ph + 10), border_radius=12)
        pygame.draw.rect(s, (186, 160, 124), (px - 4, py + ph - 2, pw + 8, 8), border_radius=6)
        pygame.draw.rect(s, K.CREAM, (px, py, pw, ph), border_radius=10)
        pygame.draw.rect(s, K.CREAM_HI, (px + 10, py + 5, pw - 20, 4), border_radius=2)
        pygame.draw.rect(s, K.WELL_LINE, (px, py, pw, ph), 2, border_radius=10)
        cache["frame"] = s
        cache["page"] = pygame.Rect(px, py, pw, ph)
        return s

    def _state_draw_journal(self):
        from .. import ui_kit as K
        scr = self.screen
        tabs = self._journal_tabs()
        self._jr_idx %= max(1, len(tabs))
        cache = self.__dict__.setdefault("_jr_cache", {})
        dim = cache.get("dim")
        if dim is None:
            dim = cache["dim"] = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            dim.fill((12, 8, 18, 170))
        scr.blit(dim, (0, 0))
        frame = self._journal_frame()
        bx = SCREEN_W // 2 - frame.get_width() // 2
        by = 26
        scr.blit(frame, (bx, by))
        page = cache["page"].move(bx, by)
        # title on the cover
        # title on the menus' parchment ribbon, centred on the cover's top
        # edge; the two farmers' names on the cover's right
        from .. import wood
        K.ribbon(scr, wood.font(24,True), "奶娃谷日志", (SCREEN_W // 2, by+6))
        wood.text(scr,"奶娃 和 奶粉",(bx+frame.get_width()-44,by+27),17,wood.CREAM,"midright")
        titles={"Guide":"玩法指南","Achievements":"成就","Collection":"收藏",
                "Farm":"农场","Friends":"村民","Bundles":"山谷修复","Places":"地点",
                "Mist City":"雾城","Stats":"统计"}
        # ---- ribbon tabs across the top of the page ----
        self._jr_rects = []
        n = len(tabs)
        strip_x = bx + 34
        strip_w = frame.get_width() - 68
        tw = max(60, min(170, strip_w // max(1, n)))
        for i, t in enumerate(tabs):
            active = (i == self._jr_idx)
            x = strip_x + i * tw
            if x + tw > bx + frame.get_width() - 30:
                break
            h = 38 if active else 30
            y = page.y - h + 4
            # parchment tabs: the active one is the page's own cream and merges
            # into it; the others are a darker paper behind
            col = K.CREAM if active else (214, 190, 152)
            pygame.draw.rect(scr, col, (x + 2, y, tw - 4, h + 6), border_radius=8)
            pygame.draw.rect(scr, K.WOOD_DK if active else K.WOOD, (x + 2, y, tw - 4, h + 6),
                             2, border_radius=8)
            if active:                                 # open into the page
                pygame.draw.rect(scr, K.CREAM, (x + 4, page.y - 2, tw - 8, 6))
            lab = titles.get(t["title"],t["title"])
            wood.text(scr, K.ellipsize(wood.font(17,active),lab,tw-12),
                      (x+tw//2,y+(h+4)//2),17,K.INK if active else K.INK_SOFT,"center",active)
            self._jr_rects.append((pygame.Rect(x + 2, y, tw - 4, h), i))
        # ---- page content (clipped, slides in on a flip) ----
        tab = tabs[self._jr_idx]
        inner = page.inflate(-40, -36)
        off = int(self._jr_dir * 36 * self._jr_flip ** 2)
        prev_clip = scr.get_clip()
        clip = page.inflate(-6, -6)
        # during a flip the page is laid out normally on its own sheet and the
        # whole sheet slides (drawing the tab at an offset clipped its text)
        dst, rect_in, sheet = scr, inner, None
        if off:
            base = cache.get("page_bg")
            if base is None:                  # the page paper without its border
                lp = cache["page"].inflate(-6, -6)
                base = cache["page_bg"] = frame.subsurface(lp).copy()
            sheet = base.copy()
            dst, rect_in = sheet, inner.move(-clip.x, -clip.y)
        else:
            scr.set_clip(clip)
        try:
            tab["draw"](dst, rect_in)
        except Exception:
            scr.set_clip(prev_clip)
            if _strict():
                raise
            er = self.ui.font.render("tab error", True, (255, 150, 150))
            dst.blit(er, (rect_in.centerx - er.get_width() // 2, rect_in.centery - 10))
        if sheet is not None:
            sheet.set_alpha(int(255 * (1.0 - 0.55 * self._jr_flip)))   # fades in as it lands
            scr.set_clip(clip)
            scr.blit(sheet, (clip.x + off, clip.y))
        scr.set_clip(prev_clip)
        if self._jr_flip > 0:                          # page-flip light sweep
            sweep_x = int(page.x + page.w * (1 - self._jr_flip) if self._jr_dir > 0
                          else page.right - page.w * (1 - self._jr_flip))
            sw = cache.get("sweep")
            if sw is None:
                sw = pygame.Surface((40, page.h), pygame.SRCALPHA)
                for i in range(40):
                    pygame.draw.line(sw, (255, 250, 230, int(50 * (1 - abs(i - 20) / 20))),
                                     (i, 0), (i, page.h))
                cache["sweep"] = sw
            scr.set_clip(page)
            scr.blit(sw, (sweep_x - 20, page.y))
            scr.set_clip(prev_clip)
        # ---- footer ----
        hint = f"左右方向键翻页      点击标签切换      {key_label(JOURNAL_KEY)} / Esc 返回"
        foot_y = page.bottom + (by + frame.get_height() - 10 - page.bottom) // 2 + 2
        wood.text(scr,hint,(SCREEN_W//2,foot_y),16,wood.CREAM,"center")
        K.blit_text(scr, self._ui_font(13), f"{self._jr_idx + 1} / {n}", (236, 214, 176),
                    (bx + frame.get_width() - 44, foot_y), align="right")

    # ---- the built-in Guide tab ----
    def _keycap(self, surf, x, y, label, col=None):
        from .. import ui_kit as K
        f = self._ui_font(12)
        w = max(24, f.size(label)[0] + 14)
        pygame.draw.rect(surf, K.WOOD, (x, y + 2, w, 20), border_radius=5)
        pygame.draw.rect(surf, col or K.CREAM_HI, (x, y, w, 19), border_radius=5)
        pygame.draw.rect(surf, K.INK_SOFT, (x, y, w, 19), 1, border_radius=5)
        K.blit_text(surf, f, label, K.INK, (x + w // 2, y + 9))
        return w

    def _journal_draw_guide(self, surf, rect):
        from .. import assets
        from ..wood import text, INK, LEAF
        from ..naiwa_poses import pose
        from ..farm_hud import ACCENT
        from ..player_profiles import short_name
        x,y = rect.x+10, rect.y+6
        mid=rect.centerx+8
        pygame.draw.line(surf,"#d09252",(mid,y+3),(mid,rect.bottom-8),2)
        actions={"up":"向上","down":"向下","left":"向左","right":"向右",
                 "action":"使用 / 交谈","prev":"上一件","next":"下一件","emote":"表情动作"}
        for i,keys in enumerate((P1_KEYS,P2_KEYS)):
            col=x+i*258
            text(surf,f"P{i+1}   "+short_name(self.players[i], 177, 22),(col,y+16),22,ACCENT[i],"midleft",True)
            for j,(act,_) in enumerate(KEY_ACTIONS):
                cy=y+57+j*31
                text(surf,actions.get(act,act),(col,cy),17,INK,"midleft")
                self._keycap(surf,col+115,cy-10,key_label(keys[act]))
        text(surf,"两人共用",(x,y+311),20,LEAF,"midleft",True)
        shared=[("农场手册",pygame.K_h),("双人背包",pygame.K_i),
                ("斗舞",pygame.K_g),("布置场景",BUILD_KEY),("全谷地图",pygame.K_m),
                ("日志",JOURNAL_KEY),("暂停",pygame.K_ESCAPE),("全屏",pygame.K_F11)]
        for j,(desc,k) in enumerate(shared):
            col=x+(j%2)*258
            cy=y+351+(j//2)*33
            text(surf,desc,(col,cy),17,INK,"midleft")
            self._keycap(surf,col+115,cy-10,key_label(k))
        left=mid+30
        text(surf,"奶娃的摸鱼指南",(left,y+16),22,INK,"midleft",True)
        tips=[("hoe","先锄地，后播种","面向空地，依次选锄头、种子和水壶。"),
              ("watering_can","作物也要喝水","每天浇一次，下雨就休假。过夜后作物生长。"),
              ("carrot","胡萝卜两天就熟","面向成熟作物按使用键，去蛙谷商店卖掉。"),
              ("wood","出门靠朋友","两人靠近可恢复体力，手持物品能给对方送礼。"),
              ("naiwa_fruit","整活也得讲默契","试试两人一起做表情，累了就回农场睡觉。")]
        for j,(name,head,body) in enumerate(tips):
            cy=y+65+j*68
            image=assets.tool_icon(name) if j<2 else assets.item_icon(name)
            surf.blit(pygame.transform.scale(image,(37,37)),(left,cy-7))
            text(surf,head,(left+54,cy),18,LEAF,"midleft",True)
            text(surf,body,(left+54,cy+26),16,INK,"midleft")
        for i in range(2):
            im=pose(i,("dab","wave")[i],self.anim_t)
            surf.blit(im,(left+122+118*i,y+385))
