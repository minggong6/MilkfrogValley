"""Local comedy stalls. Coordinates, dialogue branches and meme cues live in npcs.json."""
import json
import math
import random
from pathlib import Path

import pygame as pg

from .character_images import sprite, portrait, reaction, shadow
from .settings import MAX_ENERGY, TILE
from .wood import CREAM, RED, INK, LEAF, button, dim, font, panel, text

GUESTS = json.loads((Path(__file__).resolve().parents[1] / "data/npcs.json").read_text(encoding="utf8"))
BUTTONS = (pg.Rect(410,527,345,58), pg.Rect(768,527,345,58))
OK = pg.Rect(917,527,196,58)


class GuestMixin:
    def _on_reset_guests(self):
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
            for dx, dy in ((0,0),(-1,0),(1,0),(0,1),(0,-1),(-2,0),(2,0)):
                gx, gy = x+dx, y+dy
                if a.is_solid(gx,gy) or (a.name,gx,gy) in self.world.tilled:
                    continue
                if a.name == "farm" and (gx,gy) in self.world.farm_objects:
                    continue
                yield key,gx,gy
                break

    def try_guest(self, idx=0, facing=False):
        p = self.players[idx]
        pos = p.target_tile()
        nearby = None
        for key,gx,gy in self._guest_positions():
            if (gx,gy) == pos:
                self.start_guest(key,idx)
                return True
            if not facing and math.hypot(p.x/TILE-gx-.5,p.y/TILE-gy-.5) < 1.38:
                nearby = key
        if nearby:
            self.start_guest(nearby,idx)
            return True
        return False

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
        self._guest_timer += dt
        if self._guest_phase != "thinking" or self._guest_timer < 2:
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
        done = self._guest_phase == "done"
        if e.type==pg.KEYDOWN and e.key==pg.K_ESCAPE:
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
        elif e.key in (pg.K_RETURN,pg.K_SPACE,pg.K_e):
            if done:
                self.state = self._guest_return
            else:
                self._answer_guest()

    def _draw_world_guests(self):
        for key,gx,gy in self._guest_positions():
            x = round((gx+.5)*TILE-self.cam.x)
            y = round((gy+.8)*TILE-self.cam.y)
            if x < -60 or y < 0 or x>1340 or y>820:
                continue
            g = GUESTS[key]
            t = self.anim_t + gx*.21
            idle = "still" if key=="naidan" and self._guest_night() else g["idle"]
            image = sprite(g["asset"], t, height=68, motion=idle)
            shadow(self.screen, x, y)
            if idle == "hop":
                y -= round(abs(math.sin(t * 4)) * 12)
            elif idle == "tremble":
                x += round(math.sin(t * 24) * 2)
            self.screen.blit(image,image.get_rect(midbottom=(x,y)))
            if self.state == "play":
                near = any(math.hypot(p.x/TILE-gx-.5,p.y/TILE-gy-.5)<1.38 for p in self.players)
                msg = g["name"] + ("  · 搭话" if near else "")
                r = pg.Rect(0,0,font(16).size(msg)[0]+26,34)
                r.midbottom = (x, y - max(73, image.get_height()+4))
                r.clamp_ip(self.screen.get_rect())
                panel(self.screen,r,"active" if near else "paper")
                text(self.screen,msg,r.center,16,INK,"center")

    def _state_draw_guest(self):
        s = self.screen
        dim(s,90)
        g = GUESTS[self._guest_key]
        t = self._guest_timer
        panel(s,(126,324,1028,321))
        panel(s,(154,353,223,257),"wood")
        panel(s,(173,371,185,176))
        im = portrait(g["asset"], 160)
        s.blit(im,im.get_rect(center=(266,458)))
        text(s,g["name"],(266,575),23,INK,"center",True)
        text(s,g["title"],(410,380),22,LEAF,"midleft",True)
        bond = self.guest_bonds.get(self._guest_key,0)
        text(s,f'好感  {bond}     钱包  {self.gold} G',(1113,380),18,RED,"midright")
        pg.draw.line(s,"#cc9951",(410,405),(1113,405),2)
        msg = self._guest_text
        if self._guest_phase=="thinking":
            msg += "…"*(1+int(t*5)%3)
        lines = [""]
        for c in msg:
            if c == "\n":
                lines.append("")
                continue
            if font(22).size(lines[-1]+c)[0] > 698:
                if c in "，。！？、；…":
                    lines[-1], last = lines[-1][:-1], lines[-1][-1]
                    lines.append(last)
                else:
                    lines.append("")
            lines[-1] += c
        for i,line in enumerate(lines):
            text(s,line,(410,465+(i-(len(lines)-1)/2)*31),22,INK,"midleft")
        if self._guest_phase == "ask":
            for i,choice in enumerate(self._guest_page["choices"]):
                button(s,BUTTONS[i],choice["label"],self._guest_choice==i,20)
        elif self._guest_phase == "thinking":
            pg.draw.rect(s,INK,(410,552,700,14))
            pg.draw.rect(s,"#8abf54",(412,554,int(696*min(1,t/2)),10))
        else:
            text(s,self._guest_note,(410,556),18,RED,"midleft",True)
            button(s,OK,"知道啦",True,20)
        skin = self.skin(self._guest_idx)
        s.blit(portrait(("naiwa","naifen")[skin],40),(986,588))
        name = ("奶娃","奶粉")[skin]
        text(s,f"P{self._guest_idx+1}  {name}",(1113,608),17,LEAF,"midright",True)
        text(s,"左右选择     E / 空格 / 回车  确认     Esc  离开",(410,608),16,LEAF,"midleft")
