"""General store / shipping bin: the shop menu, buying and bulk selling.

Owner: "Farming, Animals & Cooking" chat (owns the economy/shop).
Related modules: crops.py (seeds), animals.py (livestock + produce sell),
loot.py, cooking.py, fishing.py (sell tables).

``sell_value`` is the single source of truth for what an item sells for; other
systems should route pricing through it rather than hard-coding values.
``unit_sell_value`` is what a sale actually pays (seller's crop skill + today's
market "hot item" bonus -- the ONE place that bonus is applied). Every sale
emits ``item_sold(p, item, qty, gold)``.
2026-09: "Farm Supplies" section (sprinklers, premium seeds, fertilizer, artisan
machines), section headers, daily hot item (announced each morning), Shift = x5.
"""
import random
import pygame
from ..settings import P1_KEYS, P2_KEYS, AREA_COOP
from ..crops import CROPS, shop_seeds, crop_label
from .. import crops as _crops
from .. import animals, loot, cooking
from ..animals import Animal
from ..fishing import FISH
from ..inventory import Inventory
from .. import economy
try:                                   # Farm Supplies registry (same domain)
    from .artisan_system import MACHINES, SUPPLIES, GOODS, GOOD_SOURCE
except Exception:                      # pragma: no cover - defensive
    MACHINES, SUPPLIES, GOODS, GOOD_SOURCE = {}, {}, {}, {}

# Pricing rules live in src/economy.py (registry reads + money settlement); this
# module keeps the shop *screen*. These names stay as thin aliases because
# systems/__init__, artisan_system, story_restore and inventory_screen import
# them from here. ``economy.FLAT_SELL`` also carries the sell prices from
# data/items.json (naishi / weed / loofah_soup), so the local content table
# needs no second table here.
SELL = economy.FLAT_SELL
HOT = economy.HOT                      # same dict object as economy.HOT
HOT_MULT = economy.HOT_MULT
KEEP_CATS = economy.KEEP_CATS
_NOSELECT = ("hot", "header")          # shop rows that are labels, not buttons


def bulk_sellable(item_id):
    """True if 'Sell all' may sell ``item_id`` (value aside)."""
    return economy.bulk_sellable(item_id)


def item_label(item_id):
    """Human name for any sellable id (crop / fish / food / registry item)."""
    try:                                      # Core display-name overrides
        from ..inventory import ITEM_LABELS   # ('sprinkler2' -> 'Premium Sprinkler')
        if item_id in ITEM_LABELS:
            return ITEM_LABELS[item_id]
    except Exception:                         # pragma: no cover - defensive
        pass
    if cooking.is_food(item_id):
        return cooking.label(item_id)
    if loot.is_material(item_id):
        return loot.label(item_id)
    return item_id.replace("_", " ").title()


def pick_hot_item(season, day, year):
    """Today's hot item -- deterministic per date so save/load keeps it."""
    return economy.daily_hot_item(season, day, year)


def sell_value(item_id):
    """Base registry price -- kept here as the historical entry point; the rule
    itself (and the payout chain) lives in economy.price_of."""
    return economy.price_of(item_id)


def unit_sell_value(player, item_id):
    """What ONE of ``item_id`` sells for when ``player`` is the seller
    (crop-value skill bonus, then today's hot +50%)."""
    return economy.unit_sell_value(player, item_id)


class ShopMenu:
    def __init__(self):
        self.sel = 0
        self.options = []
        self.title = "General Store"
        self.mode = "main"             # "main" | "sell" (per-item sell list)
        self._args = ("Spring", True, "General Store")   # last build() args (for Back)

    def build(self, season, allow_buy=True, title="General Store"):
        self.title = title
        self.mode = "main"
        self._args = (season, allow_buy, title)
        opts = []
        hot = HOT.get("item")
        if hot:
            opts.append((f"* HOT TODAY: {item_label(hot)} +50% *", None, "hot"))
        if allow_buy:
            opts.append(("~ Seeds ~   (Shift: buy 5)", None, "header"))
            for s in shop_seeds(season):
                opts.append((f"Buy {crop_label(s)} Seeds", CROPS[s]["seed"], "buy:" + s))
            opts.append(("~ Livestock ~", None, "header"))
            for akind, a in animals.ANIMALS.items():   # registry-driven livestock list
                opts.append((f"Buy {a['label']} (to coop)", a["cost"], "animal:" + akind))
            opts.append(("~ Farm Supplies ~", None, "header"))
            opts.append(("Buy Sprinkler", 600, "buyitem:sprinkler"))
            opts.append(("Buy Premium Sprinkler (3x3)", 1500, "buyitem:sprinkler2"))
            for s in _crops.premium_seeds(season):     # premium seeds by season
                opts.append((f"Buy {crop_label(s)} Seeds (premium)",
                             CROPS[s]["seed"], "buy:" + s))
            for sid, (lab, price) in SUPPLIES.items():
                opts.append((f"Buy {lab}", price, "buyitem:" + sid))
            for mid, m in MACHINES.items():            # artisan machines
                opts.append((f"Buy {m['label']}", m["price"], "buyitem:" + mid))
        opts.append(("Sell items...  (pick what to sell)", None, "sellmenu"))
        opts.append(("Sell all crops / fish / goods", None, "sell"))
        opts.append(("Leave", None, "leave"))
        self.options = opts
        self.sel %= len(self.options)
        self.skip_labels(1)

    def build_sell(self, player, keep_sel=False):
        """Per-item sell list for ``player`` (whoever opened the shop). Each row
        shows the held quantity and the UNIT price; rows vanish when sold out."""
        self.mode = "sell"
        self.title = f"Sell - {player.name}"
        sel = self.sel if keep_sel else 0
        opts = []
        for item_id in list(player.inv.item_order):
            if item_id.startswith("seed:"):          # seeds never sell (same as sell_all)
                continue
            val = unit_sell_value(player, item_id)
            qty = player.inv.count(item_id)
            if val <= 0 or qty <= 0:
                continue
            label = Inventory.label(("item", item_id))
            hot = "  HOT!" if item_id == HOT.get("item") else ""
            opts.append((f"Sell {label}  x{qty}{hot}", val, "sellitem:" + item_id))
        if not opts:
            opts.append(("(nothing to sell)", None, "sellback"))
        opts.append(("Back", None, "sellback"))
        self.options = opts
        self.sel = min(sel, len(opts) - 1)

    def skip_labels(self, d=1):
        """Move the cursor off label rows (hot-item banner / section headers)."""
        n = len(self.options)
        for _ in range(n):
            if self.options[self.sel % n][2] not in _NOSELECT:
                break
            self.sel = (self.sel + d) % n


class ShopMixin:
    """Shop navigation, purchases and the 'sell all' action."""

    def shop_input(self, key):
        # never crash on a missing/empty shop (state desync or an empty
        # stock list) -- just drop back to play
        if not getattr(self, "shop", None) or not self.shop.options:
            self.state = "play"
            return
        if key in (P1_KEYS["up"], P2_KEYS["up"]):
            self.shop.sel = (self.shop.sel - 1) % len(self.shop.options)
            if hasattr(self.shop, "skip_labels"):
                self.shop.skip_labels(-1)
        elif key in (P1_KEYS["down"], P2_KEYS["down"]):
            self.shop.sel = (self.shop.sel + 1) % len(self.shop.options)
            if hasattr(self.shop, "skip_labels"):
                self.shop.skip_labels(1)
        elif key in (P1_KEYS["action"], P2_KEYS["action"]):
            if getattr(self, "net_mode", None) == "client":
                self._client_shop_confirm()      # relay the purchase to the host
            else:
                self.do_shop_select()
        elif key in (P1_KEYS["prev"], P2_KEYS["prev"]):
            if self.shop.mode == "sell":         # back out of the sell list first
                self.shop.build(*self.shop._args)
                self.shop.sel = 0
                self.audio.play("ui_move")
            else:
                self.state = "play"

    def do_shop_select(self):
        label, price, kind = self.shop.options[self.shop.sel]
        if kind == "sellmenu":                       # open the per-item sell list
            self.shop.build_sell(self.players[self.shop_buyer])
            self.audio.play("ui_select")
            return
        if kind == "sellback":                       # back to the main shop page
            self.shop.build(*self.shop._args)
            self.shop.sel = 0
            self.audio.play("ui_move")
            return
        if kind.startswith("sellitem:"):
            item_id = kind.split(":", 1)[1]          # maxsplit: ids may contain ':'
            p = self.players[self.shop_buyer]
            whole = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
            self._sell_items(p, item_id, p.inv.count(item_id) if whole else 1)
            self.shop.build_sell(p, keep_sel=True)   # refresh quantities / drop empties
            return
        if kind in _NOSELECT:                        # banner / header rows do nothing
            self.audio.play("ui_move")
            return
        if kind == "leave" or kind == "none":
            self.state = "play"
        elif kind.startswith("buy:"):
            crop = kind.split(":", 1)[1]
            cost = CROPS[crop]["seed"]
            n, cost = economy.affordable(self.gold, cost, self._shop_bulk_qty())
            if self.gold >= cost * n:
                self.gold -= cost * n
                self.players[self.shop_buyer].inv.add("seed:" + crop, n)
                self.ui.log(f"Bought {n} {crop_label(crop)} Seed{'s' if n > 1 else ''}"
                            f" (-{cost * n}g)")
                self.audio.play("sell")
            else:
                self.ui.log("Not enough gold!")
                self.audio.play("error")
        elif kind.startswith("animal:"):
            akind = kind.split(":", 1)[1]
            cost = animals.ANIMALS[akind]["cost"]
            if self.gold >= cost:
                self.gold -= cost
                n = len(self.animals)
                self.animals.append(Animal(akind, 3 + n % 5, 3 + (n // 5)))   # placed in the coop barn
                if self.world.current == AREA_COOP:
                    self._rehome_animals()                                    # tidy them in immediately
                self.ui.log(f"Bought a {animals.ANIMALS[akind]['label']}! It's in the coop (-{cost}g)")
                self.audio.play("sell")
            else:
                self.ui.log("Not enough gold!")
        elif kind.startswith("buyitem:"):
            it = kind.split(":", 1)[1]
            want = self._shop_bulk_qty() if it in SUPPLIES else 1   # bulk only for consumables
            n, price = economy.affordable(self.gold, price, want)
            if self.gold >= price * n:
                self.gold -= price * n
                self.players[self.shop_buyer].inv.add(it, n)
                self.ui.log(f"Bought {n} x {item_label(it)} (-{price * n}g)" if n > 1
                            else f"Bought {item_label(it)} (-{price}g)")
                self.audio.play("sell")
                if it in MACHINES and hasattr(self, "toast"):
                    self.toast(f"{MACHINES[it]['label']} bought!",
                               "Use it on farm grass to place it", icon=it,
                               color=(255, 214, 140))
            else:
                self.ui.log("Not enough gold!")
                self.audio.play("error")
        elif kind == "sell":
            self.sell_all()

    def _shop_bulk_qty(self):
        """Shift held while buying seeds / fertilizer -> buy 5 at once."""
        try:
            return 5 if pygame.key.get_mods() & pygame.KMOD_SHIFT else 1
        except Exception:
            return 1

    def _sell_items(self, p, item_id, qty):
        """Sell up to ``qty`` of one item from ``p``'s bag (used by the per-item
        sell list, locally and via the LAN relay). Returns the gold earned."""
        earned, gold_after, qty = economy.sell(p, item_id, qty, self.gold)
        if qty <= 0 or earned <= 0:
            return 0
        self.gold = gold_after
        self.audio.play("sell")
        self.audio.play("coin")
        hot = " (HOT +50%!)" if economy.is_hot(item_id) else ""
        self.ui.log(f"{p.name} sold {qty} x {item_label(item_id)} (+{earned}g){hot}")
        self.emit("item_sold", p=p, item=item_id, qty=qty, gold=earned)
        return earned

    def sell_all(self):
        earned = 0
        hot_gold = 0
        sold = []                                  # (p, item, qty, gold) -> item_sold events
        kept = 0                                   # sellable keepsakes / meals left alone
        for p in self.players:
            rows, k = economy.bulk_sale_plan(p)    # crop skill + hot bonus decided there
            kept += k
            got, self.gold, hot = economy.settle_bulk_sale(p, rows, self.gold)
            earned += got
            hot_gold += hot
            sold.extend((p, item_id, qty, total) for item_id, qty, _u, total in rows)
        if earned:
            self.audio.play("sell")
            self.audio.play("coin")
        hot = f" (hot item bonus included: {hot_gold}g)" if hot_gold else ""
        self.ui.log(f"Sold goods for {earned}g!{hot}" if earned else "Nothing to sell.")
        if kept:
            self.ui.log("Keepsakes, tools & meals kept (sell them one by one).")
        for p, item_id, qty, gold in sold:
            self.emit("item_sold", p=p, item=item_id, qty=qty, gold=gold)

    # ---------- daily market (hot item) ----------
    def _shop_refresh_hot(self):
        t = self.time
        HOT["item"] = pick_hot_item(t.season, t.day, t.year)
        return HOT["item"]

    def _on_reset_shop_market(self):
        self._shop_refresh_hot()

    def _on_load_shop_market(self, d):
        self._shop_refresh_hot()

    def _on_new_day_shop_market(self):
        hot = self._shop_refresh_hot()
        if hot:
            self.ui.log(f"Market news: {item_label(hot)} sells +50% at the shop today!")
