"""Original family portraits for the farmbook, dance stage and dialogue."""
from .character_images import portrait as character_portrait


# Old save keys must remain stable even when a stall changes hands.
RESIDENTS = {
    "mushroom": "dounai", "fish": "naicha", "egg": "naiji", "pea": "niulai",
    "frog": "naibeng", "cat": "naimao", "dumpling": "naizhu", "onion": "naitu_paint",
    "pigeon": "naima", "panda": "naixiong", "squirrel": "naixiang", "acorn": "naixiao",
    "crab": "naiba", "melon": "naiyu", "turnip": "naitu", "cloud": "naishen",
}


def asset_key(key):
    return RESIDENTS[key]


def portrait(key, size=64, t=0.0, mood=0):
    return character_portrait(asset_key(key), size)
