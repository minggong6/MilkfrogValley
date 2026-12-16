"""Villager data for the Story domain (Chat 4): personalities, gift tastes,
birthdays, daily schedules, contextual dialogue and heart-event scripts.

Pure data + tiny pure helpers -- NO pygame / assets imports, so npc.py,
story_system.py and the tests can all import it freely.

Item ids in the taste lists may not exist yet (gems / forage land from other
domains concurrently) -- every consumer filters them against the live
registries at call time (see ``item_exists``), and ``@tokens`` expand to whole
registry categories:  @fish @crop @food @gem @ore @forage @flower @fruit @junk.
"""
from .settings import (AREA_TOWN, AREA_BEACH, AREA_FOREST, AREA_TEMPLE,
                       AREA_MEADOW)

SEASON_NAMES = ["春", "夏", "秋", "冬"]

# ---------------------------------------------------------------------------
#  Villagers (old + new).  looks = (hair_style, hair_color_idx, skin_idx)
#  birthday = (season_idx, day)   -- never the festival day (14)
# ---------------------------------------------------------------------------
VILLAGERS = {
    "Mira": {
        "title": "花店老板兼八卦王",
        "birthday": (0, 5),
        "loves": ["blueberry", "melon", "fruit_salad", "crocus", "@flower",
                  "wildflower_honey"],
        "likes": ["@crop", "@forage", "milk_tea", "@artisan"],
        "dislikes": ["slime_goo", "bone", "bat_wing", "@junk"],
    },
    "Tomas": {
        "title": "退休水手",
        "birthday": (1, 9),
        "loves": ["potato", "fish_dinner", "roast_meat", "steak_plate", "mead"],
        "likes": ["@fish", "@food", "meat", "@wine"],
        "dislikes": ["crocus", "slime_goo", "@flower"],
    },
    "Elya": {
        "title": "种子商人",
        "birthday": (2, 3),
        "loves": ["cauliflower", "veg_stew", "pumpkin", "corn_soup", "pickles_cauliflower"],
        "likes": ["@crop", "@forage", "@artisan"],
        "dislikes": ["bat_wing", "void_essence", "tainted_crystal"],
    },
    "Luang Por": {
        "title": "寺院住持",
        "birthday": (3, 20),
        "loves": ["lotus", "milk_tea", "fruit_salad", "egg_custard", "@flower"],
        "likes": ["@crop", "@forage", "@fruit", "honey", "wildflower_honey", "@artisan"],
        "dislikes": ["bone", "bat_wing", "void_essence", "tainted_crystal", "@wine"],
    },
    "Fah": {
        "title": "咖啡馆老板",
        "color": (246, 170, 120),
        "looks": ("ponytail", 5, 0),        # copper-red ponytail, fair skin
        "birthday": (0, 22),
        "loves": ["fruit_salad", "pumpkin_pie", "egg_custard", "melon", "blueberry",
                  "frost_melon", "milk_tea", "honey", "jam_strawberry", "cheese_wheel"],
        "likes": ["@fruit", "cheese", "goat_cheese", "@food", "cranberry", "@artisan"],
        "dislikes": ["slime_goo", "bone", "bat_wing", "stone", "@junk"],
    },
    "Somchai": {
        "title": "老渔夫",
        "color": (92, 130, 150),
        "looks": ("cap", 4, 4),             # white hair under a cap, tanned
        "birthday": (1, 25),
        "loves": ["tuna", "catfish", "sturgeon", "halibut", "swordfish", "fish_dinner",
                  "eel"],
        "likes": ["@fish", "milk_tea", "roast_meat", "@wine"],
        "dislikes": ["crocus", "@flower", "wire", "old_battery", "scrap_iron"],
    },
    "Kai": {
        "title": "铁匠学徒",
        "color": (196, 110, 64),
        "looks": ("spiky", 0, 2),           # black spiky hair
        "birthday": (2, 17),
        "loves": ["gold_ore", "iridium_ore", "@gem", "essence", "tainted_crystal",
                  "cursed_gear"],
        "likes": ["@ore", "copper", "iron", "roast_meat", "gear_scrap"],
        "dislikes": ["cauliflower", "eggplant", "@flower", "crocus"],
    },
    "Luna": {
        "title": "梦幻画家",
        "color": (150, 128, 210),
        "looks": ("long", 6, 1),            # long violet hair
        "birthday": (3, 8),
        "loves": ["crocus", "@flower", "blueberry", "@forage", "cranberry"],
        "likes": ["@crop", "@fruit", "wood", "milk_tea", "wildflower_honey"],
        "dislikes": ["meat", "bone", "slime_goo", "void_essence", "iron"],
    },
}

NEW_VILLAGERS = ("Fah", "Somchai", "Kai", "Luna")
DISPLAY = {"Somchai": "Grandpa Somchai"}        # long names for plates / journal


def display(name):
    return DISPLAY.get(name, name)


# ---------------------------------------------------------------------------
#  Daily schedules: (from_hour, to_hour, area, (gx, gy)).  Outside every window
#  the villager is at home (not in the world).  "rain" replaces the day on wet
#  days (rain / storm / snow); "festival" is used on every festival day.
#  Tiles are *nominal* -- story_system snaps them to the nearest walkable tile.
# ---------------------------------------------------------------------------
SCHEDULES = {
    "Fah": {
        "day": [(6, 10, AREA_TOWN, (14, 11)), (10, 14, AREA_TOWN, (18, 15)),
                (14, 18, AREA_BEACH, (13, 12)), (18, 22, AREA_TOWN, (15, 11))],
        "rain": [(6, 22, AREA_TOWN, (14, 11))],
    },
    "Somchai": {
        "day": [(5, 11, AREA_BEACH, (21, 25)), (11, 13, AREA_TOWN, (29, 21)),
                (13, 18, AREA_BEACH, (20, 24)), (18, 21, AREA_TEMPLE, (14, 13))],
        "rain": [(5, 18, AREA_BEACH, (21, 25)), (18, 21, AREA_TEMPLE, (14, 13))],
    },
    "Kai": {
        "day": [(7, 12, AREA_TOWN, (6, 25)), (12, 15, AREA_TOWN, (27, 11)),
                (15, 17, AREA_FOREST, (21, 4)), (17, 19, AREA_TOWN, (7, 24)),
                (19, 22, AREA_TOWN, (21, 17))],
        "rain": [(7, 22, AREA_TOWN, (6, 25))],
    },
    "Luna": {
        "day": [(7, 11, AREA_MEADOW, (13, 18)), (11, 14, AREA_TOWN, (16, 17)),
                (14, 17, AREA_TEMPLE, (6, 12)), (17, 20, AREA_BEACH, (24, 11)),
                (20, 22, AREA_TOWN, (17, 18))],
        "rain": [(8, 20, AREA_TEMPLE, (6, 12))],
    },
}
# meadow fallback (World may not have built the meadow yet)
MEADOW_FALLBACK = (AREA_FOREST, (15, 11))
FESTIVAL_SPOTS = {"Fah": (17, 13), "Somchai": (23, 13), "Kai": (18, 16), "Luna": (22, 16)}
# Winter Lantern Night: everyone gathers at the foot of the beach pier after dusk
LANTERN_SPOTS = {"Fah": (18, 16), "Somchai": (21, 20), "Kai": (23, 16), "Luna": (17, 18)}


def schedule_slot(name, hour, wet=False, festival=False, season_idx=0):
    """(area, (gx, gy) or None) where ``name`` is at ``hour``, or None (home)."""
    sch = SCHEDULES.get(name)
    if not sch:
        return None
    if festival and season_idx == 3 and 17 <= hour < 23 and name in LANTERN_SPOTS:
        return (AREA_BEACH, LANTERN_SPOTS[name])
    if festival and 9 <= hour < 22 and name in FESTIVAL_SPOTS:
        return (AREA_TOWN, FESTIVAL_SPOTS[name])
    rows = sch["rain"] if (wet and "rain" in sch) else sch["day"]
    for h0, h1, area, tile in rows:
        if h0 <= hour < h1:
            return (area, tile)
    return None


# ---------------------------------------------------------------------------
#  Dialogue.  Keys: any, Spring/Summer/Fall/Winter, rain/snow/storm/fog/sunny,
#  morning/afternoon/evening/night, h3/h6 (min hearts), at:<area>, birthday,
#  love/like/neutral/dislike (gift reactions), bday_gift.
#  {p} = the player talking, {q} = their partner.
# ---------------------------------------------------------------------------
LINES = {
    "Mira": {
        "any": ["这天气最适合庄稼长个儿！", "你们俩打通矿洞了吗？",
                "我最爱刚摘的蓝莓。", "你们俩搭档真默契。",
                "我昨天听见 Kai 对着一块铁唱歌。可爱极了。",
                "Luna 帮我画了招牌，现在蜜蜂老往上落！"],
        "Spring": ["广场上的郁金香总算醒来了！"],
        "Summer": ["到了夏天，大家都犯点傻。我就喜欢这样。"],
        "Fall": ["南瓜季到啦！这个月我最喜欢橙色。"],
        "Winter": ["花瓣上落了雪……冬天的花也很勇敢。"],
        "rain": ["一下雨，我就不用给窗台花箱浇水了！"],
        "morning": ["早呀，{p}！头发还乱着呢？我的也是。"],
        "evening": ["今夜陪 {q} 一起回家吧，路上的灯笼可漂亮了。"],
        "h3": ["我注意到，你俩总会替对方扶住门。"],
        "h6": ["{p}，本想跟你说个秘密……可你肯定会告诉 {q}。这样也挺好。"],
        "birthday": ["你们居然记得我的生日？！真拿你们没办法！"],
        "love": ["哇，这是我最喜欢的东西！", "你也太懂我了。我要一直留着！"],
        "like": ["真贴心，谢谢你。", "哎呀，真漂亮。"],
        "neutral": ["谢谢你的礼物！", "咦？你真好。"],
        "dislike": ["……它本来就这么黏吗？", "啊。呃。谢谢……吧？"],
    },
    "Tomas": {
        "any": ["今天池塘里的鱼肯咬钩。", "哪天给我捎个土豆呗？",
                "下矿洞小心点，史莱姆到处都是。", "来了两个农夫？山谷有福了。",
                "我跟老 Somchai 天天为了用什么饵拌嘴。", "水手永远忘不了海的味道。"],
        "Summer": ["热得能在栈桥上煎鸡蛋！"],
        "Winter": ["冬海一片灰，人看着倒觉得踏实。"],
        "storm": ["这才叫暴风雨！让我想起出海的日子。"],
        "fog": ["雾大成这样，只能听海鸥叫声掌舵。"],
        "night": ["我从前靠星星认路。有些晚上，现在也这样。"],
        "h3": ["{p}，你干活很卖力。真像我原来那些船员。"],
        "h6": ["当年船上要是有 {q} 这样的搭档，我才舍不得上岸。"],
        "birthday": ["嘿，又老一岁，还是这么帅。多谢你来。"],
        "love": ["这才叫礼物！眼光不错。", "哈，你还记得！欠你个人情。"],
        "like": ["好东西，多谢。", "这个正合用。"],
        "neutral": ["行吧，谢谢。", "嗯。谢了。"],
        "dislike": ["送花？我又不是蜜蜂。", "哼，我不爱这玩意儿。"],
    },
    "Elya": {
        "any": ["我在杂货店卖种子，记得来看看！", "这儿以前种出过一颗大得吓人的花椰菜……",
                "友情跟庄稼一样，浇了水才长得好。", "冬天记得穿暖和点，你们俩。",
                "Fah 为了买到第一批草莓，拿蛋糕贿赂我。", "每粒种子都是一个小小的约定。"],
        "Spring": ["春天的种子到啦！头一回可以先种防风草。"],
        "Summer": ["蓝莓整个夏天都会结果！"],
        "Fall": ["南瓜、南瓜、都是南瓜！记得早点种。"],
        "Winter": ["冬天的根菜比看起来耐寒。就像你们俩呀。"],
        "rain": ["下雨就不用浇水啦，放心睡个午觉！"],
        "h3": ["你家农场可真好看，我趴在篱笆边偷偷瞧过！"],
        "h6": ["你们是我遇过最好的顾客，也是朋友。"],
        "birthday": ["我过生日啦！我每年种一颗种子，如今都长成一片树林了。"],
        "love": ["哎呀，太合心意了！这是你种的？", "真棒！我得把种子留起来。"],
        "like": ["多好的礼物。", "谢谢你，孩子。"],
        "neutral": ["谢谢你！", "你真好。"],
        "dislike": ["哦……真是份特别的礼物。", "嗯，我找个地方放起来。"],
    },
    "Luang Por": {
        "any": ["心如水，静下来，才看得清。", "心怀慷慨，福德自会跟随。",
                "来，请跪坐。我为你看看今日的运势。",
                "运势如四季轮转，顺逆都以平常心待之。",
                "两颗心同行，脚下的路也轻松些。",
                "Luna 每天下午来画佛像。她的画笔也是一种祈愿。",
                "雾后有座钟楼，那里的钟不知何时该停。若要前去，记得结伴。"],
        "rain": ["听一听雨。它在教人耐心。"],
        "Winter": ["再冷的季节，也有一盏暖灯。"],
        "morning": ["清晨最宜静心。"],
        "h3": ["比起初来时，你们的步子轻柔了许多。"],
        "h6": ["你们善待彼此，这本身就是一种福德。"],
        "birthday": ["生辰提醒人，要感念岁月又转了一圈。"],
        "love": ["有心的供赠，愿福德也回到你身上。", "这份小小的欢喜，我收下了。谢谢你。"],
        "like": ["谢谢你，孩子。", "一份善意的礼物。"],
        "neutral": ["礼出自真心，就是好的。", "谢谢。"],
        "dislike": ["……我会平心静气收下。", "唔，这事就不必再提了。"],
    },
    "Fah": {
        "any": ["欢迎欢迎！咖啡我请……开玩笑的，5 金币。",
                "人生太短，不能浪费在难吃的蛋糕上！",
                "我在试做甜瓜麻薯。要来当试吃员吗？",
                "Somchai 爷爷每天点同一样东西。黑咖啡，连个笑脸都不给。",
                "Kai 早饭能吃三个点心。正在长个儿呢！",
                "你俩是我最喜欢的熟客。别告诉其他人。"],
        "Spring": ["我开咖啡馆，就是为了春天的草莓！"],
        "Summer": ["冰茶天气！冰还没卖出去就先化了。"],
        "Fall": ["全都换成南瓜香料味！没错，餐巾纸也算。"],
        "Winter": ["喝热可可的季节到啦！我什么都要放棉花糖。"],
        "rain": ["雨天就该吃蛋糕。这是规矩。"],
        "storm": ["嘶，好冷！快来我这儿的遮雨棚下面！"],
        "morning": ["早！第一炉点心刚刚出炉！"],
        "afternoon": ["下午犯困了？吃点甜的就好。"],
        "evening": ["快打烊了，想要最后一块蛋糕吗？你俩免费！"],
        "at:beach": ["来海边歇一会儿！开咖啡馆的人也得晒晒太阳。"],
        "h3": ["{p}！我给你留了靠窗的座位。"],
        "h6": ["我用你们俩的名字给蛋糕命了名。当然，是双层的。"],
        "birthday": ["今天我生日！我给自己烤了蛋糕。烤了三个，一不小心！"],
        "love": ["哇！太好吃了！我要把它加进菜单！", "天啊，你果然懂我！太谢谢了！"],
        "like": ["看着就好吃！谢谢！", "拿它做点心一定很棒！"],
        "neutral": ["哎呀，谢谢！", "你真贴心。"],
        "dislike": ["唔……这应该不能加进蛋糕吧？", "哦，不妙。它……是脆的。"],
    },
    "Somchai": {
        "any": ["哼。大海有进有出。进得最多的是我的鱼饵。",
                "在这栈桥上钓了七十年，还是斗不过鱼。",
                "年轻人，耐心点。鱼闻得出谁性子急。",
                "我老伴儿从前就在这儿给我送午饭。天天都来，一送四十年。",
                "Tomas 以为他懂鱼。他懂的是船。",
                "轻点声，别把金枪鱼吓跑。",
                "起雾的夜里，雾那边传来钟声。是那座老钟楼。现在没人去那儿了。"],
        "Spring": ["春潮一来，鲱鱼就靠岸了。"],
        "Summer": ["热天大鱼躲在深水里。要钓就趁破晓。"],
        "Fall": ["秋天适合钓鳗鱼。滑溜溜的小东西。"],
        "Winter": ["水冷，鱼就慢。钓鱼的人也慢。"],
        "rain": ["下雨好，正是钓鱼的天气。别人说什么都别听。"],
        "storm": ["风暴要来了。大鱼这会儿最饿。"],
        "morning": ["天刚亮时，大海最诚实。"],
        "evening": ["太阳要下山了。该去祈愿，也该让膝盖歇歇了。"],
        "at:temple": ["老渔夫也得积点福德。"],
        "at:beach": ["这栈桥跟我同岁。我们俩都吱呀作响。"],
        "h3": ["你们俩……让我想起我跟 Malee。"],
        "h6": ["{p}，改天陪我钓鱼。带上 {q}。老头子也喜欢有人作伴。"],
        "birthday": ["生日？到了我这年纪就不数日子了，钓鱼去。"],
        "love": ["这才叫鱼！哈，你真有两下子！", "哎呀……你还记得老头子爱什么。"],
        "like": ["不错，不错。", "嗯，多谢，年轻人。"],
        "neutral": ["嗯，谢谢。", "唔。"],
        "dislike": ["花？我看起来像蜜蜂吗？", "呸，破烂。"],
    },
    "Kai": {
        "any": ["铁敲对地方会唱歌，你知道吗？叮——！",
                "总有一天我要打把剑。一把特别特别大的剑。",
                "师父说我话太多了。你觉得呢？",
                "矿洞能一直往下挖！好吧，可能不是一直。也说不准！",
                "我替 Fah 搬面粉，她就多给我点点心！",
                "晶体跟植物一样会长，可慢了。特别特别慢。",
                "听说雾城钟楼里都是诅咒齿轮！……你要是捡到，能给我看一眼吗？就一眼！"],
        "Spring": ["春天总有人打新农具，冬天都使坏了！"],
        "Summer": ["夏天的炉子旁热坏了。不过值得！"],
        "Fall": ["秋天挖矿最好。风凉，锤子热！"],
        "Winter": ["冰窟里的宝石最好看。可师父不让我一个人去。"],
        "rain": ["下雨矿洞会滴水。滴答、滴答，有点吓人！"],
        "morning": ["我四点就起了！一想矿石就兴奋得睡不着！"],
        "night": ["嘘，我现在本该在床上……"],
        "at:forest": ["师父叫我来找柴火，结果我找到块超酷的石头！"],
        "h3": ["{p}，你是我认识最厉害的矿工！排在师父后面。大概。"],
        "h6": ["等我打出第一把真正的剑，先让你们俩拿！"],
        "birthday": ["今天我生日！给我带石头了？！快说是石头！"],
        "love": ["哇，认真的吗？！这是我见过最棒的东西！",
                 "不会吧！我要把它放进我的宝物架！"],
        "like": ["酷！谢啦！", "哇，亮晶晶的。谢谢！"],
        "neutral": ["呃，谢了！", "好吧，还挺有意思。"],
        "dislike": ["呸！蔬菜？！", "花？我拿花能做什么？"],
    },
    "Luna": {
        "any": ["今天光线好柔……别动，我画一下你。",
                "颜色只是穿了衣服的心情。",
                "我找不到蓝颜料了。看见云了吗？我就用它。",
                "Somchai 说我不说话就让我画他。可我总在说。",
                "每个地方都有秘密的颜色。矿洞的是紫色。",
                "你们俩站在一起很像一幅画，暖色调的。"],
        "Spring": ["春天有绿色！我数过，十七种。"],
        "Summer": ["夏天的光太吵。我偏爱安静一点的颜色。"],
        "Fall": ["秋天不用人画，它自己会画。"],
        "Winter": ["雪是一张白画布。它让我又爱又恨。"],
        "rain": ["雨把颜色晕开了。我最好的几张画都是这么偶然画成的。"],
        "fog": ["我最爱雾，什么都像化成了一幅水彩画。"],
        "morning": ["晨露兜住一点光，像小小的灯笼。"],
        "evening": ["海上的落日。我怎么都画不出这么粉的颜色。"],
        "at:temple": ["这儿的金箔在暗处也亮。这是怎么做到的？"],
        "at:meadow": ["花甸在哼歌。听见了吗？是蜜蜂，也是颜色。"],
        "h3": ["我在山坡上画过你们的农场。它看起来好快乐。"],
        "h6": ["{p}，我想画你和 {q}，挂进镇公所。如果你们愿意的话。"],
        "birthday": ["我的生日……我以为大家都忘了。谢谢。"],
        "love": ["啊……它真美。我今晚就画它。", "你找到的正是我一直在想的那个颜色！"],
        "like": ["真好看。谢谢。", "漂亮！我画张速写。"],
        "neutral": ["哦，给我的？谢谢。", "嗯，有趣的形状。"],
        "dislike": ["哦……这个有些……灰。", "这件东西……我不想画。"],
    },
}


# lines that unlock as the Valley Restoration progresses ("r:<bundle id>",
# "restored" = every bundle done) -- the valley notices what you two fixed
RESTORE_LINES = {
    "Mira": {"r:spring": ["广场的花箱开花了！你们俩真让我骄傲。"],
             "restored": ["你们俩的金雕像！我哭了一会儿。好吧，哭了很久。"]},
    "Tomas": {"r:angler": ["听说你们修好了栈桥上的老鱼架。我这个水手得谢谢你们。"],
              "restored": ["山谷收拾得跟整过的船一样利落。换我来都做不到更好。"]},
    "Elya": {"r:spring": ["你们的春季捐赠一到，田地都醒了。谢谢！"],
             "r:summer": ["水果车天天卖光。生意可好啦！"]},
    "Luang Por": {"r:together": ["你们一起搭起的拱门……是一份安静的福德。"],
                  "restored": ["破损的又回归完整。耐心到了，自然如此。"]},
    "Fah": {"r:summer": ["水果车回来啦！我的果塔每天一早都有新鲜水果。"],
            "r:chef": ["池塘旁的野餐桌？我在那儿吃过午饭，简直太棒了。"],
            "restored": ["广场上有两尊金色农夫！我要做一个雕像形状的蛋糕。"]},
    "Somchai": {"r:angler": ["老鱼架回到栈桥上了。跟当年一模一样。"],
                "restored": ["哼，金雕像。……是座好雕像。"]},
    "Kai": {"r:miner": ["看见矿洞边的灯了吗？我现在看得见自己的脚啦！哈哈！"],
            "restored": ["雕像是真金的吗？！放心，我不去敲。最多敲一点点。"]},
    "Luna": {"r:forager": ["每天清早都有只小鸟来新鸟浴盆。我给它取名 Pip。"],
             "r:together": ["农场路口那座爱心拱门……我已经画了四次。"],
             "restored": ["整座山谷都有了新的颜色。是你们俩画上的。"]},
}


# said when BOTH farmers come to chat within a few seconds of each other
COUPLE_LINES = {
    "Mira": ["又是你们俩！形影不离，真可爱。",
             "{p} 和 {q}，今天笑得一模一样。出什么好事啦？全告诉我！"],
    "Tomas": ["哈！一个走到哪儿，另一个就跟到哪儿。真是好搭档。",
              "两个农夫，同一个航向。就这么稳稳走下去吧。"],
    "Elya": ["哦，你们都来啦！两位顾客，两份开心。",
             "知道吗？一起打理菜园的人，种出的果实最甜。"],
    "Luang Por": ["两颗心一同到来，寺里都暖了几分。",
                  "结伴往前走，就不是独自一人。"],
    "Fah": ["两位是吗？马上来！当然要多撒些彩糖。",
            "哎呀，是你俩！我要用你们给饮品命名，叫「一起更好」拿铁！"],
    "Somchai": ["哼，两个人都来了。……我和 Malee 以前也是一起来的。",
                "坐吧，你俩都坐。这栈桥容得下两个人。"],
    "Kai": ["哇，全队都来了！能不能让我做第三个？求你了！",
            "你俩就像锤子和铁砧！……这是夸奖！"],
    "Luna": ["别动！你俩就这样。光线正好。",
             "你们俩有同一种颜色，知道吗？是落日里那种暖暖的金色。"],
}


def time_band(minutes):
    h = int(minutes) // 60
    if h < 11:
        return "morning"
    if h < 17:
        return "afternoon"
    if h < 21:
        return "evening"
    return "night"


def context_lines(name, season, weather, minutes, hearts_n, area_name, done=(),
                  restored=False):
    """(contextual, general) candidate lines for a talk right now."""
    L = LINES.get(name, {})
    ctx = []
    R = RESTORE_LINES.get(name, {})
    for b in done:
        ctx += R.get("r:" + str(b), [])
    if restored:
        ctx += R.get("restored", [])
    for k in (season, weather, time_band(minutes), "at:" + str(area_name)):
        ctx += L.get(k, [])
    if hearts_n >= 3:
        ctx += L.get("h3", [])
    if hearts_n >= 6:
        ctx += L.get("h6", [])
    return ctx, list(L.get("any", []))


# ---------------------------------------------------------------------------
#  Heart events.  pages: list of (speaker or None for narration, text).
#  reward: {"gold": n, "items": [(item_id, qty), ...]}  (missing ids -> gold)
# ---------------------------------------------------------------------------
HEART_EVENTS = {
    "Mira": {
        2: {"title": "压花", "bg": (236, 186, 206), "pages": [
            (None, "Mira 跪在花箱旁，正小心地把花瓣夹进书里。"),
            ("Mira", "噢！{p}！被你发现了。每个季节我都会压一朵花。"),
            ("Mira", "这朵是你们俩来的那天摘的。我不想忘了那天。"),
            ("Mira", "来——拿几颗种子。种点什么，好记住今天。")],
            "reward": {"gold": 0, "items": [("seed:cauliflower", 4), ("fruit_salad", 1)]}},
        4: {"title": "秘密花园", "bg": (214, 196, 236), "pages": [
            (None, "Mira 带你们绕到店后，来到一座小小隐秘的花园。"),
            ("Mira", "没人知道这个地方。嗯……现在你们知道了。"),
            ("Mira", "这是我奶奶种的。想她的时候，我就来这儿。"),
            ("Mira", "谢谢你听我说，{p}。像你这样的朋友可不多见。")],
            "reward": {"gold": 250, "items": [("seed:melon", 4)]}},
        6: {"title": "花环", "bg": (246, 206, 226), "pages": [
            (None, "Mira 用雏菊编着两个花环，嘴里轻轻哼着歌。"),
            ("Mira", "一个给你，{p}，一个给 {q}。别争，我量过你们的头围！"),
            (None, "她把花环往两人头上一扣。不知哪儿，Luna 倒吸一口气，抓起速写本。"),
            ("Mira", "完美。现在你们正式成为奶娃谷的种田王室小两口了。")],
            "reward": {"gold": 400, "items": [("fruit_salad", 2), ("seed:blueberry", 5)]}},
        8: {"title": "奶奶的种子", "bg": (226, 214, 250), "pages": [
            (None, "在秘密花园里，Mira 递出一个小小的铁皮盒。"),
            ("Mira", "这是我奶奶留下的最后一批种子。"),
            ("Mira", "我想让它们长在充满爱的地方。所以……你们的农场。"),
            ("Mira", "答应我，你们俩要一起种？好。哎呀，我要哭了。快去吧！")],
            "reward": {"gold": 800, "items": [("seed:cauliflower", 8), ("seed:melon", 8)]}},
    },
    "Tomas": {
        2: {"title": "绳结与故事", "bg": (170, 196, 226), "pages": [
            (None, "Tomas 正在木箱上打绳结，嘴里哼着船歌。"),
            ("Tomas", "称人结、卷结、接索结……学了就忘不了。"),
            ("Tomas", "拿着，{p}。我的幸运鱼饵。用它钓过一条门板那么大的金枪鱼。"),
            ("Tomas", "嗯。一扇小门。别告诉 Somchai。")],
            "reward": {"gold": 150, "items": [("tuna", 1)]}},
        4: {"title": "最后的航行", "bg": (120, 150, 196), "pages": [
            (None, "Tomas 望着大海，比平时沉默了许多。"),
            ("Tomas", "我最后一次航行时，暴风雨打断了桅杆。我们在海上漂了九天。"),
            ("Tomas", "让我们活下来的是船员。大家彼此照应。"),
            ("Tomas", "你们俩也有这个。好好守着。来——这个给你们的厨房。")],
            "reward": {"gold": 200, "items": [("fish_dinner", 2)]}},
        6: {"title": "瓶中信", "bg": (150, 186, 220), "pages": [
            (None, "Tomas 手里翻来覆去地转着一个绿玻璃瓶。"),
            ("Tomas", "在海滩上捡到的。里面有一封信，四十年了。"),
            ("Tomas", "是我大副写的。“Tomas，要是你看到这封信——就回家吧。”"),
            ("Tomas", "花了我好长时间。不过我想，现在这个山谷就是我的家了。多亏了你们俩。")],
            "reward": {"gold": 450, "items": [("tuna", 2)]}},
        8: {"title": "瓶中船", "bg": (190, 214, 240), "pages": [
            (None, "Tomas 拿出一个装着小小帆船的玻璃瓶。船帆上写着“DUO”。"),
            ("Tomas", "我自己造的。花了一整个冬天。这双手不比当年了。"),
            ("Tomas", "一艘船得有一群彼此信任的船员。说的就是你们俩。"),
            ("Tomas", "一路顺风，农夫们。你们身边永远有个水手。")],
            "reward": {"gold": 900, "items": [("fish_dinner", 3)]}},
    },
    "Elya": {
        2: {"title": "种子图书馆", "bg": (196, 226, 170), "pages": [
            (None, "Elya 正按颜色整理小小的纸袋。"),
            ("Elya", "这是种子图书馆！借走种子，种出来，再还回双倍的种子。"),
            ("Elya", "你们俩是我的第一批会员。这些拿去，算我送的！")],
            "reward": {"gold": 0, "items": [("seed:potato", 5), ("seed:parsnip", 8)]}},
        4: {"title": "巨大的花椰菜", "bg": (226, 232, 196), "pages": [
            (None, "Elya 拿出一张旧照片，上面是一颗硕大无比的花椰菜。"),
            ("Elya", "这是我父亲种出来的。整个奶娃谷的人都跑来看！"),
            ("Elya", "他说秘诀是“和别人一起”种东西，而不是一个人。"),
            ("Elya", "我觉得你们俩也能种出一颗。拿着，这是他的最后一批种子。")],
            "reward": {"gold": 150, "items": [("seed:cauliflower", 6), ("cauliflower", 2)]}},
        6: {"title": "雨天账本", "bg": (206, 222, 190), "pages": [
            (None, "雨点敲打着商店屋顶。Elya 对着一本厚厚的账本皱起了眉。"),
            ("Elya", "数字，数字……我拿种子在行，算数可不在行。"),
            (None, "{p} 和 {q} 帮她核算账目。第一次算，就平了。"),
            ("Elya", "你们俩都能来管这家店了！……不过别真来啊，我会想它的。给你们打个折！")],
            "reward": {"gold": 500, "items": [("seed:pumpkin", 5)]}},
        8: {"title": "奶娃谷的丰收", "bg": (240, 226, 170), "pages": [
            (None, "Elya 站在你们农场边，望着成排的作物。"),
            ("Elya", "你们刚到的时候，这里到处都是杂草和石头。"),
            ("Elya", "现在它能养活半个奶娃谷了。我父亲要是能看到就好了。"),
            ("Elya", "给你——他的金色洒水壶挂坠。现在它该跟着你们了。")],
            "reward": {"gold": 900, "items": [("sprinkler2", 2)]}},
    },
    "Luang Por": {
        2: {"title": "清晨布施", "bg": (238, 200, 140), "pages": [
            (None, "天刚亮，Luang Por 托着钵缓缓走着。"),
            ("Luang Por", "{p}，布施不在于礼物的多少。"),
            ("Luang Por", "重要的是捧出礼物的那颗心。你的心是暖的。"),
            ("Luang Por", "收下这份祝福。愿你的收成平顺丰足。")],
            "reward": {"gold": 200, "items": [("milk_tea", 2)]}},
        4: {"title": "两支蜡烛", "bg": (250, 214, 150), "pages": [
            (None, "Luang Por 用同一簇火苗点亮了两支蜡烛。"),
            ("Luang Por", "你看，第一支蜡烛点亮第二支，自己一点也不会少。"),
            ("Luang Por", "你和 {q} 也是这样。尽管把光分出去吧。"),
            ("Luang Por", "把这份功德带回家吧。心里沉重的时候，随时回来。")],
            "reward": {"gold": 400, "items": []}},
        6: {"title": "行禅", "bg": (236, 214, 170), "pages": [
            (None, "Luang Por 在寺院大殿里慢慢走着，招手示意你们跟上。"),
            ("Luang Por", "迈步。呼吸。再迈步。没有什么地方需要赶。"),
            (None, "你们一起慢绕了三圈。世界似乎安静了些。"),
            ("Luang Por", "把这份平静带到田里去。心静了，庄稼也长得更好。")],
            "reward": {"gold": 500, "items": [("egg_custard", 2)]}},
        8: {"title": "祈福线", "bg": (255, 226, 170), "pages": [
            (None, "Luang Por 在 {p} 的手腕上系了一根白棉线，接着是 {q}。"),
            ("Luang Por", "Sai sin，一根祈福的线。它把你们的命运连在一起。"),
            ("Luang Por", "你们中有一个绊倒时，另一个会感到那股牵动。要把彼此扶起来。"),
            ("Luang Por", "平安地去吧，孩子们。这座寺院也永远是你们的家。")],
            "reward": {"gold": 1000, "items": [("milk_tea", 3)]}},
    },
    "Fah": {
        2: {"title": "试吃", "bg": (250, 206, 176), "pages": [
            (None, "Fah 端着一盘颤悠悠的点心，招手叫你们过去。"),
            ("Fah", "好，好，好。新配方。说实话。要毫不留情地说实话。"),
            (None, "你咬了一口。居然……出奇地好吃。"),
            ("Fah", "真的吗？！呀！带点回家！分给 {q} 尝尝！")],
            "reward": {"gold": 0, "items": [("egg_custard", 2), ("milk_tea", 2)]}},
        4: {"title": "烤焦的蛋糕", "bg": (236, 176, 150), "pages": [
            (None, "咖啡馆窗口飘出烟来。Fah 正扇着一个烤焦的蛋糕。"),
            ("Fah", "这是为妈妈的食谱比赛准备的！全毁了！"),
            (None, "你们俩一起刮掉烤焦的表层，再铺满水果。"),
            ("Fah", "……这么一弄反而更好看了。你们俩真是天才！"),
            ("Fah", "给，奖金。你们该拿一半。不——全拿去！")],
            "reward": {"gold": 350, "items": [("fruit_salad", 2)]}},
        6: {"title": "打烊后的咖啡馆", "bg": (190, 150, 190), "pages": [
            (None, "咖啡馆打烊了，椅子倒扣在桌上。Fah 倒了两杯茶。"),
            ("Fah", "去年我差点把这店卖了。根本没人进来。"),
            ("Fah", "后来你们俩就开始来了。天天来。靴子上还带着泥巴。"),
            ("Fah", "所以……谢谢你们。这是我秘方食谱里的一页。别弄丢了！")],
            "reward": {"gold": 300, "items": [("pumpkin_pie", 2)]}},
        8: {"title": "菜单留名", "bg": (255, 222, 170), "pages": [
            (None, "门外挂着一块新黑板：“THE DUO”——两层，一颗心。"),
            ("Fah", "嗒哒！已经是我们的销冠了！"),
            ("Fah", "你们俩教会了我，最好的配方需要两个厨师。"),
            ("Fah", "永远是最好的朋友，好吗？拉钩。你们两个都要！")],
            "reward": {"gold": 800, "items": [("pumpkin_pie", 3), ("egg_custard", 3)]}},
    },
    "Somchai": {
        2: {"title": "安静的规矩", "bg": (150, 186, 206), "pages": [
            (None, "Grandpa Somchai 盯着鱼线，头也不抬。"),
            ("Somchai", "坐下。别说话。盯着浮漂。"),
            (None, "你们安静地坐着。一只海鸥落在旁边。浮漂轻轻起伏。"),
            ("Somchai", "……嗯。能坐得住。年轻人里少见。拿着。")],
            "reward": {"gold": 120, "items": [("sardine", 3)]}},
        4: {"title": "Malee 的帽子", "bg": (206, 186, 150), "pages": [
            (None, "Somchai 手里捧着一顶旧编织帽，帽檐已经磨出了毛边。"),
            ("Somchai", "这顶帽子是我妻子 Malee 戴过的。论钓鱼，她哪天都能赢我。"),
            ("Somchai", "她一定会喜欢你们俩的。总是一起笑个不停。"),
            ("Somchai", "给。她以前的旧渔具箱。它该用来钓鱼，不该用来积灰。")],
            "reward": {"gold": 300, "items": [("halibut", 1)]}},
        6: {"title": "溜走的大鱼", "bg": (110, 140, 176), "pages": [
            (None, "在码头尽头，Somchai 指着幽暗的水面。"),
            ("Somchai", "一条鱼，我追了四十年。一条大鱼。银得像月亮。"),
            ("Somchai", "也许这条鱼不该由我钓上来。也许该由你们。"),
            ("Somchai", "要是你们真钓到了……让它看一眼天空。然后回来讲给我听。")],
            "reward": {"gold": 400, "items": [("swordfish", 1)]}},
        8: {"title": "爷爷", "bg": (236, 196, 150), "pages": [
            (None, "Somchai 递给你们一条小小的木雕鱼。"),
            ("Somchai", "我刻了两条。你们俩一人一条。"),
            ("Somchai", "我这辈子没有孙辈。可如今……我觉得自己也有了。"),
            ("Somchai", "去吧。别让一个老头子在自家码头上掉眼泪。")],
            "reward": {"gold": 900, "items": [("fish_dinner", 3)]}},
    },
    "Kai": {
        2: {"title": "第一簇火花", "bg": (240, 176, 120), "pages": [
            (None, "Kai 正在敲一颗钉子。敲得特别、特别使劲。钉子已经歪得不成样子了。"),
            ("Kai", "这本来要做成马蹄铁的！……给一匹特别小的马用的。"),
            ("Kai", "嘿 {p}，能帮我拿一下这个吗？不对，等等，烫！抱歉！"),
            ("Kai", "来，这些矿石给你！我多找到了些。别告诉师父！")],
            "reward": {"gold": 0, "items": [("copper", 8), ("iron", 3)]}},
        4: {"title": "迷失矿洞", "bg": (150, 130, 176), "pages": [
            (None, "Kai 脸色苍白，紧抱着一盏提灯。"),
            ("Kai", "我一个人下到了第五层。提灯灭了。"),
            ("Kai", "我想到了你们俩。你们俩总是一起下矿。"),
            ("Kai", "所以我就一直唱歌，直到找到梯子。哈哈……拜托别告诉师父。")],
            "reward": {"gold": 250, "items": [("gold_ore", 2)]}},
        6: {"title": "第一把刀", "bg": (200, 200, 216), "pages": [
            (None, "Kai 自豪地举起一把小小的、有点歪的刀。"),
            ("Kai", "我第一把真正的刀！师父说它“不算太差”！"),
            ("Kai", "这是他夸过我最动听的话！有史以来！"),
            ("Kai", "我是用你们俩给我的矿石做的。所以一半算你们的！")],
            "reward": {"gold": 400, "items": [("iron", 6), ("gold_ore", 2)]}},
        8: {"title": "正式出师", "bg": (255, 206, 120), "pages": [
            (None, "全镇的人都聚在一起，看 Kai 接过属于自己的锤子。"),
            ("Kai", "我现在是真正的铁匠了！你敢信吗？！"),
            ("Kai", "你们俩比谁都更早相信我。比我自己都早！"),
            ("Kai", "这是我最好的作品。送给你们的农场。永远永远！")],
            "reward": {"gold": 800, "items": [("iridium_ore", 2)]}},
    },
    "Luna": {
        2: {"title": "色彩习作", "bg": (200, 186, 236), "pages": [
            (None, "Luna 的画架上是一片模糊的柔绿，还有一个小小的金点。"),
            ("Luna", "那就是你，{p}。那个金点。你在笑。"),
            ("Luna", "人开心的时候更好画。"),
            ("Luna", "给，一些蓝莓。为了……找灵感。是给我自己找的，不是给你。")],
            "reward": {"gold": 100, "items": [("blueberry", 3)]}},
        4: {"title": "遗失的画", "bg": (176, 170, 220), "pages": [
            (None, "Luna 坐在一堆撕破的画布中间，一脸茫然。"),
            ("Luna", "风把我的整本速写本都吹进池塘了。"),
            ("Luna", "……不过你看。水把颜色晕染开了。真美。"),
            ("Luna", "也许弄丢一些东西，只是给新的颜色腾地方。谢谢你留下来。")],
            "reward": {"gold": 300, "items": [("seed:crocus", 5)]}},
        6: {"title": "肖像画", "bg": (236, 200, 220), "pages": [
            (None, "Luna 把画架转过来。上面是你和 {q} 的画像。"),
            ("Luna", "这一整季我都在偷偷画它。"),
            ("Luna", "我想画下你们看向彼此的样子。那是最难调的颜色。"),
            ("Luna", "它要挂到镇公所去。大家都会看到。可以吗？")],
            "reward": {"gold": 500, "items": [("fruit_salad", 2)]}},
        8: {"title": "壁画", "bg": (255, 214, 190), "pages": [
            (None, "日出时，Luna 为整座山谷的壁画揭幕。"),
            (None, "画里有每一位镇民。正中间，是两位手牵手的农夫。"),
            ("Luna", "你们俩现在是奶娃谷的心脏。我只是把真实画了出来。"),
            ("Luna", "谢谢你们做我的朋友。我最明亮的颜色。")],
            "reward": {"gold": 900, "items": [("crocus", 3)]}},
    },
}

EVENT_LEVELS = (2, 4, 6, 8)


def events_for(name):
    return HEART_EVENTS.get(name, {})


# ---------------------------------------------------------------------------
#  Gift tastes -- resolved against the live registries at call time.
# ---------------------------------------------------------------------------
_FLOWER_WORDS = ("flower", "bloom", "daisy", "tulip", "poppy", "rose", "lily", "lotus",
                 "orchid", "crocus", "sunflower", "lavender", "jasmine", "petal")
_FRUIT = {"blueberry", "melon", "tomato", "cranberry", "frost_melon", "strawberry",
          "grape", "apple", "mango", "peach", "cherry", "orange", "banana", "berry"}
_JUNK = {"wire", "old_battery", "scrap_iron", "gear_scrap", "slime_goo", "trash", "junk"}


def _registries():
    from . import loot
    from .crops import CROPS
    from .fishing import FISH
    try:
        from .cooking import FOODS
    except Exception:
        FOODS = {}
    return loot.MATERIALS, CROPS, FISH, FOODS


def item_exists(item):
    if not isinstance(item, str) or not item:
        return False
    M, C, F, FD = _registries()
    if item.startswith("seed:"):
        return item[5:] in C
    return item in M or item in C or item in F or item in FD or item in (
        "egg", "milk", "duck_egg", "goat_milk", "wool", "truffle", "sprinkler", "sprinkler2")


def _cat(item):
    M, C, F, FD = _registries()
    if item in F:
        return "fish"
    if item in C:
        return "crop"
    if item in FD:
        return "food"
    return (M.get(item) or {}).get("cat", "")


def token_match(tok, item):
    """Does item match a taste entry (an id or an @category token)?"""
    if not tok.startswith("@"):
        return tok == item
    t = tok[1:]
    c = _cat(item)
    low = item.lower()
    if t in ("fish", "crop", "food"):
        return c == t
    if t == "gem":
        return c in ("gem", "gems", "crystal")
    if t == "ore":
        return c == "ore"
    if t == "forage":
        return c in ("forage", "flower")
    if t == "flower":
        return c == "flower" or (c in ("forage", "crop") and
                                 any(w in low for w in _FLOWER_WORDS))
    if t == "fruit":
        return low in _FRUIT or any(w in low for w in ("berry", "melon", "fruit"))
    if t == "junk":
        return low in _JUNK or c == "junk"
    if t == "artisan":                    # jams, pickles, juice, cheese, honey (Farming)
        return c == "artisan"
    if t == "wine":                       # the keg's wines + mead
        return c == "artisan" and (low.startswith("wine_") or low == "mead")
    return False


def taste(name, item):
    """'love' | 'like' | 'dislike' | 'neutral' for giving ``item`` to ``name``.
    Concrete ids win over @categories; love beats like beats dislike."""
    v = VILLAGERS.get(name)
    if not v:
        return "neutral"
    for kind in ("loves", "likes", "dislikes"):          # exact ids first
        if item in v.get(kind, ()):
            return {"loves": "love", "likes": "like", "dislikes": "dislike"}[kind]
    for kind in ("loves", "dislikes", "likes"):
        for tok in v.get(kind, ()):
            if tok.startswith("@") and token_match(tok, item):
                return {"loves": "love", "likes": "like", "dislikes": "dislike"}[kind]
    return "neutral"


def loved_items(name):
    """Concrete loved ids that exist right now (registry-filtered), for hints."""
    v = VILLAGERS.get(name, {})
    out = [i for i in v.get("loves", ()) if not i.startswith("@") and item_exists(i)]
    return out


def birthday_str(name):
    b = VILLAGERS.get(name, {}).get("birthday")
    if not b:
        return "?"
    return f"{SEASON_NAMES[b[0] % 4]} {b[1]}"
