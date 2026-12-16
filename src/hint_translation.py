"""Translate legacy UI notices at presentation, never on the network or disk."""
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
    "The two bells ring together... Harmony!": "双钟同时鸣响，获得和鸣祝福！",
    "A rainbow after the rain - make a wish together!": "雨后出现了彩虹，一起许个愿吧！",
    "They say a promise made together under the old tree lasts forever...": "听说在老树下共同许下的约定会一直有效……",
    "Careful -- molten lava pools burn!": "小心，熔岩会灼伤你！",
    "You renew today's promise under the tree. <3": "你们在树下再次许下了今天的约定。",
}
_EGG_COUNT = re.compile(r"Find (\d+) eggs around town in 60 seconds!")
_OLD_ACHIEVEMENTS = re.compile(r"(\d+) from earlier play - see Journal \(J\)")


def display_hint(message):
    if not message:
        return message
    if message in _TEXT:
        return _TEXT[message]
    if match := _EGG_COUNT.fullmatch(message):
        return f"\u5728 60 \u79d2\u5185\u5230\u9547\u4e0a\u627e\u5230 {match[1]} \u679a\u5f69\u86cb\uff01"
    if match := _OLD_ACHIEVEMENTS.fullmatch(message):
        return f"\u8865\u8bb0\u4e86 {match[1]} \u9879\u4ee5\u5f80\u6210\u5c31\uff0c\u53ef\u5728\u65e5\u5fd7\u67e5\u770b\u3002"
    return message
