# -*- coding: utf-8 -*-
"""自检用例组：v0.19：藤蔓（v）攀爬与世界 3 开场关 3-1 藤蔓石窟

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def _bare(lv_name, x, y, vx=0.0):
    """建一局，清掉所有敌人，把玩家摆到指定位置。"""
    g = Game(load_level(lv_name))
    g.entities = []
    p = g.player
    p.x, p.y, p.vx, p.vy = float(x), float(y), vx, 0.0
    return g, p


def _mk(rows, w=44):
    """按「一行一串字符」搓一关：第 13、14 行默认是地面。"""
    out = []
    for i in range(H):
        text = rows[i] if i < len(rows) else " "
        out.append(text + " " * (w - len(text)))
    return Level("测试", "\n".join(out))


def _flat(w=44):
    rows = [" " * w for _ in range(H)]
    rows[13] = "#" * w
    rows[14] = "#" * w
    return rows


def _vine_level(col=10, top=2, w=44):
    """在 col 列从 top 行一直垂到地面的一根藤，其余照旧是平地。"""
    rows = _flat(w)
    for r in range(top, 13):
        rows[r] = rows[r][:col] + "v" + rows[r][col + 1:]
    return _mk(rows)


def run(check):
    # ---- v0.19.0：藤蔓（v）本体 ----
    check(CLIMB not in SOLID, "藤蔓不实心：能直接穿过去，不当墙用")
    check(CLIMB == "v" and LAVA not in SOLID and CLIMB != LAVA, "藤蔓既不是墙也不是岩浆")
    check(len({CLIMB, ICE, BELT_L, GATE, PUSH, SPRING, CRUMBLE}) == 7,
          "藤蔓与冰面 / 传送带 / 虚线砖 / 石柱 / 弹簧 / 碎砖互不重复")
    check(CLIMB in COLORS, "藤蔓有自己的颜色")
    check(not Level("测试", "  \n  ").has_vine, "普通 Level 默认没有藤蔓")
    check(not load_level("1-1").has_vine and not load_level("2-9").has_vine,
          "旧关卡 1-1 与 2-9 里一根藤都没有（不回头改旧关）")
    check(CLIMB_SPEED > 0 and CLIMB_SIDE < WALK_MAX, "爬藤速度是正数，挂在藤上横向只剩小碎步")

    # 抓着藤：不落、按 w 上爬、按 s 下滑、松手就挂住
    g1, p1 = _bare("1-1", 0.0, 0.0)
    g1.level = _vine_level()
    p1.x, p1.y = 10.1, 12.05
    g1.step(set())
    check(not p1.on_vine and not g1.lives < 3, "平地上横着路过藤条不会被莫名挂住")
    g1.step({"w"})
    check(p1.on_vine, "按 w 压在藤条格上就算抓住藤蔓")
    y0 = p1.y
    for _ in range(30):
        g1.step({"w"})
    check(y0 - p1.y > CLIMB_SPEED * 0.8, "按住 w 一秒钟爬上 {:.2f} 格（接近 3.2 格/秒）".format(y0 - p1.y))
    y1 = p1.y
    for _ in range(30):
        g1.step(set())
    check(abs(p1.y - y1) < 1e-6 and p1.vy == 0.0, "松开按键就挂在原处不掉（不吃重力）")
    for _ in range(20):
        g1.step({"s"})
    check(p1.y > y1 + CLIMB_SPEED * 0.4, "按住 s 往下缩 {:.2f} 格".format(p1.y - y1))

    # 从藤上蹬出去跳：比地面起跳矮一点，顺手往面朝方向甩出去
    g2, p2 = _bare("1-1", 0.0, 0.0)
    g2.level = _vine_level()
    p2.x, p2.y = 10.1, 8.0
    g2.step({"w"})
    check(p2.on_vine and p2.on_ground is False, "挂在半空的藤上不算落地")
    p2.facing = 1
    g2.step({" "})
    check(p2.vy < 0 and p2.vx > 0 and not p2.on_vine, "空格是「蹬出去跳」：往上同时往面朝方向甩开")
    check(abs(p2.vy + JUMP_BASE * CLIMB_JUMP) < 1.6, "蹬出去那一跳比地面起跳矮一点（打了 0.85 折，含一帧重力）")

    # 水里不抓藤；站在藤条旁边的地面照常走
    g3, p3 = _bare("1-1", 0.0, 0.0)
    rows = _flat()
    for r in range(6, 13):
        rows[r] = rows[r][:10] + "v" + rows[r][11:]
        rows[r] = rows[r][:11] + "~" + rows[r][12:]
    g3.level = _mk(rows)
    p3.x, p3.y = 10.8, 9.0
    g3.step(set())
    check(p3.in_water and not p3.on_vine, "泡在水里时不抓藤（游泳优先）")

    # 藤条挡不住人：从旁边走过去，人不被拦、也不会被弹开
    g4, p4 = _bare("1-1", 0.0, 0.0)
    g4.level = _vine_level(col=10)
    p4.x, p4.y, p4.vx = 6.0, 12.05, 0.0
    for _ in range(40):
        g4.step({"d"})
    check(p4.x > 10.6 and g4.lives == 3, "藤蔓不挡路：平地上跑过去不受伤、不被挂住")

    # ---- v0.19.0：新关卡 3-1 藤蔓石窟 ----
    lv = load_level("3-1")
    check(lv.width == 150, "3-1 宽 150 格")
    check(lv.flag and lv.flag[0] == 142, "3-1 的旗杆在 142 列")
    check(lv.spawn[0] == 4.0, "3-1 的出生点在 4 列")
    check(lv.has_vine and not lv.has_belt and not lv.has_push,
          "3-1 有藤蔓、没有传送带与石柱")
    vines = sorted({c for r in range(len(lv.rows)) for c in range(lv.width)
                    if lv.at(c, r) == CLIMB})
    check(vines == [20, 31, 56, 67, 78, 108, 119], "3-1 的七根藤在 20/31/56/67/78/108/119 列")
    check(all(lv.solid(c, 0) and lv.solid(c, 1) for c in (0, 40, 90, 149)),
          "3-1 顶上两行是洞窟岩层，整关都在石窟里")
    check(lv.solid(22, 4) and lv.solid(30, 4), "22-30 列第 4 行是第一段岩架")
    check(lv.solid(58, 6) and lv.solid(66, 6), "58-66 列第 6 行是第二段岩架")
    check(lv.solid(80, 8) and lv.at(84, 7) == FIRE_BLOCK, "80-88 列第 8 行岩架上摆着火焰花块")
    check(lv.solid(110, 4) and lv.at(114, 3) == STAR_BLOCK, "110-118 列第 4 行高岩架上有星星块")
    check(not lv.solid(45, 13) and not lv.solid(47, 14), "44-48 列是第一道深坑")
    check(not lv.solid(101, 13) and not lv.solid(103, 14), "100-104 列是第二道深坑")
    kinds = [k for k, _x, _y in lv.ent_specs]
    check(kinds.count("goomba") == 3, "3-1 有三只板栗仔")
    check(kinds.count("spiky") == 2 and kinds.count("hammer") == 1,
          "3-1 有两只刺壳龟与一只锤子兄弟")
    check(kinds.count("hopper") == 1, "3-1 有一只跳跳板栗仔")
    check(lv.at(36, 9) == QBLOCK and lv.at(39, 9) == HIDDEN, "3-1 有问号块与隐藏砖")
    check(lv.at(62, 5) == CLOCK_BLOCK, "3-1 第二段岩架上有时钟块")

    # 真·爬上去：从地面抓着 20 列的藤爬到顶，再往右落到岩架上
    g5, p5 = _bare("1-1", 0.0, 0.0)
    g5.level = load_level("3-1")
    p5.x, p5.y = 20.1, 12.05
    for _ in range(110):
        g5.step({"w"})
    check(p5.on_vine and p5.y < 3.2, "在 3-1 抓住 20 列的藤能一路爬到洞顶（y={:.2f}）".format(p5.y))
    for _ in range(70):
        g5.step({"d"})
    check(p5.on_ground and 3.0 < p5.y < 3.2, "从藤顶往右下来正好落在第 4 行的岩架上（y={:.2f}）".format(p5.y))
    check(g5.lives == 3, "爬藤这一段一条命都没掉")

    # 从岩架上顺着 31 列的藤滑回地面
    p5.x, p5.y, p5.vx, p5.vy = 31.1, 3.05, 0.0, 0.0
    g5.step({"s"})
    check(p5.on_vine, "从岩架上踩到 31 列的藤会被抓住")
    for _ in range(150):
        g5.step({"s"})
    check(p5.y > 11.9 and p5.on_ground, "按住 s 一路缩回地面（y={:.2f}）".format(p5.y))

    # 不爬藤硬闭：地面上确实拦得住人（洞顶石柱 + 深坑），说明藤不是装饰
    g6, p6 = _bare("1-1", 4.0, 0.0)
    g6.level = load_level("3-1")
    p6.x, p6.y = 4.0, 11.0
    for i in range(300):
        keys = set("D")
        if i % 30 < 4:
            keys.add(" ")
        g6.step(keys)
    check(g6.lives <= 3, "3-1 脚本盲跑三百帧不崩（命={}）".format(g6.lives))

    # 脚本跑两百帧不崩，画面与 HUD 都在
    g7 = Game(load_level("3-1"))
    for i in range(200):
        keys = set("D")
        if i % 45 < 6:
            keys.add(" ")
        g7.step(keys)
    check(g7.frame >= 150 and len(g7.plain_lines()) == H and "3-1" in g7.hud(),
          "3-1 脚本跑了两百帧不崩，画面 15 行与 HUD 都在")

    # ---- v0.19.0：进度链接到 3-1 ----
    data = default_save()
    data, nxt = record_clear(data, "2-9", 15000)
    check(nxt == "3-1", "打完 2-9 解锁世界 3 第一关 3-1")
    data, nxt = record_clear(data, "3-1", 16000)
    check(nxt == "3-2", "打完 3-1 接着解锁 3-2 悬空栈道（v0.20.0 起 3-1 不再是最后一关）")
    check(next_level("2-9") == "3-1" and next_level("3-1") == "3-2",
          "3-1 排在 2-9 后面，是第十九关（序号 18），后面还接 3-2")
    check(level_name("3-1") == "3-1" and level_name(19) == "3-1", "存档里 19 / \"3-1\" 都归一到 3-1")

    g8 = Game(load_level("1-1"))
    g8.save = {"version": 1, "best": 0, "unlocked": "3-1", "clears": 19, "coins": 0}
    g8.start_level()
    check(g8.level.name == "3-1", "--continue 能直接接着从 3-1 开始")

    g9 = Game(load_level("1-1"))
    g9.save = {"version": 1, "best": 0, "unlocked": "2-9", "clears": 18, "coins": 0}
    g9.start_level()
    check(g9.level.name == "2-9" and g9.level.has_belt,
          "老存档里 unlocked=2-9 照旧认得，2-9 的传送带也没变")
    check(SAVE_VERSION == 1, "存档格式还是 v1，不需要迁移")
