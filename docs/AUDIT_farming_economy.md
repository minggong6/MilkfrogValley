# 农业系统与经济系统 — 存量代码审计

**审计范围**：成员 2 职责（耕地 / 播种 / 浇水 / 收获、作物与生长周期、背包数据、买卖与金币结算、价格与资源消耗、测试）
**审计对象**：本仓库当前克隆版本 `b4888cf`（`git log` 仅有一条 clone 记录）
**方法**：静态走查（函数级定位）+ 数据核算（从 `crops.py` 数据表实算经济指标）+ 事件/存档链路追踪
**行号约定**：所有行号对应上述 commit；改动后请以函数名为准

---

## 0. 一句话结论

这条职责的**功能已经 100% 实现并可运行**，但实现分散在 6 个文件、以「工具交互 + 菜单 UI」的形式存在，缺少独立可测的规则层；交付物要求的 `farming.py`、`economy.py` 与作物/商品配置文件**不存在**。

因此本职责的真实工作量是：**抽取规则层（约 300 行新代码）+ 配置外置 + 补经济测试**，而不是从零实现玩法。任何"新建一套平行实现"的做法都会造成双份逻辑，属于本任务最大的返工风险（见 §6.1）。

---

## 1. 任务要求 ↔ 实现位置对照

| # | 任务书要求 | 现有实现 | 状态 |
|---|---|---|---|
| 1 | 扩展耕地机制 | `systems/actions_system.py` `use_tool` → `name == "hoe"`（690–701），AoE 由 `_aoe_cells`（226–237）按工具等级展开 | ✅ 已实现 |
| 2 | 播种机制 | 同文件 `name.startswith("seed:")` 分支（669–684） | ✅ 已实现 |
| 3 | 浇水机制 | 同文件 `name == "watering_can"`（702–715） | ✅ 已实现 |
| 4 | 收获机制 | `player_action` 第 5 步（587–620），含幸运/厄运分支 | ✅ 已实现 |
| 5 | 多种作物 + 生长周期 | `crops.py`：`CROPS` 20 种（16 常规 + 4 高价），`Crop.advance_day`（93–102）、`Crop.harvest`（104–111） | ✅ 已实现 |
| 6 | 每日生长结算 | `game.py` `on_new_day`（563–595）：逐株推进 + 浇灌状态清零 | ✅ 已实现（位置不当，见 §2.4） |
| 7 | 背包物品数据管理 | `inventory.py`：`Inventory`（23–176），10 格快捷栏 + 背包、自愈式排序 | ✅ 已实现，质量良好 |
| 8 | 购买 / 出售 / 金币结算 | `systems/shop_system.py`：`do_shop_select`（212–281）买入、`_sell_items`（289–305）、`sell_all`（306–338） | ✅ 已实现 |
| 9 | 作物价格与资源消耗 | `shop_system.sell_value`（83–98）/ `unit_sell_value`（99–108）、`settings.TOOL_ENERGY`、`craft.RECIPES` | ✅ 已实现，设计合理 |
| 10 | 农业与交易测试 | `tools/tests/test_farming.py`（11 个 check，含端到端种收卖）；**无** `test_economy.py` | ⚠️ 一半 |
| 11 | 交付 `farming.py` | 不存在 | ❌ 缺 |
| 12 | 交付 `inventory.py` | 已存在（177 行） | ✅ |
| 13 | 交付 `economy.py` | 不存在（能力在 `shop_system.py`） | ❌ 缺 |
| 14 | 交付作物/商品配置文件 | 数据硬写在 `crops.py` / `shop_system.py` / `animals.py` / `cooking.py` 的 Python 字面量里 | ❌ 缺 |

---

## 2. 农业链路（逐环节）

### 2.1 整地（till）

| 项 | 内容 |
|---|---|
| 入口 | `actions_system.use_tool` → `name == "hoe"`（690–701） |
| 前置判定 | 区域必须是 `farm`；地块 tile 属于 `GRASS / GRASS2 / DIRT / PATH`；非实心；`(area, gx, gy)` 不在 `world.tilled` |
| 写入 | `world.tilled.add(key)`，逐格尘土粒子 |
| 代价 | 能量 `_tool_energy(p, "hoe")`（238–242） |
| 副作用 | 成功至少一格才播 `till` 音效 + `_grant_xp(p, "farming", 3)`（`progress.py:114`） |

**AoE 等级表**（`_aoe_cells`，按朝向展开，219–237）：tier 0 `1×1`、1 `3×1`、2 `5×1`、3 `3×3`、4 `5×3`。能量**不随格数增加**，只随等级折扣 —— 这是"升级工具 = 提升单位能量产出"的核心机制。

### 2.2 播种（plant）

| 项 | 内容 |
|---|---|
| 入口 | `use_tool` → `kind == "item"` 且 `name` 以 `seed:` 开头（669–684） |
| 前置判定 | `key in world.tilled` 且 `key not in world.crops`；`CROPS[crop]["season"] == time.season` |
| 写入 | `world.crops[key] = Crop(crop_name)`，扣 1 个种子 |
| 事件 | `emit("crop_planted", p=p, crop=crop_name)` |
| 审计发现 | **播种不消耗能量**（早于 686 行的能量扣除），与整地/浇水不对称；若要做"资源消耗机制"设计，这里是可调点，改动前需确认不是刻意设计 |

### 2.3 浇水（water）

| 项 | 内容 |
|---|---|
| 入口 | `use_tool` → `name == "watering_can"`（702–715） |
| 写入 | `world.watered.add(key)`；若该格有作物则 `crop.watered = True` |
| 代价 | 能量（同上），AoE 同等级表 |

### 2.4 每日结算（day rollover）——核心但位置不当

`game.py` `on_new_day`（563–595）按顺序做四件事，**四件事相互依赖，拆开时不能改变顺序**：

1. `for key, crop in self.world.crops.items(): crop.advance_day()`（564–566）
2. `self.world.watered.clear()`（567）
3. 天气若 `weather.waters(...)`（雨天/雷雨）→ 所有已耕地重新标记为已浇水（569–574）
4. 洒水器：`sprinkler` 补上下左右 4 格，`sprinkler2` 补 3×3（577–591）

顺序的意义：先按"昨天的浇水状态"推进作物，再清空，再由天气/洒水器为"今天"补水。**任何重排都会让作物生长快一天或慢一天。**

→ 建议整体迁移到 `farming.advance_day(world, weather, sprinklers)`，`game.on_new_day` 只留一行调用。

### 2.5 生长规则（`crops.Crop`）

```text
age += 1  当且仅当：本株已浇水 且 尚未成熟
速度肥料：若 crop.fert == "fertilizer" 且 (age % 3 == 0) 且仍未成熟 → 再 +1
浇水标记在 advance_day 末尾无条件清空
成熟 = age >= data["grow"]
```

关键不变量（测试必须守住）：

- **不浇水不生长**，但也不会枯死（`dead` 字段存在但当前无逻辑写入）
- 速度肥料是"每第 3 个生长夜多一级"，不是倍率；`grow=4` 的作物实际 3 夜成熟
- 成熟后不再累加 `age`（`and not self.grown` 守卫），因此 `growth_ratio()` 上限为 1.0

### 2.6 收获（harvest）

`player_action` 第 5 步（587–620）：

1. 目标格有作物且 `ready_to_harvest` → 进入收获；**若当前手持镐子则跳过**，交给 `use_tool` 走"清除地块"分支（740–750）
2. `crop.harvest()` 返回 `(name, remove)`
3. 幸运（`fortune == "lucky"`，50% 概率）→ 数量 ×2，飘字 `LUCKY x2!`
4. 厄运（`fortune == "unlucky"`，25% 概率）→ 数量 0，飘字 `Spoiled!`
5. `inv.add(name, qty)` + `emit("harvest", ...)` + XP 8
6. `remove` 为真才删作物**并回退耕地**（`world.tilled.discard`）

### 2.7 再生作物（regrow）

```python
# crops.Crop.harvest
if regrow > 0:
    self.age = grow - regrow      # 例：番茄 grow=11 regrow=4 → age=7，4 天后再次成熟
    return name, False
return name, True
```

10 种作物有再生（strawberry / green_bean / grape / tomato / blueberry / pepper / cranberry / corn / eggplant / ice_berry）。**再生作物收获后地块保持耕地状态**，这一条直接影响耐久与经济计算，迁移时最容易漏。

### 2.8 肥料（fertilizer）

- 数据在 `crops.FERTILIZERS`：`fertilizer → speed`、`quality_fertilizer → quality`
- 铺设状态在 `ArtisanMixin.fert_tiles`（`artisan_system.py:645`），存档键由该域自己写（`656`）
- 生长读的是 `Crop.fert`（artisan 铺设时复制过去），因此 `crops.py` 不需要知道地块
- `quality` 的翻倍判定不在 `crops.py`，在收获事件的下游（`artisan_system.py:1043` 起的 `_on_event_artisan_harvest`）

→ 这是一条**跨模块的隐形依赖**：审计"产量为什么翻倍"时容易只查 `crops.py` 而漏掉。

### 2.9 闲置耕地回草

`farm_system._revert_idle_tilled`（56–80）：空置 2 个早晨且无作物、无肥料 → 恢复为草地。计数存 `self.tilled_idle`（Core 初始化 + 存档持久化）。带肥料的地块不算闲置（`test_farming.py:528` 有对应 case）。

---

## 3. 经济链路

### 3.1 价格注册表（分散在 6 处）

| 品类 | 注册表 | 位置 | 字段 |
|---|---|---|---|
| 作物售价 + 种子进价 | `crops.CROPS` | `crops.py:11–37` | `sell` / `seed` / `grow` / `regrow` / `season` / `premium` |
| 鱼 | `fishing.FISH_DATA` | `fishing.py` | 数值即售价 |
| 矿石/怪物材料 | `loot.MATERIALS` | `loot.py:15+` | `sell` |
| 料理 | `cooking.FOODS` | `cooking.py:12+` | `sell` |
| 牲畜 + 产物 | `animals.ANIMALS` / `PRODUCE_SELL` | `animals.py:8–16` | `cost` / 售价 |
| 加工品 / 机器 / 物资 | `artisan_system.MACHINES`(43) / `SUPPLIES`(60) / `GOODS`(68) | `artisan_system.py` | `price` / `sell` |
| 少量兜底 | `shop_system.SELL`（第 30 行） | `shop_system.py` | 石/木/铜/铁/金矿 |

**统一入口**：`shop_system.sell_value(item_id)`（83–98）按上表顺序查找，是价格唯一真源。`docs/TASK_no_hardcode.md` 明确要求任何系统都不得绕过它硬编码价格。

### 3.2 售价计算链（实际支付）

```text
val = sell_value(item_id)                       # 基础价
if 是作物: val *= player.skills.crop_value_mult # 技能加成（progress.py:85）
if 是今日热销: val *= 1.5                       # shop_system.HOT_MULT，全游戏唯一施加点
```

- 热销品由 `pick_hot_item(season, day, year)`（69–82）用日期做种子确定性抽取，因此存档/读档不会变
- 两次乘法都是 `int()` 截断，**顺序固定：先技能后热销**。改顺序会让价格差 1 金，属于会被玩家发现的微妙差异
- 批量出售排除了种子、料理、纪念品（`bulk_sellable`，45–52），避免"一键卖掉任务道具/回血料理"

### 3.3 买入链

| 品类 | 分支 | 单价来源 | 批量 |
|---|---|---|---|
| 种子 | `buy:<crop>` | `CROPS[crop]["seed"]` | Shift ×5，且按 `gold // cost` 夹取 |
| 牲畜 | `animal:<kind>` | `ANIMALS[kind]["cost"]` | 1 |
| 物资/机器 | `buyitem:<id>` | 菜单行自带 price | 仅 `SUPPLIES` 内可 ×5 |

金币不足时：日志 `Not enough gold!` + `error` 音效，**不做扣款**，状态无副作用。

### 3.4 资源消耗与金币

| 常量 | 值 | 位置 |
|---|---|---|
| 起始金币 | 500 | `game.py:218` |
| 死亡惩罚 | −50 金 | `game.py:818` |
| 最大能量 | 270 | `settings.py:47` |
| 单次工具能量 | 2（`max(1, round(2 × (1 − 折扣)))`） | `settings.py:49` + `actions_system.py:238–242` |
| 睡眠恢复 | 床上 100%，未睡床 55% | `game.py:609` |
| 一天时长 | 06:00 → 次日 02:00（20 小时） | `settings.py:40–41` |
| 一季 | 28 天 | `settings.py:42` |
| 工具升级 | 铜 300+5铜矿 / 铁 800+5铁矿 / 金 2000+5金矿+3精华 / 铱 5000+8铱矿+5虚空精华 | `craft.py:22–28` |

→ 270 能量 / 2 = **每天 135 次工具挥动**上限（技能折扣后更多）。这是整个经济体的产能天花板，所有价格都应相对它校准。

### 3.5 作物经济实算（审计产出，非代码原文）

假设单格、季初第 1 天种下、成熟即收、单季 28 天、无技能加成、无肥料：

| 季 | 作物 | 种价 | 售价 | 成长 | 再生 | 季内收获次数 | 季净收益 | 日均 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Spring | strawberry ★ | 150 | 120 | 8 | 4 | 6 | 570 | 20.4 |
| Spring | green_bean | 60 | 40 | 10 | 3 | 7 | 220 | 7.9 |
| Spring | cauliflower | 80 | 175 | 12 | 0 | 2 | 190 | 6.8 |
| Spring | potato | 50 | 80 | 6 | 0 | 4 | 120 | 4.3 |
| Spring | parsnip | 20 | 35 | 4 | 0 | 7 | 105 | 3.8 |
| Summer | melon | 80 | 250 | 12 | 0 | 2 | 340 | 12.1 |
| Summer | pepper | 40 | 40 | 5 | 3 | 8 | 280 | 10.0 |
| Summer | starfruit ★ | 380 | 520 | 13 | 0 | 2 | 280 | 10.0 |
| Summer | tomato | 50 | 60 | 11 | 4 | 5 | 250 | 8.9 |
| Summer | blueberry | 80 | 50 | 13 | 4 | 4 | 120 | 4.3 |
| Fall | grape ★ | 160 | 95 | 10 | 3 | 7 | 505 | 18.0 |
| Fall | pumpkin | 100 | 320 | 13 | 0 | 2 | 440 | 15.7 |
| Fall | eggplant | 20 | 60 | 5 | 5 | 5 | 280 | 10.0 |
| Fall | cranberry | 240 | 75 | 7 | 5 | 5 | 135 | 4.8 |
| Fall | corn | 150 | 50 | 14 | 4 | 4 | **50** | **1.8** |
| Winter | ice_berry ★ | 170 | 150 | 9 | 4 | 5 | 580 | 20.7 |
| Winter | frost_melon | 90 | 300 | 12 | 0 | 2 | 420 | 15.0 |
| Winter | snow_yam | 60 | 120 | 7 | 0 | 4 | 240 | 8.6 |
| Winter | winter_root | 30 | 70 | 5 | 0 | 5 | 200 | 7.1 |
| Winter | crocus | 40 | 90 | 6 | 0 | 4 | 200 | 7.1 |

★ = 高价种子（`premium: True`，在商店 "Farm Supplies" 区售卖）

**两个审计发现（可直接写进交付报告的"价格设计分析"）**：

1. **再生作物首轮必亏**：种子价 > 单次售价（葡萄 160/95、蔓越莓 240/75、玉米 150/50、草莓 150/120…），必须收 2–4 次才回本。这是有意设计（鼓励持续照料），但**任何按"卖价 − 种价"计算首轮收益的测试或 UI 都会显示亏损**，需在文档和测试里显式写清。
2. **玉米是数值陷阱**：种价 150、售价 50、14 天成熟、再生 4 天，整季仅 4 次收获 → 季净收益 50 金、日均 1.8，是所有常规作物里最低的一档（秋季次低的蔓越莓也有 135）。若任务要求"设计作物价格与资源消耗机制"，这是最该调整的一条：建议售价 50→85 或种价 150→90，并补一条回归测试锁定新的日均区间。

同理夏季蓝莓（120，日均 4.3）偏低，可一并评估。

---

## 4. 背包数据模型（`inventory.py`）

### 4.1 结构

```text
items       {item_id: qty}            # 计数表，qty 归零即删键
item_order  [item_id, ...]            # 物品首次获得顺序（稳定排序基准）
selected    int                       # 快捷栏选中下标
hotbar_order [("tool"|"item", name), ...]   # 玩家自定义顺序，覆盖全部条目
HOTBAR_SIZE = 10                      # 前 10 个在快捷栏，其余在背包
```

条目是元组 `("tool", name)` / `("item", id)`，**不是对象**，因此可直接 JSON 序列化。6 件工具固定存在，新档默认 15 个 `seed:parsnip`。

### 4.2 三条不变量

1. **hotbar_order 永远自愈**：`_reconciled()`（66–83）以真实持有条目为真集，丢弃失效项、补齐新增项。任何直接改 `items` / `item_order` 的代码（商店一键卖、读档）都不会让快捷栏错位。
2. **工具永远在最前且不可移除**：`_entries()` 每次重建 `[("tool", t) for t in TOOLS]`。
3. **背包没有容量上限**：只有"快捷栏 10 格"这一硬约束，溢出进背包，背包无限。若任务书要求"背包容量/负重"，这是需要新增的唯一功能点（见 §7）。

### 4.3 序列化

`save_system.py` 98–100 写出 `{"items", "order", "selected", "hotbar"}`，231–239 读回后调用 `reconcile()` 自愈。存档格式是"平铺键 + 域钩子"结构，新增字段必须走 `_on_save_<domain>` / `_on_load_<domain>`，**不允许直接改 save_system.py**（该文件顶部 8–9 行明确写了这条纪律）。

---

## 5. 交付物设计（缺口 → 具体动作）

### 5.1 `src/farming.py` — 农业规则层（**已落地，见 §9**）

职责：纯规则，不 import `assets` / `ui` / `pygame`（`crops.py` 顶部注释同样约束，否则循环导入）。

实际实现的公开 API（签名以此为准）：

```python
def can_till(world, area, gx, gy) -> bool
def till(world, area, cells) -> list[tuple]              # 实际翻到的格子
def can_plant(world, season, area_name, gx, gy, crop) -> str  # "ok"|"not_tilled"|"wrong_season"
def plant(world, season, area_name, gx, gy, crop) -> str
def water(world, cells, area_name) -> list[tuple]        # 实际浇到的格子
def harvest(world, inv, area_name, gx, gy, *,
            fortune=None, rng=None, on_harvest=None) -> dict | None
def advance_day(world, will_rain=False, sprinklers=None) -> None
SPRINKLER_AREA   # {item id: ((dx, dy), ...)}
```

三个刻意的设计：

- **`cells` 由调用方算**（`_aoe_cells` 依赖玩家朝向与工具等级），`farming.py` 不认识 `Player`，所以整个农业循环可以无窗口单测。
- **`harvest` 用 `on_harvest(item, qty)` 回调发事件**，回调发生在删作物**之前** —— 优质肥料的下游处理要按「地块坐标 + 作物名」再查一次作物，先删就查不到，翻倍会静默失效（`artisan_system.py` `_on_event_artisan_harvest`）。
- **`advance_day` 保留四步顺序**（作物推进 → 清空浇水 → 雨水 → 洒水器），见 §2.4。

迁移 seam（**已改完，共 5 处**）：

| 调用点 | 文件 | 改法 |
|---|---|---|
| 整地 | `systems/actions_system.py` `use_tool` | `farming.till(...)` + 逐格尘土 |
| 浇水 | 同上 | `farming.water(...)` + 逐格水花 |
| 播种 | 同上 | `farming.plant(...)` 返回码决定日志 |
| 收获 | `systems/actions_system.py` `player_action` | `farming.harvest(...)` + 飘字/粒子/音效 |
| 日结算 | `game.py` `on_new_day` | `farming.advance_day(...)` 一次调用 |

保留在原地的：粒子、音效、XP、`emit()`、飘字 —— 这些属于表现层，不进 `farming.py`。

### 5.2 `src/economy.py` — 定价与结算层（新建，约 120 行）

```python
def price_of(item_id) -> int                       # 迁 sell_value
def unit_sell_value(player, item_id) -> int        # 技能 × 热销，顺序固定
def daily_hot_item(season, day, year) -> str       # 迁 pick_hot_item
def bulk_sellable(item_id) -> bool
def buy_gold(gold, unit_price, qty) -> tuple[bool, int, int]   # (ok, new_gold, actual_qty)
def sell(player, inventory, gold, item_id, qty) -> tuple[int, int, list]  # (earned, new_gold, events)
```

`shop_system.py` 退化为"菜单构建 + 输入处理 + 动画"，价格计算全部改调 `economy`。**不必删函数**：把 `sell_value` 保留为 `economy.price_of` 的别名，避免其它 10+ 处引用（`fishing`/`cooking`/`artisan` 等）一次性改动。

### 5.3 `config/crops.json` + `config/goods.json` — 配置外置（新建）

```jsonc
// config/crops.json
{ "parsnip": { "season": "Spring", "grow": 4, "sell": 35, "seed": 20, "regrow": 0,
               "color": [210,200,150], "premium": false }, ... }
// config/goods.json
{ "fish": {...}, "loot": {...}, "cooking": {...}, "animal_produce": {...},
  "machines": {...}, "supplies": {...} }
```

加载策略（保证零回归）：**默认值仍是 Python 字面量**，`config/*.json` 存在时逐键覆盖同名条目，缺失键用默认。这样老存档、老行为不变，同时满足"策划改数值不改代码"的交付要求。加载器放 `src/config_loader.py`（约 40 行），在 `crops.py` 末尾与 `shop_system` 导入时执行一次。

### 5.4 `inventory.py` — 已达标，仅需补 2 个可选能力

1. `to_dict() / from_dict()`：把现在写在 `save_system.py` 98–100、231–239 的序列化收进类内部（存档格式不变，只是归位）
2. `capacity`（可选）：如果要交付"背包容量/堆叠上限"，这是唯一需要新增的功能，改动面在 `add()` 的返回值与 UI 提示，风险中等，建议放二期

---

## 6. 耦合与风险清单

### 6.1 最高风险：造出第二套实现

`src/` 下若新建 `farming.py` 却保留 `actions_system` 里的原逻辑不调用它，会出现"改了 `farming.py` 但游戏里不生效"。判定方法：迁移后 grep 确认旧循环体已消失，且 `tools/smoke_test.py` 仍 0 failed。

### 6.2 共享文件（必须提前和队友定边界）

| 文件 | 谁会碰 | 冲突点 |
|---|---|---|
| `systems/actions_system.py` | 战斗（剑/镐）、家具交互、床、纪念日 | 同文件多处 `elif` 链 |
| `systems/shop_system.py` | 加工品/机器（artisan）、牲畜 | 菜单行构建 |
| `game.py` | 所有人 | `on_new_day` 与 `player_action` |
| `systems/save_system.py` | 所有人 | **禁止直接改**，只加域钩子 |

建议约定：只改上述 5 个函数体，不重排 `elif` 顺序，不删除任何函数名。

### 6.3 循环导入约束

`crops.py` 顶部明确「must never import `assets`」；`assets` 反向依赖 `crops` 取作物颜色画图鉴。`farming.py` 只能依赖 `crops` / `inventory` / `world`（数据结构），不能依赖 `assets` / `ui` / `systems`。

### 6.4 存档兼容

作物存档字段：`{"name", "age", "watered", "dead"}` + 键 `"area|gx|gy"`（`save_system.py:102, 172–178`）。若给 `Crop` 加字段（例如品质星级），必须在 `_on_save_` 里加键并在 `_on_load_` 提供默认值，否则老存档读入即崩。

### 6.5 数值平衡

`advance_day` 的 +1/肥料 +1、收获幸运 ×2 / 厄运 ×0、热销 ×1.5、技能 `crop_value_mult` —— 这些是全游戏经济校准过的。重构必须用 **golden test** 守住：同一存档、同一随机种子、连续推进 N 天，产出与金币必须与重构前完全一致。

---

## 7. 测试现状与待补用例

现有 `tools/tests/test_farming.py`（11 个 check，由 `smoke_test.py` 的 `s_domain_tests` 驱动）：

| 行 | 覆盖内容 |
|---|---|
| 145 | 整地/施肥/播种/浇水/睡眠/收获/出售 端到端 |
| 255 | 加工机 放置→投料→存档→等待→收取 |
| 306 | 加工配方表与价格 |
| 342 | 增益料理 |
| 390 | 商店物资 / 热销 / `item_sold` 事件 |
| 420 | 显示名（加工品、高级洒水器） |
| 455 | 一键出售保留纪念品/工具/料理 |
| 479 | 野味料理 |
| 510 | 优质肥料翻倍 |
| 528 | 施肥地块不闲置回草 |
| 576 | 牲畜亲密度 |

**缺口 → 建议新增 `tools/tests/test_economy.py`（约 8 个 case）**：

1. 金币不足买入：不扣款、不改背包、不抛异常
2. 买入数量夹取：`gold // price` 与 Shift×5 的组合边界（余额刚好等于总价、差 1 金）
3. 卖出清空堆叠：`items` 删键、`item_order` 移除、`hotbar_order` 自愈
4. 热销 + 技能同时生效：验证"先技能后热销"的取整顺序（构造 `crop_value_mult=1.1` 的作物卖热销价）
5. `sell_all` 白名单：种子/料理/纪念品/机器不被卖出
6. 售价 0 物品：卖出无金币、无事件、无异常
7. 再生作物：收获后地块仍为耕地、`age == grow - regrow`
8. 存档往返：背包 → 存 → 读 → 快捷栏顺序与原状一致

新增 `tools/tests/test_farming_rules.py`（若做了 `farming.py` 抽取）：纯函数级，不需要起游戏窗口。

**运行方式**（当前机器未装 pygame，需先 `pip install pygame-ce`）：

```bash
py tools/smoke_test.py                  # 全量无头自检，必须 0 failed
py tools/smoke_test.py --only farm,shop # 子集
```

---

## 8. 排期建议

| 阶段 | 内容 | 出口条件 |
|---|---|---|
| D1 | 装 Git、开分支 `feature/farming-economy`、`pip install pygame-ce`、跑一次 smoke_test 记基线 | 基线 0 failed |
| D1–D2 | 完成本审计 + 与队友确认 5 处 seam 边界 | 边界表发群 |
| D3–D5 | 抽 `farming.py`，改 5 处调用点 | smoke_test 仍 0 failed + golden test 一致 |
| D6–D8 | 抽 `economy.py`，`shop_system` 只留 UI | 同上 |
| D9 | `config/*.json` + 加载器 | 改 JSON 数值后游戏内生效 |
| D10 | `test_economy.py` 8 个 case + 玉米/蓝莓价格修正（可选） | 全部通过，写进交付报告 |

---

## 附录 A：审计用命令（可复现本文行号）

```powershell
# 函数清单 + 行号
Select-String -Path src\crops.py,src\inventory.py -Pattern '^\s*(def|class) '
# 农场交互四分支
Select-String -Path src\systems\actions_system.py -Pattern 'name == "hoe"|name == "watering_can"|startswith\("seed:"\)'
# 日结算
Select-String -Path src\game.py -Pattern 'advance crops|sprinkler|def on_new_day'
# 经济函数
Select-String -Path src\systems\shop_system.py -Pattern '^def '
# 事件流量
Select-String -Path src\systems\*.py -Pattern '"crop_planted"|"harvest"|"item_sold"'
```

## 附录 B：事件总线（农业/经济侧）

| 事件 | 发出点 | 订阅方（用途） |
|---|---|---|
| `crop_planted` | `actions_system.py:678` | `coop_system`（当日统计）、`progress_system`（成就） |
| `harvest` | `actions_system.py:611` | `coop_system`、`progress_system:159`（收获数量成就）、`artisan_system:1043`（优质肥料翻倍） |
| `item_sold` | `shop_system.py:303, 336` | `coop_system:73`（当日销售额）、`progress_system:177` |
| `day_started` | `game.py:615` | 天气、日报、热销品刷新 |

> 改动这些事件的参数名会静默破坏订阅方（无异常、只丢数据），修改前先 grep 全部订阅点。

---

## 附录 C：第一步 / 第二步完成记录（`farming.py` 抽取）

### C.1 改动的文件（4 个）

| 文件 | 状态 | 内容 |
|---|---|---|
| `src/farming.py` | **新增** 175 行 | 规则层：`can_till` / `till` / `can_plant` / `plant` / `water` / `harvest` / `advance_day` / `SPRINKLER_AREA` |
| `src/systems/actions_system.py` | 改 4 处 | 整地、浇水、播种、收获改为调 `farming`；`from .. import farming` |
| `src/game.py` | 改 1 处 | `on_new_day` 的作物/浇水/洒水器三段 → `farming.advance_day(...)`；`from . import farming` |
| `tools/tests/test_farming.py` | +1 check | `farming rules: advance_day / till match the pre-refactor logic`（等价测试） |

表现层一律留在原处：粒子、水花、音效、XP（`SKILL_XP`）、`_popup` 飘字、`emit()`、`ui.log`。

### C.2 验证证据

| 验证 | 命令 | 结果 |
|---|---|---|
| 语法 | `python -m py_compile src/game.py src/farming.py src/systems/actions_system.py` | 通过 |
| 全量无头自检 | `python tools/smoke_test.py` | **453 passed / 1 failed**（新增 1 个 check） |
| 等价测试 | 套件内 `farming rules` | `advance_day 40×28 + till 40 patches: identical to old code` |
| 独立压测（临时脚本，未入库） | 300 组随机世界 × 28 天 + 200 组随机地块 | `8400 day-steps, mismatches=0`；`till 200 patches, mismatches=0` |
| 端到端数值 | `test_farming.py` e2e | 与重构前一致：`ripe after 3 nights (fertilized), harvested 1, sold +52g` |

### C.3 关于那 1 个 failed（**重构前就存在，与本改动无关**）

`domain / piano: pedal voices, frozen-room notes, hint pills`（`test_piano.py:430`）在**原始代码的干净副本**上同样失败：

- 基线副本（把 3 个文件回滚到重构前 + 删掉 `farming.py`）：`452 passed, 1 failed`，失败项同一个
- 当前代码：`453 passed, 1 failed`，失败项同一个

原因是该 check 断言合成器通道音量比值（`min(vols) >= max(vols)*0.8`），在无头 / dummy 音频驱动下音量随运行随机波动，属既有的音频后端相关脆弱断言，与农业逻辑无关。修不修由钢琴模块的负责人决定。

另：单独跑 `--only domain` 时会多出一条 `core: LAN client never overwrites its own save`（断言 `no local save to protect`），那是该用例依赖前序用例留下的存档，属于 `--only` 子集运行的已知依赖，全量跑不出现。

### C.4 下一步（未做）

1. `src/economy.py`：迁出 `sell_value` / `unit_sell_value` / `pick_hot_item` / 买卖结算（§5.2）
2. `config/crops.json` + `config/goods.json` + `src/config_loader.py`（§5.3）
3. `tools/tests/test_economy.py` 8 个用例（§7）
4. 玉米（季净 50 金）与蓝莓（120 金）的价格修正（§3.5）


### C.5 第三步完成记录：`economy.py` + 配置层（已提交）

| 交付物 | 状态 | 说明 |
| --- | --- | --- |
| `src/economy.py` | 已完成 | 定价/结算规则层，纯函数，不 import pygame；`price_of` 是唯一基础价来源，`unit_sell_value` 固定「技能 → 热销」两次 `int()` 截断 |
| `src/config_loader.py` | 已完成 | JSON 覆盖层，非第二数据源：文件缺失/损坏/未知 id/类型错误一律忽略并回落到代码字面量 |
| `config/crops.json` | 已完成 | 20 种作物 × season/grow/sell/seed/regrow/color/premium，当前值与代码完全一致 |
| `config/goods.json` | 已完成 | loot 121 / cooking 26 / fish 33 / animal_produce 5 / machines 5 / supplies 2 |
| `src/systems/shop_system.py` | 已退化 | 只留 UI；`SELL/HOT/HOT_MULT/KEEP_CATS` 为 `economy.*` 别名（`HOT` 同一 dict 对象），4 个取值函数改为一行委托 |
| `tools/tests/test_economy.py` | 已完成 | 10 个 check（原 8 个 + 配置覆盖 2 个） |

覆盖层挂载点（每处 2 行，均在注册表字面量之后、派生数据之前）：

| 文件 | 调用 | 必须在派生之前，因为 |
| --- | --- | --- |
| `crops.py` | `apply_crops(CROPS)` | `FRUITS` 与后续 `artisan_system.GOODS` 的价格由作物售价派生 |
| `loot.py` | `apply_sell_dict(MATERIALS, "loot")` | 工坊原料价在建表时被读取 |
| `cooking.py` | `apply_sell_dict(FOODS, "cooking")` | 同上 |
| `animals.py` | `apply_sell_flat(PRODUCE_SELL, ...)` | 同上 |
| `fishing.py` | `apply_fish(FISH_DATA)` | `FISH = {k: v[1] ...}` 在其下一行派生 |
| `systems/artisan_system.py` | `apply_prices(MACHINES/SUPPLIES, ...)` | `MACHINES` 被 `craft.py` 与商店读取 |

验证证据：

| 项目 | 结果 |
| --- | --- |
| 全量 smoke test | `464 passed, 1 failed`，失败项仍是既有的 `piano: pedal voices`（C.3 已归因） |
| 关键数值未变 | `hot=parsnip 35g->52g`、`sold +52g`、`sell all kept 12 kinds`、`pumpkin 320→361→541g` |
| 覆盖真的生效 | 手工把 `config/crops.json` 的 parsnip sell 改成 999 → `price_of("parsnip") == 999`；还原 → 35 |
| 容错 | 注入 `{"sell": "abc"}`、未知作物、未知 loot id → 均返回空改动列表且价格不变 |

### C.6 仍可选（设计决策，未做）

1. 玉米（`sell 50 / seed 150 / grow 14 / regrow 4`）季净 50 金、日均 1.8 金，全场最低；蓝莓季净 120 金。若调整，直接改 `config/crops.json` 即可，无需碰代码，但建议同时补一条锁定日均区间的回归测试。
2. 所有再生作物首轮必亏（需收 2–4 次回本），属数值设计而非缺陷，是否要平滑看策划。

### C.7 数值修正：玉米与蓝莓（已提交）

判断标准：**日均收益应与种价投入、操作量成比例**——复收作物因多浇水多跑腿，日均应高于单收作物，但不能出现「投入最高、产出最低」的反例。

| 作物 | 项 | 改前 | 改后 |
| --- | --- | --- | --- |
| corn 玉米（Fall, 首熟 14 / 复熟 4） | 种价 | 150 | 110 |
| | 售价 | 50 | 85 |
| | 季净 / 日均 / ROI | 50g / 1.8 / 33% | **230g / 8.2 / 209%** |
| blueberry 蓝莓（Summer, 首熟 13 / 复熟 4） | 种价 | 80 | 80（不动） |
| | 售价 | 50 | 65 |
| | 季净 / 日均 / ROI | 120g / 4.3 / 150% | **180g / 6.4 / 325%** |

定位依据：玉米落在南瓜 7.9/日 与茄子 10.0/日 之间（秋季中档）；蓝莓作为夏季最便宜的复收作物，低于番茄 8.9/日，但明显优于改前。两个作物均未改变生长周期，所以玩家的浇水节奏、UI 显示天数、存档字段全部不受影响，只动了钱。

同步位置：`src/crops.py` 字面量 与 `config/crops.json`（配置覆盖在导入时生效，两处必须一致，否则 JSON 会把旧价盖回去）。

回归锁：`test_economy.py` 新增 `crop balance` check——
- 全部 20 种作物整季净收益 > 0（杜绝「种了就亏」的陷阱作物）
- 玉米日均锁在 7.5–9.5、ROI ≥ 1.5x
- 蓝莓日均锁在 5.5–7.5、ROI ≥ 2.0x
- 该 check 读的是 `CROPS`（已叠加 config），因此同时验证了配置覆盖真的到达了运行时表

结果：全量 smoke test `465 passed, 1 failed`，失败项仍是既有的 `piano: pedal voices`。

### C.8 复查与优化：三个真 bug + 两处加固（已提交）

复查方法：把 `farming.py` / `economy.py` / `config_loader.py` 与 `b4888cf` 的原始代码逐段对照，并给配置层加上"出问题必须出声"的诊断，再用诊断结果反查设计缺陷。

#### 抓到的三个真 bug

| # | 问题 | 根因 | 后果 | 修法 |
| --- | --- | --- | --- | --- |
| 1 | `goods.json` 里约 90 个 id 被永久忽略 | 覆盖挂在 `loot.py` 末尾，但 `loot.MATERIALS` 在 `artisan_system`（工坊产物/机器）和 `forage`（野果）导入时才继续增长 | 工坊产物、野果、奶酪、蜂蜜**全部不可调**，且毫无提示 | 改成延迟应用：`apply_goods_all()` 在 `systems/__init__` 末尾（全部 mixin 导入完）执行，`economy.price_of` 做一次懒兜底 |
| 2 | 我自己的配置把改价效果又盖了回去 | `jam_blueberry`/`wine_*`/`pickles_corn`/`juice_corn` 的售价是**导入时由作物价派生**的，`goods.json` 却存了改价前的快照 | 玉米 50→85 后，果酱/腌菜价格被配置文件拉回旧值——等于数值修改在派生链上失效 | 派生值不进配置：`goods.json` 的 loot 段只保留 `loot.py` 字面量里**自己定义**的 30 个 id，工坊产物与野果彻底剔除 |
| 3 | 配置写错全静默 | 解析失败、id 拼错、`"85"` 当数字、`85.5` 截断、`"false"` 变 `True`（`bool("false")` 是真） | 策划改了没生效，没人知道 | 严格类型 + stderr 警告 + `LAST_UNKNOWN` / `LAST_APPLIED` 诊断集合 |

顺带发现：`premium` 被写到 16 个原本没有该键的作物上（`"premium": false` 与缺键等价，但会污染诊断），已让"缺键 + false"成为 no-op。

#### 两处加固

| 项 | 说明 |
| --- | --- |
| `FLAT_SELL` 死代码 | 5 个 id 全在 `loot.MATERIALS` 里，`price_of` 永远走不到那一行，改它无效。已标注为 fallback，并加 check 断言两处价格一致 |
| 重复读文件 | `goods.json` 原先一次启动被解析 5 遍，改为按 `(mtime, size)` 缓存 |

#### 核对后确认"不需要改"的地方

- `farming.harvest` 与原始 587–620 行逐条等价：运气判定顺序、先 `inv.add` 再发 `harvest`、删作物时机、"pickaxe 选中时不走收获"的分支全部一致
- 播种分支的消息映射与原始一致（原代码也把"未耕地"和"已占用"合成一条提示）
- `sell_all` 遍历顺序仍是 `inv.items.keys()`，与原实现同序
- `Inventory.remove` 比原手写逻辑更严：同时清理 `item_order` 与 `hotbar_order`（原来留给下次 `_reconciled` 自愈）

#### 验证

| 项目 | 结果 |
| --- | --- |
| 全量 smoke test | `467 passed, 1 failed`（失败项仍是既有 `piano: pedal voices`） |
| 启动诊断 | `LAST_UNKNOWN = []`，`LAST_APPLIED = {}`（随仓库发布的配置是纯镜像，不改变任何数值） |
| 派生值跟随 | `jam_blueberry 180`、`pickles_corn 220` 随玉米改价自动重算，不再被配置拉回 |
| 改配置生效 | `goods.json` 的 sardine 改 99 → `price_of("sardine") == 99`；`machine_keg` 改 7777 → 机器价 7777；还原后复原 |
| 配置写错 | 注入 8 处错误（字符串数字、小数、`"false"`、未知作物、未知鱼、未知机器）→ 8 条 stderr 警告，0 处生效，注册表原值不动 |
| 新回归锁 | `shipped config only tunes independent prices`（20 作物 / 30 of 30 loot 字面量 id / 0 派生钉死）、`config typos warn on stderr and change nothing`、`FLAT_SELL agrees with loot.MATERIALS` |

---

## 附录 D — 合并 main（成员 5 的内容与 UI 分支）

### D.1 合入的东西

`main` 领先我的分支 15 个提交，顶端 `0b8e7dd 完善奶娃谷物语成员 5：游戏 UI、双人交互与存档 (#1)`。与农业/经济直接相关的四项：

| 新增 | 内容 |
| --- | --- |
| `data/crops.json` | 5 个谷地作物（carrot / tomato / strawberry / sunflower / naiwa_fruit），带中文 label；**无 `regrow` 字段** |
| `data/items.json` | `naishi`（奶屎，1）、`weed`（神秘杂草，1）、`loofah_soup`（丝瓜汤，15） |
| `src/core/content.py` | `read()` 把三张表读成 `CROP_DATA` / `ITEMS` / `QUESTS` |
| `actions_system.py` / `shop_system.py` | 谷地全年可种、湿土播种即浇水、`valley_tilled` 事件；商店改用 `ITEMS` 现搭一份 `SELL` |

### D.2 三处冲突与解法

原则：**不动他们新增的行为，把我的规则层折过去。**

| 文件 | 冲突形态 | 解法 |
| --- | --- | --- |
| `crops.py` | 他们用循环把 `CROP_DATA` 覆盖进 `CROPS`；我在字面量后调 `apply_crops` | 两段都留，顺序定为"内容表在前、平衡表在后"，并写注释说明一个数字只有一个归属 |
| `actions_system.py` 播种块 | 他们改成内联建 `Crop` + 湿土标记；我改成调 `farming.plant` | 回到 `plant(...)`，新增 `soaked=` 参数承接"湿土即刻浇水"，事件与音效全保留 |
| `actions_system.py` 锄地块 | 他们发 `valley_tilled`；我调 `farming.till` | `till` 返回列表后逐格 `emit("valley_tilled", p=p)` |
| `shop_system.py` | 他们新建 `SELL = {**ITEMS...}`；我保留 `economy` 别名 | 保留别名（下游 4 个模块依赖它），价格改由 `economy` 从 `ITEMS` 并入 `FLAT_SELL` |

### D.3 两处 farm 侧适配

- `can_plant` 认识 `crops.VALLEY`：这 5 个 id 跳过季节检查。"全年可种"从调用方的 `or` 条件变成规则层的一条分支。
- `plant(..., soaked=False)`：成功种下且地块湿时调 `_soak`，把原本重复的两行（`crop.watered = True` + `world.watered.add`）收进同一个入口。

### D.4 数值归属：谁的表里有这个 id，谁说了算

一度把 `tomato` / `strawberry` 从 `data/crops.json` 抄进 `config/crops.json` 并沿用旧的 `regrow=4`，实测草莓日均 20.2、ROI 1883%，明显破坏平衡。判断：成员 5 的 `regrow=0` 不是漏字段，而是"低种价 + 短周期 + 一次性"的分层设计（配套把 grow 从 8 缩到 4、种价从 150 降到 30）。**因此把这两项从我的配置里删除**，5 个谷地作物完全交给 `data/crops.json`，`config/crops.json` 只管其余 18 项。

最终 23 种作物、日均 3.8（parsnip）到 20.7（ice_berry）；春季商店种子顺序 parsnip / potato / cauliflower / green_bean / carrot / sunflower / naiwa_fruit。

### D.5 三处测试修正

都是我的测试，都是既有隐患被新数据触发：

| check | 症状 | 修法 |
| --- | --- | --- |
| `empty_and_unsellable_sell_nothing` | 没隔离 `HOT`；作物从 20 变 23 后当日热销品变成 parsnip，期望 70 实得 104 | try/finally 里置 `HOT["item"]=None` 再断言 |
| `flat_sell_agrees_with_loot` | 假设 `FLAT_SELL` 每个 id 都在 `loot.MATERIALS`，新道具会 KeyError | 分两类：来自 `data/items.json` 的必须与文件一致且不在 `loot`；其余必须与 `loot` 一致 |
| `stand_ins_without_skills` | `got = int(want*MULT)` 之后仍断言 `got == want`，逻辑写反，只是此前未触发 | 热销时先把 `want` 乘上倍率再比较 |

### D.6 合并后验证

| 项目 | 结果 |
| --- | --- |
| 全量 smoke test | **483 passed, 0 failed**（此前 470/1 的 `piano: pedal voices` 由 main 的 `9869f16` 隔离修复） |
| 配置自检 | `no overrides` + `OK: every id resolved`，退出码 0 |
| 提交 | `8d5ffdd`（merge）、`f5fe5c0`（把番茄/草莓让给 data 表） |
