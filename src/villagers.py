"""Interactive residents for Naiwa Valley. Their stamps belong to the shared farm."""
from dataclasses import dataclass
import math

import pygame as pg

from .crops import VALLEY
from .settings import AREA_FARM, AREA_TOWN, AREA_FOREST, AREA_BEACH, AREA_MEADOW, AREA_COOP, TILE
from .character_images import sprite, reaction, shadow, draw_swimmer
from .village_art import asset_key, portrait
from .ui.conversation import CHOICES as _CHOICES, CLOSE, NEXT as _NEXT, postcard
from .wood import INK
from .talk_focus import draw_plate, prompts, target_for


@dataclass(frozen=True)
class Resident:
    key: str
    name: str
    title: str
    area: str
    gx: int
    gy: int
    act: str
    seed: str
    # Each skit has a setup followed by two pairs of player replies and punchlines.
    skits: tuple


VILLAGERS = (
    Resident("mushroom", "豆奶", "早餐铺 · 豆浆研磨师", AREA_FARM, 10, 12, "squat", "carrot", (
        ("今天喝甜的还是咸的？", "甜的！", "先夸我两句，夸甜了再给你装。", "咸的！", "稍等，我去听奶粉讲她的营业额。"),
        ("有人说我和奶豆长得像。", "你俩谁大？", "他大。我是他加了水以后的样子。", "你俩什么关系？", "他负责种豆，我负责破壁。"),
    )),
    Resident("fish", "奶茶", "三分糖 · 七分摆烂", AREA_FARM, 13, 9, "sleep", "tomato", (
        ("老板说，今天的珍珠得我自己种。", "种出来了？", "种出一排葡萄，明天改卖果茶。", "那你怎么躺着？", "我在当茶底。"),
        ("今天限定，喝完这一杯，体重不变！", "秘诀呢？", "先称体重，喝完别称。", "真有这好事？", "当然。你点单，我帮你喝。"),
    )),
    Resident("egg", "奶鸡", "早餐研究员", AREA_COOP, 3, 5, "shock", "sunflower", (
        ("鸡和蛋到底谁先到？", "鸡！", "错。外卖员到了，在村口找门牌。", "蛋！", "我先到的。蛋还在睡美容觉。"),
        ("我想练个马甲线。", "一起深蹲", "等一下，我刚蹲出了明天的早餐。", "先吃点蛋白", "你再说一遍，你要吃谁？"),
    )),
    Resident("pea", "牛来", "庄稼拉拉队长", AREA_FARM, 8, 15, "wave", "strawberry", (
        ("以后只要喊一声牛来，我马上就到！", "牛来！", "来了！先说清楚，今天只加油，不拉犁。", "牛走！", "这条口令我没练过。"),
        ("早上有人问我，这块草地怎么这么平整。", "你修的？", "嗯，早餐是东边那半块。", "怎么收费？", "不用。午饭给我留着西边那半块。"),
    )),
    Resident("frog", "奶蹦", "池塘声乐系主任", AREA_TOWN, 14, 8, "dance", "tomato", (
        ("学我发声，先气沉丹田。", "呱！", "好！把隔壁三亩田的蛙都喊来开会了。", "咕咕咕", "鸽子班在对面，今天又没来。"),
        ("昨晚合唱团少了一位男低音。", "他去哪了？", "变声了。现在去小卖部当门铃。", "我来补位", "太好了，你负责唱蚊子飞过的部分。"),
    )),
    Resident("cat", "奶猫", "粮仓夜班保安", AREA_TOWN, 28, 10, "belly", "carrot", (
        ("粮仓少了三袋小鱼干，现场只留下一撮猫毛。", "你有头绪吗？", "本案疑点重重。先给我梳个毛。", "看看你的肚子", "这里是私人粮仓，参观请预约。"),
        ("我刚把一只老鼠吓跑了。", "怎么吓的？", "翻了个身。它以为粮仓塌了。", "发个奖金", "折成纸箱吧，奖状我睡不下。"),
    )),
    Resident("dumpling", "奶猪", "蒸笼房产中介", AREA_TOWN, 18, 17, "spin", "sunflower", (
        ("精装小圆屋，带地暖，拎包入住。", "几户一层？", "八户。揭盖就是全景天窗。", "楼下是谁？", "一锅开水。邻里关系很热乎。"),
        ("我又在梦里听见蒸笼开了。", "起床了？", "一个翻身，把枕头蘸了醋。", "梦见什么了？", "我把房源全吃了。"),
    )),
    Resident("onion", "奶涂", "村口理发师", AREA_TOWN, 7, 16, "dab", "strawberry", (
        ("今天想剪个什么头？", "和你一样", "这颜色得另算，两盒颜料都不够。", "随便修修", "好嘞！葱花还是葱段？"),
        ("我给隔壁的玉米烫了个头。", "效果如何？", "它突然开花了，满屋子都是。", "我也来一个", "先签字。上个客人现在按桶卖。"),
    )),
    Resident("pigeon", "奶马", "次次日达邮差", AREA_TOWN, 25, 22, "wave", "naiwa_fruit", (
        ("有你一封加急信。路上耽搁了一点。", "谁寄的？", "你自己。信上说别等了，饭先吃。", "多久了？", "信封上那颗种子已经结了两茬瓜。"),
        ("明天一起去看海，说好了啊！", "我带吃的", "我负责带一句临时有事。", "你会来吗？", "我当然会！我可以把我自己寄过去。"),
    )),
    Resident("panda", "奶熊", "竹林作息顾问", AREA_FOREST, 16, 10, "sleep", "carrot", (
        ("我从不熬夜。我只是起得早。", "几点起？", "昨天早上六点。", "眼圈怎么回事？", "祖传的。你那个才要早点睡。"),
        ("最近在练习用筷子吃饭。", "学会了吗？", "每次才夹两口，筷子就被我吃了。", "换个勺子", "行，麻烦来一把竹制的。"),
    )),
    Resident("squirrel", "奶象", "橡果储蓄所", AREA_FOREST, 23, 13, "shock", "sunflower", (
        ("我把全部积蓄埋在这棵树下了。", "还在吗？", "本金长成树了，利息今年秋天掉下来。", "存折呢？", "记在树上了。糟了，是哪棵来着？"),
        ("昨天我数了一晚上松子。", "有多少？", "从三百数到零，嘴有点干。", "怎么不睡？", "我在算冬眠预算，越算越饿。"),
    )),
    Resident("acorn", "小奶蛙", "超低空飞行员", AREA_FOREST, 19, 17, "spin", "strawberry", (
        ("我考到飞行执照了！", "飞一个", "刚才已经飞完了，你眨眼了吧。", "能飞多高？", "取决于松鼠把我扔得多用力。"),
        ("刚才有只鸟说我的帽子不合规。", "为什么？", "它说飞行期间不能携带鸟巢。", "摘掉吧", "等里面那两只小的学会飞再说。"),
    )),
    Resident("crab", "奶霸", "海滩交通协管员", AREA_BEACH, 9, 9, "dance", "tomato", (
        ("路考又挂了。教练让我直行。", "你怎么走的？", "我把教练转了九十度。", "再试一次", "后来我改考平行停车，满分。"),
        ("想学我的招牌舞步吗？", "来！", "左左右右，再左左。好了，已经到隔壁村了。", "脚跟不上", "没事，我借你两双。"),
    )),
    Resident("melon", "奶鱼记者", "湖上吃瓜记者", AREA_FARM, 32, 4, "belly", "sunflower", (
        ("我手上有个保熟的大瓜。", "说来听听", "你低头看看，我手上托着的就是我自己。", "甜不甜？", "采访到此结束，放下勺子。"),
        ("这个村子，只有我知道夏天的秘密。", "什么秘密？", "昨天戴草帽来卖瓜的，是我爸。", "你脸红了", "里面更红，我先声明。"),
    )),
    Resident("turnip", "奶兔", "土壤勘测员", AREA_MEADOW, 17, 24, "squat", "carrot", (
        ("猜猜我在地下住了多久？", "三天？", "两天半。半夜有人拔错了。", "不知道", "哎！叫我干吗？"),
        ("刚才有人夸我长得水灵。", "确实", "谢谢。就是后来他去拿了个刨丝器。", "秘诀呢？", "睡前敷泥膜。起床有点费劲。"),
    )),
    Resident("cloud", "奶神", "局部降雨专员", AREA_MEADOW, 26, 16, "heart", "naiwa_fruit", (
        ("你们农场今天需要多少雨？", "一点点", "好。左边那颗草莓，张嘴。", "下大一点", "先把晾着的袜子收了。我上回挨过骂。"),
        ("我一紧张就打雷。", "深呼吸", "谢谢。刚才那口气吹走了两顶草帽。", "别怕，抱抱", "轰！……这是我在打呼噜。"),
    )),
)

_BY_KEY = {v.key: v for v in VILLAGERS}
_FARM_STANDBY = {"mushroom": (11,9), "pea": (18,9)}
_HECKLES = {
    "mushroom": "别晃，豆奶洒了！", "fish": "别卷了，快躺。", "egg": "蛋都摇匀了！",
    "pea": "这舞，牛！", "frog": "你跳，我呱！", "cat": "尾巴没跟上！",
    "dumpling": "这段蒸不错。", "onion": "发型稳住！", "pigeon": "明天再练，真来！",
    "panda": "困意全无。", "squirrel": "这段我要存起来。", "acorn": "起飞了！",
    "crab": "再横一点！", "melon": "大新闻！", "turnip": "我的根动了！", "cloud": "闪电伴舞！",
}


class VillagerMixin:
    def _on_reset_village(self):
        self._speaker = None
        self._talk_focus = {}
        self.village_met = set()
        self._visits = {}
        self._encore = None
        self._encore_end = 0

    def _on_area_enter_village_focus(self):
        self._talk_focus = {}

    def _on_save_village(self):
        return {"village_visits": dict(self._visits)}

    def _on_load_village(self, data):
        visits = data.get("village_visits", {})
        self._visits = {k: n for k, n in visits.items()
                        if k in _BY_KEY and isinstance(n, int) and n > 0}
        self.village_met = set(self._visits)

    def _locals(self):
        if self.net_mode:
            return
        area = self.world.area
        occupied = set()
        for v in VILLAGERS:
            if v.area != area.name:
                continue
            if v.key == "melon":
                if area.is_water(v.gx, v.gy):
                    yield v, v.gx, v.gy
                continue
            if v.key == "egg":
                # One resident identity keeps dialogue progress and gifts shared.
                for pos in ((v.gx, v.gy), (5, 3), (9, 6), (12, 4)):
                    if not area.is_solid(*pos):
                        occupied.add(pos)
                        yield v, *pos
                continue
            # A visitor steps aside when you put a garden or furniture on their spot.
            sites = [(v.gx,v.gy)]
            if v.key in _FARM_STANDBY:
                sites.append(_FARM_STANDBY[v.key])
            for x,y in sites:
                if (x,y) in occupied:
                    continue
                if area.is_solid(x,y) or (v.area,x,y) in self.world.tilled:
                    continue
                if v.area == AREA_FARM and (x,y) in self.world.farm_objects:
                    continue
                occupied.add((x,y))
                yield v, x, y
                break

    def _start_skit(self, v, idx):
        self._speaker = v
        self._listener = idx
        self._choice = 0
        self._reaction = 0
        self._chat_time = 0
        self._gift = ""
        self._script = v.skits[self._visits.get(v.key, 0) % len(v.skits)]
        self.state = "village"
        self.audio.play("page")

    def _interact_early_03_village(self, idx, p, *, shortcut=False):
        key = target_for(self, idx, "village", shortcut=shortcut)
        if not key:
            return False
        self._start_skit(_BY_KEY[key], idx)
        return True

    def _respond(self):
        v = self._speaker
        self._reaction = 1+self._choice
        self._chat_time = 0
        self._visits[v.key] = self._visits.get(v.key,0) + 1
        if v.key not in self.village_met:
            self.village_met.add(v.key)
            bag = self.players[self._listener].inv
            bag.add("seed:"+v.seed)
            self._gift = VALLEY[v.seed] + "种子 × 1"
            if len(self.village_met) % 4 == 0:
                self.gold += 50
                self._gift += "    +50 G"
            self.audio.play("gift")
        else:
            self.audio.play("emote")
        self.trigger_meme(reaction(asset_key(v.key)), v.name + "  ·  " + self._script[2*self._reaction])

    def _state_event_village(self, event):
        if self._speaker is None:
            self.state = "play"
            return
        if event.type == pg.MOUSEMOTION and not self._reaction:
            for i, rect in enumerate(_CHOICES):
                if rect.collidepoint(event.pos):
                    self._choice = i
            return
        if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            if CLOSE.collidepoint(event.pos):
                self._close_skit()
                return
            if self._reaction:
                if _NEXT.collidepoint(event.pos):
                    self._close_skit()
            else:
                for i, rect in enumerate(_CHOICES):
                    if rect.collidepoint(event.pos):
                        self._choice = i
                        self._respond()
            return
        if event.type != pg.KEYDOWN or getattr(event,"repeat",False):
            return
        if event.key == pg.K_ESCAPE:
            self._close_skit()
        elif event.key in (pg.K_LEFT,pg.K_a,pg.K_RIGHT,pg.K_d):
            self._choice = int(event.key in (pg.K_RIGHT,pg.K_d))
        elif event.key in (pg.K_RETURN, pg.K_SPACE, pg.K_e) or any(
                event.key == p.keys["action"] for p in self.players):
            if self._reaction:
                self._close_skit()
            else:
                self._respond()

    def _close_skit(self):
        self.state = "play"
        if not self._reaction:
            return
        self._encore = self._speaker.key
        self._encore_end = self.anim_t + 2.2
        p = self.players[self._listener]
        self.parts.star_burst(p.x, p.y-20, color=(255,213,73), n=9)
        perform = getattr(self, "play_meme", None)
        if perform:
            perform(self._listener, self._speaker.act)
        else:
            p.hop()

    def _state_update_village(self, dt):
        if self._speaker is None:
            self.state = "play"
            return
        self._chat_time += dt

    def _draw_world_village(self):
        s = self.screen
        visible = list(self._locals())
        labels = prompts(self, by_tile=True) if visible else {}
        audience = set()
        for player in self.players:
            if not getattr(player, "meme_name", "") or not visible:
                continue
            dist, key = min((math.hypot(player.x-(gx+.5)*TILE,player.y-(gy+.5)*TILE), v.key)
                            for v,gx,gy in visible)
            if dist < 6*TILE:
                audience.add(key)
        for v,gx,gy in visible:
            x = int((gx+.5)*TILE - self.cam.x)
            y = int((gy+.78)*TILE - self.cam.y)
            if x < -50 or x > s.get_width()+50 or y < 0 or y > s.get_height()+110:
                continue
            tick = self.anim_t + gx*0.43 + gy
            encore = v.key in audience or (v.key == self._encore and self.anim_t < self._encore_end)
            talk = labels.get(("village", v.key, (gx, gy)))
            if v.key == "melon":
                draw_swimmer(s, asset_key(v.key), tick, x, y)
                if self.state == "play":
                    draw_plate(s, v.name, (x, y-60), talk)
                continue
            motion = "hop" if encore else "bob" if v.key in ("acorn", "cloud", "egg") else "still"
            direction = "down"
            if v.key == "egg":
                direction = "left" if gx < 8 else "right"
                if not encore and math.sin(tick * 2.1) > .65:
                    motion = "squat"
            image = sprite(asset_key(v.key), tick, height=68, facing=direction, motion=motion)
            shadow(s, x, y)
            if encore:
                y -= round(abs(math.sin(tick * 9)) * 16)
            elif motion == "bob":
                y -= round(5 + math.sin(tick * 3) * 4)
            s.blit(image, image.get_rect(midbottom=(x,y)))
            top = y - max(68, image.get_height())
            if self.state != "play":
                continue
            if v.key == "egg" and not talk and (gx, gy) != (v.gx, v.gy):
                continue
            nearby = any(math.hypot(p.x-(gx+.5)*TILE,p.y-(gy+.5)*TILE)<TILE*2.6 for p in self.players)
            if talk or nearby or encore or v.area in (AREA_FARM, AREA_COOP):
                name = _HECKLES[v.key] if encore and not talk else v.name
                anchor = x, int((gy+.78)*TILE - self.cam.y) - 80
                draw_plate(s, name, anchor, talk, encore)
            elif v.key not in self.village_met:
                top -= 22
                pg.draw.rect(s,INK,(x-4,top,8,12))
                pg.draw.rect(s,INK,(x-4,top+12,8,7))
                pg.draw.rect(s,"#ffdb4d",(x-2,top+2,4,9))
                pg.draw.rect(s,"#ffdb4d",(x-2,top+14,4,3))

    def _state_draw_village(self):
        if self._speaker is None:
            self.state = "play"
            return
        v = self._speaker
        status = f"村民印章   {len(self.village_met)} / {len(VILLAGERS)}"
        note = f"初见礼物    {self._gift}" if self._gift else "这段我能笑到明天。"
        postcard(self, image=portrait(v.key, 154), name=v.name, title=v.title,
                 status=status, line=self._script[self._reaction * 2], t=self._chat_time,
                 player=self._listener, phase="done" if self._reaction else "ask",
                 choices=(self._script[1], self._script[3]), selected=self._choice,
                 note=note, next_label="一起整活")
