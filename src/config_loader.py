"""Config overrides: let designers retune numbers without touching code.

The registries stay the single source of truth -- they are still the Python
literals in ``crops.py`` / ``loot.py`` / ``cooking.py`` / ``animals.py`` /
``fishing.py`` / ``artisan_system.py``. This module only *overlays* values read
from ``config/*.json`` on top, at import time, and it is deliberately paranoid:

* a missing file -> nothing happens (the shipped game runs on the defaults)
* an unknown id in the file -> ignored
* a bad type / unparsable JSON -> that file is ignored entirely
* only the keys listed below are writable -- nothing can inject new items

So ``config/`` is a tuning surface, not a second data source: delete the folder
and you are back to the code's numbers, byte for byte.

Files
    config/crops.json    crop id -> {season, grow, sell, seed, regrow, premium}
    config/goods.json    {"loot": {id: sell}, "cooking": {id: sell},
                          "fish": {id: sell}, "animal_produce": {id: sell},
                          "machines": {id: price}, "supplies": {id: price}}
"""
import json
import os

CONFIG_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config")

# writable keys per crop, with the type each must end up as
_CROP_FIELDS = {"season": str, "grow": int, "sell": int, "seed": int,
                "regrow": int, "premium": bool}
_CROP_COLOR = "color"


def _read(name):
    """Parsed JSON dict from config/<name>, or {} if absent/broken."""
    path = os.path.join(CONFIG_DIR, name)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:                       # broken file = play on the defaults
        return {}


def _as(value, typ):
    """Coerce to ``typ``; None if it cannot be done without surprises."""
    try:
        if typ is bool:
            return bool(value)
        if typ is int:
            return int(value)
        if typ is str:
            return str(value)
        return typ(value)
    except (TypeError, ValueError):
        return None


def apply_crops(table, data=None):
    """Overlay config/crops.json onto a CROPS-like dict (in place).

    ``data`` is injectable for tests. Returns the ids that changed.
    """
    data = _read("crops.json") if data is None else data
    changed = []
    for crop_id, fields in data.items():
        entry = table.get(crop_id)
        if not isinstance(entry, dict) or not isinstance(fields, dict):
            continue
        touched = False
        for key, typ in _CROP_FIELDS.items():
            if key not in fields:
                continue
            val = _as(fields[key], typ)
            if val is None:
                continue
            if entry.get(key) != val:
                entry[key] = val
                touched = True
        color = fields.get(_CROP_COLOR)
        if isinstance(color, (list, tuple)) and len(color) == 3:
            col = tuple(_as(c, int) for c in color)
            if all(c is not None for c in col) and entry.get(_CROP_COLOR) != col:
                entry[_CROP_COLOR] = col
                touched = True
        if touched:
            changed.append(crop_id)
    return changed


def apply_sell_dict(table, section, data=None):
    """Overlay one ``{"id": {"sell": n}}`` table (loot materials, cooked food)."""
    data = _read("goods.json") if data is None else data
    section = data.get(section, {}) if isinstance(data, dict) else {}
    changed = []
    for item_id, fields in section.items():
        entry = table.get(item_id)
        if not isinstance(entry, dict) or not isinstance(fields, dict):
            continue
        val = _as(fields.get("sell"), int)
        if val is not None and entry.get("sell") != val:
            entry["sell"] = val
            changed.append(item_id)
    return changed


def apply_sell_flat(table, section, data=None):
    """Overlay one ``{"id": sell}`` flat price map (animal produce)."""
    data = _read("goods.json") if data is None else data
    section = data.get(section, {}) if isinstance(data, dict) else {}
    changed = []
    for item_id, value in section.items():
        if item_id not in table:
            continue
        val = _as(value, int)
        if val is not None and table[item_id] != val:
            table[item_id] = val
            changed.append(item_id)
    return changed


def apply_fish(fish_data, price_map=None, data=None):
    """Overlay ``config/goods.json`` -> "fish" onto FISH_DATA (index 1 = price)."""
    data = _read("goods.json") if data is None else data
    section = data.get("fish", {}) if isinstance(data, dict) else {}
    changed = []
    for fish_id, value in section.items():
        row = fish_data.get(fish_id)
        if not isinstance(row, (list, tuple)) or len(row) < 2:
            continue
        val = _as(value, int)
        if val is not None and row[1] != val:
            fish_data[fish_id] = (row[0], val) + tuple(row[2:])
            if price_map is not None:
                price_map[fish_id] = val
            changed.append(fish_id)
    return changed


def apply_prices(table, section, data=None):
    """Overlay ``{"id": {"price": n}}`` for artisan machines (dict) and farm
    supplies (``id -> (label, price)`` tuples)."""
    data = _read("goods.json") if data is None else data
    section = data.get(section, {}) if isinstance(data, dict) else {}
    changed = []
    for item_id, fields in section.items():
        entry = table.get(item_id)
        val = None
        if isinstance(fields, dict):
            val = _as(fields.get("price"), int)
        else:
            val = _as(fields, int)
        if val is None or entry is None:
            continue
        if isinstance(entry, dict):
            if entry.get("price") != val:
                entry["price"] = val
                changed.append(item_id)
        elif isinstance(entry, tuple) and len(entry) >= 2:
            if entry[1] != val:
                table[item_id] = (entry[0], val) + tuple(entry[2:])
                changed.append(item_id)
    return changed
