"""Farming rules: till / plant / water / harvest / daily growth.

Owner: Farming & Economy (member 2). This is the **rules layer** for
``crops.py``'s data: it never imports ``pygame``, ``assets`` or ``ui``
(``assets`` imports ``crops``, so importing it here would close an import
cycle). Every function returns plain data and does not draw, play sound or emit
events -- ``systems/actions_system.py`` and ``game.py`` keep those and only
call in here. That makes the whole farming loop unit-testable headlessly.

State lives on the ``World`` object (single source of truth, unchanged):

    world.tilled   set[(area, gx, gy)]        hoed soil
    world.watered  set[(area, gx, gy)]        watered today
    world.crops    dict[(area, gx, gy)] -> crops.Crop
    world.farm_objects  dict[(gx, gy)] -> item id     (sprinklers, machines...)

Public API
    can_till(world, area, gx, gy)            -> bool
    till(world, area, cells)                 -> [(gx, gy), ...]   tilled now
    can_plant(world, season, area, gx, gy, crop) -> "ok" | reason
    plant(world, season, area, gx, gy, crop) -> "ok" | reason
    water(world, cells, area)                -> [(gx, gy), ...]   watered now
    harvest(world, inv, area, gx, gy, ...)   -> dict | None
    advance_day(world, will_rain, sprinklers) -> None
    SPRINKLER_AREA                           -> {item id: ((dx, dy), ...)}

Ordering contracts (do not "tidy" these):
  * ``advance_day`` must run crops -> clear watered -> rain -> sprinklers.
    Reordering makes every crop grow a day fast or slow.
  * ``harvest`` calls ``on_harvest`` *before* deleting the crop, because the
    quality-fertilizer bonus in ``systems/artisan_system.py`` looks the crop up
    again by tile while handling the ``harvest`` event.
"""
import random

from .crops import CROPS, VALLEY, Crop
from .settings import AREA_FARM
from .world import GRASS, GRASS2, DIRT, PATH

# soil a hoe may turn over (farm only)
TILLABLE = (GRASS, GRASS2, DIRT, PATH)

# sprinklers water their neighbours each morning; basic = 4 orthogonal tiles,
# premium ("sprinkler2") = the full 3x3 block around it
SPRINKLER_AREA = {
    "sprinkler": ((1, 0), (-1, 0), (0, 1), (0, -1)),
    "sprinkler2": tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                        if (dx, dy) != (0, 0)),
}


# ---------------------------------------------------------------- tilling ----
def can_till(world, area, gx, gy):
    """True if a hoe swing may turn this tile into soil right now."""
    if area.name != AREA_FARM:
        return False
    if area.tile(gx, gy) not in TILLABLE:
        return False
    if area.is_solid(gx, gy):
        return False
    return (area.name, gx, gy) not in world.tilled


def till(world, area, cells):
    """Turn every eligible tile in ``cells`` (an ``_aoe_cells`` result).

    Returns the tiles actually tilled, so the caller can dust/animate exactly
    those and only play the sound when the list is non-empty.
    """
    out = []
    for gx, gy in cells:
        if can_till(world, area, gx, gy):
            world.tilled.add((area.name, gx, gy))
            out.append((gx, gy))
    return out


# ------------------------------------------------------------- planting -----
def can_plant(world, season, area_name, gx, gy, crop_name):
    """Why a seed can (not) go into this tile.

    Status codes: ``"ok"`` | ``"not_tilled"`` (untilled *or* already occupied)
    | ``"wrong_season"`` | ``"unknown_crop"``. The last one exists so a bogus
    seed id (content bug, modded item, stale save) reports instead of raising
    ``KeyError`` in the middle of an interaction.

    Crops listed in ``crops.VALLEY`` (the local content table in data/crops.json)
    are the exception to the season rule: they are sowable all year round.
    """
    data = CROPS.get(crop_name)
    if data is None:
        return "unknown_crop"
    key = (area_name, gx, gy)
    if key not in world.tilled or key in world.crops:
        return "not_tilled"
    if crop_name not in VALLEY and data["season"] != season:
        return "wrong_season"
    return "ok"


def plant(world, season, area_name, gx, gy, crop_name, soaked=False):
    """Sow ``crop_name``; returns the same status codes as :func:`can_plant`.

    ``soaked`` says the soil is already wet (it was watered before sowing, or it
    is raining). The new crop then starts the day watered instead of waiting for
    a second pass with the can.
    """
    status = can_plant(world, season, area_name, gx, gy, crop_name)
    if status != "ok":
        return status
    key = (area_name, gx, gy)
    world.crops[key] = Crop(crop_name)
    if soaked:
        _soak(world, key)
    return "ok"


# ------------------------------------------------------------- watering -----
def _soak(world, key):
    """Mark one tilled tile as watered for today, and its crop if it has one.

    The single place that knows what "watered" means -- a watering can, rain and
    a sprinkler must not be able to drift apart.
    """
    world.watered.add(key)
    crop = world.crops.get(key)
    if crop is not None:
        crop.watered = True


def water(world, cells, area_name):
    """Water every tilled tile in ``cells``. Returns the tiles watered now."""
    out = []
    for gx, gy in cells:
        key = (area_name, gx, gy)
        if key in world.tilled:
            _soak(world, key)
            out.append((gx, gy))
    return out


# ------------------------------------------------------------ harvesting -----
def harvest(world, inv, area_name, gx, gy, fortune=None, rng=None, on_harvest=None):
    """Pick a ripe crop in front of the player and put it in ``inv``.

    ``fortune`` is the day's temple fortune ("lucky" / "unlucky" / None) and
    keeps its original odds: lucky -> 50% chance of x2, unlucky -> 25% chance
    of nothing. ``on_harvest(item, qty)`` is called between adding to the bag
    and deleting the crop (see the module docstring).

    Returns ``None`` if there is nothing ripe there, else::

        {"item", "qty", "note", "flag", "removed", "color"}

    ``flag`` is "lucky"/"unlucky"/None so the caller can raise the popup, and
    ``note`` is the log suffix (" Bumper crop! (x2)" / " ...but bad luck...").
    """
    key = (area_name, gx, gy)
    crop = world.crops.get(key)
    if crop is None or not crop.ready_to_harvest:
        return None
    roll = rng or random
    name, remove = crop.harvest()
    qty, note, flag = 1, "", None
    if fortune == "lucky" and roll.random() < 0.5:
        qty, note, flag = 2, " Bumper crop! (x2)", "lucky"
    elif fortune == "unlucky" and roll.random() < 0.25:
        qty, note, flag = 0, " ...but bad luck spoiled it!", "unlucky"
    color = crop.data.get("color") or (255, 255, 255)
    if qty:
        inv.add(name, qty)
        if on_harvest is not None:
            on_harvest(name, qty)
    if remove:
        world.crops.pop(key, None)
        world.tilled.discard(key)
    return {"item": name, "qty": qty, "note": note, "flag": flag,
            "removed": remove, "color": color}


# ---------------------------------------------------------- day rollover -----
def advance_day(world, will_rain=False, sprinklers=None):
    """One morning: grow crops, reset watering, then water for the new day.

    ``will_rain`` comes from ``weather.waters(weather)``; ``sprinklers``
    defaults to ``world.farm_objects`` (other objects there are ignored).
    """
    for crop in list(world.crops.values()):
        crop.advance_day()
    world.watered.clear()
    if will_rain:
        for key in list(world.tilled):
            _soak(world, key)
    for (sx, sy), kind in (world.farm_objects if sprinklers is None else sprinklers).items():
        for dx, dy in SPRINKLER_AREA.get(kind, ()):
            key = (AREA_FARM, sx + dx, sy + dy)
            if key in world.tilled:
                _soak(world, key)
