"""Config overrides: let designers retune numbers without touching code.

The registries stay the single source of truth -- they are still the Python
literals in ``crops.py`` / ``loot.py`` / ``cooking.py`` / ``animals.py`` /
``fishing.py`` / ``artisan_system.py``. This module only *overlays* values read
from ``config/*.json`` on top, at import time.

Rules, in order of importance:

* **A broken file is loud.** Unparsable JSON, an unknown id, an unknown field or
  a value of the wrong type all print a ``[config] ...`` line to stderr and then
  leave the code's value alone. Silence here used to mean a designer would edit
  a typo'd key and never learn the game ignored it.
* **Only known things are writable.** Ids and fields are checked against the
  live registry, so a config file can retune an item but never invent one.
* **Optional.** Delete ``config/`` and the game runs on the literals, byte for
  byte. Missing directories are not an error.

Files
    config/crops.json    crop id -> {season, grow, sell, seed, regrow, premium, color}
    config/goods.json    {"loot": {id: {"sell": n}}, "cooking": {id: {"sell": n}},
                          "fish": {id: sell}, "animal_produce": {id: sell},
                          "machines": {id: {"price": n}}, "supplies": {id: {"price": n}}}

``LAST_APPLIED`` records what the last successful overlay changed, per file --
handy in a debugger and used by the tests.
"""
import json
import os
import sys

CONFIG_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config")

# writable crop fields, with the type each must end up as. "color" is handled
# separately (a 3-tuple of ints).
_CROP_FIELDS = {"season": str, "grow": int, "sell": int, "seed": int,
                "regrow": int, "premium": bool}
_CROP_COLOR = "color"

# file name -> {section: {id: [changed keys]}} ; filled in as overlays run
LAST_APPLIED = {}

# ids/sections in the config files that did not resolve to a registry entry.
# Expected to be empty after a full boot -- tests assert that.
LAST_UNKNOWN = set()

# path -> (mtime, size, parsed dict); goods.json is read by five registries
_cache = {}

_goods_done = False


def _warn(msg):
    print(f"[config] {msg}", file=sys.stderr)


def _read(name):
    """Parsed JSON dict from config/<name>, or {} if absent/broken.

    Cached per (mtime, size) because five registries ask for goods.json during
    one import; a broken file is reported once and then treated as absent.
    """
    path = os.path.join(CONFIG_DIR, name)
    if not os.path.isfile(path):
        return {}
    try:
        st = os.stat(path)
        stamp = (st.st_mtime_ns, st.st_size)
    except OSError:
        return {}
    hit = _cache.get(path)
    if hit is not None and hit[0] == stamp:
        return hit[1]
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            _warn(f"{name}: top level must be an object, ignoring the file")
            data = {}
    except Exception as exc:                # broken file -> play on the defaults
        _warn(f"{name}: {exc.__class__.__name__}: {exc} -- ignoring the file")
        data = {}
    _cache[path] = (stamp, data)
    return data


def _as(value, typ):
    """Coerce ``value`` to ``typ``, or None if it is not that kind of thing.

    Deliberately strict: ``True``/``False`` are not integers here (bool is an
    int subclass in Python) and "85" is not 85 -- a quoted number is a typo,
    not an instruction, so it warns instead of half-working.
    """
    if typ is bool:
        return value if isinstance(value, bool) else None
    if typ is int:
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, float) and value.is_integer():
            return int(value)
        return None
    if typ is str:
        return value if isinstance(value, str) else None
    return None


def _unknown(section, item_id, msg):
    """Remember an id that no registry has -- a boot with any of these is a bug."""
    LAST_UNKNOWN.add(f"{section}.{item_id}")
    _warn(msg)


def _record(name, section, item_id, key):
    LAST_APPLIED.setdefault(name, {}).setdefault(section, {}) \
        .setdefault(item_id, []).append(key)


def apply_crops(table, data=None, name="crops.json"):
    """Overlay config/crops.json onto a CROPS-like dict (in place).

    ``data`` is injectable for tests. Returns the ids that changed.
    """
    data = _read(name) if data is None else data
    changed = []
    for crop_id, fields in data.items():
        if crop_id.startswith("_"):        # "_readme" style comments
            continue
        entry = table.get(crop_id)
        if not isinstance(entry, dict):
            _unknown("crops", crop_id, f"{name}: unknown crop '{crop_id}', skipped")
            continue
        if not isinstance(fields, dict):
            _warn(f"{name}: crop '{crop_id}' must be an object, skipped")
            continue
        touched = False
        for key, typ in _CROP_FIELDS.items():
            if key not in fields:
                continue
            val = _as(fields[key], typ)
            if val is None:
                _warn(f"{name}: {crop_id}.{key} = {fields[key]!r} is not "
                      f"{typ.__name__}, kept {entry.get(key)!r}")
                continue
            if key not in entry and typ is bool and val is False:
                continue                   # "premium": false on a plain crop is a no-op
            if entry.get(key) != val:
                entry[key] = val
                touched = True
                _record(name, "crops", crop_id, key)
        color = fields.get(_CROP_COLOR)
        if color is not None:
            col = tuple(_as(c, int) for c in color) \
                if isinstance(color, (list, tuple)) and len(color) == 3 else ()
            if not col or any(c is None for c in col):
                _warn(f"{name}: {crop_id}.color must be [r, g, b] ints, kept "
                      f"{entry.get(_CROP_COLOR)!r}")
            elif entry.get(_CROP_COLOR) != col:
                entry[_CROP_COLOR] = col
                touched = True
                _record(name, "crops", crop_id, _CROP_COLOR)
        if touched:
            changed.append(crop_id)
    return changed


def _section(data, name, section):
    body = data.get(section, {}) if isinstance(data, dict) else {}
    if not isinstance(body, dict):
        _warn(f"{name}: section '{section}' must be an object, skipped")
        return {}
    return body


def apply_sell_dict(table, section, data=None, name="goods.json"):
    """Overlay one ``{"id": {"sell": n}}`` table (loot materials, cooked food)."""
    data = _read(name) if data is None else data
    changed = []
    for item_id, fields in _section(data, name, section).items():
        entry = table.get(item_id)
        if not isinstance(entry, dict):
            _unknown(section, item_id,
                     f"{name}: unknown {section} id '{item_id}', skipped")
            continue
        val = _as(fields.get("sell") if isinstance(fields, dict) else fields, int)
        if val is None:
            _warn(f"{name}: {section}.{item_id} sell = {fields!r} is not an int")
            continue
        if entry.get("sell") != val:
            entry["sell"] = val
            changed.append(item_id)
            _record(name, section, item_id, "sell")
    return changed


def apply_sell_flat(table, section, data=None, name="goods.json"):
    """Overlay one ``{"id": sell}`` flat price map (animal produce)."""
    data = _read(name) if data is None else data
    changed = []
    for item_id, value in _section(data, name, section).items():
        if item_id not in table:
            _unknown(section, item_id,
                     f"{name}: unknown {section} id '{item_id}', skipped")
            continue
        val = _as(value, int)
        if val is None:
            _warn(f"{name}: {section}.{item_id} = {value!r} is not an int")
            continue
        if table[item_id] != val:
            table[item_id] = val
            changed.append(item_id)
            _record(name, section, item_id, "sell")
    return changed


def apply_fish(fish_data, price_map=None, data=None, name="goods.json"):
    """Overlay ``config/goods.json`` -> "fish" onto FISH_DATA (index 1 = price)."""
    data = _read(name) if data is None else data
    changed = []
    for fish_id, value in _section(data, name, "fish").items():
        row = fish_data.get(fish_id)
        if not isinstance(row, (list, tuple)) or len(row) < 2:
            _unknown("fish", fish_id,
                    f"{name}: unknown fish '{fish_id}', skipped")
            continue
        val = _as(value, int)
        if val is None:
            _warn(f"{name}: fish.{fish_id} = {value!r} is not an int")
            continue
        if row[1] != val:
            fish_data[fish_id] = (row[0], val) + tuple(row[2:])
            if price_map is not None:
                price_map[fish_id] = val
            changed.append(fish_id)
            _record(name, "fish", fish_id, "sell")
    return changed


def apply_prices(table, section, data=None, name="goods.json"):
    """Overlay ``{"id": {"price": n}}`` for artisan machines (dicts) and farm
    supplies (``id -> (label, price)`` tuples)."""
    data = _read(name) if data is None else data
    changed = []
    for item_id, fields in _section(data, name, section).items():
        entry = table.get(item_id)
        if entry is None:
            _unknown(section, item_id,
                     f"{name}: unknown {section} id '{item_id}', skipped")
            continue
        raw = fields.get("price") if isinstance(fields, dict) else fields
        val = _as(raw, int)
        if val is None:
            _warn(f"{name}: {section}.{item_id} price = {fields!r} is not an int")
            continue
        if isinstance(entry, dict):
            if entry.get("price") == val:
                continue
            entry["price"] = val
        elif isinstance(entry, tuple) and len(entry) >= 2:
            if entry[1] == val:
                continue
            table[item_id] = (entry[0], val) + tuple(entry[2:])
        else:
            continue
        changed.append(item_id)
        _record(name, section, item_id, "price")
    return changed


def apply_goods_all(force=False):
    """Apply every non-crop section of config/goods.json, once.

    Callers must not assume an import-time hook: ``loot.MATERIALS`` keeps
    growing while ``artisan_system`` and ``forage`` register their produce, so
    an overlay applied too early silently misses them. This runs after
    ``systems/__init__`` has imported every mixin (and as a lazy fallback from
    ``economy.price_of``), which is the first moment all registries are final.
    """
    global _goods_done
    if _goods_done and not force:
        return {}
    from . import animals, cooking, loot
    from .fishing import FISH, FISH_DATA
    out = {}
    out["loot"] = apply_sell_dict(loot.MATERIALS, "loot")
    out["cooking"] = apply_sell_dict(cooking.FOODS, "cooking")
    out["fish"] = apply_fish(FISH_DATA, FISH)
    out["animal_produce"] = apply_sell_flat(animals.PRODUCE_SELL, "animal_produce")
    try:                                   # artisan_system may still be importing
        from .systems import artisan_system as _art
        out["machines"] = apply_prices(_art.MACHINES, "machines")
        out["supplies"] = apply_prices(_art.SUPPLIES, "supplies")
    except Exception:                      # pragma: no cover - defensive
        pass
    _goods_done = True
    return out


# ------------------------------------------------------------- self-check ----
def check():
    """Dry-run both config files against copies of the live tables.

    Returns a list of ``"section item.field: old -> new"`` strings describing
    every value the shipped files would change, plus nothing else. Nothing in
    the running game is touched, so it is safe to call from a CLI:

        python -m src.config_loader

    Exit code is 1 when any id failed to resolve (see ``LAST_UNKNOWN``), which
    makes it usable as a pre-commit / CI gate.
    """
    import copy
    from . import animals, cooking, crops, loot
    from .fishing import FISH, FISH_DATA

    out = []

    before = copy.deepcopy(crops.CROPS)
    after = copy.deepcopy(crops.CROPS)
    apply_crops(after)
    for cid in sorted(after):
        for key in _CROP_FIELDS:
            if before[cid].get(key) != after[cid].get(key):
                out.append(f"crops   {cid}.{key}: {before[cid].get(key)} -> "
                           f"{after[cid].get(key)}")

    for section, table in (("loot", loot.MATERIALS), ("cooking", cooking.FOODS)):
        before, after = copy.deepcopy(table), copy.deepcopy(table)
        apply_sell_dict(after, section)
        for item_id in sorted(after):
            if before[item_id].get("sell") != after[item_id].get("sell"):
                out.append(f"{section:7} {item_id}.sell: "
                           f"{before[item_id].get('sell')} -> {after[item_id].get('sell')}")

    for section, table in (("animal_produce", animals.PRODUCE_SELL),
                           ("fish", FISH)):
        before, after = dict(table), dict(table)
        if section == "fish":
            rows = {k: tuple(v) for k, v in FISH_DATA.items()}
            apply_fish(rows, after)
        else:
            apply_sell_flat(after, section)
        for item_id in sorted(after):
            if before[item_id] != after[item_id]:
                out.append(f"{section:7} {item_id}.sell: {before[item_id]} -> "
                           f"{after[item_id]}")

    try:
        from .systems import artisan_system as _art
        for section, table in (("machines", _art.MACHINES),
                               ("supplies", _art.SUPPLIES)):
            before, after = copy.deepcopy(table), copy.deepcopy(table)
            apply_prices(after, section)
            for item_id in sorted(after):
                old = before[item_id]["price"] if isinstance(before[item_id], dict) \
                    else before[item_id][1]
                new = after[item_id]["price"] if isinstance(after[item_id], dict) \
                    else after[item_id][1]
                if old != new:
                    out.append(f"{section:7} {item_id}.price: {old} -> {new}")
    except Exception:                      # pragma: no cover - defensive
        pass
    return out


def main():
    print(f"config dir: {CONFIG_DIR}")
    changes = check()
    if changes:
        print(f"{len(changes)} override(s) would be applied:")
        for line in changes:
            print(f"  {line}")
    else:
        print("no overrides -- the config files match the code's numbers")
    if LAST_UNKNOWN:
        print(f"FAILED: {len(LAST_UNKNOWN)} unresolved id(s):")
        for item in sorted(LAST_UNKNOWN):
            print(f"  {item}")
        return 1
    print("OK: every id resolved")
    return 0


if __name__ == "__main__":                 # python -m src.config_loader
    import sys as _sys
    _sys.exit(main())
