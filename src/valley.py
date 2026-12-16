"""Naiwa Valley local farm ledger, trading and shared milestones."""
import pygame as pg
from .crops import CROPS, VALLEY, Crop
from .wood import INK
from .settings import AREA_FARM, TILE
from .farmbook import NAMES, draw_book, book_event

TOOLS = dict(stone="石头",hoe="锄头", watering_can="水壶", axe="斧头", fishing_rod="鱼竿",
             pickaxe="镐子", sword="剑", wood="木材")
from .core.content import QUESTS
STARTER, LUMBER = QUESTS["starter"], QUESTS["lumber"]
GOALS = STARTER["goals"]

def item_name(key, fallback):
    crop = key.split(":")[-1]
    if crop in VALLEY:
        return VALLEY[crop] + ("种子" if key.startswith("seed:") else "")
    return TOOLS.get(key, fallback)


class ValleyMixin:
    def _on_reset_valley(self):
        self.valley = dict(valley_tilled=0,crop_planted=0,harvest=0,claimed=False,wood=False)
        # Two sample beds beside the spawn, with a row ready to pick.
        for col, name in enumerate(VALLEY):
            for row in range(3):
                key = (AREA_FARM, 17+col, 12+row)
                if self.world.area.is_solid(*key[1:]):
                    continue
                crop = Crop(name)
                crop.age = max(0, crop.data["grow"] - row*2)
                self.world.tilled.add(key)
                self.world.crops[key] = crop
        self.book_page = self.book_row = self.book_player = 0
        self.book_note = ""

    def _on_event_valley(self,event,data):
        if event in GOALS:
            self.valley[event] += 1

    def _on_save_valley(self):
        return {"valley":dict(self.valley)}

    def _on_load_valley(self,data):
        self.valley.update(data.get("valley",{}))

    def _on_keydown_00_valley(self,key):
        if self.net_mode:
            return False
        if key == pg.K_h:
            self.state = "valley"
            self.book_page = self.book_row = 0
            self.book_note = ""
            return True
        if pg.K_1 <= key <= pg.K_9:
            inv = self.players[0].inv
            n = key - pg.K_1
            bar = inv.hotbar()
            if n > 5:
                if n < len(bar):
                    inv.selected = n
                return True
            def matches(entry):
                kind, name = entry
                if n < 3:
                    return name == ("hoe", "watering_can", "axe")[n]
                if n == 3:
                    return name.startswith("seed:")
                if n == 4:
                    return name in CROPS
                return kind == "item" and not name.startswith("seed:") and name not in CROPS
            found = [entry for entry in bar + inv.backpack() if matches(entry)]
            if not found:
                self.ui.log("背包里暂时没有这类物品。")
                return True
            current = inv.selected_entry()
            index = (found.index(current)+1) % len(found) if current in found else 0
            entry = found[index]
            if entry not in bar:
                inv.set_slot(len(bar)-1,entry)
            inv.selected = inv.hotbar().index(entry)
            return True
        return False

    def _draw_world_valley(self):
        if self.world.current != AREA_FARM:
            return
        for i,p in enumerate(self.players):
            gx,gy=p.target_tile()
            x,y=int(gx*TILE-self.cam.x),int(gy*TILE-self.cam.y)
            color=("#fffbad","#94fff1")[i]
            for dx,dy in ((1,1),(-1,1),(1,-1),(-1,-1)):
                a,b=x+24-dx*20,y+24-dy*20
                points=[(a+dx*10,b),(a,b),(a,b+dy*10)]
                pg.draw.lines(self.screen,INK,False,points,4)
                pg.draw.lines(self.screen,color,False,points,2)

    def _trade_valley(self,buy):
        p=self.players[self.book_player]
        crop=list(VALLEY)[self.book_row]
        cost=CROPS[crop]["seed"]
        if buy:
            if self.gold<cost:
                return "金币不足"
            self.gold-=cost
            p.inv.add("seed:"+crop)
            self.audio.play("coin")
            return f"{NAMES[self.skin(self.book_player)]}获得{VALLEY[crop]}种子 × 1"
        earned=self._sell_items(p,crop,1)
        return f"已售出，收到 {earned} G" if earned else "这位玩家的背包里没有这种作物"

    def _claim_valley(self):
        v=self.valley
        if self.book_row==0:
            if v["claimed"]:
                return "已领取"
            if any(v[k]<n for k,n in GOALS.items()):
                return "先完成三项目标，两人进度共享"
            v["claimed"]=True
            self.gold+=STARTER["gold"]
            self.players[self.book_player].inv.add(STARTER["reward"],STARTER["qty"])
            self.audio.play("coin")
            return f"金币 +{STARTER['gold']}，{NAMES[self.skin(self.book_player)]}获得奶娃果种子 × {STARTER['qty']}"
        if v["wood"]:
            return "已交付"
        if self._count_all(LUMBER["item"])<LUMBER["qty"]:
            return "还需要收集木材"
        self._remove_all(LUMBER["item"],LUMBER["qty"])
        v["wood"]=True
        self.gold+=LUMBER["gold"]
        self.audio.play("coin")
        return f'已交付木材，金币 +{LUMBER["gold"]}'

    def _state_event_valley(self,e):
        book_event(self,e)

    def _state_draw_valley(self):
        draw_book(self)
