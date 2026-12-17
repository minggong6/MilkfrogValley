# 代码导览：农业与经济系统（成员 2）

> 面向：接手这份代码的人、答辩时的自己、以及三个月后忘了细节的我。
> 配套阅读：`docs/AUDIT_farming_economy.md`（为什么这么改）、`成员2_正式交付/解读文件.md`（交付说明）。
> 本文件讲的是"代码怎么读"，顺序按打开文件从上往下。

---

## 0. 文件地图

| 文件 | 行数 | 性质 |
| --- | --- | --- |
| `src/farming.py` | 198 | 农业规则层，全新 |
| `src/economy.py` | 224 | 经济规则层，全新 |
| `src/config_loader.py` | 388 | 配置绑定层 + 自检 CLI，全新 |
| `config/crops.json` | 20 | 18 条作物数值 |
| `config/goods.json` | 76 | 142 项商品数值 |
| `src/inventory.py` | 182 | **不是本模块所写**，审计判定达标，一行未动 |
| `tools/tests/test_economy.py` | 405 | 15 个 check，全新 |
| `tools/tests/test_farming.py` | 752 | 项目原有，追加 3 个 check |
| `src/crops.py` | +14 / −2 | 只加了内容表覆盖段与两行挂载 |

数据流是单向的，没有回边：

```
data/crops.json  data/items.json      （成员 5 的内容表，先加载）
        ↓
config/crops.json  config/goods.json  （本模块的平衡表，后加载）
        ↓
注册表 crops.CROPS / loot.MATERIALS / cooking.FOODS / ...
        ↓
farming.py（读作物）        economy.py（读价格）
        ↓
actions_system.py / game.py / shop_system.py   （只留 UI、音效、事件）
```

---

## 1. `farming.py`

### 1.1 为什么它不 import pygame

文件头 docstring 写明了：`assets` 反向依赖 `crops`，`farming` 若 import `assets` 就形成循环导入。副作用是无窗口环境下整个农业循环可测（`SDL_VIDEODRIVER=dummy` 只是为别处需要）。

规则层只做三件事：读注册表、读写 `world` 上的集合、返回普通数据。**不画、不响、不发事件**。

### 1.2 状态在哪儿

```
world.tilled       set[(area, gx, gy)]       已翻的地
world.watered      set[(area, gx, gy)]       今天浇过水
world.crops        dict[(area, gx, gy)] -> crops.Crop
world.farm_objects dict[(gx, gy)] -> item id 洒水器、机器
```

状态仍然只有一个来源，本模块不新建容器，因此存档格式零改动。

### 1.3 常量

```python
TILLABLE = (GRASS, GRASS2, DIRT, PATH)      # "." "," "d" "P"
SPRINKLER_AREA = {
    "sprinkler":  ((1,0), (-1,0), (0,1), (0,-1)),          # 正交四格
    "sprinkler2": tuple((dx,dy) for dx in (-1,0,1) for dy in (-1,0,1)
                        if (dx,dy) != (0,0)),               # 3×3 去中心
}
```

覆盖范围做成表：以后加第三种洒水器只是加一个键，`advance_day` 的循环体不用动。

### 1.4 `can_till` — 四个守卫子句

```python
if area.name != AREA_FARM:            return False
if area.tile(gx, gy) not in TILLABLE: return False
if area.is_solid(gx, gy):             return False
return (area.name, gx, gy) not in world.tilled
```

全是提前返回，没有嵌套。加条件只需再加一行。

### 1.5 `till` — 返回"真正翻成的格子"

```python
out = []
for gx, gy in cells:
    if can_till(world, area, gx, gy):
        world.tilled.add((area.name, gx, gy))
        out.append((gx, gy))
return out
```

不信任调用方传来的格子，逐格再问一次 `can_till`。返回列表让调用方精确地撒尘土、放音效（列表为空则不响），也让 `valley_tilled` 事件能逐格发。

### 1.6 `can_plant` — 状态码的顺序不能换

```python
data = CROPS.get(crop_name)
if data is None:          return "unknown_crop"     # ① 东西存在吗
key = (area_name, gx, gy)
if key not in world.tilled or key in world.crops:
                          return "not_tilled"       # ② 地可用吗
if crop_name not in VALLEY and data["season"] != season:
                          return "wrong_season"     # ③ 季节对吗
return "ok"
```

- 先判存在性：否则未知 id 会在 `data["season"]` 处抛 `KeyError`；
- `not_tilled` 一码两义（没翻过 / 已占用），因为原游戏对两者显示同一句提示；
- `VALLEY` 豁免是合并 main 时加的，把"谷地作物全年可种"从调用方的 `or` 条件收进规则层。

### 1.7 `plant` — 先问、再建、顺带浇水

```python
status = can_plant(...)
if status != "ok": return status
world.crops[key] = Crop(crop_name)
if soaked: _soak(world, key)
return "ok"
```

**不扣种子**——扣物品是调用方的事（种子可能来自背包，也可能来自快捷键直接使用）。`soaked` 承接成员 5 的"湿土播种即刻浇水"，复用同一个 `_soak` 而不是重写两行。

### 1.8 `_soak` — 全模块唯一知道"浇过水"是什么的函数

```python
world.watered.add(key)              # 地块标记：雨和洒水器扫田用
crop = world.crops.get(key)
if crop is not None:
    crop.watered = True             # 作物标记：advance_day 的生长判定用
```

两行必须同时做。只做第一行：地是湿的但作物不长；只做第二行：洒水器扫田漏空格子。四条路径（壶、雨、洒水器、湿土播种）都汇到这里。

### 1.9 `harvest` — 四段结构

```python
crop = world.crops.get(key)
if crop is None or not crop.ready_to_harvest:
    return None                     # 段1：没有/没熟 → None，不是异常
roll = rng or random                # 可注入随机源（测试用）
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
        on_harvest(name, qty)       # 段3：回调必须在删除之前
if remove:
    world.crops.pop(key, None)
    world.tilled.discard(key)       # 段4：一次性作物收完地也回退
return {"item": name, "qty": qty, "note": note,
        "flag": flag, "removed": remove, "color": color}
```

三个细节：

- `rng or random`：测试塞固定种子的 `Random`，把"幸运双倍"变成确定性断言；
- `qty == 0` 跳过 `inv.add`，但仍返回记录 → "倒霉颗粒无收"也能弹提示、播音效；
- 返回值就是给 UI 的说明书：`flag` 决定弹什么字，`note` 是日志后缀，`color` 有兜底可直接喂粒子系统。

### 1.10 `advance_day` — 四步，不许整理

```python
for crop in list(world.crops.values()):   # 1 生长（读昨天的 watered）
    crop.advance_day()
world.watered.clear()                     # 2 清空今天
if will_rain:                             # 3 下雨
    for key in list(world.tilled): _soak(world, key)
for (sx, sy), kind in (...).items():      # 4 洒水器
    for dx, dy in SPRINKLER_AREA.get(kind, ()):
        key = (AREA_FARM, sx + dx, sy + dy)
        if key in world.tilled: _soak(world, key)
```

换序的后果是可预测的灾难：2 提到 1 前 → 所有作物永远没浇过水，一天不长；3 提到 1 前 → 下雨多算一天生长。这条被 `test_farming.py` 的黄金对照锁死（40 世界 × 28 天，0 处不一致）。

`list(...)` 不是多余的：断开迭代器与字典的联系，避免 `dictionary changed size during iteration`。

---

## 2. `economy.py`

### 2.1 三个模块级对象

```python
FLAT_SELL = {"stone": 5, "wood": 5, "copper": 60, "iron": 120, "gold_ore": 300}
HOT = {"item": None}      # 共享可变字典，shop_system.HOT is economy.HOT
HOT_MULT = 1.5
KEEP_CATS = ("trophy", "relic", "bomb", "tool", "machine", "farming")
```

`FLAT_SELL` 前五个 id 全都已在 `loot.MATERIALS` 里，`price_of` 在第 3 步就返回，**改这几个数字对游戏没有任何效果**。保留是因为 `shop_system.SELL` 指向它、多处按名字导入；测试断言它与 `loot` 一致，防止后来人误改后以为调了价。

`HOT` 是同一个对象被两个模块共享，目的是联机两端对"今天什么热销"不可能有分歧。

### 2.2 模块级注入：把 `data/items.json` 并进兜底表

```python
def _local_item_prices():
    try:
        from .core.content import ITEMS
    except Exception:
        return {}
    out = {}
    for item_id, spec in ITEMS.items():
        if isinstance(spec, dict) and isinstance(spec.get("sell"), (int, float)):
            out[item_id] = int(spec["sell"])
    return out

for _item_id, _price in _local_item_prices().items():
    FLAT_SELL.setdefault(_item_id, _price)
```

用 `setdefault` 而非赋值：已有的 id 不许被内容表劫持。读不到文件就返回空字典，三个道具退回"不可卖"，不崩。

### 2.3 `price_of` — 唯一允许决定基础价的地方

```python
def price_of(item_id):
    _ensure_overlay()                        # goods.json 已叠加（幂等）
    if item_id in CROPS:          return CROPS[item_id]["sell"]
    if item_id in FISH:           return FISH[item_id]
    if loot.is_material(item_id): return loot.sell_value(item_id)
    if cooking.is_food(item_id):  return cooking.sell_value(item_id)
    if item_id in animals.PRODUCE_SELL: return animals.PRODUCE_SELL[item_id]
    if item_id in FLAT_SELL:      return FLAT_SELL[item_id]
    return 0                                 # 0 = 不可出售
```

顺序有意义：兜底表排最后，任何已注册物品都不会被兜底价抢走。

### 2.4 `unit_sell_value` — 两次 `int()` 的位置是契约

```python
val = price_of(item_id)
if val > 0 and item_id in CROPS:
    mult = getattr(getattr(player, "skills", None), "crop_value_mult", 1.0)
    val = int(val * mult)                    # 技能，只作用作物
if val > 0 and item_id == HOT.get("item"):
    val = int(val * HOT_MULT)                # 热销，只作用当天那一件
return val
```

南瓜：`320 → 361 → 541`。顺序反了是 `542`，差 1 金玩家看得出来，测试断言 `541`。

三层 `getattr` 是防御式读取：NPC 送礼、剧情回档会传只有部分属性的替身对象。

### 2.5 `daily_hot_item` — 字符串种子

```python
rng = random.Random(f"hot|{year}|{season}|{day}")
roll = rng.random()
pool = crops if roll < 0.5 else fish if roll < 0.75 else goods
pool = pool or crops or fish            # 三级兜底，永不为空
return rng.choice(pool) if pool else None
```

字符串种子跨版本稳定且可读（调试时一眼看出是哪天）。同一天重开游戏、读档，热销品不变。

### 2.6 结算

```python
def sell(player, item_id, qty, gold):
    qty = max(0, min(int(qty), player.inv.count(item_id)))   # 夹到实际持有量
    unit = unit_sell_value(player, item_id)
    if qty <= 0 or unit <= 0:
        return 0, gold, 0                                   # 卖不出：钱不变
    earned = unit * qty
    player.inv.remove(item_id, qty)
    return earned, gold + earned, qty
```

返回三元组而不是直接改 `player.gold`：调用方能把钱与物品的变化一起写日志、一起发 `item_sold`，测试也好断言。

`bulk_sale_plan` / `settle_bulk_sale` 分成两步：UI 先拿计划画预览，玩家确认才扣货。"打开面板又取消"不会吞物品——这是重复扣款 bug 的标准预防写法。

`kept` 不计种子：种子被排除但不算"已保留的宝贝"，因为玩家知道那是自己要留的。

---

## 3. `config_loader.py`

### 3.1 三条规则

1. **坏文件必须响**：解析失败、未知 id、未知字段、类型不对 → stderr 打 `[config] ...`，然后保留代码原值。
2. **只能改已知的东西**：id 和字段都对活的注册表校验，配置能调价，造不出新物品。
3. **可选**：删掉 `config/`，游戏按字面量跑。

### 3.2 `_read` — `(mtime_ns, size)` 缓存

```python
st = os.stat(path)
stamp = (st.st_mtime_ns, st.st_size)
hit = _cache.get(path)
if hit is not None and hit[0] == stamp:
    return hit[1]
```

一次启动里五张注册表都要读 `goods.json`，不能重复解析。用纳秒级 mtime 是因为秒级精度在快速连续保存时会漏判。异常整体捕获 → `{}`，坏文件不致命但一定出声。

### 3.3 `_as` — 为什么 `"85"` 不算 85

```python
if typ is bool:
    return value if isinstance(value, bool) else None
if typ is int:
    if isinstance(value, bool):            return None   # True 不是 1
    if isinstance(value, int):             return value
    if isinstance(value, float) and value.is_integer(): return int(value)
    return None
```

`bool` 是 `int` 的子类，不排掉会让 `"premium": true` 被当成 `grow = 1`。字符串不转数字：带引号几乎总是手误。`85.0` 允许：JSON 里写 `85.0` 无害。

### 3.4 `apply_crops` — 逐字段校验 + 逐字段记账

```python
for key, typ in _CROP_FIELDS.items():
    if key not in fields:      continue
    val = _as(fields[key], typ)
    if val is None:
        _warn(f"{name}: {crop_id}.{key} = {fields[key]!r} is not "
              f"{typ.__name__}, kept {entry.get(key)!r}")
        continue
    if key not in entry and typ is bool and val is False:
        continue                            # "premium": false 对普通作物是空操作
    if entry.get(key) != val:
        entry[key] = val
        _record(name, "crops", crop_id, key)   # 写进 LAST_APPLIED
```

警告里同时给出错的值和保留的旧值，策划不用去翻源码确认发生了什么。颜色单独处理（三元组而非标量）。

### 3.5 四个 `apply_*` — 同一模子，四种表形状

| 函数 | 目标结构 | 特殊处理 |
| --- | --- | --- |
| `apply_sell_dict` | `{id: {"sell": n}}` | `loot` / `cooking` 共用 |
| `apply_sell_flat` | `{id: n}` | 畜产是扁平字典 |
| `apply_fish` | `{id: (label, price, ...)}` | 元组不可变，改价需切片重建并同步 `FISH` |
| `apply_prices` | `{id: {"price": n}}` 或 `(label, price)` | 两种形状都接 |

`apply_fish` 这一行值得看：

```python
fish_data[fish_id] = (row[0], val) + tuple(row[2:])
```

保留第 0 位、替换第 1 位、原样接回后面所有位。以后鱼的记录多一列"季节"，这行自动兼容。

### 3.6 `apply_goods_all` — 时机契约

```python
def apply_goods_all(force=False):
    global _goods_done
    if _goods_done and not force:
        return {}
```

不能在建表时就调用：`loot.MATERIALS` 在导入期间还在长大（`artisan_system`、`forage` 会陆续注册）。叠得太早，后来注册的物品会被静默漏掉——配置里有它们的价格，却不生效，也不报错，因为解析时它们还不存在。

因此只在 `systems/__init__` 导入完全部 mixin 之后调一次；`economy.price_of` 里的 `_ensure_overlay()` 只作兜底。

### 3.7 `check()` / `main()` — 自检

```python
before = copy.deepcopy(crops.CROPS)
after  = copy.deepcopy(crops.CROPS)
apply_crops(after)                        # 只在副本上跑
for cid in sorted(after):
    for key in _CROP_FIELDS:
        if before[cid].get(key) != after[cid].get(key):
            out.append(f"crops {cid}.{key}: {before[cid].get(key)} -> {after[cid].get(key)}")
```

手法是**深拷贝 + 差量对比**：在副本上跑 overlay，比对前后每个字段。所以它既能列出"随包配置会改什么"，又完全不碰正在运行的游戏，可以安全地从命令行调用。

```python
if LAST_UNKNOWN:
    print(f"FAILED: {len(LAST_UNKNOWN)} unresolved id(s): ...")
    return 1
print("OK: every id resolved")
return 0
```

`return 1` 让它能当 CI 或提交前钩子。

当前输出：

```
config dir: ...\MilkfrogValley1\config
no overrides -- the config files match the code's numbers
OK: every id resolved        （退出码 0）
```

"no overrides"＝随包 JSON 与代码字面量完全一致，是纯镜像，不含隐藏改动。

---

## 4. `crops.py` 里属于本模块的三段

```python
CROPS = { ...23 条字面量... }            # ① 代码里的原始数字

from .core.content import CROP_DATA      # ② 成员 5 的内容表（先）
for key, spec in CROP_DATA.items():
    base = CROPS.get(key, {})
    CROPS[key] = dict(base, season=base.get("season", "Spring"),
                      grow=spec["grow"], sell=spec["sell"], seed=spec["seed"],
                      regrow=0, color=tuple(spec["color"]))

from . import config_loader as _cfg      # ③ 本模块的平衡表（后）
_cfg.apply_crops(CROPS)
```

- `dict(base, **updates)` = 以旧值打底、只覆盖指定键。所以草莓原有的 `premium: True` 和 `season` 不会被内容表抹掉（初版是直接赋新字典，会丢 `premium`）。
- `regrow=0` 是硬编码，因为 `data/crops.json` 没有这个字段。
- 加载顺序：内容表在前、平衡表在后 → **一个 id 只有一个所有者**。`config/crops.json` 因此只有 18 条，故意不含 `data/crops.json` 拥有的 5 个 id。

---

## 5. `inventory.py`（非本模块所写，但要能讲）

```python
self.items = {item_id: qty}            # 真数据
self.hotbar_order = [...]              # 只存顺序（HOTBAR_SIZE = 10）
self.backpack_order = [...]            # 只存顺序
self.selected = 0
```

自愈在 `_reconciled`：读视图时剔掉"顺序里有但物品没了"的、补上"物品有但不在任何顺序里"的。价值是**写入方不必维护不变量**——别的系统随便写 `items[id] = n`，下一次读就正确。

`add` / `remove` 同时维护三份；`remove` 会同时清 `hotbar_order` 与 `backpack_order`，比原实现更严（原来只清一个，靠下次自愈补）。

---

## 6. 两条端到端走查

### 6.1 按 E 收一颗南瓜

| 步 | 位置 | 发生什么 |
| --- | --- | --- |
| 1 | `actions_system` 交互第 5 步 | 调 `farming.harvest(world, inv, area, gx, gy, fortune=..., on_harvest=...)` |
| 2 | `farming.harvest` | 查 `world.crops[key]`，`ready_to_harvest` 为真 |
| 3 | 同上 | `crop.harvest()` → `("pumpkin", False)`（复熟，不删） |
| 4 | 同上 | 幸运日掷骰 → `qty = 2` |
| 5 | 同上 | `inv.add` → `on_harvest` 回调（工坊优质肥料按格子回查） |
| 6 | 同上 | 返回 dict |
| 7 | 回到 `actions_system` | 用 `color` 放粒子、`note` 写日志、`flag` 弹提示、发 `harvest` 事件、加 XP |

第 5 步的顺序（加包 → 回调 → 删除）是工坊逻辑工作的前提。

### 6.2 卖一颗南瓜

| 步 | 位置 | 结果 |
| --- | --- | --- |
| 1 | `shop_system` | 调 `economy.unit_sell_value(player, "pumpkin")` |
| 2 | `price_of` | 命中 `CROPS["pumpkin"]["sell"]` → `320` |
| 3 | `unit_sell_value` | 作物 → `int(320 × 1.13) = 361` |
| 4 | 同上 | 若是热销 → `int(361 × 1.5) = 541` |
| 5 | `economy.sell` | `earned = 541 × qty`，`inv.remove`，返回 `(earned, gold+earned, qty)` |
| 6 | 回到 `shop_system` | 音效、日志、`item_sold` 事件 |

---

## 7. 契约清单（改动前必看）

### 顺序契约

| 位置 | 契约 | 违反后果 |
| --- | --- | --- |
| `advance_day` | 生长 → 清空 watered → 雨 → 洒水器 | 作物每天快一天或慢一天，全服一致 |
| `harvest` | `on_harvest` 在删除作物之前 | 优质肥料静默失效，不报错不崩 |
| `unit_sell_value` | 先技能倍率、后热销倍率，各截断一次 | 部分物品差 1–2 金 |
| `crops.py` | `data/` 先、`config/` 后 | 一个数字两个所有者 |

### 时机契约

| 位置 | 契约 | 违反后果 |
| --- | --- | --- |
| `apply_goods_all` | 必须在全部 mixin 导入完之后 | 后期注册的物品价格静默不生效 |
| `_ensure_overlay` | 只在 `price_of` 开头兜底一次 | 重复叠加（幂等，但白跑） |

### 数据契约

| 位置 | 契约 |
| --- | --- |
| `data/crops.json` | 无 `regrow` 字段 → 覆盖后强制 0（一次性作物） |
| `data/items.json` | 只提供 `sell`，价格并入 `FLAT_SELL` 的兜底层 |
| 事件总线 | `crop_planted` / `harvest` / `item_sold` / `day_started` / `valley_tilled`，改参数名会静默失效 |

---

## 8. 建议的读码顺序

1. `farming.py` 顶部 docstring（1–33 行）——接口与两条顺序契约都在这里；
2. `farming.py` 的 `can_plant` / `plant` / `_soak`（约 79–139 行）——状态码 + 单一入口，是全模块骨架；
3. `economy.py` 的 `price_of` / `unit_sell_value`（约 101–131 行）——定价链就这 30 行；
4. `config_loader.py` 的 `_read` / `_as`（约 58–107 行）——理解这两个，四个 `apply_*` 是同一个模子；
5. `config_loader.py` 的 `check` / `main`（约 302–388 行）——不改运行状态的自检，答辩最好讲的一段。

---

## 9. 想改一处的时候改哪里

| 想做的事 | 改哪里 | 不要改 |
| --- | --- | --- |
| 调作物价格/周期 | `config/crops.json` | 不改 `crops.py` 字面量，也不改 `data/crops.json`（别人的） |
| 加一种新商品价格 | `config/goods.json` 对应段 | 不改 `loot.py` / `cooking.py` 字面量 |
| 加一种新作物 | 先在 `crops.py` 的 `CROPS` 注册，再在 `config/crops.json` 调价 | 不能只写配置——"物品是否存在"只有一处答案 |
| 改浇水的含义 | `farming._soak` | 不要在调用方补标记 |
| 加新的售价加成 | `economy.unit_sell_value` 的链上，注意位置与截断 | 不要散在 UI 里 |
| 加新的事件 | 在调用方 `emit`，规则层不碰事件 | 不要为了发事件让 `farming` 依赖 `systems` |

---

## 10. 验证命令

```powershell
$env:SDL_VIDEODRIVER="dummy"; $env:SDL_AUDIODRIVER="dummy"
python tools\smoke_test.py        # 483 passed, 0 failed
python -m src.config_loader       # no overrides / OK: every id resolved
```
