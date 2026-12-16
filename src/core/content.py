"""Local content tables and optional asset overrides."""
import json
from pathlib import Path
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[2]


def read(name):
    return json.loads((ROOT / "data" / (name + ".json")).read_text(encoding="utf-8"))


CROP_DATA = read("crops")
ITEMS = read("items")
QUESTS = read("quests")


@lru_cache(256)
def picture(relative, size=None):
    import pygame as pg
    path = ROOT / "assets" / relative
    if path.is_file():
        try:
            original = pg.image.load(str(path))
            return pg.transform.smoothscale(original, size) if size else original
        except (OSError, pg.error, ValueError):
            pass
    return None
