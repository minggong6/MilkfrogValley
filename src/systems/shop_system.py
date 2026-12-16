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
from ..local_text import animal_name, item_name as ui_item
try:                                   # Farm Supplies registry (same domain)
    from .artisan_system import MACHINES, SUPPLIES, GOODS, GOOD_SOURCE
except Exception:                      # pragma: no cover - defensive
    MACHINES, SUPPLIES, GOODS, GOOD_SOURCE = {}, {}, {}, {}

# Flat sell prices for raw materials not covered by another pricing table.
from ..core.content import ITEMS
SELL = {**{k:v["sell"] for k,v in ITEMS.items()}, "stone": 5, "wood": 5, "copper": 60, "iron": 120, "gold_ore": 300}

# Daily market "hot item": one crop / fish / artisan good sells +50% today.
# Picked deterministically from the date (no save key needed) by ShopMixin.
HOT = {"item": None}
HOT_MULT = 1.5
_NOSELECT = ("hot", "header")          # shop rows that are labels, not buttons

# "Sell all" (shop row + shipping bin) only bulk-sells produce and loot. Keepsakes
# (Twin Heart Locket, Golden Egg, City Key, relics), bombs / rope ladders, machines,
# fertilizer and cooked meals (buff dishes!) stay in the bag; they can still be
# sold one at a time from the "Sell items..." list.
KEEP_CATS = ("trophy", "relic", "bomb", "tool", "machine", "farming")


def bulk_sellable(item_id):
    """True if 'Sell all' may sell ``item_id`` (value aside)."""
    if item_id.startswith("seed:") or cooking.is_food(item_id):
        return False
    if loot.is_material(item_id) and loot.MATERIALS[item_id].get("cat") in KEEP_CATS:
        return False
    return True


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
    rng = random.Random(f"hot|{year}|{season}|{day}")
    crops = sorted(c for c, d in CROPS.items() if d["season"] == season)
    fish = sorted(f for f, v in FISH.items() if 0 < v <= 160)
    # artisan goods made from an in-season crop, or from animals / bees
    goods = sorted(g for g in GOODS
                   if GOOD_SOURCE.get(g) is None or GOOD_SOURCE.get(g) in crops)
    roll = rng.random()
    pool = crops if roll < 0.5 else fish if roll < 0.75 else goods
    pool = pool or crops or fish
    return rng.choice(pool) if pool else None


def sell_value(item_id):
    if item_id in CROPS:
        return CROPS[item_id]["sell"]
    if item_id in FISH:
        return FISH[item_id]
    if loot.is_material(item_id):       # ores + monster materials
        return loot.sell_value(item_id)
    if cooking.is_food(item_id):        # cooked dishes
        return cooking.sell_value(item_id)
    if item_id in animals.PRODUCE_SELL:  # egg / milk
        return animals.PRODUCE_SELL[item_id]
    if item_id in SELL:
        return SELL[item_id]
    return 0


def unit_sell_value(player, item_id):
    """What ONE of ``item_id`` sells for when ``player`` is the seller
    (applies their crop-value skill bonus, like sell_all does)."""
    val = sell_value(item_id)
    if val > 0 and item_id in CROPS:
        val = int(val * player.skills.crop_value_mult)
    if val > 0 and item_id == HOT.get("item"):      # the ONE place the hot bonus applies
        val = int(val * HOT_MULT)
    return val


def bulk_sale_quote(players):
    """Ordered immutable quote: both farmers, eligible stacks, current prices."""
    lines = []
    for idx, player in enumerate(players):
        for item, qty in player.inv.items.items():
            if qty > 0 and bulk_sellable(item):
                price = unit_sell_value(player, item)
                if price > 0:
                    lines.append((idx, item, qty, price))
    return tuple(lines)


class ShopMenu:
    def __init__(self):
        self.sel = 0
        self.options = []
        self.title = "杂货店"
        self.mode = "main"             # "main" | "sell" (per-item sell list)
        self._args = ("Spring", True, "General Store")   # last build() args (for Back)
        self.pointer_press = None
        self.pointer = (-1, -1)
        self.sale_quote = None
        self.sale_choice = False

    def build(self, season, allow_buy=True, title="General Store"):
        self.title = {"General Store": "杂货店", "Shipping Bin": "出货箱"}.get(title, title)
        self.pointer_press = None
        self.sale_quote = None
        self.mode = "main"
        self._args = (season, allow_buy, title)
        opts = []
        hot = HOT.get("item")
        if hot:
            opts.append((f"今日热卖：{ui_item(hot, item_label(hot))}  +50%", None, "hot"))
        if allow_buy:
            opts.append(("农作物种子（按住 Shift 批量购买）", None, "header"))
            for s in shop_seeds(season):
                opts.append((f"购买{ui_item('seed:' + s, crop_label(s) + '种子')}", CROPS[s]["seed"], "buy:" + s))
            opts.append(("牲畜", None, "header"))
            for akind, a in animals.ANIMALS.items():   # registry-driven livestock list
                opts.append((f"购买{animal_name(akind, a['label'])}（送到畜舍）", a["cost"], "animal:" + akind))
            opts.append(("农场用品", None, "header"))
            opts.append(("购买洒水器", 600, "buyitem:sprinkler"))
            opts.append(("购买高级洒水器（3 × 3）", 1500, "buyitem:sprinkler2"))
            for s in _crops.premium_seeds(season):     # premium seeds by season
                opts.append((f"购买{ui_item('seed:' + s, crop_label(s) + '种子')}（高级）",
                             CROPS[s]["seed"], "buy:" + s))
            for sid, (lab, price) in SUPPLIES.items():
                opts.append((f"购买{ui_item(sid, lab)}", price, "buyitem:" + sid))
            for mid, m in MACHINES.items():            # artisan machines
                opts.append((f"购买{ui_item(mid, m['label'])}", m["price"], "buyitem:" + mid))
        opts.append(("按物品出售…", None, "sellmenu"))
        opts.append(("一键出售农产、鱼获和其他货物", None, "sell"))
        opts.append(("离开", None, "leave"))
        self.options = opts
        self.sel %= len(self.options)
        self.skip_labels(1)

    def build_sell(self, player, keep_sel=False):
        """Per-item sell list for ``player`` (whoever opened the shop). Each row
        shows the held quantity and the UNIT price; rows vanish when sold out."""
        self.mode = "sell"
        self.pointer_press = None
        self.sale_quote = None
        self.title = f"出售物品 · {player.name}"
        sel = self.sel if keep_sel else 0
        opts = []
        for item_id in list(player.inv.item_order):
            if item_id.startswith("seed:"):          # seeds never sell (same as sell_all)
                continue
            val = unit_sell_value(player, item_id)
            qty = player.inv.count(item_id)
            if val <= 0 or qty <= 0:
                continue
            label = ui_item(item_id, item_label(item_id))
            hot = "  · 热卖" if item_id == HOT.get("item") else ""
            opts.append((f"{label}  ×{qty}{hot}", val, "sellitem:" + item_id))
        if not opts:
            opts.append(("没有可出售的物品", None, "sellback"))
        opts.append(("返回", None, "sellback"))
        self.options = opts
        self.sel = min(sel, len(opts) - 1)

    def back(self):
        self.build(*self._args)
        self.sel = next(i for i, opt in enumerate(self.options) if opt[2] == "sellmenu")

    def skip_labels(self, d=1):
        """Move the cursor off label rows (hot-item banner / section headers)."""
        n = len(self.options)
        for _ in range(n):
            if self.options[self.sel % n][2] not in _NOSELECT:
                break
            self.sel = (self.sel + d) % n


def shop_key_command(key):
    """Honor both players' custom keys before applying familiar menu shortcuts."""
    for command in ("up", "down", "action", "prev"):
        if key in (P1_KEYS[command], P2_KEYS[command]):
            return command
    if key in (pygame.K_UP, pygame.K_w):
        return "up"
    if key in (pygame.K_DOWN, pygame.K_s):
        return "down"
    if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
        return "action"
    if key in (pygame.K_q, pygame.K_BACKSPACE):
        return "prev"
    return None


class ShopMixin:
    """Shop navigation, purchases and the 'sell all' action."""

    def shop_input(self, key):
        # A missing menu after a disconnect must never trigger a transaction.
        if not getattr(self, "shop", None) or not self.shop.options:
            self.state = "play"
            return
        command = shop_key_command(key)
        if self.shop.sale_quote is not None:
            if key == pygame.K_ESCAPE or command == "prev":
                self.shop.sale_quote = None
            elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d, pygame.K_TAB) or command in ("up", "down"):
                self.shop.sale_choice = not self.shop.sale_choice
            elif command == "action":
                self._choose_bulk_sale(self.shop.sale_choice)
            return
        if command in ("up", "down"):
            self._shop_move(-1 if command == "up" else 1)
        elif command == "action":
            self._shop_confirm()
        elif command == "prev":
            self._shop_back()

    def _shop_move(self, step):
        self.shop.sel = (self.shop.sel + step) % len(self.shop.options)
        self.shop.skip_labels(step)
        self.audio.play("ui_move")

    def _shop_confirm(self):
        if self.shop.options[self.shop.sel][2] not in _NOSELECT:
            if self.shop.options[self.shop.sel][2] == "sell":
                self.shop.sale_quote = bulk_sale_quote(self.players)
                self.shop.sale_choice = False
                self.audio.play("ui_select")
            elif getattr(self, "net_mode", None) == "client":
                self._client_shop_confirm()
            else:
                self.do_shop_select()

    def _choose_bulk_sale(self, confirmed):
        shop = self.shop
        if not confirmed:
            shop.sale_quote = None
            return
        current = bulk_sale_quote(self.players)
        if current != shop.sale_quote:
            shop.sale_quote = current
            shop.sale_choice = False
            self.ui.log("库存或价格有变化，请重新确认。")
            return
        shop.sale_quote = None
        if not current:
            self.ui.log("没有可出售的物品。")
        elif getattr(self, "net_mode", None) == "client":
            self._client_shop_confirm()
        else:
            self.sell_all()

    def _shop_back(self):
        if self.shop.mode == "sell":
            self.shop.back()
        else:
            self.state = "play"
        self.audio.play("ui_move")

    def _state_event_shop(self, event):
        """A row click selects; only the deliberate confirm button trades."""
        from .. import shop_layout as layout

        if not getattr(self, "shop", None) or not self.shop.options:
            self.state = "play"
            return
        shop = self.shop
        if hasattr(event, "pos"):
            shop.pointer = event.pos
        if event.type == pygame.KEYDOWN:
            shop.pointer_press = None
            if shop.sale_quote is not None:
                self.shop_input(event.key)
            else:
                self.on_keydown(event.key)
        elif event.type == pygame.WINDOWFOCUSLOST:
            shop.pointer_press = None
        elif event.type == pygame.MOUSEWHEEL:
            shop.pointer_press = None
            if shop.sale_quote is None and layout.PANEL.collidepoint(shop.pointer) and event.y:
                for _ in range(min(3, abs(event.y))):
                    self._shop_move(-1 if event.y > 0 else 1)
        elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) and event.button == 1:
            pos = event.pos
            kind = shop.options[shop.sel][2]
            if shop.sale_quote is not None:
                target = ("sale", False) if layout.SALE_CANCEL.collidepoint(pos) else (
                    ("sale", True, shop.sale_quote) if layout.SALE_CONFIRM.collidepoint(pos) else None)
            elif layout.CLOSE.collidepoint(pos):
                target = ("close",)
            elif layout.CONFIRM.collidepoint(pos) and kind not in _NOSELECT:
                target = ("confirm", shop.mode, shop.sel, shop.options[shop.sel])
            elif layout.BACK.collidepoint(pos):
                target = ("back",)
            else:
                _, _, lines = layout.rows(shop)
                idx = next((i for i, rect in lines if rect.collidepoint(pos)
                            and shop.options[i][2] not in _NOSELECT), None)
                target = ("row", idx) if idx is not None else None
            if event.type == pygame.MOUSEBUTTONDOWN:
                shop.pointer_press = target
                return
            pressed, shop.pointer_press = shop.pointer_press, None
            if not target or target != pressed:
                return
            if target[0] == "sale":
                self._choose_bulk_sale(target[1])
            elif target[0] == "row":
                shop.sel = target[1]
                self.audio.play("ui_move")
            elif target[0] == "confirm":
                self._shop_confirm()
            elif target[0] == "back":
                self._shop_back()
            else:
                self.state = "play"
    def do_shop_select(self):
        label, price, kind = self.shop.options[self.shop.sel]
        if kind == "sellmenu":                       # open the per-item sell list
            self.shop.build_sell(self.players[self.shop_buyer])
            self.audio.play("ui_select")
            return
        if kind == "sellback":                       # back to the main shop page
            self.shop.back()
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
            n = self._shop_bulk_qty()
            cost = CROPS[crop]["seed"]
            n = max(1, min(n, self.gold // max(1, cost))) if self.gold >= cost else 1
            if self.gold >= cost * n:
                self.gold -= cost * n
                self.players[self.shop_buyer].inv.add("seed:" + crop, n)
                label = ui_item("seed:" + crop, crop_label(crop) + "种子")
                self.ui.log(f"购入{label} ×{n}（−{cost * n} G）")
                self.audio.play("sell")
            else:
                self.ui.log("金币不足。")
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
                self.ui.log(f"已购入{animal_name(akind, animals.ANIMALS[akind]['label'])}，它在畜舍等你（−{cost} G）。")
                self.audio.play("sell")
            else:
                self.ui.log("金币不足。")
        elif kind.startswith("buyitem:"):
            it = kind.split(":", 1)[1]
            n = self._shop_bulk_qty() if it in SUPPLIES else 1   # bulk only for consumables
            n = max(1, min(n, self.gold // max(1, price))) if self.gold >= price else 1
            if self.gold >= price * n:
                self.gold -= price * n
                self.players[self.shop_buyer].inv.add(it, n)
                label = ui_item(it, item_label(it))
                self.ui.log(f"购入{label} ×{n}（−{price * n} G）")
                self.audio.play("sell")
                if it in MACHINES and hasattr(self, "toast"):
                    self.toast(f"已购入{label}",
                               "选中后在农场空地放置。", icon=it,
                               color=(255, 214, 140))
            else:
                self.ui.log("金币不足。")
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
        qty = max(0, min(int(qty), p.inv.count(item_id)))
        val = unit_sell_value(p, item_id)
        if qty <= 0 or val <= 0:
            return 0
        earned = val * qty
        p.inv.remove(item_id, qty)
        self.gold += earned
        self.audio.play("sell")
        self.audio.play("coin")
        hot = "（热卖加成 +50%）" if item_id == HOT.get("item") else ""
        self.ui.log(f"{p.name}出售{ui_item(item_id, item_label(item_id))} ×{qty}（+{earned} G）{hot}")
        self.emit("item_sold", p=p, item=item_id, qty=qty, gold=earned)
        return earned

    def sell_all(self):
        earned = 0
        hot_gold = 0
        sold = []                                  # (p, item, qty, gold) -> item_sold events
        kept = 0                                   # sellable keepsakes / meals left alone
        for p in self.players:
            for item_id in list(p.inv.items.keys()):
                if not bulk_sellable(item_id):
                    if not item_id.startswith("seed:") and sell_value(item_id) > 0:
                        kept += 1
                    continue
                val = unit_sell_value(p, item_id)  # crop skill + hot bonus, one place
                if val > 0:
                    qty = p.inv.count(item_id)
                    earned += val * qty
                    if item_id == HOT.get("item"):
                        hot_gold += val * qty
                    sold.append((p, item_id, qty, val * qty))
                    p.inv.items[item_id] = 0
                    del p.inv.items[item_id]
                    p.inv.item_order.remove(item_id)
        self.gold += earned
        if earned:
            self.audio.play("sell")
            self.audio.play("coin")
        hot = "（含热卖收入）" if hot_gold else ""
        self.ui.log(f"出售收入：{earned} G{hot}" if earned else "没有可出售的物品。")
        if kept:
            self.ui.log("纪念品、工具和料理已保留，可逐件出售。")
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
            self.ui.log(f"今日热卖：{ui_item(hot, item_label(hot))}售价提高 50%。")
