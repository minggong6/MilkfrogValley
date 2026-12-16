# 奶娃谷物语 0.5.1

在 [Harvest Duo](https://github.com/Intelisgod/harvest-duo) 上改造的本地双人农场。奶娃和奶粉可以种地、造房、买卖和斗舞。12 位访客、16 位村民和原作的 8 位镇民都换上了奶娃家族的原图，聊天时能触发表情包。

## 0.5.1 鸡舍和湖边

- 农场东边的鸡舍里有 4 只奶鸡和 3 只奶蛋，白天可以开盲盒，夜里可以叫奶蛋起床。同类角色共享对话进度和奖励。
- 鸡舍北边的湖里有奶鱼、奶鱼记者和奶豚。在岸边或栈桥上面对它们按 E 搭话。手持钓竿时会优先钓鱼，切到其他工具再聊天。
- 本次更新沿用 0.5 存档。

## 0.5 合并版

- 按 M 打开全谷地图，点击地点查看区域和出口，Tab 定位当前区域。F7 让二号玩家集合。
- 农场、小镇和森林使用 Tiled 地图。两人可以合力砍树，雨天新锄的地也会浇湿。
- 玉米种子每份 110 G，玉米和蓝莓的基础售价分别为 85 G 和 65 G。种植和交易参数在 `config/` 目录。
- 地图改用原图生成的像素精灵，对话保留清晰头像。两位玩家可分别选择八种形象。

## 快速开始

Apple 芯片 Mac 双击「奶娃谷物语 0.5.1.app」。在主菜单直接点左下角「放映室」或右下角「演示场」。Mac 如果把功能键分配给系统，按住 Fn 再按对应功能键即可。

**用源码启动**需要 Python 3.11 或更高版本，在项目根目录运行以下命令。已在 Python 3.12、Pygame CE 2.5.8、Pillow 13.0 的 Apple 芯片 Mac 上测试。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/download_assets.py
python main.py
```

Windows 在项目根目录用 `py -3 -m venv .venv`，再在 PowerShell 执行 `.\.venv\Scripts\Activate.ps1`，之后的 python 命令相同。源码整合包已经带齐动图，可以离线游玩。下载原文件只需要 Python 标准库。制作透明精灵、头像和播放动图需要 Pillow。

Windows 已有项目虚拟环境时，可在项目根目录直接运行以下 PowerShell 命令，不触发启动器的自动更新。

```powershell
.\.venv\Scripts\python.exe main.py
```

## 90 秒演示路线

1. 点「放映室」或按 F8。共 29 段，鼠标滚轮或 PgUp / PgDn 翻页，点卡片全屏播放。空格、Esc 或鼠标左键可以跳过。用 Esc 回到主菜单。
2. 点「演示场」或按 F9。演示农场有 500 G、番茄、木材、种子和成熟的胡萝卜。第一页直接选访客，Tab 切换到放映页。选「哭泣奶粉」后，买种子会播放「报告就位」，选「我兜比脸干净」会播放「老板破防」。
3. 找「奶鱼」，选喂番茄。等两秒，脚下九格会浇水。回到演示场按 N 切成夜晚，叫醒奶蛋。第二排的奶龙兜售发财种子，肥嘟嘟能送体力餐。选「给奶龙送一份」看看他上回拿什么付的款。
4. Esc 去演示农场。靠近奶狗按 F。当天第一次会笑场，空格跳过后再连续按四次，奶狗就要申请工伤。按 H 打开手册，翻到过夜页，回车看奶娃拍闹钟。动图结束或跳过后才换日。F9 可再次打开演示场。
5. 在演示场、村民对话或演示农场按 F6 返回原进度。演示期间不会写入正式农场。演示中的 Esc 从农场退出演示，放映时仅跳过动图。

## 同屏玩法

- 主菜单和暂停菜单右上角有全屏按钮，也可按 **F11** 在窗口和全屏之间切换。
- 进入同屏农场后，右上角的「操作按键」卡片显示两位玩家的当前键位。点击卡片标题可折叠；若 F1 未被自定义绑定，也可按 **F1**。

| 操作 | 一号玩家 | 二号玩家 |
| --- | --- | --- |
| 移动 | W A S D | 方向键 |
| 使用、收获、对话 | 空格或左键 | 回车 |
| 切换物品 | Q / E | 逗号 / 句号 |
| 整活动作 | R | / |

- Tab 在主菜单或农场交换两人的外观，保留各自的物品。F 撸狗。面对村民按 E 对话，选择回答后自动播放动图。E 在访客或商店旁互动，在小屋床边睡觉，其他时候向后切换工具。
- 数字键 1 至 6 依次选择锄头、水壶、斧头、种子、收获物、道具。面向草地，按 1 再按空格锄地，按 4 再按空格播种，按 2 再按空格浇水。反复按 4 可切换种子。每天浇水，雨天自动浇。成熟后面对作物按使用键。
- H 打开手册，买卖、领农场委托、查看村民、过夜。I 打开背包，J 查看日志，按 M 或点击时钟下的地点名打开全谷地图，G 去村口斗舞。两人靠近，同时按 R 和 / 会合体。
- F5 快速保存，F6 在正常农场读取最近存档。Esc 打开暂停菜单，也可在菜单保存或确认读档。点击本地同屏的快捷栏只选择物品，不会同时触发农作。
- 「新建农场」需要确认。新档写入成功前不会删除旧进度。主档损坏时尝试读取最近可用备份；无可用存档或发现更高版本的存档时，暂停自动覆盖。
- 主菜单的「表情馆」可独立调整两个角色的动作。A / D 和左右方向键选动作，空格随机搭戏，P 保存合影到用户的「图片/奶娃谷物语」文件夹。
- 新增玩法针对本地同屏。局域网沿用原项目的规则，部分扩展页面保留英文。未新增剧情篇章。部分角色共用奶蛙反应动图。鸭子和鸡共用奶鸡形象，山羊和绵羊共用奶兔形象。
- 0.5 版首次运行时优先复制 0.4 版的三个农场存档、备份、上次选择和设置，再考虑旧版目录。各版本之后独立保存。Mac 默认存档位置为 `~/.local/share/NaiwaValley-0.5/`。

## 文件、素材和验证

- [角色原图清单](data/character_sources.json) 记录 36 张 [NaiwaHub 站内素材](https://naiwahub.com/zh/assets?view=model) 的来源。奶狗使用站内实际封面地址。原始 WebP 在 `assets/characters/raw/`。原角色包和三视图合图也保留在 `assets/raw/` 和 `assets/characters/frog-turnaround.png`。
- 运行 `python scripts/download_assets.py` 会跳过已有的有效文件，补齐缺失或损坏的资源。用 `--force` 可强制重新下载。透明图保留原有透明度，单色浅背景从四角按容差去除，肥嘟嘟海报额外去除蓝天和灯塔。裁剪后的原图、68 像素高精灵和 128 × 128 头像都在 `assets/characters/`，共 39 组，包含方向和别名。左向由右向水平翻转，走路时轻微弹跳并左右倾斜 6 度。奶娃头像单独采用托腮原图。
- [动图文件和详情页](assets/memes/README_ASSETS.md) 对应放映室的 [片单和字幕](data/clips.json)。[默认反应](data/reactions.json) 由角色选取，[特殊分支](data/npcs.json) 由对话选择决定。地图、头像和动图分开加载。找不到同名 GIF 或解码失败时自动尝试动态 WebP，两者都无效时展示带文件名的奶娃提示卡。游戏全程可离线运行。
- `python main.py --check-assets` 检查原图、精灵和头像，并逐段解码动图。用 `python main.py --cinema` 直接进入放映室。
- 原创作者素材的使用许可需单独核实。此版本供本地试玩。

### 回归测试

```sh
python -m unittest -v scripts.test_download_assets
python tools/test_character_images.py
python tools/test_meme_playback.py
python tools/test_guests.py
python tools/test_naiwa_pet.py
python tools/member5_smoke.py
python tools/test_menu_flow.py
python tools/test_conversation.py
python tools/test_savegame.py
python tools/test_valley_chinese_font.py
python tools/test_keyboard_movement.py
```
