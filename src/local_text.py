"""Chinese display labels. Item, animal and packet IDs stay unchanged."""

_ANIMALS = dict(chicken="鸡", duck="鸭", sheep="绵羊", cow="奶牛", goat="山羊")

_ITEMS = {
    "egg": "鸡蛋", "duck_egg": "鸭蛋", "milk": "牛奶", "wool": "羊毛", "goat_milk": "羊奶",
    "copper": "铜矿", "iron": "铁矿", "gold_ore": "金矿", "iridium_ore": "铱矿",
    "slime_goo": "史莱姆黏液", "essence": "怪物精华", "void_essence": "虚空精华",
    "meat": "兽肉", "hide": "兽皮", "pelt": "毛皮", "bomb": "炸弹",
    "mega_bomb": "巨型炸弹", "rope_ladder": "绳梯", "sprinkler": "洒水器",
    "sprinkler2": "高级洒水器", "fertilizer": "肥料", "quality_fertilizer": "优质肥料",
    "machine_preserves_jar": "腌制罐", "machine_keg": "酿造桶",
    "machine_cheese_press": "压奶酪机", "machine_mayo_machine": "蛋黄酱机",
    "machine_bee_house": "蜂箱", "blackberry": "黑莓", "hazelnut": "榛子",
    "mushroom": "蘑菇", "wild_horseradish": "野山葵", "spring_onion": "野葱",
    "fried_egg": "煎蛋", "milk_tea": "奶茶", "veg_stew": "蔬菜炖菜",
    "fish_dinner": "鲜鱼料理", "pumpkin_soup": "南瓜浓汤", "fruit_salad": "水果沙拉",
    "roast_meat": "烤肉", "cheese": "奶酪", "veggie_omelette": "蔬菜煎蛋卷",
    "corn_soup": "玉米浓汤", "steak_plate": "牛排拼盘", "pumpkin_pie": "南瓜派",
    "egg_custard": "蒸蛋羹", "goat_cheese": "羊奶酪", "spicy_curry": "香辣咖喱",
    "lucky_dumplings": "幸运饺子", "miners_pie": "矿工派", "sushi_roll": "寿司卷",
    "farmers_lunch": "农夫午餐", "hero_stew": "勇士炖菜", "yam_porridge": "雪山药粥",
    "honey_tea": "蜂蜜茶", "wild_salad": "野蔬沙拉", "berry_tart": "黑莓挞",
    "hazelnut_cookies": "榛子饼干", "mushroom_soup": "鲜菇浓汤", "loofah_soup": "丝瓜汤",
    "carp": "鲤鱼", "bluegill": "蓝鳃太阳鱼", "sunfish": "太阳鱼", "perch": "河鲈",
    "bass": "黑鲈", "salmon": "鲑鱼", "pike": "狗鱼", "catfish": "鲶鱼", "sturgeon": "鲟鱼",
    "rainbow_trout": "虹鳟", "crimson_bass": "绯红鲈", "glacier_pike": "冰川狗鱼",
    "the_legend": "传说之鱼", "void_eel": "虚空鳗", "phantom_carp": "幻影鲤",
    "unseeing_maw": "无眼巨口鱼", "anchovy": "鳀鱼", "sardine": "沙丁鱼",
    "herring": "鲱鱼", "mackerel": "鲭鱼", "tuna": "金枪鱼", "cod": "鳕鱼",
    "red_snapper": "红鲷", "pufferfish": "河豚", "eel": "鳗鱼", "halibut": "大比目鱼",
    "swordfish": "旗鱼", "coelacanth": "腔棘鱼", "golden_swordfish": "金色旗鱼",
    "abyssal_tuna": "深渊金枪鱼", "kraken_spawn": "海怪幼体",
    "maelstrom_ray": "漩涡鳐", "the_leviathan": "利维坦",
    "bat_wing": "蝙蝠翅", "bone": "骨头", "scrap_iron": "废铁",
    "wire": "金属线", "old_coin": "旧硬币", "gear_scrap": "废齿轮",
    "old_battery": "旧电池", "mutant_herb": "变异草药", "tainted_crystal": "受污晶石",
    "amethyst": "紫水晶", "ruby": "红宝石", "emerald": "绿宝石", "diamond": "钻石",
    "spice_berry": "香浆果", "wild_grape": "野葡萄", "wild_plum": "野李子",
    "crystal_fruit": "水晶果", "wild_leek": "野韭", "morel": "羊肚菌",
    "chanterelle": "鸡油菌", "snow_mushroom": "雪菇", "apple": "苹果", "persimmon": "柿子",
    "cheese_wheel": "圆奶酪", "goat_cheese_wheel": "圆羊奶酪",
    "mayonnaise": "蛋黄酱", "duck_mayonnaise": "鸭蛋蛋黄酱",
    "honey": "蜂蜜", "wildflower_honey": "野花蜜", "mead": "蜂蜜酒",
}


def uses_cjk(text):
    return any("\u3000" <= c <= "\u303f" or "\u3400" <= c <= "\u9fff" for c in str(text))


_ARTISAN_LABELS = {
    "jam": "{name}果酱", "wine": "{name}酒",
    "pickles": "腌{name}", "juice": "{name}汁",
}


def item_name(item_id, fallback=None):
    from .valley import item_name as valley_item_name
    form, sep, source = item_id.partition("_")
    if sep and form in _ARTISAN_LABELS:
        name = valley_item_name(source, _ITEMS.get(source))
        if name:
            return _ARTISAN_LABELS[form].format(name=name)
    return valley_item_name(item_id, _ITEMS.get(item_id, fallback or item_id.replace("_", " ").title()))


def animal_name(kind, fallback=None):
    return _ANIMALS.get(kind, fallback or kind)
