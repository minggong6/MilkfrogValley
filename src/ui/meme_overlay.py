"""Transparent GIF / animated WebP cut-ins. No network calls during play."""
from bisect import bisect_right
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import math

import pygame as pg
from ..wood import text, font, panel, CREAM

ROOT = Path(__file__).resolve().parents[2] / "assets"
MEMES = ROOT / "memes"
# Background thread only constructs memory surfaces. Display, audio and input
# always remain on the SDL main thread.
_WORKER = ThreadPoolExecutor(max_workers=1, thread_name_prefix="meme")
_LIMIT = 96 * 1024 ** 2


@dataclass
class Animation:
    frames: list
    ends: list

    def frame(self, seconds):
        pos = seconds * 1000 % self.ends[-1]
        return self.frames[bisect_right(self.ends, pos)]

    @property
    def size(self):
        first = self.frames[0]
        return first.get_pitch() * first.get_height() * len(self.frames)


def decode(path):
    from PIL import Image, ImageSequence
    frames, ends = [], []
    elapsed = 0
    with Image.open(path) as source:
        count = source.n_frames
        if count < 2 or count > 1500 or source.width * source.height > 8_000_000:
            raise ValueError("Expected an animated image")
        # Retain aspect ratio and bound per-clip RAM even on large submissions.
        scale = min(1, math.sqrt((_LIMIT / 4) / (count * source.width * source.height)))
        size = tuple(max(1, int(x * scale)) for x in source.size)
        for frame in ImageSequence.Iterator(source):
            # Loading before sampling info matters for WebP. The decoder only
            # attaches the current frame's duration when reading its pixels.
            rgba = frame.convert("RGBA")
            ms = int(frame.info.get("duration", 0) or 0)
            elapsed += ms if ms > 0 else 80
            if rgba.size != size:
                rgba = rgba.resize(size, Image.Resampling.BILINEAR)
            frames.append(pg.image.frombytes(rgba.tobytes(), size, "RGBA"))
            ends.append(elapsed)
    if len(frames) != count:
        raise ValueError("Incomplete animation")
    return Animation(frames, ends)


class Clips:
    """LRU keyed by path and file version. A dropped-in replacement wins."""
    def __init__(self, directory=MEMES):
        self.directory = Path(directory)
        self.cache = OrderedDict()

    def load(self, name):
        stem = Path(name).stem
        for suffix in (".gif", ".webp"):
            p = self.directory / (stem + suffix)
            try:
                st = p.stat()
                key = (p, st.st_mtime_ns, st.st_size)
                if key not in self.cache:
                    clip = decode(p)
                    while self.cache and sum(c.size for c in self.cache.values()) + clip.size > _LIMIT:
                        self.cache.popitem(last=False)
                    self.cache[key] = clip
                self.cache.move_to_end(key)
                return self.cache[key]
            except FileNotFoundError:
                continue
            except Exception as exc:
                # Pillow plugins can fail with different exception types. Try
                # the next format, including when the GIF is only a cover.
                print(f"[memes] {p.name}: {exc}")
        return None


class MemeOverlay:
    def __init__(self, directory=MEMES):
        self.clips = Clips(directory)
        self.active = False
        self.future = None
        self.clip = None
        self._last = None
        self._scaled = None

    def show(self, screen, gif, caption, duration=3., sound=None, shake=True, audio=None):
        self.name = Path(gif).stem
        self.caption = " ".join(str(caption).splitlines())
        self.duration = max(.01, float(duration))
        self.elapsed = 0.
        self.active = True
        self.shake = shake
        self._last = self._scaled = self.clip = None
        self.future = _WORKER.submit(self.clips.load, self.name)
        self.screen = screen
        self.background = screen.copy()
        self.backdrop = self.background.copy()
        shade = pg.Surface(screen.get_size(), pg.SRCALPHA)
        shade.fill((9, 5, 10, 182))
        self.backdrop.blit(shade, (0, 0))
        if sound and pg.mixer.get_init():
            try:
                path = ROOT / "audio" / Path(sound).name
                if path.is_file():
                    effect = pg.mixer.Sound(str(path))
                    effect.set_volume(getattr(audio, "master", 1.) * getattr(audio, "sfx_vol", 1.))
                    effect.play()
                elif audio:
                    audio.play(sound)
            except (ValueError, KeyError, OSError, pg.error):
                pass

    def update(self, dt):
        if not self.active:
            return
        if self.future is not None:
            if not self.future.done():
                return
            self.clip = self.future.result()
            self.future = None
        self.elapsed += dt
        if self.elapsed >= self.duration:
            self.close()

    def close(self):
        if self.future is not None:
            self.future.cancel()
        if self.active:
            self.screen.blit(self.background,(0,0))
            self.background = None
        self.active = False
        self.future = self.backdrop = self.clip = self._last = self._scaled = None

    def handle_event(self, e):
        if e.type == pg.KEYDOWN and e.key in (pg.K_SPACE, pg.K_ESCAPE):
            self.close()
        elif e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            self.close()

    def draw(self, screen):
        if not self.active:
            return
        w, h = screen.get_size()
        x, y = w // 2, int(h * .425)
        screen.fill("#241c22")
        t = self.elapsed
        power = 11 * max(0, 1 - t / .3) if self.shake and not self.future else 0
        dx, dy = round(power * math.sin(t * 96)), round(power * math.cos(t * 119))
        screen.blit(self.backdrop, (dx, dy))
        x, y = x + dx, y + dy
        if self.future:
            text(screen, "好戏马上开场…", (x, y), 28, CREAM, "center", True)
        elif self.clip:
            frame = self.clip.frame(t)
            if self._last is not frame:
                f = min(.65*h / frame.get_height(), .92*w / frame.get_width())
                target = tuple(max(1, round(d*f)) for d in frame.get_size())
                self._scaled = pg.transform.smoothscale(frame, target)
                self._last = frame
            screen.blit(self._scaled, self._scaled.get_rect(center=(x, y)))
        else:
            # Missing or invalid media never traps the player in the cut-in.
            a = 1 + .08 * math.sin(7*t)
            r = pg.Rect(0, 0, round(422*a), round(307*a))
            r.center = (x+round(6*math.sin(t*23)), y)
            panel(screen, r, "active")
            from ..character_images import portrait
            cheek = portrait("naiwa", round(170*a))
            screen.blit(cheek, cheek.get_rect(center=(r.centerx, y-24)))
            text(screen, self.name+"  ·  动图缺失", (x, y+90), 23, anchor="center", bold=True)
        # Bold subtitles remain readable on light frames and dark scenery.
        face = font(min(43, max(20, (w-60)//max(1,len(self.caption)))), True)
        ink = face.render(self.caption, True, "#1c1112")
        title = face.render(self.caption, True, "#fff3c3")
        pos = title.get_rect(center=(w//2, round(.837*h)))
        for i in range(12):
            screen.blit(ink, pos.move(round(4*math.cos(i*.524)),round(4*math.sin(i*.524))))
        screen.blit(title, pos)
        panel(screen, (w-282,h-60,254,42), "dark")
        text(screen, "空格 / Esc / 点击跳过", (w-155,h-39), 18, CREAM, "center")
        pg.draw.rect(screen, "#ffc958", (0,h-5,round(w*min(1,t/self.duration)),5))
