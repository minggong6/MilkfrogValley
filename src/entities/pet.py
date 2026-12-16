"""Local dog companion. Its short trail follows the farmer around tree corners."""
from collections import deque
import math
import random

import pygame as pg

from ..settings import AREA_HOME, AREA_MIST, TILE
from ..character_images import sprite, shadow, reaction
from ..critters import FARM_IMAGES
from ..wood import INK, RED, font, panel, text

LEASH = 60
REACH = 86
GIFTS = {
    "wood": "捡到木材！树说它自愿的。",
    "gold": "打工挣的 15 G，交给你！",
    "naishi": "奶屎 × 1，趁热卖！",
}
CHATS = ("再往左挠两厘米！", "好，好，就是这块！", "停！尾巴转冒烟了！",
         "最后一下，汪！", "我要申请工伤。")


PET_LINES = {
    "cat": "再摸一下，房租就算你交过了。",
    "chicken": "蛋归你，双休归我！",
    "duck": "今天不加班，我要去划水。",
    "sheep": "说好只摸一下，怎么掏剪刀了？",
    "goat": "好耶，今天的草有人替我拔了！",
    "cow": "你也来体验一下早起挤地铁吗？",
    "pig": "把饭放下，手可以留下。",
}


class MilkDog:
    def __init__(self):
        self.affection = 0
        self.last_day = None
        self.clock = self.idle = 0.
        self.streak = 0
        self.last_pat = -10.
        self.message = ""
        self.message_until = 0.
        self.pos = pg.Vector2()
        self.distance = 0.
        self.trail = deque()
        self.left = False

    def place(self, player, area, partner=None):
        """Make a fresh, traversable lead on a map transition."""
        owner = pg.Vector2(player.x, player.y)
        self.pos = owner.copy()
        # Keep the entrance mat and the other farmer free in the isometric room.
        primary = (20, -56) if area.name == AREA_HOME else (48, 36)
        if partner is not None and area.name != AREA_HOME:
            # On shared doorways P2 appears just to the right of P1.
            if (owner + primary).distance_to((partner.x, partner.y)) < 52:
                primary = (-55, 24)
        for delta in (primary, (-42, 43), (0, 60), (55, 24), (0, -60), (-32, 0)):
            dest = owner + delta
            if not area.is_solid(int(dest.x // TILE), int(dest.y // TILE)):
                self.pos = dest
                break
        self.trail.clear()
        self.trail.append(owner)
        self.distance = owner.distance_to(self.pos)
        self.idle = 0.
        self.left = self.pos.x > owner.x

    def follow(self, p, area, dt):
        self.clock += dt
        self.idle = 0 if p.moving else self.idle + dt
        if self.clock - self.last_pat > 2.5:
            self.streak = 0
        target = pg.Vector2(p.x, p.y)
        if not self.trail:
            self.place(p, area)
        delta = self.trail[-1].distance_to(target)
        if delta > 4 * TILE or area.is_solid(int(self.pos.x // TILE), int(self.pos.y // TILE)):
            self.place(p, area)
            return
        if delta >= 2:
            self.trail.append(target)
            self.distance += delta
        # While running, walk the same distance as the lead farmer. A short
        # easing tail smooths tile changes and catches up after a sprint.
        step = max(0, self.distance - LEASH) * (1 - math.exp(-26 * dt))
        while step > 0 and self.trail:
            segment = self.trail[0] - self.pos
            length = segment.length()
            if abs(segment.x) > 1:
                self.left = segment.x < 0
            if step < length:
                self.pos += segment * (step / length)
                self.distance -= step
                break
            self.pos = self.trail.popleft()
            step -= length
            self.distance -= length
        if self.idle >= .5 and abs(p.x - self.pos.x) > 5:
            self.left = p.x < self.pos.x

    def draw(self, surf, cam):
        self.paint(surf, self.pos.x - cam.x, self.pos.y - cam.y)

    def paint(self, surf, x, y):
        happy = self.clock - self.last_pat < .8
        sit = self.idle >= .5
        facing = "left" if self.left else "right"
        motion = "hop" if happy else "bob" if sit else "walk"
        # Settle to a lower, slightly smaller pose, anchored at the paws.
        h = 68 - round(8 * min(1., max(0., (self.idle - .5) * 5)))
        pic = sprite("naigou", self.clock, height=h, facing=facing, motion=motion)
        feet = round(x), round(y) + 7
        shadow(surf, *feet, width=48)
        surf.blit(pic, pic.get_rect(midbottom=feet))


class PetMixin:
    def _on_reset_dog(self):
        self.dog = MilkDog()

    def _on_area_enter_dog(self):
        self.dog.place(self.players[0], self.world.area, self.players[1])

    def _on_new_day_dog(self):
        self.dog.streak = 0
        self.dog.message_until = 0.

    def _on_save_dog(self):
        return {"naiwa_dog": {"affection": self.dog.affection, "last_day": self.dog.last_day}}

    def _on_load_dog(self, data):
        info = data.get("naiwa_dog") or {}
        self.dog = MilkDog()
        if isinstance(info, dict):
            affection = info.get("affection", 0)
            if isinstance(affection, int):
                self.dog.affection = max(0, affection)
            self.dog.last_day = info.get("last_day")
        self._on_area_enter_dog()

    def _dog_here(self):
        return not self.net_mode and self.world.current != AREA_MIST

    def _on_update_dog(self, dt):
        if self._dog_here():
            self.dog.follow(self.players[0], self.world.area, dt)

    def pet_dog(self):
        dog = self.dog
        p = self.players[0]
        if (self.state != "play" or not self._dog_here() or
                dog.pos.distance_to((p.x, p.y)) > REACH):
            return False
        dog.affection += 1
        dog.last_pat = dog.clock
        dog.streak += 1
        dog.message = CHATS[dog.streak - 1]
        day = [self.time.year, self.time.season_idx, self.time.day]
        first_today = dog.last_day != day
        if first_today:
            dog.last_day = day  # Even an empty first fetch consumes today's roll.
            if random.random() < .5:
                item = random.choice(tuple(GIFTS))
                if item == "gold":
                    self.gold += 15
                else:
                    p.inv.add(item)
                dog.message = GIFTS[item]
        dog.message_until = dog.clock + 2.1
        self._raw_fx(self.parts.heart_burst, *self._fx(*dog.pos, 52), n=7, color=(255, 125, 163))
        self.audio.play("gift")
        if dog.streak == 5:
            dog.streak = 0
            self.trigger_meme("calm_down", "行行行，别撸了，狗毛都要秃了！")
        elif first_today:
            self.trigger_meme(reaction("naigou"), "奶狗  ·  " + dog.message)
        return True

    def _on_event_pet_reaction(self, event, data):
        # Animal products can emit multiple events for a single collection.
        # React only to the separate petting action, once per completed press.
        if event != "animal_petted" or self.net_mode or self.meme.active:
            return
        kind = data.get("animal")
        if kind in PET_LINES:
            key = "naimao" if kind == "cat" else FARM_IMAGES[kind]
            self.trigger_meme(reaction(key), PET_LINES[kind])

    def _world_sprites_dog(self):
        if self._dog_here() and self.world.current != AREA_HOME:
            return [(self.dog.pos.y + 7, None, self.dog)]
        return []

    def _home_actors_dog(self):
        if not self._dog_here() or self.world.current != AREA_HOME or self.state == "build":
            return []
        from ..homeiso import proj
        gx, gy = self.dog.pos / TILE

        def draw(screen, ox, oy):
            self.dog.paint(screen, *proj(ox, oy, gx, gy))
        return [(gx, gy, draw)]

    def _draw_world_zz_dog(self):
        if not self._dog_here() or self.state != "play":
            return
        dog = self.dog
        if dog.clock < dog.message_until:
            msg = dog.message
        elif not dog.affection and dog.idle >= .5 and dog.clock < 6:
            msg = "F  撸奶狗"
        else:
            return
        x, y = self._fx(*dog.pos)
        x, y = round(x-self.cam.x), round(y-self.cam.y)
        width = font(15, True).size(msg)[0]
        badge = font(15, True).size(str(dog.affection))[0] + 23 if dog.affection else 0
        r = pg.Rect(0, 0, 26+width+badge, 34)
        r.center = (x, y-85)
        # Never obscure a farmer's face when the dog sits between both players.
        for p in self.players:
            px, py = self._fx(p.x, p.y)
            if r.colliderect((px-self.cam.x-24, py-self.cam.y-65, 48, 74)):
                r.centery = y+33 if self.world.current != AREA_HOME else y-114
                break
        r.clamp_ip(self.screen.get_rect())
        panel(self.screen, r, "paper")
        text(self.screen, msg, (r.left+13, r.centery), 15, INK, "midleft", True)
        if badge:
            x, y = r.left+width+25, r.centery
            for i, pixels in enumerate(("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")):
                for j, bit in enumerate(pixels):
                    if bit == "1":
                        pg.draw.rect(self.screen, "#dc5360", (x+2*j-7, y+2*i-6, 2, 2))
            text(self.screen, dog.affection, (x+11, y), 15, RED, "midleft", True)
