"""Local comedy stalls. Coordinates, dialogue branches and meme cues live in npcs.json."""
import json
import math
import random
from pathlib import Path

import pygame as pg

from .character_images import sprite, portrait, reaction, shadow, draw_swimmer
from .settings import MAX_ENERGY, TILE
from .ui.conversation import CHOICES as BUTTONS, CLOSE, NEXT as OK, postcard
from .talk_focus import draw_plate, prompts, target_for

GUESTS = json.loads((Path(__file__).resolve().parents[1] / "data/npcs.json").read_text(encoding="utf8"))
THINK_SECONDS = 2.0


class GuestMixin:
    def _on_reset_guests(self):
        self._guest_key = None
        self.guest_bonds = {}
        self.guest_days = {}
        self._candy_stage = 0
        self._candy_active = False

    def _on_save_guests(self):
        return {"guests":{"bonds":dict(self.guest_bonds), "days":dict(self.guest_days),
                          "stage":self._candy_stage, "active":self._candy_active}}

    def _on_load_guests(self, d):
        record = d.get("guests", {})
        self.guest_bonds = dict(record.get("bonds", {}))
        self.guest_days = dict(record.get("days", {}))
        self._candy_stage = min(4, max(0, int(record.get("stage", 0))))
        self._candy_active = bool(record.get("active", False))

    def guest_level(self):
        rank = sum(self.valley["harvest"] >= n for n in (1,5,12,25))
        return 1 + max(rank, self._candy_stage)

    def guest_title(self):
        from .farmbook import RANKS
        return RANKS[self.guest_level()-1]

    def _guest_date(self):
        return [self.time.year, self.time.season_idx, self.time.day]

    def guest_buff(self, idx, kind):
        return self.guest_days.get(f"{idx}.{kind}") == self._guest_date()

    def _mark_guest_day(self, kind):
        self.guest_days[f"{self._guest_idx}.{kind}"] = self._guest_date()

    def _guest_positions(self):
        if self.net_mode:
            return
        a = self.world.area
        for key, guest in GUESTS.items():
            if a.name != guest["area"]:
                continue
            x, y = guest["pos"]
            if guest["idle"] == "float":
                if a.is_water(x, y):
                    yield key, x, y
                continue
            for cx, cy in guest.get("companions", ()):
                if not a.is_solid(cx, cy):
                    yield key, cx, cy
            for dx, dy in ((0,0),(-1,0),(1,0),(0,1),(0,-1),(-2,0),(2,0)):
                gx, gy = x+dx, y+dy
                if a.is_solid(gx,gy) or (a.name,gx,gy) in self.world.tilled:
                    continue
                if a.name == "farm" and (gx,gy) in self.world.farm_objects:
                    continue
                yield key,gx,gy
                break

    def try_guest(self, idx=0, facing=False):
        key = target_for(self, idx, "guest", shortcut=not facing)
        if not key:
            return False
        self.start_guest(key, idx)
        return True

    def _on_keydown_01_guests(self,key):
        return key == pg.K_e and self.try_guest()

    def _interact_early_02_guests(self,idx,p):
        return self.try_guest(idx, facing=True)

    def _guest_night(self):
        return self.time.minutes >= 18*60 or self.time.minutes < 6*60

    def start_guest(self, key, idx=0, return_to="play"):
        guest = GUESTS[key]
        self._guest_key = key
        self._guest_idx = idx
        self._guest_return = return_to
        self._guest_page = guest["night"] if "night" in guest and self._guest_night() else guest
        self._guest_choice = 0
        self._guest_note = ""
        self._guest_text = self._guest_page["line"]
        self._guest_timer = 0
        self._guest_phase = "ask"
        self.state = "guest"
        self.audio.play("page")
        if guest.get("shake"):
            self.add_shake(7)
        p = self.players[idx]
        if "low" in guest and p.energy < MAX_ENERGY*.6:
            p.inv.add("loofah_soup")
            p.inv.remove("loofah_soup")
            p.energy = MAX_ENERGY
            self._guest_note = "丝瓜汤已下肚，体力全满"
            self._guest_result(guest["low"])

    def _guest_result(self, branch, reply=None, scripted=True):
        self._guest_phase = "done"
        self._guest_text = reply or branch["reply"]
        key = self._guest_key
        if not self.guest_buff(self._guest_idx, key):
            self.guest_bonds[key] = self.guest_bonds.get(key,0)+1
            self._mark_guest_day(key)
        if scripted and branch.get("gif"):
            self.trigger_meme(branch["gif"], branch["caption"], duration=branch.get("duration"))
        else:
            guest = GUESTS[key]
            self.trigger_meme(reaction(guest["asset"]), guest["name"] + "  ·  " + self._guest_text)

    def _guest_task(self, choice):
        tasks = GUESTS["candy"]["tasks"]
        if self._candy_stage == len(tasks):
            return "毕业啦！别再替萝卜写请假条了。"
        task = tasks[self._candy_stage]
        count = self.valley[task["metric"]]
        self._guest_note = f'{task["name"]} · {task["label"]} {count}/{task["goal"]}   奖励 {task["gold"]} G'
        if choice["action"] == "progress":
            return choice["reply"]
        if not self._candy_active:
            self._candy_active = True
            return "给你登记好了。达标了就来交，之前干过的活也算哦！"
        if count < task["goal"]:
            return "离目标还差一点。替你加过油了，这就不耽误你干活啦。"
        self._candy_stage += 1
        self._candy_active = False
        self.gold += task["gold"]
        self._guest_note = f'+{task["gold"]} G    Lv.{self.guest_level()}  {self.guest_title()}'
        return choice["reply"]

    def _answer_guest(self):
        choices = self._guest_page["choices"]
        choice = choices[self._guest_choice]
        idx = self._guest_idx
        player = self.players[idx]
        bag = player.inv
        price = choice.get("cost", 0)
        if self.gold < price:
            if "poor" in choice:
                return self._guest_result(choices[choice["poor"]])
            return self._guest_result(choice, "钱包里有回声，先攒点金币再来吧。", False)
        self.gold -= price
        action = choice.get("action")
        if action == "buy":
            bag.add(choice["item"])
            self._guest_note = f'-{price} G    胡萝卜种子 +1'
        elif action == "meal":
            player.energy = MAX_ENERGY
            self._guest_note = f'-{price} G    体力全满'
        elif action == "free_seed":
            if self.guest_buff(idx, "seed"):
                return self._guest_result(choice, choice["again"])
            self._mark_guest_day("seed")
            bag.add("seed:carrot")
            self._guest_note = "胡萝卜种子 +1"
        elif action == "draw":
            if random.random() < choice["chance"]:
                bag.add("seed:naiwa_fruit", choice["amount"])
                self._guest_note = f'-{price} G    奶娃果种子 +{choice["amount"]}'
                return self._guest_result(choice, scripted=False)
            bag.add(choice["item"])
            self._guest_note = f'-{price} G    ' + ("石头" if choice["item"]=="stone" else "神秘杂草") + " +1"
            return self._guest_result(choice, choice["miss"])
        elif action in ("quest","progress"):
            return self._guest_result(choice, self._guest_task(choice))
        elif action == "calm":
            self._mark_guest_day("calm")
            self._guest_note = "情绪稳定 · 今日体力消耗减半"
        elif action == "lumber":
            if self.guest_buff(idx, "chop"):
                return self._guest_result(choice, "今天的班已经上完了，明天再来吧！")
            if not bag.remove("wood",5):
                return self._guest_result(choice,"木材还不够！我数得清的，刚好一只手。")
            self._mark_guest_day("chop")
            self.gold += 80
            self._guest_note = "木材 -5    +80 G    今日加速砍树"
        elif action == "fake_thinking":
            if not bag.count("tomato"):
                return self._guest_result(choice, "番茄不足。番茄种子也不行，我不能等它长大！",False)
            # Spend the tomato only at completion. Esc cancels without charging.
            self._guest_phase = "thinking"
            self._guest_timer = 0
            self._guest_text = choice["thinking"]
            return
        self._guest_result(choice)

    def _state_update_guest(self, dt):
        if self._guest_key is None:
            self.state = "play"
            return
        self._guest_timer += dt
        if self._guest_phase != "thinking" or self._guest_timer < THINK_SECONDS:
            return
        choice = self._guest_page["choices"][self._guest_choice]
        p = self.players[self._guest_idx]
        if not p.inv.remove("tomato"):
            return self._guest_result(choice, "番茄怎么不见了？", False)
        x, y = int(p.x//TILE), int(p.y//TILE)
        watered = 0
        for i in range(x-1,x+2):
            for j in range(y-1,y+2):
                k = (self.world.current, i, j)
                if k in self.world.tilled:
                    self.world.watered.add(k)
                    watered += 1
                    if k in self.world.crops:
                        self.world.crops[k].watered = True
        self._guest_note = f"番茄 -1    身边 3 × 3 范围浇水 {watered} 格"
        self._guest_result(choice)

    def _state_event_guest(self, e):
        if self._guest_key is None:
            self.state = "play"
            return
        done = self._guest_phase == "done"
        if ((e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE) or
                (e.type == pg.MOUSEBUTTONDOWN and e.button == 1 and CLOSE.collidepoint(e.pos))):
            self.state = self._guest_return
            return
        if self._guest_phase=="thinking":
            return
        if e.type in (pg.MOUSEMOTION,pg.MOUSEBUTTONDOWN):
            clicked = e.type==pg.MOUSEBUTTONDOWN and e.button==1
            if done:
                if clicked and OK.collidepoint(e.pos):
                    self.state = self._guest_return
                return
            for i, r in enumerate(BUTTONS):
                if r.collidepoint(e.pos):
                    self._guest_choice = i
                    if clicked:
                        self._answer_guest()
                    return
        if e.type!=pg.KEYDOWN or getattr(e,"repeat",False):
            return
        if e.key in (pg.K_LEFT,pg.K_RIGHT,pg.K_a,pg.K_d):
            self._guest_choice = int(e.key in (pg.K_RIGHT,pg.K_d))
        elif e.key in (pg.K_RETURN, pg.K_SPACE, pg.K_e, self.players[self._guest_idx].keys["action"]):
            if done:
                self.state = self._guest_return
            else:
                self._answer_guest()

    def _draw_world_guests(self):
        labels = prompts(self, by_tile=True)
        for key,gx,gy in self._guest_positions():
            x = round((gx+.5)*TILE-self.cam.x)
            y = round((gy+.8)*TILE-self.cam.y)
            if x < -60 or y < 0 or x>1340 or y>820:
                continue
            g = GUESTS[key]
            t = self.anim_t + gx*.21
            idle = "still" if key=="naidan" and self._guest_night() else g["idle"]
            talk = labels.get(("guest", key, (gx, gy)))
            if idle == "float":
                from .farm_hud import controls_rect
                draw_swimmer(self.screen, g["asset"], t, x, y)
                if self.state == "play":
                    draw_plate(self.screen, g["name"], (x, y-60), talk, avoid=controls_rect(self))
                continue
            direction = "right" if key == "naidan" and gx == g["pos"][0] else "down"
            image = sprite(g["asset"], t, height=54 if key == "naidan" else 68, facing=direction, motion=idle)
            shadow(self.screen, x, y)
            if idle == "hop":
                y -= round(abs(math.sin(t * 4)) * 12)
            elif idle == "tremble":
                x += round(math.sin(t * 24) * 2)
            self.screen.blit(image,image.get_rect(midbottom=(x,y)))
            if self.state == "play" and (key != "naidan" or talk or [gx,gy] == g["pos"]):
                anchor = round((gx+.5)*TILE-self.cam.x), round((gy+.8)*TILE-self.cam.y)-80
                draw_plate(self.screen, g["name"], anchor, talk)

    def _state_draw_guest(self):
        if self._guest_key is None:
            self.state = "play"
            return
        guest = GUESTS[self._guest_key]
        t = self._guest_timer
        line = self._guest_text
        if self._guest_phase == "thinking":
            line += "…" * (1 + int(t * 5) % 3)
        choices = [option["label"] for option in self._guest_page["choices"]]
        task = None
        if self._guest_key == "candy" and self._guest_phase == "ask":
            tasks = guest["tasks"]
            if self._candy_stage < len(tasks):
                task = tasks[self._candy_stage]
                ready = self.valley[task["metric"]] >= task["goal"]
                choices[0] = ("交成果" if ready else "查看委托") if self._candy_active else "接下委托"
            else:
                choices[0] = "已经毕业啦"
        bond = self.guest_bonds.get(self._guest_key, 0)
        postcard(self, image=portrait(guest["asset"], 154), name=guest["name"],
                 title=guest["title"], status=f"好感  {bond}     钱包  {self.gold} G",
                 line=line, t=t, player=self._guest_idx, phase=self._guest_phase,
                 choices=choices, selected=self._guest_choice, note=self._guest_note,
                 task=task, wait=THINK_SECONDS)
