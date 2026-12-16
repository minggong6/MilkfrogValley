"""Economy domain checks (member 2): pricing, the payout chain, buying and selling.

run(g, check, H) is called by tools/smoke_test.py. These checks pin the rules in
``src/economy.py`` -- the registry is the only price source, skill multiplies
before the hot bonus, "Sell all" keeps keepsakes, and a sale can never produce
gold from an empty or unsellable stack.
"""
from src import economy
from src import animals, cooking, loot
from src.crops import CROPS
from src.fishing import FISH
from src.inventory import Inventory


class _Skills:
    """Just enough of progress.Skills for the payout chain."""

    def __init__(self, mult=1.0):
        self.crop_value_mult = mult


class _Player:
    def __init__(self, mult=1.0):
        self.name = "Tester"
        self.skills = _Skills(mult)
        self.inv = Inventory()
        for item in list(self.inv.items):          # drop the starter parsnip seeds
            self.inv.remove(item, self.inv.count(item))


def run(g, check, H):
    def prices_come_from_registries():
        """economy.price_of must agree with every registry, and know nothing else."""
        checked = 0
        for name, d in CROPS.items():
            assert economy.price_of(name) == d["sell"], f"crop price drift: {name}"
            checked += 1
        for fid, v in FISH.items():
            assert economy.price_of(fid) == v, f"fish price drift: {fid}"
            checked += 1
        for mid, m in loot.MATERIALS.items():
            assert economy.price_of(mid) == m["sell"], f"material price drift: {mid}"
            checked += 1
        for food, d in cooking.FOODS.items():
            assert economy.price_of(food) == d["sell"], f"food price drift: {food}"
            checked += 1
        for pid, v in animals.PRODUCE_SELL.items():
            assert economy.price_of(pid) == v, f"produce price drift: {pid}"
            checked += 1
        for mid, v in economy.FLAT_SELL.items():
            assert economy.price_of(mid) == v, f"flat price drift: {mid}"
            checked += 1
        assert economy.price_of("not_a_real_item") == 0, "unknown ids must be worthless"
        assert economy.price_of("seed:parsnip") == 0, "seeds are not sellable goods"
        return f"{checked} registry prices agree, unknown id -> 0"
    check("economy: price_of mirrors the registries (single source of truth)",
          prices_come_from_registries)

    def skill_before_hot():
        """Payout order is fixed: crop skill first, then today's hot +50%."""
        p = _Player(mult=1.13)
        saved = economy.HOT.get("item")
        try:
            economy.HOT["item"] = None
            plain = economy.unit_sell_value(p, "pumpkin")
            base = CROPS["pumpkin"]["sell"]
            assert plain == int(base * 1.13), ("skill bonus missing", plain)

            economy.HOT["item"] = "pumpkin"
            hot = economy.unit_sell_value(p, "pumpkin")
            want = int(int(base * 1.13) * economy.HOT_MULT)
            swapped = int(int(base * economy.HOT_MULT) * 1.13)
            assert hot == want, (f"order changed: {hot} != {want}")

            # non-crops get only the hot bonus (no skill term)
            economy.HOT["item"] = "gold_ore"
            assert economy.unit_sell_value(p, "gold_ore") == int(300 * economy.HOT_MULT)
        finally:
            economy.HOT["item"] = saved
        return (f"pumpkin {base}g -> skill {plain}g -> hot {hot}g "
                f"(swapped order would pay {swapped}g)")
    check("economy: crop skill applies before the hot-item bonus", skill_before_hot)

    def empty_and_unsellable_sell_nothing():
        """A sale can never mint gold: empty stack, zero price, or absurd qty.

        The day's hot item is cleared first: it is picked from the whole crop
        list, so adding a crop to the content table can make *any* id 1.5x today
        and this check is about the clamp, not about the market.
        """
        saved = economy.HOT["item"]
        economy.HOT["item"] = None
        try:
            p = _Player()
            p.inv.add("parsnip", 2)
            earned, gold, sold = economy.sell(p, "parsnip", 99, 100)     # clamp to 2
            assert (earned, sold) == (2 * CROPS["parsnip"]["sell"], 2), (earned, sold)
            assert p.inv.count("parsnip") == 0, "stack not emptied"
            assert gold == 100 + earned
            earned2, gold2, sold2 = economy.sell(p, "parsnip", 1, gold)   # nothing left
            assert (earned2, sold2, gold2) == (0, 0, gold), "sold from an empty stack"
            p.inv.add("seed:parsnip", 3)
            earned3, gold3, sold3 = economy.sell(p, "seed:parsnip", 3, gold2)
            assert (earned3, sold3, gold3) == (0, 0, gold2) and p.inv.count("seed:parsnip") == 3
            return "clamped to the stack, empty/zero-price sales pay 0 and keep the item"
        finally:
            economy.HOT["item"] = saved
    check("economy: a sale cannot pay for what you do not have", empty_and_unsellable_sell_nothing)

    def affordable_clamps():
        """Buying: gold-capped, at least 1 unit, exact balance buys exactly want."""
        assert economy.affordable(0, 20, 1) == (1, 20), "broke shopper must still try 1"
        assert economy.affordable(19, 20, 5) == (1, 20), "under one unit"
        assert economy.affordable(100, 20, 5) == (5, 20), "exact balance"
        assert economy.affordable(99, 20, 5) == (4, 20), "floor to 4 units"
        assert economy.affordable(10_000, 20, 5) == (5, 20), "want caps the count"
        assert economy.affordable(100, 0, 3) == (3, 0), "free item keeps the wish"
        return "0/19/99/100/10000 gold x price 20: 1/1/4/5/5 units"
    check("economy: affordable() clamps purchases to gold and to the wish",
          affordable_clamps)

    def sell_all_whitelist():
        """'Sell all' sweeps produce and loot, never seeds, meals or keepsakes."""
        assert economy.bulk_sellable("parsnip")
        assert economy.bulk_sellable("gold_ore")
        assert not economy.bulk_sellable("seed:parsnip"), "seeds must stay"
        assert not economy.bulk_sellable("fried_egg"), "meals are buffs, keep them"
        kept = [i for i in ("ancient_relic", "bomb", "rope_ladder", "fertilizer")
                if economy.bulk_sellable(i)]
        assert not kept, f"keepsakes would be swept up: {kept}"
        return "crops/ore sold; seeds, meals, relics, bombs, tools, fertilizer kept"
    check("economy: sell-all whitelist keeps seeds, meals and keepsakes",
          sell_all_whitelist)

    def bulk_plan_settles():
        """The plan is side-effect free; settling removes the stacks and pays out."""
        p = _Player()
        for item, qty in (("parsnip", 3), ("gold_ore", 2), ("seed:parsnip", 4),
                          ("ancient_relic", 1)):
            p.inv.add(item, qty)
        before = dict(p.inv.items)
        rows, keptcount = economy.bulk_sale_plan(p)
        assert dict(p.inv.items) == before, "planning must not mutate the bag"
        got, gold, hot = economy.settle_bulk_sale(p, rows, 0)
        assert set(r[0] for r in rows) == {"parsnip", "gold_ore"}, rows
        assert got == gold > 0, (got, gold)
        assert p.inv.count("parsnip") == 0 and p.inv.count("gold_ore") == 0
        assert p.inv.count("seed:parsnip") == 4 and p.inv.count("ancient_relic") == 1
        assert keptcount == 1, f"keepsake hint count off ({keptcount})"
        # the hotbar self-heals even though two ids vanished
        assert all(("item", i) not in p.inv.hotbar_order
                   for i in ("parsnip", "gold_ore")), "stale hotbar entries"
        return f"plan kept the bag intact; settle paid {got}g, kept relic + seeds"
    check("economy: bulk sale plan is dry, settling pays and prunes the bag",
          bulk_plan_settles)

    def hot_item_is_stable():
        """Today's hot item is deterministic per date (save/load must not reroll)."""
        a = economy.daily_hot_item("Fall", 14, 2)
        b = economy.daily_hot_item("Fall", 14, 2)
        assert a == b, ("hot item is not deterministic", a, b)
        picks = {economy.daily_hot_item("Fall", d, 2) for d in range(1, 29)}
        assert len(picks) > 1, "hot item never changes"
        for name in picks:
            if name is None:
                continue
            is_season_crop = name in CROPS and CROPS[name]["season"] == "Fall"
            is_fish = name in FISH and 0 < FISH[name] <= 160
            is_good = loot.MATERIALS.get(name, {}).get("cat") == "artisan"
            assert is_season_crop or is_fish or is_good, \
                f"{name} is not a legal hot item"
        return f"{len(picks)} distinct hot items over 28 Fall days"
    check("economy: daily hot item is deterministic per date", hot_item_is_stable)

    def shop_sells_through_economy():
        """Live game: ShopMixin._sell_items pays the economy price and empties the bag."""
        p = g.players[0]
        for item in list(p.inv.items):
            p.inv.remove(item, p.inv.count(item))
        p.inv.add("melon", 2)
        saved_hot = economy.HOT.get("item")
        try:
            economy.HOT["item"] = None
            g.gold = 0
            got = g._sell_items(p, "melon", 5)               # ask for 5, own 2
            want = 2 * economy.unit_sell_value(p, "melon")
            assert got == want == g.gold, (got, want, g.gold)
            assert p.inv.count("melon") == 0
            assert ("item", "melon") not in p.inv.hotbar_order
        finally:
            economy.HOT["item"] = saved_hot
        return f"sold 2 melons for {got}g, bag pruned"
    check("economy: the shop pays through economy and prunes the hotbar",
          shop_sells_through_economy)

    def config_overlay_bites():
        """config/*.json overlays reach price_of, and bad input changes nothing."""
        from src import config_loader
        saved = dict(CROPS["parsnip"])
        unknown_before = set(config_loader.LAST_UNKNOWN)
        try:
            changed = config_loader.apply_crops(
                CROPS, data={"parsnip": {"sell": 999, "grow": 4}})
            assert changed == ["parsnip"], changed
            assert economy.price_of("parsnip") == 999, economy.price_of("parsnip")
            # junk must be ignored rather than crash or corrupt the table
            assert config_loader.apply_crops(
                CROPS, data={"parsnip": {"sell": "abc"}, "ghost_crop": {"sell": 1},
                             "parsnip2": {}}) == []
            assert economy.price_of("parsnip") == 999
            assert config_loader.apply_sell_dict(loot.MATERIALS, "loot",
                                                 data={"loot": {"ghost": {"sell": 5}}}) == []
        finally:
            CROPS["parsnip"].clear()
            CROPS["parsnip"].update(saved)
            config_loader.LAST_UNKNOWN.clear()
            config_loader.LAST_UNKNOWN.update(unknown_before)
        assert economy.price_of("parsnip") == saved["sell"]
        return f"parsnip {saved['sell']}g -> 999g -> {economy.price_of('parsnip')}g"
    check("economy: config/crops.json overlay reaches price_of and is revertible",
          config_overlay_bites)

    def config_schema_ok():
        """The shipped config only tunes independent prices the code really has.

        Two invariants, both learned the hard way:
        * every id/field must exist (otherwise the file is silently ignored);
        * nothing derived may be pinned. Artisan goods (jam/wine/pickles/juice/
          cheese/honey/mead) read their price off the crop or animal table at
          import, so a snapshot in goods.json would undo a later rebalance --
          exactly what happened when corn went 50 -> 85.
        """
        import ast
        import os
        from src import config_loader
        from src.systems import artisan_system as artisan
        cdir = config_loader.CONFIG_DIR
        assert not config_loader.LAST_UNKNOWN, \
            f"unresolved config ids at boot: {sorted(config_loader.LAST_UNKNOWN)}"
        crops_data = config_loader._read("crops.json")
        for cid, fields in crops_data.items():
            assert cid in CROPS, f"crops.json: unknown crop {cid}"
            for key in fields:
                assert key in CROPS[cid], f"crops.json: {cid} has no field {key}"
        goods = config_loader._read("goods.json")
        tables = {"loot": loot.MATERIALS, "cooking": cooking.FOODS,
                  "fish": FISH, "animal_produce": animals.PRODUCE_SELL,
                  "machines": artisan.MACHINES, "supplies": artisan.SUPPLIES}
        for section, ids in goods.items():
            if section.startswith("_"):
                continue
            assert section in tables, f"goods.json: unknown section {section}"
            for item_id in ids:
                assert item_id in tables[section], \
                    f"goods.json: unknown {section} id {item_id}"
        # loot entries must be prices defined in loot.py itself, never derived
        loot_src = os.path.join(os.path.dirname(cdir), "src", "loot.py")
        tree = ast.parse(open(loot_src, encoding="utf-8").read())
        literal = set()
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(
                    getattr(t, "id", None) == "MATERIALS" for t in node.targets):
                literal = {ast.literal_eval(k) for k in node.value.keys}
        assert literal, "loot.py MATERIALS literal not found"
        derived = {i for i in goods.get("loot", {})
                   if i not in literal
                   or loot.MATERIALS[i].get("cat") == "artisan"}
        assert not derived, \
            f"goods.json pins derived/non-literal loot prices: {sorted(derived)}"
        files = [f for f in os.listdir(cdir) if f.endswith(".json")] if os.path.isdir(cdir) else []
        return (f"{len(crops_data)} crops, {len(goods['loot'])}/{len(literal)} loot "
                f"literal ids, {len(goods) - 1} sections, 0 derived pins in {files}")
    check("economy: shipped config only tunes independent prices", config_schema_ok)

    def config_typos_are_loud():
        """A typo'd config must warn and change nothing -- never half-apply."""
        import contextlib
        import io
        from src import config_loader
        saved = dict(CROPS["parsnip"])
        saved_stone = loot.MATERIALS["stone"]["sell"]
        unknown_before = set(config_loader.LAST_UNKNOWN)
        buf = io.StringIO()
        try:
            with contextlib.redirect_stderr(buf):
                changed = config_loader.apply_crops(CROPS, data={
                    "parsnip": {"sell": "85", "grow": 4.5, "premium": "false"},
                    "ghost": {"sell": 1},
                })
                flat = config_loader.apply_sell_dict(
                    loot.MATERIALS, "loot",
                    data={"loot": {"stone": {"sell": "cheap"}}})
                fish = config_loader.apply_fish(
                    {"sardine": ("Sardine", 30, 0, 0)},
                    data={"fish": {"sardine": "thirty", "ghost_fish": 5}})
                price = config_loader.apply_prices(
                    {}, "machines", data={"machines": {"ghost": {"price": 1}}})
        finally:
            CROPS["parsnip"].clear()
            CROPS["parsnip"].update(saved)
            config_loader.LAST_UNKNOWN.clear()
            config_loader.LAST_UNKNOWN.update(unknown_before)
        log = buf.getvalue()
        assert changed == [] and flat == [] and fish == [] and price == [], \
            (changed, flat, fish, price)
        assert CROPS["parsnip"] == saved, "parsnip was modified by bad config"
        assert loot.MATERIALS["stone"]["sell"] == saved_stone
        for needle in ("parsnip.sell", "parsnip.grow", "parsnip.premium",
                       "unknown crop 'ghost'", "loot.stone sell",
                       "fish.sardine", "unknown fish 'ghost_fish'",
                       "unknown machines id 'ghost'"):
            assert needle in log, f"missing warning about {needle!r}: {log}"
        return f"{log.count('[config]')} warnings on stderr, nothing applied"
    check("economy: config typos warn on stderr and change nothing",
          config_typos_are_loud)

    def flat_sell_agrees_with_loot():
        """FLAT_SELL is a fallback shadowed by loot.MATERIALS -- keep them equal.

        It also carries the ids priced only by the local content table
        (data/items.json: naishi / weed / loofah_soup). Those must agree with that
        file and must *not* also appear in loot.MATERIALS, or price_of() would
        quietly prefer the other number.
        """
        from src.core.content import ITEMS
        local = {k: int(v["sell"]) for k, v in ITEMS.items()
                 if isinstance(v, dict) and "sell" in v}
        for k, v in economy.FLAT_SELL.items():
            if k in local:
                assert v == local[k], f"{k}: FLAT_SELL {v} != data/items.json {local[k]}"
                assert k not in loot.MATERIALS, f"{k} is priced twice (loot + data/items)"
                continue
            assert k in loot.MATERIALS, f"{k} is in FLAT_SELL but in no pricing table"
            assert loot.MATERIALS[k]["sell"] == v, \
                f"FLAT_SELL drifted from loot.MATERIALS: {k} {v} != {loot.MATERIALS[k]['sell']}"
        for k in economy.FLAT_SELL:
            assert economy.price_of(k) == economy.FLAT_SELL[k], k
        return (f"{len(economy.FLAT_SELL)} fallback prices agree "
                f"({len(local)} of them from data/items.json)")
    check("economy: FLAT_SELL agrees with loot.MATERIALS", flat_sell_agrees_with_loot)

    def crop_balance():
        """No crop is a trap, and the two retuned crops sit where they should.

        A crop's season income = sell * harvests (planted day 1, regrowing while
        it fits in the season) - seed cost. Both values are read through CROPS,
        i.e. after config/crops.json is overlaid, so this also proves the tune
        reached the live table.
        """
        season_days = 28
        report = {}
        for cid, d in CROPS.items():
            days, harvests = d["grow"], 0
            while days <= season_days:
                harvests += 1
                days += d["regrow"] if d["regrow"] else season_days + 1
            net = d["sell"] * harvests - d["seed"]
            report[cid] = (net, net / season_days, d["sell"] * harvests / d["seed"])
            assert net > 0, f"{cid} loses money over a full season (net {net}g)"
        # corn: mid-tier Fall crop, between pumpkin (7.9/day) and eggplant (10.0)
        corn_net, corn_day, corn_roi = report["corn"]
        assert 7.5 <= corn_day <= 9.5, f"corn {corn_day:.1f}g/day out of band"
        assert corn_roi >= 1.5, f"corn ROI {corn_roi:.2f} too poor for its seed price"
        # blueberry: cheapest Summer regrow, below tomato (8.9/day) but not a dud
        bb_net, bb_day, bb_roi = report["blueberry"]
        assert 5.5 <= bb_day <= 7.5, f"blueberry {bb_day:.1f}g/day out of band"
        assert bb_roi >= 2.0, f"blueberry ROI {bb_roi:.2f} too poor"
        return (f"corn {corn_net}g ({corn_day:.1f}/day, roi {corn_roi:.1f}x), "
                f"blueberry {bb_net}g ({bb_day:.1f}/day, roi {bb_roi:.1f}x), "
                f"{len(report)} crops all profitable")
    check("economy: crop balance -- corn and blueberry land in their bands",
          crop_balance)

    def stand_ins_without_skills():
        """Pricing must survive objects that are not full Players (NPC gifts,
        story/restore paths) -- the skill multiplier defaults to 1.0."""
        class Bare:
            pass
        for item_id in ("parsnip", "melon", "sardine", "stone"):
            want = economy.price_of(item_id)
            if economy.is_hot(item_id):        # the market bonus still applies
                want = int(want * economy.HOT_MULT)
            got = economy.unit_sell_value(Bare(), item_id)
            assert got == want, (item_id, got, want)
        assert economy.unit_sell_value(Bare(), "not_an_item") == 0
        return "4 items priced correctly for a skills-less stand-in"
    check("economy: unit_sell_value tolerates objects without skills",
          stand_ins_without_skills)

    def shipped_config_is_inert():
        """The committed config must describe zero changes (it is a mirror)."""
        from src import config_loader
        saved_unknown = set(config_loader.LAST_UNKNOWN)
        try:
            changes = config_loader.check()
            assert not changes, f"shipped config changes values: {changes[:5]}"
            assert not config_loader.LAST_UNKNOWN, sorted(config_loader.LAST_UNKNOWN)
        finally:
            config_loader.LAST_UNKNOWN.clear()
            config_loader.LAST_UNKNOWN.update(saved_unknown)
        return "check() reports 0 overrides, 0 unresolved ids"
    check("economy: config_loader.check() is clean on the shipped config",
          shipped_config_is_inert)

    return "economy domain ok"
