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

SEASON_NAMES = ["Spring", "Summer", "Fall", "Winter"]

# ---------------------------------------------------------------------------
#  Villagers (old + new).  looks = (hair_style, hair_color_idx, skin_idx)
#  birthday = (season_idx, day)   -- never the festival day (14)
# ---------------------------------------------------------------------------
VILLAGERS = {
    "Mira": {
        "title": "Florist & Gossip",
        "birthday": (0, 5),
        "loves": ["blueberry", "melon", "fruit_salad", "crocus", "@flower",
                  "wildflower_honey"],
        "likes": ["@crop", "@forage", "milk_tea", "@artisan"],
        "dislikes": ["slime_goo", "bone", "bat_wing", "@junk"],
    },
    "Tomas": {
        "title": "Retired Sailor",
        "birthday": (1, 9),
        "loves": ["potato", "fish_dinner", "roast_meat", "steak_plate", "mead"],
        "likes": ["@fish", "@food", "meat", "@wine"],
        "dislikes": ["crocus", "slime_goo", "@flower"],
    },
    "Elya": {
        "title": "Seed Merchant",
        "birthday": (2, 3),
        "loves": ["cauliflower", "veg_stew", "pumpkin", "corn_soup", "pickles_cauliflower"],
        "likes": ["@crop", "@forage", "@artisan"],
        "dislikes": ["bat_wing", "void_essence", "tainted_crystal"],
    },
    "Luang Por": {
        "title": "Temple Abbot",
        "birthday": (3, 20),
        "loves": ["lotus", "milk_tea", "fruit_salad", "egg_custard", "@flower"],
        "likes": ["@crop", "@forage", "@fruit", "honey", "wildflower_honey", "@artisan"],
        "dislikes": ["bone", "bat_wing", "void_essence", "tainted_crystal", "@wine"],
    },
    "Fah": {
        "title": "Cafe Owner",
        "color": (246, 170, 120),
        "looks": ("ponytail", 5, 0),        # copper-red ponytail, fair skin
        "birthday": (0, 22),
        "loves": ["fruit_salad", "pumpkin_pie", "egg_custard", "melon", "blueberry",
                  "frost_melon", "milk_tea", "honey", "jam_strawberry", "cheese_wheel"],
        "likes": ["@fruit", "cheese", "goat_cheese", "@food", "cranberry", "@artisan"],
        "dislikes": ["slime_goo", "bone", "bat_wing", "stone", "@junk"],
    },
    "Somchai": {
        "title": "Old Fisherman",
        "color": (92, 130, 150),
        "looks": ("cap", 4, 4),             # white hair under a cap, tanned
        "birthday": (1, 25),
        "loves": ["tuna", "catfish", "sturgeon", "halibut", "swordfish", "fish_dinner",
                  "eel"],
        "likes": ["@fish", "milk_tea", "roast_meat", "@wine"],
        "dislikes": ["crocus", "@flower", "wire", "old_battery", "scrap_iron"],
    },
    "Kai": {
        "title": "Blacksmith Apprentice",
        "color": (196, 110, 64),
        "looks": ("spiky", 0, 2),           # black spiky hair
        "birthday": (2, 17),
        "loves": ["gold_ore", "iridium_ore", "@gem", "essence", "tainted_crystal",
                  "cursed_gear"],
        "likes": ["@ore", "copper", "iron", "roast_meat", "gear_scrap"],
        "dislikes": ["cauliflower", "eggplant", "@flower", "crocus"],
    },
    "Luna": {
        "title": "Dreamy Painter",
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
        2: {"title": "Pressed Petals", "bg": (236, 186, 206), "pages": [
            (None, "Mira is kneeling by a flower box, carefully tucking petals into a book."),
            ("Mira", "Oh! {p}! You caught me. I press one flower from every season."),
            ("Mira", "This one's from the day you two arrived. I didn't want to forget it."),
            ("Mira", "Here -- take a few seeds. Plant something to remember today by.")],
            "reward": {"gold": 0, "items": [("seed:cauliflower", 4), ("fruit_salad", 1)]}},
        4: {"title": "The Secret Garden", "bg": (214, 196, 236), "pages": [
            (None, "Mira leads you behind the shop to a tiny, hidden garden."),
            ("Mira", "Nobody knows about this place. Well... now you do."),
            ("Mira", "My grandmother planted it. I come here when I miss her."),
            ("Mira", "Thank you for listening, {p}. Friends like you are rare.")],
            "reward": {"gold": 250, "items": [("seed:melon", 4)]}},
        6: {"title": "Flower Crowns", "bg": (246, 206, 226), "pages": [
            (None, "Mira is weaving two crowns out of daisies, humming to herself."),
            ("Mira", "One for you, {p}, and one for {q}. Don't argue, I measured your heads!"),
            (None, "She plops the crowns on. Somewhere, Luna gasps and grabs her sketchbook."),
            ("Mira", "Perfect. Now you're officially the valley's royal couple of farming.")],
            "reward": {"gold": 400, "items": [("fruit_salad", 2), ("seed:blueberry", 5)]}},
        8: {"title": "Grandmother's Seeds", "bg": (226, 214, 250), "pages": [
            (None, "In the hidden garden, Mira holds out a tiny tin box."),
            ("Mira", "These are the very last seeds my grandmother saved."),
            ("Mira", "I want them to grow somewhere full of love. So... your farm."),
            ("Mira", "Promise you'll plant them together? Okay. Now I'm crying. Go!")],
            "reward": {"gold": 800, "items": [("seed:cauliflower", 8), ("seed:melon", 8)]}},
    },
    "Tomas": {
        2: {"title": "Knots and Stories", "bg": (170, 196, 226), "pages": [
            (None, "Tomas is tying rope knots on a crate, humming a sea shanty."),
            ("Tomas", "Bowline, clove hitch, sheet bend... you never forget them."),
            ("Tomas", "Here, {p}. My lucky lure. Caught a tuna the size of a door with it."),
            ("Tomas", "Well. A small door. Don't tell Somchai.")],
            "reward": {"gold": 150, "items": [("tuna", 1)]}},
        4: {"title": "The Last Voyage", "bg": (120, 150, 196), "pages": [
            (None, "Tomas stares out towards the sea, quieter than usual."),
            ("Tomas", "My last voyage, a storm took our mast. We drifted nine days."),
            ("Tomas", "What kept us alive was the crew. Looking out for each other."),
            ("Tomas", "You two have that. Hold on to it. Here -- for your kitchen.")],
            "reward": {"gold": 200, "items": [("fish_dinner", 2)]}},
        6: {"title": "The Bottle Letter", "bg": (150, 186, 220), "pages": [
            (None, "Tomas turns a green glass bottle over and over in his hands."),
            ("Tomas", "Found it on the beach. A letter inside, forty years old."),
            ("Tomas", "It's from my first mate. 'If you find this, Tomas -- go home.'"),
            ("Tomas", "Took me a long time. But I think this valley is home now. Thanks to you two.")],
            "reward": {"gold": 450, "items": [("tuna", 2)]}},
        8: {"title": "Ship in a Bottle", "bg": (190, 214, 240), "pages": [
            (None, "Tomas presents a tiny ship in a bottle. Its sails say 'DUO'."),
            ("Tomas", "Built her myself. Took all winter. My hands aren't what they were."),
            ("Tomas", "A ship needs a crew that trusts each other. That's you two."),
            ("Tomas", "Fair winds, farmers. You'll always have a sailor on your side.")],
            "reward": {"gold": 900, "items": [("fish_dinner", 3)]}},
    },
    "Elya": {
        2: {"title": "Seed Library", "bg": (196, 226, 170), "pages": [
            (None, "Elya is sorting tiny paper envelopes by colour."),
            ("Elya", "It's a seed library! Borrow seeds, grow them, return twice as many."),
            ("Elya", "You two are my first members. Take these, on the house!")],
            "reward": {"gold": 0, "items": [("seed:potato", 5), ("seed:parsnip", 8)]}},
        4: {"title": "The Giant Cauliflower", "bg": (226, 232, 196), "pages": [
            (None, "Elya pulls out an old photo of an enormous cauliflower."),
            ("Elya", "My father grew this. The whole valley came to see it!"),
            ("Elya", "He said the secret was growing things WITH someone. Not alone."),
            ("Elya", "I think you two could grow one. Take these -- his last seeds.")],
            "reward": {"gold": 150, "items": [("seed:cauliflower", 6), ("cauliflower", 2)]}},
        6: {"title": "Rainy Day Ledger", "bg": (206, 222, 190), "pages": [
            (None, "Rain drums on the shop roof. Elya is frowning at a thick ledger."),
            ("Elya", "Numbers, numbers... I'm better with seeds than sums."),
            (None, "{p} and {q} help her tally the columns. It balances on the first try."),
            ("Elya", "You two could run this shop! ...Don't, though. I'd miss it. Take a discount!")],
            "reward": {"gold": 500, "items": [("seed:pumpkin", 5)]}},
        8: {"title": "The Valley Harvest", "bg": (240, 226, 170), "pages": [
            (None, "Elya stands at the edge of your farm, looking over the rows."),
            ("Elya", "When you arrived, this was all weeds and rocks."),
            ("Elya", "Now it feeds half the valley. My father would have loved to see it."),
            ("Elya", "Here -- his golden watering can charm. It belongs with you now.")],
            "reward": {"gold": 900, "items": [("sprinkler2", 2)]}},
    },
    "Luang Por": {
        2: {"title": "Morning Alms", "bg": (238, 200, 140), "pages": [
            (None, "At dawn, Luang Por walks slowly with his alms bowl."),
            ("Luang Por", "Giving is not about the size of the gift, {p}."),
            ("Luang Por", "It is about the heart that offers it. Yours is warm."),
            ("Luang Por", "Take this blessing. May your harvest be gentle and full.")],
            "reward": {"gold": 200, "items": [("milk_tea", 2)]}},
        4: {"title": "Two Candles", "bg": (250, 214, 150), "pages": [
            (None, "Luang Por lights two candles from a single flame."),
            ("Luang Por", "See? The first candle loses nothing by lighting the second."),
            ("Luang Por", "So it is with you and {q}. Share your light freely."),
            ("Luang Por", "Carry this merit home. Return whenever your minds are heavy.")],
            "reward": {"gold": 400, "items": []}},
        6: {"title": "Walking Meditation", "bg": (236, 214, 170), "pages": [
            (None, "Luang Por walks slowly around the temple hall. He waves you to follow."),
            ("Luang Por", "Step. Breathe. Step. There is nowhere to hurry to."),
            (None, "You walk three slow circles together. The world feels quieter."),
            ("Luang Por", "Bring this calm to your fields. Crops grow better near a peaceful heart.")],
            "reward": {"gold": 500, "items": [("egg_custard", 2)]}},
        8: {"title": "Blessing String", "bg": (255, 226, 170), "pages": [
            (None, "Luang Por ties a white cotton string around {p}'s wrist, then {q}'s."),
            ("Luang Por", "Sai sin. A thread of blessing. It joins your fortunes together."),
            ("Luang Por", "When one of you stumbles, the other will feel the pull. Help each other up."),
            ("Luang Por", "Go in peace, my children. This temple will always be your home too.")],
            "reward": {"gold": 1000, "items": [("milk_tea", 3)]}},
    },
    "Fah": {
        2: {"title": "Taste Test", "bg": (250, 206, 176), "pages": [
            (None, "Fah waves you over, holding a plate of wobbly pastries."),
            ("Fah", "Okay okay okay. New recipe. Be honest. Brutally honest."),
            (None, "You take a bite. It is... surprisingly amazing."),
            ("Fah", "REALLY?! Eee! Take some home! Share with {q}!")],
            "reward": {"gold": 0, "items": [("egg_custard", 2), ("milk_tea", 2)]}},
        4: {"title": "The Burnt Cake", "bg": (236, 176, 150), "pages": [
            (None, "Smoke drifts from the cafe window. Fah is fanning a charred cake."),
            ("Fah", "It was for my mum's recipe contest! It's ruined!"),
            (None, "Together you scrape off the burnt top and cover it in fruit."),
            ("Fah", "...It actually looks better now. You two are geniuses!"),
            ("Fah", "Here, the prize money. You earned half. No -- all of it!")],
            "reward": {"gold": 350, "items": [("fruit_salad", 2)]}},
        6: {"title": "Cafe After Dark", "bg": (190, 150, 190), "pages": [
            (None, "The cafe is closed, chairs up on the tables. Fah pours two teas."),
            ("Fah", "I almost sold this place last year. Nobody came in."),
            ("Fah", "Then you two started showing up. Every day. Muddy boots and all."),
            ("Fah", "So... thank you. Here's my secret recipe book page. Don't lose it!")],
            "reward": {"gold": 300, "items": [("pumpkin_pie", 2)]}},
        8: {"title": "Named on the Menu", "bg": (255, 222, 170), "pages": [
            (None, "A new chalkboard hangs outside: 'THE DUO -- two layers, one heart.'"),
            ("Fah", "Ta-daa! It's our bestseller already!"),
            ("Fah", "You two taught me that the best recipes need two cooks."),
            ("Fah", "Best friends forever, okay? Pinky swear. Both of you!")],
            "reward": {"gold": 800, "items": [("pumpkin_pie", 3), ("egg_custard", 3)]}},
    },
    "Somchai": {
        2: {"title": "The Quiet Rule", "bg": (150, 186, 206), "pages": [
            (None, "Grandpa Somchai doesn't look up from his line."),
            ("Somchai", "Sit. Don't talk. Watch the float."),
            (None, "You sit in silence. A gull lands nearby. The float bobs."),
            ("Somchai", "...Hm. You can sit still. Rare, for young people. Take this.")],
            "reward": {"gold": 120, "items": [("sardine", 3)]}},
        4: {"title": "Malee's Hat", "bg": (206, 186, 150), "pages": [
            (None, "Somchai is holding an old woven hat, frayed at the brim."),
            ("Somchai", "My wife Malee wore this. She could out-fish me any day."),
            ("Somchai", "She'd have liked you two. Always laughing together."),
            ("Somchai", "Here. Her old tackle box. It should catch fish, not dust.")],
            "reward": {"gold": 300, "items": [("halibut", 1)]}},
        6: {"title": "The One That Got Away", "bg": (110, 140, 176), "pages": [
            (None, "At the end of the pier, Somchai points at the dark water."),
            ("Somchai", "Forty years I've chased one fish. A giant. Silver as the moon."),
            ("Somchai", "Maybe I'm not meant to catch it. Maybe you are."),
            ("Somchai", "If you ever do... let it see the sky. Then tell me about it.")],
            "reward": {"gold": 400, "items": [("swordfish", 1)]}},
        8: {"title": "Grandpa", "bg": (236, 196, 150), "pages": [
            (None, "Somchai hands you a small carved wooden fish."),
            ("Somchai", "I carved two. One for each of you."),
            ("Somchai", "I never had grandchildren. But these days... I feel like I do."),
            ("Somchai", "Now go on. Don't make an old man cry on his own pier.")],
            "reward": {"gold": 900, "items": [("fish_dinner", 3)]}},
    },
    "Kai": {
        2: {"title": "First Spark", "bg": (240, 176, 120), "pages": [
            (None, "Kai is hammering a nail. Very, very hard. It is very bent."),
            ("Kai", "It's supposed to be a horseshoe! ...For a very small horse."),
            ("Kai", "Hey {p}, can you hold this? No wait, it's hot! Sorry!"),
            ("Kai", "Here, have some ore! I found extra. Don't tell Master!")],
            "reward": {"gold": 0, "items": [("copper", 8), ("iron", 3)]}},
        4: {"title": "Lost in the Mine", "bg": (150, 130, 176), "pages": [
            (None, "Kai looks pale, clutching a lantern."),
            ("Kai", "I went down to floor five alone. The lantern went out."),
            ("Kai", "I thought about you two. How you always go down together."),
            ("Kai", "So I sang until I found the ladder. Haha... Please don't tell Master.")],
            "reward": {"gold": 250, "items": [("gold_ore", 2)]}},
        6: {"title": "The First Blade", "bg": (200, 200, 216), "pages": [
            (None, "Kai proudly holds up a small, slightly wobbly knife."),
            ("Kai", "My first REAL blade! Master said it's 'not terrible'!"),
            ("Kai", "That's the nicest thing he's ever said! Ever!"),
            ("Kai", "I made it with the ore you two gave me. So it's half yours!")],
            "reward": {"gold": 400, "items": [("iron", 6), ("gold_ore", 2)]}},
        8: {"title": "Apprentice No More", "bg": (255, 206, 120), "pages": [
            (None, "The whole town gathers as Kai is handed his own hammer."),
            ("Kai", "I'm a real smith now! Can you believe it?!"),
            ("Kai", "You two believed in me before anyone. Even before me!"),
            ("Kai", "This is my best work. It's for your farm. Forever and ever!")],
            "reward": {"gold": 800, "items": [("iridium_ore", 2)]}},
    },
    "Luna": {
        2: {"title": "Colour Study", "bg": (200, 186, 236), "pages": [
            (None, "Luna's easel shows a blur of soft greens and a small golden dot."),
            ("Luna", "That's you, {p}. The golden dot. You were laughing."),
            ("Luna", "People are easier to paint when they're happy."),
            ("Luna", "Here, some blueberries. For... inspiration. Mine, not yours.")],
            "reward": {"gold": 100, "items": [("blueberry", 3)]}},
        4: {"title": "Lost Paintings", "bg": (176, 170, 220), "pages": [
            (None, "Luna sits among torn canvases, looking lost."),
            ("Luna", "The wind took my whole sketchbook into the pond."),
            ("Luna", "...But look. The water made the colours bleed. It's beautiful."),
            ("Luna", "Maybe losing things just makes room for new colours. Thank you for staying.")],
            "reward": {"gold": 300, "items": [("seed:crocus", 5)]}},
        6: {"title": "The Portrait", "bg": (236, 200, 220), "pages": [
            (None, "Luna turns her easel around. It's a portrait of you and {q}."),
            ("Luna", "I've been painting it in secret all season."),
            ("Luna", "I wanted to capture how you look at each other. It's the hardest colour."),
            ("Luna", "It's going in the town hall. Everyone will see it. Okay?")],
            "reward": {"gold": 500, "items": [("fruit_salad", 2)]}},
        8: {"title": "The Mural", "bg": (255, 214, 190), "pages": [
            (None, "At sunrise, Luna unveils a mural of the whole valley."),
            (None, "Every villager is in it. And in the middle, two farmers holding hands."),
            ("Luna", "You two are the heart of the valley now. I just painted what's true."),
            ("Luna", "Thank you for being my friends. My brightest colours.")],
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
