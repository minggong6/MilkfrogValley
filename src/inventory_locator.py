"""Read-only inventory index: locate stacks without filtering or moving slots."""

from .cooking import FOODS
from .crops import CROPS
from .fishing import FISH_DATA
from .loot import MATERIALS

ALL = "全部"
CATEGORIES = (ALL, "工具", "种子", "作物", "鱼获", "料理", "材料", "其他")


def category(entry):
    kind, key = entry
    if kind == "tool":
        return "工具"
    if key.startswith("seed:"):
        return "种子"
    if key in CROPS:
        return "作物"
    if key in FISH_DATA:
        return "鱼获"
    if key in FOODS:
        return "料理"
    if key in MATERIALS:
        return "材料"
    return "其他"


def positions(hot, backpack):
    """Return real (region, index) pairs in the same order as the two grids."""
    groups = {kind: [] for kind in CATEGORIES}
    for region, entries in (("hot", hot), ("bp", backpack)):
        for i, entry in enumerate(entries):
            position = (region, i)
            groups[ALL].append(position)
            groups[category(entry)].append(position)
    return groups
