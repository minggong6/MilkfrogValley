"""Economy: what an item is worth and how a sale settles.

Owner: Farming & Economy (member 2). Pure pricing rules -- no pygame, no UI.
``systems/shop_system.py`` owns the shop *screen* (rows, cursor, sounds) and
calls in here; other systems that need a price call ``price_of`` /
``unit_sell_value`` straight from this module.

**Single source of truth.** ``price_of`` is the only function allowed to decide
a base price, and it reads the registries -- never a literal:

    crops.CROPS[name]["sell"]        fish.FISH_DATA / FISH
    loot.MATERIALS (ores, materials, gems, relics)
    cooking.FOODS                    animals.PRODUCE_SELL
    FLAT_SELL (stone / wood / ores)  artisan goods (registered into loot)

The chain that actually pays out a sale is always::

    base  = price_of(item)                       # registry price
    val   = base * player.skills.crop_value_mult # crops only
    val   = int(val * HOT_MULT)                  # today's hot item only

Both multipliers floor via ``int()`` and the order is fixed (skill first, hot
second). Swapping them changes prices by 1-2g on some items, which players do
notice, so do not "simplify" it.

``bulk_sale_plan`` is the "Sell all" whitelist: seeds, cooked meals (they are
buffs) and keepsakes (relics, gems in KEEP_CATS, machines, tools, bombs,
fertilizer) are never swept up -- they must be sold one at a time on purpose.
"""
import random

from . import animals, config_loader, cooking, loot
from .crops import CROPS
from .fishing import FISH

# Flat sell prices for raw materials -- a FALLBACK only. Every id here is also
# registered in ``loot.MATERIALS``, which is consulted first, so editing these
# numbers has no effect on the game; the values must agree with loot.py and
# ``test_economy`` asserts that. Kept because ``shop_system.SELL`` has always
# been this dict and a few call sites import it by name.
FLAT_SELL = {"stone": 5, "wood": 5, "copper": 60, "iron": 120, "gold_ore": 300}


def _local_item_prices():
    """Sell prices declared by the local content table (data/items.json).

    data/items.json is member 5's content file (naishi / weed / loofah_soup); it
    is the only place those ids are priced, so they are folded into FLAT_SELL --
    which is also what shop_system.SELL exposes -- instead of keeping a second
    table in shop_system. Unreadable file -> empty dict, i.e. those ids simply
    keep their old (unsellable) behaviour.
    """
    try:
        from .core.content import ITEMS
    except Exception:                      # pragma: no cover - defensive
        return {}
    out = {}
    for item_id, spec in ITEMS.items():
        if isinstance(spec, dict) and isinstance(spec.get("sell"), (int, float)):
            out[item_id] = int(spec["sell"])
    return out


for _item_id, _price in _local_item_prices().items():
    FLAT_SELL.setdefault(_item_id, _price)

# Daily market "hot item": one crop / fish / artisan good sells +50% today.
# A single shared dict (shop_system.HOT is the same object) so the LAN/host
# copies never disagree about which item is hot.
HOT = {"item": None}
HOT_MULT = 1.5

# "Sell all" leaves these categories in the bag: trophy / relic / bomb / tool /
# machine / farming (fertilizer, sprinklers) -- see bulk_sale_plan().
KEEP_CATS = ("trophy", "relic", "bomb", "tool", "machine", "farming")


def _artisan_goods():
    """Artisan good table, imported lazily (artisan_system is a systems module
    and must not be imported while the systems package is still initialising)."""
    try:
        from .systems.artisan_system import GOODS, GOOD_SOURCE
        return GOODS, GOOD_SOURCE
    except Exception:                      # pragma: no cover - defensive
        return {}, {}


# ------------------------------------------------------------------ prices ----
_OVERLAY_READY = False


def _ensure_overlay():
    """Apply config/goods.json once (no-op after systems/__init__ did it)."""
    global _OVERLAY_READY
    if _OVERLAY_READY:
        return
    _OVERLAY_READY = True
    config_loader.apply_goods_all()


def price_of(item_id):
    """Base sell price of one unit, straight from the registries (0 = unsellable)."""
    _ensure_overlay()
    if item_id in CROPS:
        return CROPS[item_id]["sell"]
    if item_id in FISH:
        return FISH[item_id]
    if loot.is_material(item_id):          # ores + monster materials
        return loot.sell_value(item_id)
    if cooking.is_food(item_id):           # cooked dishes
        return cooking.sell_value(item_id)
    if item_id in animals.PRODUCE_SELL:    # egg / milk
        return animals.PRODUCE_SELL[item_id]
    if item_id in FLAT_SELL:
        return FLAT_SELL[item_id]
    return 0


def unit_sell_value(player, item_id):
    """What ONE unit pays ``player`` right now: crop skill bonus, then hot item.

    The multiplier is read defensively (``getattr``) because NPC gifting and the
    story/restore paths call in with lightweight stand-ins that have no skills.
    """
    val = price_of(item_id)
    if val > 0 and item_id in CROPS:
        mult = getattr(getattr(player, "skills", None), "crop_value_mult", 1.0)
        val = int(val * mult)
    if val > 0 and item_id == HOT.get("item"):     # the ONE place the hot bonus applies
        val = int(val * HOT_MULT)
    return val


def is_hot(item_id):
    return item_id is not None and item_id == HOT.get("item")


def bulk_sellable(item_id):
    """True if 'Sell all' may sweep ``item_id`` up (value aside)."""
    if item_id.startswith("seed:") or cooking.is_food(item_id):
        return False
    if loot.is_material(item_id) and loot.MATERIALS[item_id].get("cat") in KEEP_CATS:
        return False
    return True


def daily_hot_item(season, day, year):
    """Today's hot item -- deterministic per date so save/load keeps it."""
    crops = sorted(c for c, d in CROPS.items() if d["season"] == season)
    fish = sorted(f for f, v in FISH.items() if 0 < v <= 160)
    goods_tbl, source_of = _artisan_goods()
    # artisan goods made from an in-season crop, or from animals / bees
    goods = sorted(g for g in goods_tbl
                   if source_of.get(g) is None or source_of.get(g) in crops)
    rng = random.Random(f"hot|{year}|{season}|{day}")
    roll = rng.random()
    pool = crops if roll < 0.5 else fish if roll < 0.75 else goods
    pool = pool or crops or fish
    return rng.choice(pool) if pool else None


# ------------------------------------------------------------- settlement -----
def affordable(gold, unit_price, want):
    """How many units buyable: want, gold-capped, at least 1 so the caller can
    still show "Not enough gold!" instead of silently doing nothing."""
    want = max(1, int(want))
    if unit_price <= 0:
        return want, 0
    if gold < unit_price:
        return 1, unit_price
    return max(1, min(want, gold // unit_price)), unit_price


def sell(player, item_id, qty, gold):
    """Sell up to ``qty`` of ``item_id`` out of ``player``'s bag.

    Returns ``(earned, gold_after, qty_sold)``; does not log or emit -- the
    caller plays the sound, writes the message and emits ``item_sold``.
    """
    qty = max(0, min(int(qty), player.inv.count(item_id)))
    unit = unit_sell_value(player, item_id)
    if qty <= 0 or unit <= 0:
        return 0, gold, 0
    earned = unit * qty
    player.inv.remove(item_id, qty)
    return earned, gold + earned, qty


def sell_stack(player, item_id, gold):
    """Sell the whole stack of one item; same return shape as :func:`sell`."""
    return sell(player, item_id, player.inv.count(item_id), gold)


def bulk_sale_plan(player):
    """What "Sell all" would sell, without touching anything.

    Returns ``(rows, kept)``: ``rows`` is ``[(item_id, qty, unit, total), ...]``
    and ``kept`` counts the sellable-but-protected items left in the bag (used
    for the "keepsakes kept" hint).
    """
    rows = []
    kept = 0
    for item_id in list(player.inv.items.keys()):
        if not bulk_sellable(item_id):
            if not item_id.startswith("seed:") and price_of(item_id) > 0:
                kept += 1
            continue
        unit = unit_sell_value(player, item_id)
        if unit > 0:
            qty = player.inv.count(item_id)
            rows.append((item_id, qty, unit, unit * qty))
    return rows, kept


def settle_bulk_sale(player, rows, gold):
    """Remove the planned stacks and add up the money (no I/O, no events)."""
    earned = 0
    hot_gold = 0
    for item_id, qty, _unit, total in rows:
        player.inv.remove(item_id, qty)
        earned += total
        if is_hot(item_id):
            hot_gold += total
    return earned, gold + earned, hot_gold
