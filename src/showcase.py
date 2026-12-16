"""Local cut-ins, actor switching and the reversible F9 demonstration."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
import pygame as pg

from .core.events import EventBus, TRIGGER_MEME_POPUP
from .settings import AREA_HOME, TILE, P1_KEYS, P2_KEYS
from .ui.meme_overlay import MemeOverlay, MEMES
from .wood import panel, text, button, dim, INK, CREAM, LEAF, RED

# Preserve the original order and tuple API for keyboard navigation and tests.
CLIPS = tuple(
    (row["name"], row["title"], row["caption"], row["duration"])
    for row in json.loads((Path(__file__).resolve().parents[1] / "data/clips.json").read_text(encoding="utf8"))
)
CLIP_DURATIONS = {name: duration for name, _, _, duration in CLIPS}
PAGE_SIZE = 8
PAGE_COUNT = (len(CLIPS) + PAGE_SIZE - 1) // PAGE_SIZE
PREV_PAGE = pg.Rect(175, 587, 158, 50)
NEXT_PAGE = pg.Rect(945, 587, 158, 50)
END_DEMO = pg.Rect(711, 612, 202, 34)
AREA_NAMES = {"coop":"鸡舍", "town": "村庄", "forest": "森林", "farm": "农场", "meadow": "花甸", "beach": "海滩"}
GUEST_TAB = pg.Rect(350, 113, 277, 54)
GIF_TAB = pg.Rect(653, 113, 277, 54)
TOGGLE = pg.Rect(942, 114, 149, 51)
BACK = pg.Rect(177, 114, 159, 51)


@lru_cache(48)
def _poster(path, modified):
    from PIL import Image
    with Image.open(path) as im:
        im.thumbnail((180, 139))
        img = im.convert("RGBA")
        return pg.image.frombytes(img.tobytes(), img.size, "RGBA")


def poster(stem):
    for suffix in (".gif", ".webp"):
        path = MEMES / (stem + suffix)
        try:
            return _poster(path, path.stat().st_mtime_ns)
        except Exception:
            continue
    return None


def tile(i, movies):
    return pg.Rect(175 + i % 4 * 234, 184 + i // 4 * (195 if movies else 129),
                   226, 186 if movies else 120)


class ShowcaseMixin:
    def init_presentation(self):
        self.demo = False
        self.meme = MemeOverlay()
        self.event_bus = EventBus()
        self.event_bus.subscribe(TRIGGER_MEME_POPUP, self._show_meme)
        self.after_clip = None
        self.cinema_index = 0

    def _on_event_popup(self, event, data):
        if event == TRIGGER_MEME_POPUP:
            self.event_bus.emit(event, data)

    def trigger_meme(self, gif, caption, duration=None, sound=None, shake=True):
        if duration is None:
            duration = CLIP_DURATIONS.get(Path(gif).stem, 3.)
        self.emit(TRIGGER_MEME_POPUP, gif=gif, caption=caption, duration=duration,
                  sound=sound, shake=shake)

    def _show_meme(self, **payload):
        if not self.net_mode and not self.meme.active:
            self.meme.show(self.screen, audio=self.audio, **payload)

    def finish_clip(self):
        if not self.meme.active and self.after_clip:
            callback, self.after_clip = self.after_clip, None
            callback()

    def skin(self, idx=0):
        return int(self.players[idx].appearance.get("naiwa", idx))

    def swap_players(self):
        self.look.reverse()
        for idx, p in enumerate(self.players):
            p.set_appearance(self.look[idx], self.look[idx]["name"])
            p.hop()
        self.audio.play("emote")
        from .player_profiles import display_name
        self.ui.log("已交换形象与名字，P1 为 " + display_name(self.players[0]))

    def open_showcase(self, movies):
        self.show_origin = self.state
        self.state = "showcase"
        self.movies = movies
        self.cinema_index = 0
        self.audio.play("page")

    def begin_demo(self):
        if not self.demo:
            self._before_demo = (self.state, self.started, self.has_save,
                                 deepcopy(self._collect_save()), deepcopy(self.look),
                                 self._disk_extensions)
            self.demo = True
            self.reset()
            self.gold = 500
            self.weather = "sunny"
            self.time.minutes = 600
            # Give the irrigation scene some nearby soil, including a ripe crop.
            from .crops import Crop
            for x in range(11, 14):
                for y in range(11, 14):
                    self.world.tilled.add(("farm", x, y))
            crop = Crop("carrot")
            crop.age = crop.data["grow"]
            self.world.crops[("farm", 12, 13)] = crop
            self.players[0].inv.add("tomato", 5)
            self.players[0].inv.add("wood", 12)
            self.players[0].inv.add("seed:naiwa_fruit", 3)
            self.players[0].energy *= .5
            self.started = True
            self.state = "play"
            self._update_camera(self.world.area)
        self.open_showcase(False)

    def end_demo(self):
        state, started, saved, data, look, extensions = self._before_demo
        self.look = look
        self.reset()
        self._apply_save(data)
        self._disk_extensions = extensions
        self.state, self.started, self.has_save = state, started, saved
        self.demo = False
        self._before_demo = None
        self.audio.play("page")
        self.ui.log("演示结束，已返回原进度。")

    def quick_load(self):
        if self.demo:
            self.end_demo()
            return True
        if self.net_mode or getattr(self, "_net_client_session", False):
            return False
        if not self._restore_farm():
            self.ui.log(self.save_error)
            return False
        self.begin_play()
        self.ui.log("已从备份恢复农场。" if self.save_recovered else "农场已读档。")
        return True

    def local_shortcut(self, key):
        if self.net_mode or (self.state == "menu" and self.menu.page != "main"):
            return False
        if key == pg.K_F6 and self.demo and self.state in ("guest", "village", "showcase", "play"):
            self.end_demo()
            return True
        if self.state not in ("play", "menu"):
            return False
        if key == pg.K_F9:
            if self.state == "menu":
                self.menu._return_to("main", "preview")
            self.begin_demo()
        elif key == pg.K_F8:
            if self.state == "menu":
                self.menu._return_to("main", "theatre")
            self.open_showcase(True)
        elif key == pg.K_TAB:
            self.swap_players()
        elif self.state != "play":
            return False
        elif key == pg.K_F7 and all(key not in keys.values() for keys in (P1_KEYS, P2_KEYS)):
            self._regroup_p2()
            self.leash_hint = 0.0
            self.ui.log("二号玩家已集合。")
        elif key == pg.K_F5:
            if self.demo:
                self.ui.log("演示模式不覆盖存档。")
            else:
                self.ui.log("已保存农场。" if self._save() else "保存失败，原进度已保留。")
        elif key == pg.K_F6:
            self.quick_load()
        elif key == pg.K_ESCAPE and self.demo:
            self.end_demo()
        else:
            return False
        return True

    def _on_keydown_02_local(self, key):
        if self.net_mode:
            return False
        if key == pg.K_f:
            if not self.pet_dog():
                self.ui.log("等奶狗跑近一些，再按 F 摸摸它。")
        elif key == pg.K_e:
            from .talk_focus import quick_key_free
            if not quick_key_free(self):
                return False
            p = self.players[0]
            a = self.world.area
            gx, gy = int(p.x // TILE), int(p.y // TILE)
            if self.world.current == AREA_HOME:
                bed = self.world.furniture_at(*p.target_tile())
                if (bed and bed.kind == "bed") or (a.bed and
                        abs(gx-a.bed[0]) <= 1 and abs(gy-a.bed[1]) <= 1):
                    self.request_sleep(0)
                    return True
            if self._interact_early_03_village(0, p, shortcut=True):
                return True
            by_npc = any(abs(npc.x-p.x) < TILE*1.1 and abs(npc.y-p.y) < TILE*1.1
                         for npc in self.npcs)
            if by_npc or (a.shop and abs(gx-a.shop[0]) <= 1 and abs(gy-a.shop[1]) <= 1):
                self.player_action(0)
                return True
            return False  # E cycles tools elsewhere.
        else:
            return False
        return True

    def _showcase_pick(self):
        if self.movies:
            name, _, line, seconds = CLIPS[self.cinema_index]
            self.trigger_meme(name, line, seconds, "emote")
        elif self.demo:
            from .guests import GUESTS
            self.start_guest(list(GUESTS)[self.cinema_index], return_to="showcase")

    def _cinema_turn(self, delta):
        page, slot = divmod(self.cinema_index, PAGE_SIZE)
        page = (page + delta) % PAGE_COUNT
        self.cinema_index = min(len(CLIPS) - 1, page * PAGE_SIZE + slot)
        self.audio.play("page")

    def _state_event_showcase(self, e):
        from .guests import GUESTS
        total = len(CLIPS if self.movies else GUESTS)
        key = e.key if e.type == pg.KEYDOWN else None
        if self.movies and e.type == pg.MOUSEWHEEL and e.y:
            self._cinema_turn(-1 if e.y > 0 else 1)
            return
        if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            if self.demo and END_DEMO.collidepoint(e.pos):
                self.end_demo()
                return
            if BACK.collidepoint(e.pos):
                key = pg.K_ESCAPE
            elif self.demo and TOGGLE.collidepoint(e.pos):
                key = pg.K_n
            elif self.demo and (GUEST_TAB.collidepoint(e.pos) or GIF_TAB.collidepoint(e.pos)):
                self.movies = GIF_TAB.collidepoint(e.pos)
                self.cinema_index = 0
                return
            elif self.movies and PREV_PAGE.collidepoint(e.pos):
                key = pg.K_PAGEUP
            elif self.movies and NEXT_PAGE.collidepoint(e.pos):
                key = pg.K_PAGEDOWN
            else:
                first = self.cinema_index // PAGE_SIZE * PAGE_SIZE if self.movies else 0
                stop = min(first + PAGE_SIZE, total) if self.movies else total
                for i in range(first, stop):
                    if tile(i-first, self.movies).collidepoint(e.pos):
                        self.cinema_index = i
                        self._showcase_pick()
                        return
        if key == pg.K_ESCAPE:
            self.state = self.show_origin
        elif key == pg.K_F9 and not self.demo:
            self.state = self.show_origin
            self.local_shortcut(key)
        elif key == pg.K_TAB and self.demo:
            self.movies = not self.movies
            self.cinema_index = 0
        elif key == pg.K_n and self.demo:
            self.time.minutes = 600 if self.time.minutes >= 1080 else 1260
        elif key in (pg.K_RETURN, pg.K_SPACE):
            self._showcase_pick()
        elif self.movies and key in (pg.K_PAGEUP, pg.K_PAGEDOWN):
            self._cinema_turn(-1 if key == pg.K_PAGEUP else 1)
        elif key in (pg.K_LEFT, pg.K_RIGHT, pg.K_UP, pg.K_DOWN):
            delta = {pg.K_LEFT:-1, pg.K_RIGHT:1, pg.K_UP:-4, pg.K_DOWN:4}[key]
            # Up/down stay in their column when wrapping past a partial row.
            if abs(delta) == 4:
                column = self.cinema_index % 4
                rows = (total - 1 - column) // 4 + 1
                row = (self.cinema_index // 4 + delta // 4) % rows
                self.cinema_index = row * 4 + column
            else:
                self.cinema_index = (self.cinema_index + delta) % total
            self.audio.play("ui_move")

    def _state_draw_showcase(self):
        from .guest_art import sprite
        from .guests import GUESTS
        from .title_valley import landscape
        s = self.screen
        t = pg.time.get_ticks() / 1000
        s.blit(landscape(), (0, 0))
        dim(s, 95)
        panel(s, (144, 66, 992, 602))
        badge = panel(s, (435, 28, 410, 68), "green")
        text(s, "整活演示场" if self.demo else "村口放映室", badge.center, 31, CREAM, "center", True)
        button(s, BACK, "去农场 Esc" if self.demo else "返回 Esc", size=18)
        night = self.time.minutes >= 1080
        if self.demo:
            button(s, GUEST_TAB, "村民串门", not self.movies)
            button(s, GIF_TAB, "动图放映", self.movies)
            button(s, TOGGLE, "夜晚  N" if night else "白天  N", size=18)
        else:
            text(s, f"共 {len(CLIPS)} 段好戏，回车或点击播放", (640, 138), 23, LEAF, "center", True)
        if self.movies:
            page, selected = divmod(self.cinema_index, PAGE_SIZE)
            first = page * PAGE_SIZE
            for i, (key, title, _, seconds) in enumerate(CLIPS[first:first+PAGE_SIZE]):
                r = tile(i, True)
                panel(s, r, "active" if i == selected else "wood")
                pic = poster(key)
                if pic:
                    s.blit(pic, pic.get_rect(center=(r.centerx, r.y+77)))
                else:
                    text(s, "待补图", (r.centerx,r.y+77), 22, RED, "center")
                text(s, f"{title}   {seconds:g} 秒", (r.centerx, r.bottom-23), 17, INK, "center", True)
        else:
            for i, (key, data) in enumerate(GUESTS.items()):
                r = tile(i, False)
                panel(s, r, "active" if i == self.cinema_index else "wood")
                pic = sprite(key, 82, t, night=night)
                s.blit(pic, pic.get_rect(center=(r.x+52, r.centery)))
                text(s, data["name"], (r.x+98, r.y+46), 18, INK, "midleft", True)
                text(s, "农场湖" if data["idle"] == "float" else AREA_NAMES.get(data["area"], "村口"), (r.x+98, r.y+77), 16, LEAF, "midleft")
        if self.movies:
            button(s, PREV_PAGE, "上一页", size=19)
            button(s, NEXT_PAGE, "下一页", size=19)
            text(s, f"第 {page+1} / {PAGE_COUNT} 页      方向键挑片    PgUp / PgDn 翻页",
                 (640, 594), 18, INK, "center", True)
        else:
            text(s, "方向键挑人    回车确认    N 切换昼夜", (640, 594), 18, INK, "center", True)
        if self.demo:
            text(s, "Tab 切页    空格 / Esc 跳过动图", (534,629), 17, LEAF, "center")
            button(s, END_DEMO, "结束演示  F6", size=16)
        else:
            text(s, "空格 / Esc 跳过动图     F9 开启独立演示", (640,629), 17, LEAF, "center")

    def _draw_hud_demo(self):
        if self.demo and self.state == "play":
            r = panel(self.screen, (427, 80, 426, 36), "green")
            text(self.screen, "演示中 · 不写存档    F9 选人    F6 结束", r.center, 17, CREAM, "center")
