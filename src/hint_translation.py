"""Translate legacy UI notices at presentation, never on the network or disk."""
from functools import lru_cache
import re


_TEXT = {
    "Sleeping...": "正在睡觉……",
    "Sleeping... a new day begins.": "正在休息，新的一天即将开始。",
    "Player 1 is busy - you'll both sleep as soon as they're done.": "玩家 1 还在操作，完成后两人会一起休息。",
    "Together, you open the cabana... happy anniversary! <3": "你们一起打开了小屋。纪念日快乐！",
    "Almost! Both of you are by the cabana -- now press Space AND Enter together.": "两人都到小屋旁了！请同时按下各自的使用键。",
    "This gift opens together -- bring your partner to the cabana too, then press together.": "这份礼物要两人一起打开。请带搭档到小屋旁，再同时按使用键。",
    "A boss guards the way down — defeat it first!": "首领挡住了下层入口，请先击败它！",
    "A boss guards the way down - defeat it first!": "首领挡住了下层入口，请先击败它！",
    "Place a sprinkler on open farm ground.": "请将洒水器放在空旷的农田地面上。",
    "Need tilled, empty soil here.": "这里需要一块已锄好、未种植的土地。",
    "Pulled up the crop.": "已拔掉作物。",
    "Filled the soil back in.": "土地已填平。",
    "Face the water to fish.": "请面朝水面钓鱼。",
    "New artisan good!": "获得新的加工品！",
    "Placed a Bee House. Honey every 2 days (flowers nearby = wildflower honey!).": "已放置蜂箱，每两天产蜜；附近有花时产野花蜜。",
    "Place machines on open farm grass (not soil, paths or objects).": "请把机器放在农场空草地上，避开田地、小路和其他物件。",
    "Use fertilizer on tilled soil.": "请将肥料用在已锄好的地块上。",
    "This soil is already fertilized.": "这块地已经施过肥了。",
    "Fertilized: this crop grows faster.": "已施肥，这株作物会长得更快。",
    "Deep rumbles echo from the mines... the bosses have returned.": "矿洞深处传来轰鸣，首领回来了。",
    "This floor's boss is already defeated - the way down is open.": "本层首领已被击败，下层入口已开放。",
    "BOSS DEFEATED!": "击败首领！",
    "The way down is open - find the ladder!": "下层入口已开放，去找梯子吧！",
    "Swing!": "挥击！",
    "Hit!": "命中！",
    "Bombs only work down in the mines.": "炸弹只能在矿洞里使用。",
    "Bomb placed - stand back!": "炸弹已放置，请退到安全距离！",
    "A rope ladder only helps down in the mines.": "绳梯只能在矿洞里使用。",
    "The collector whirs... no produce ready right now.": "收集器转了一圈，暂时没有可收取的产物。",
    "New Forage Find!": "发现新的采集物！",
    "It's getting really late - time for bed!": "夜深了，该睡觉了！",
    "Snuggled up together... cosy! +25 energy for you both <3": "依偎在一起真暖和！两人的体力各恢复 25 点。",
    "The TV was switched off.": "电视已关闭。",
    "New gem discovered!": "发现新的宝石！",
    "Achievements recorded": "已记录成就",
    "Achievement unlocked!": "解锁成就！",
    "Last night's wish came true: a lucky day for you both! (+Luck)": "昨晚许下的愿望成真了！今天两人的运气都提高了。",
    "Tip: paint something at an easel and hang it on the wall!": "提示：可以在画架上作画，再把作品挂到墙上。",
    "The valley is restored!": "山谷重建完成！",
    "Harvest Fair: Best in Show": "丰收展：最佳展品",
    "EGG HUNT!": "寻蛋比赛！",
    "Egg Hunt called off": "寻蛋比赛已取消",
    "Back at the town stall, you can start again": "回到镇上的节日摊位即可重新开始。",
    "Lantern Night": "花灯之夜",
    "Your lanterns drift up together. +250g": "两盏灯笼一同升起。获得 250 金币。",
    "More lanterns float over the sea...": "更多灯笼飘过海面……",
    "Flower Festival today!": "今天是花卉节！",
    "Summer Luau today!": "今天是夏日海滩宴会！",
    "Harvest Fair today!": "今天是丰收展！",
    "Star Festival: Lantern Night": "星空节：花灯之夜",
    "New faces in the valley!": "山谷里来了新朋友！",
    "Meet the neighbours!": "去认识一下邻居吧！",
    "The Restoration Board is up!": "重建公告板已经设好了！",
    "Bring goods to the board in the town square to restore the valley": "把物资送到小镇广场的公告板，帮助重建山谷。",
    "The two bells ring together... Harmony!": "双钟同时鸣响，获得和鸣祝福！",
    "A rainbow after the rain - make a wish together!": "雨后出现了彩虹，一起许个愿吧！",
    "They say a promise made together under the old tree lasts forever...": "听说在老树下共同许下的约定会一直有效……",
    "Careful -- molten lava pools burn!": "小心，熔岩会灼伤你！",
    "You renew today's promise under the tree. <3": "你们在树下再次许下了今天的约定。",
    "Quality fertilizer: chance of a double harvest!": "已施优质肥料，有机会获得双倍收成！",
    "Made together! +1": "默契合作！额外获得 1 份",
    "The bees are busy...": "蜜蜂正在忙着采蜜……",
    "Needs a fruit or vegetable": "需要水果或蔬菜",
    "Needs a crop, wild fruit or honey": "需要作物、野果或蜂蜜",
    "Needs milk or goat milk": "需要牛奶或羊奶",
    "Needs an egg or duck egg": "需要鸡蛋或鸭蛋",
    "Large! x2": "双份产物！",
    "Loved by you both!": "双人抚摸加成！",
    "+Affection": "好感提高",
    "Quality x2!": "优质肥料：双倍收成！",
    "Pick up machine": "收回机器",
    "Bees at work...": "蜜蜂正在采蜜……",
}


# Catalogued achievement names are display labels, not save keys or LAN IDs.
_ACHIEVEMENTS = {
    "first_harvest": "初次丰收", "harvest_50": "茁壮成长", "harvest_250": "丰收大师",
    "first_fish": "初次垂钓", "fish_25": "钓鱼好手", "legendary_fish": "深水传说",
    "depth_10": "初探矿洞", "depth_20": "深渊行者", "depth_30": "失落王国",
    "boss_slime_king": "击败史莱姆王", "boss_rock_titan": "击倒岩石巨人",
    "boss_void_overlord": "征服虚空", "boss_abyss_wyrm": "深渊猎龙人",
    "boss_ruin_colossus": "击破遗迹巨像", "kills_100": "怪物猎人",
    "first_gem": "晶光闪闪", "all_gems": "宝石收藏家", "first_bomb": "爆破行家",
    "master_smith": "铸造大师", "cooked_5": "家庭大厨", "friend_5": "好朋友",
    "friend_10": "挚友", "partner_gifts": "心意相赠", "emotes_20": "表情达人",
    "first_artisan": "初露手艺", "artisan_50": "农场工坊",
    "first_bundle": "齐心重建", "valley_restored": "山谷焕新",
    "festival_won": "节日冠军", "festival_all": "节日之星",
    "mist_run": "走进迷雾", "mist_tower": "钟楼守望者",
    "mist_zombies": "清扫僵尸", "boss_bell_keeper": "让钟声停下",
    "gold_1k": "攒些零花", "gold_10k": "生意兴隆", "gold_100k": "农场大亨",
}


@lru_cache(maxsize=1)
def _achievement_titles():
    from .progress import ACH

    return {data["title"]: _ACHIEVEMENTS[key] for key, data in ACH.items()
            if key in _ACHIEVEMENTS}


def _achievement_reward(match):
    title = _achievement_titles().get(match[2])
    if not title:
        return None
    lead = "解锁成就：" if match[1] else ""
    return f"{lead}{title}（+{match[3]} 金币）"


def _item(label):
    from .local_text import item_name

    return item_name(label.lower().replace(" ", "_"), label)


def _animal(label):
    from .local_text import animal_name

    return animal_name(label.lower(), label)


def _machine(label):
    from .local_text import item_name
    from .systems.artisan_system import MACHINES

    return next((item_name(key) for key, spec in MACHINES.items()
                 if spec["label"] == label), label)


def _good(label, fallback=None):
    from .local_text import item_name
    from .systems.artisan_system import GOODS

    # Generated labels do not necessarily resemble IDs: Melon Jam is jam_melon.
    return next((item_name(key, label) for key, spec in GOODS.items()
                 if spec["label"] == label), fallback)


def _duration(value):
    if value == "tomorrow":
        return "明天"
    remain = value.removeprefix("in ")
    if remain.endswith(" days"):
        return f"{remain[:-5]} 天后"
    if "h " in remain:
        hours, minutes = remain.removesuffix("m").split("h ")
        return f"{hours} 小时 {int(minutes)} 分钟后"
    if remain.endswith("h"):
        return f"约 {remain[1:-1]} 小时后" if remain.startswith("~") else f"{remain[:-1]} 小时后"
    return f"{remain[:-1]} 分钟后"


_INPUTS = {
    "a fruit or vegetable": "水果或蔬菜",
    "a crop, wild fruit or honey": "作物、野果或蜂蜜",
    "milk or goat milk": "牛奶或羊奶",
    "an egg or duck egg": "鸡蛋或鸭蛋",
}


def _placed_machine(match):
    machine, material = match.groups()
    return f"已放置{_machine(machine)}。手持{_INPUTS.get(material, material)}，面向它按使用键。"


def _collector(match):
    summary, large = match.groups()
    parts = [piece.split(" ", 1) for piece in summary.split(", ")]
    if not all(len(p) == 2 and p[0].isascii() and p[0].isdecimal() for p in parts):
        return None
    names = "、".join(f"{_item(item)} ×{quantity}" for quantity, item in parts)
    return f"收集器已收取：{names}。" + (f"双份加成额外获得 {large} 份。" if large else "")


def _ready_product(match):
    name = _good(match[1])
    return f"{name} · {_duration(match[2])}可取" if name else None


def _machine_status(match):
    name = _good(match[1])
    if not name:
        return None
    remain = match[2]
    until = "tomorrow" if remain == "ready tomorrow" else "in " + remain.removesuffix(" left")
    return f"{name} · {_duration(until)}可取"


def _machine_action(match):
    name = _good(match[2])
    return f"{'收取' if match[1] == 'Collect' else '投料制作'}：{name}" if name else None


def _added_product(match):
    name = _good(match[2])
    return f"{name} +{match[1]}" if name else None


_TIME = r"(tomorrow|in (?:\d+ days|\d+h \d{2}m|\d+m|~?\d+h))"
_LIVESTOCK = r"(Chicken|Duck|Sheep|Cow|Goat)"
# Match the entire schema produced by the game. Names and unknown player-authored
# text are not globally translated. Keep regexes separate from save/LAN formats.
_DYNAMIC = tuple((re.compile(pattern), render) for pattern, render in (
    (r"Say hi to everyone in town\. New friends appear in Journal \(([^()]{1,20})\) > Friends",
     lambda m: f"跟镇上的居民打个招呼。打开日志（{m[1]}），在「好友」页查看新朋友。"),
    (r"Fah, Grandpa Somchai, Kai and Luna have moved in\. See Journal \(([^()]{1,20})\) > Friends",
     lambda m: f"Fah、Somchai 爷爷、Kai 和 Luna 搬来了。打开日志（{m[1]}）查看「好友」。"),
    (r"Find (\d+) eggs around town in 60 seconds!",
     lambda m: f"在 60 秒内到镇上找到 {m[1]} 枚彩蛋！"),
    (r"(\d+) from earlier play - see Journal \(J\)",
     lambda m: f"补记了 {m[1]} 项以往成就，可在日志查看。"),
    (r"(\d+) achievements? from earlier play recorded in the Journal \(no reward\)\.",
     lambda m: f"日志已补记 {m[1]} 项以往成就，不重复发放奖励。"),
    (r"(Achievement unlocked! )?(.+?) {1,2}\(\+(\d+)g\)", _achievement_reward),
    (r"Your artisan machines finished (\d+) batch(?:es)? overnight!",
     lambda m: f"加工机器昨夜完成了 {m[1]} 批产品。"),
    (r"Placed a (.+?)\. Face it and press Action holding (.+?)\.", _placed_machine),
    (r"Picked up the (.+?)\.", lambda m: f"已收回{_machine(m[1])}。"),
    (r"(.+?) put (.+?) in the (.+?): (.+?) ready " + _TIME + r"\.",
     lambda m: f"{m[1]}把{_item(m[2])}放进{_machine(m[3])}，{_duration(m[5])}可取{_good(m[4], m[4])}。"),
    (r"(.+?) collected (\d+) (.+?) from the (.+?)\.",
     lambda m: f"{m[1]}从{_machine(m[4])}收取了{_good(m[3], m[3])} ×{m[2]}。"),
    (r"(.+?)  -  sells for (\d+)g", lambda m: f"{_good(m[1], m[1])}，售价 {m[2]} 金币"),
    (r"(.+?): (ready tomorrow|\d+ days left|\d+h \d{2}m left|\d+m left)", _machine_status),
    (r"(Collect|Fill)[: ] ?(.+?)(?:!)?", _machine_action),
    (r"(.+?) " + _TIME, _ready_product),
    (r"\+(\d+) (.+)", _added_product),
    (r"\+(\d+)g", lambda m: f"+{m[1]} 金币"),
    (r"Collected (\d+) (.+?) from the " + _LIVESTOCK + r"!",
     lambda m: f"从{_animal(m[3])}身上收取了{_item(m[2])} ×{m[1]}。"),
    (_LIVESTOCK + r" loves you!", lambda m: f"{_animal(m[1])}更喜欢你了！"),
    (r"(\d+)/5 hearts(  -  more large produce)?",
     lambda m: f"好感 {m[1]} / 5 心" + ("，更容易收获双份产物" if m[2] else "")),
    (r"The " + _LIVESTOCK + r" is loved by you both today! \(bonus affection\)",
     lambda m: f"你们今天都摸了摸{_animal(m[1])}，额外提高了好感！"),
    (r"(.+?) pets the " + _LIVESTOCK + r"\. It looks happy! \((\d+\.\d+)/5 hearts\)",
     lambda m: f"{m[1]}摸了摸{_animal(m[2])}，它看起来很开心！（好感 {m[3]} / 5 心）"),
    (r"The " + _LIVESTOCK + r" nuzzles (.+?)\. \(already petted today\)",
     lambda m: f"{_animal(m[1])}蹭了蹭{m[2]}。（今天已抚摸过）"),
    (r"Auto-Collector gathered (.+?) from your animals!(?: \((\d+) large!\))?",
     _collector),
))


@lru_cache(maxsize=512)
def display_hint(message):
    if not message:
        return message
    if message in _TEXT:
        return _TEXT[message]
    for pattern, render in _DYNAMIC:
        if match := pattern.fullmatch(message):
            return render(match) or message
    return message
