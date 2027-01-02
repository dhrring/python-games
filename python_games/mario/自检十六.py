# -*- coding: utf-8 -*-
"""自检用例组：v0.20：单向薄台（+）与世界 3-2 悬空栈道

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


def _pad_level(left=8, right=18, row=11, w=44):
    """在 row 行、left～right 列铺一条单向薄台，其余照旧是平地。"""
    rows = _flat(w)
    rows[row] = (rows[row][:left] + "+" * (right - left + 1)
                 + rows[row][right + 1:])
    return _mk(rows)


def run(check):
    # ---- v0.20.0：单向薄台（+）本体 ----
    check(ONEWAY == "+" and ONEWAY not in SOLID, "单向薄台不是实心块：从下面能直接穿过去")
    check(len({ONEWAY, ICE, BELT_L, GATE, PUSH, SPRING, CRUMBLE, CLIMB}) == 8,
          "薄台与冰面 / 传送带 / 虚线砖 / 石柱 / 弹簧 / 碎砖 / 藤蔓互不重复")
    check(ONEWAY in COLORS, "薄台有自己的颜色")
    check(ONEWAY_DROP > 0, "往下钻之后的落空时间是正数")
    check(not Level("测试", "  \n  ").has_oneway, "普通 Level 默认没有薄台")
    check(not load_level("1-1").has_oneway and not load_level("3-1").has_oneway,
          "旧关卡 1-1 与 3-1 里一块薄台都没有（不回头改旧关）")
    check(not load_level("3-2").has_belt and not load_level("3-2").has_push,
          "3-2 不靠传送带与石柱，主角就是薄台")
    check(load_level("3-2").has_oneway, "3-2 认得出自己有关薄台")

    lv0 = _pad_level()
    check(not lv0.solid(10, 11) and lv0.oneway(10, 11),
          "薄台格子 solid 为假、oneway 为真：挡上不挡下")

    # 从地面往上跳：一路穿过去，不被薄台拦住，再落回它上面
    g1, p1 = _bare("1-1", 0.0, 0.0)
    g1.level = _pad_level()
    p1.x, p1.y = 10.1, 12.05
    for _ in range(6):
        g1.step({" "})
    check(p1.vy < 0 and not p1.on_ground, "从地面起跳后上升途中没被薄台挡住")
    for _ in range(40):
        g1.step(set())
    check(abs(p1.y - (11 - p1.h)) < 0.02 and p1.on_ground,
          "跳起来之后落在薄台上（y={:.2f}）".format(p1.y))
    check(p1.on_oneway, "站在薄台上 on_oneway 为真")

    # 站在薄台上照样能起跳（薄台算落地，coyote 有值）
    g1.step({" "})
    check(p1.vy < 0 and not p1.on_oneway, "站在薄台上照样能起跳")

    # 从头再站上去，按 s 往下钻
    g2, p2 = _bare("1-1", 0.0, 0.0)
    g2.level = _pad_level()
    p2.x, p2.y = 12.1, 10.05
    g2.step(set())
    check(p2.on_ground and p2.on_oneway, "直接摆到薄台上就踩得住")
    g2.step({"s"})
    check(p2.drop_t > 0 and not p2.on_ground and p2.vy > 0,
          "站在薄台上按 s 就往下钻（不用先跳）")
    for _ in range(30):
        g2.step(set())
    check(abs(p2.y - (13 - p2.h)) < 0.02 and p2.on_ground and not p2.on_oneway,
          "钻下去之后落入下层地面（y={:.2f}）".format(p2.y))
    check(g2.lives == 3, "薄台这一段一条命都没掉")

    # 从侧面横着穿过薄台那一行：不该被半路接住
    g3, p3 = _bare("1-1", 0.0, 0.0)
    g3.level = _pad_level()
    p3.x, p3.y, p3.vx = 8.0, 10.6, 5.0
    caught = False
    for _ in range(24):
        g3.step({"d"})
        if p3.on_ground and p3.y < 11.6:
            # 脚底还在薄台那一行附近就被「接住」了，说明侧面进入也被当成了落地
            caught = True
    check(p3.x > 11.0 and not caught, "从侧面横着进薄台那一行不会被接住（一路穿过去）")

    # 薄台不挡横向走：站在台上的那行里左右跑不受阻
    g4, p4 = _bare("1-1", 0.0, 0.0)
    g4.level = _pad_level()
    p4.x, p4.y = 9.0, 10.05
    for _ in range(50):
        g4.step({"d"})
    check(p4.x > 13.0, "薄台不挡横着走：在台上往右跑得动（x={:.2f}）".format(p4.x))

    # ---- v0.20.0：新关卡 3-2 悬空栈道 ----
    lv = load_level("3-2")
    check(lv.width == 150, "3-2 宽 150 格")
    check(lv.flag and lv.flag[0] == 144, "3-2 的旗杆在 144 列")
    check(lv.spawn[0] == 4.0, "3-2 的出生点在 4 列")
    check(lv.has_oneway and not lv.has_vine and not lv.has_belt and not lv.has_push,
          "3-2 以薄台为主，没有藤蔓 / 传送带 / 石柱")
    check(lv.scroll_speed == 0.0, "3-2 不是强制卷轴关")

    check(not lv.solid(10, 13) and not lv.solid(14, 14), "10-14 列是教学段的第一道坑")
    check(lv.oneway(10, 11) and lv.oneway(15, 11), "10-15 列第 11 行是横在坑上的薄台桥")
    check(lv.oneway(24, 11) and lv.oneway(30, 11), "24-30 列第 11 行是低台")
    check(lv.oneway(26, 9) and lv.oneway(34, 9), "26-34 列第 9 行是上层高台")
    check(lv.oneway(26, 11) and lv.oneway(26, 9), "26 列上下叠着两层薄台（第 11 行与第 9 行）")
    check(not lv.solid(46, 13) and not lv.solid(50, 14), "46-50 列是断桥下面的坑")
    check(lv.oneway(44, 11) and not lv.oneway(48, 11) and lv.oneway(50, 11),
          "44-47 / 50-53 两截薄台中间空两格，得跳过去")
    check(not lv.solid(82, 13) and lv.oneway(80, 11) and lv.oneway(91, 11),
          "82-90 列深坑上铺着一条 80-91 列的长薄台")
    check(not lv.solid(108, 13) and lv.oneway(104, 11) and lv.oneway(120, 11),
          "106-118 列宽坑上铺着一条 104-120 列的大薄台")
    check(lv.oneway(70, 10) and lv.oneway(78, 10), "70-78 列第 10 行是需要跑跳才上得去的高台")

    kinds = [k for k, _x, _y in lv.ent_specs]
    check(kinds.count("goomba") == 4, "3-2 有四只板栗仔")
    check(kinds.count("spiky") == 2 and kinds.count("hammer") == 1,
          "3-2 有两只刺壳龟与一只锤子兄弟")
    check(kinds.count("hopper") == 1, "3-2 有一只跳跳板栗仔")
    check(lv.at(62, 9) == QBLOCK and lv.at(131, 9) == QBLOCK, "3-2 有两块问号块")
    check(lv.at(128, 9) == MUSH_BLOCK, "3-2 尾巴上有一块蘑菇块")

    # 真·踩上去：从地面跳上教学薄台，一路走到坑对岸
    g5, p5 = _bare("1-1", 0.0, 0.0)
    g5.level = load_level("3-2")
    p5.x, p5.y = 8.6, 12.05
    for i in range(120):
        keys = set("D")
        if i < 4:
            keys.add(" ")
        g5.step(keys)
    check(p5.x > 16.0 and g5.lives == 3, "从地面跳上教学薄台、走过坑落到对岸（x={:.2f}）".format(p5.x))

    # 上层高台：站上去以后按 s 一层层往下钻
    g6, p6 = _bare("1-1", 0.0, 0.0)
    g6.level = load_level("3-2")
    p6.x, p6.y = 28.1, 8.05
    g6.step(set())
    check(p6.on_ground and p6.on_oneway, "站到 3-2 第 9 行的高台上踩得住")
    g6.step({"s"})
    for _ in range(30):
        g6.step(set())
    check(p6.y > 9.4, "从高台按 s 往下钻，穿过高台往下落（y={:.2f}）".format(p6.y))
    g6.step({"s"})
    for _ in range(30):
        g6.step(set())
    check(p6.y > 11.9 and p6.on_ground, "再按一次 s 从低台钻到地面（y={:.2f}）".format(p6.y))
    check(g6.lives == 3, "上下钻这一段一条命都没掉")

    # 脚本盲跑：九百帧之内跑通 3-2（薄台桥一律接得住）
    g7 = Game(load_level("3-2"))
    for i in range(900):
        keys = set("D")
        if i % 45 < 8:
            keys.add(" ")
        g7.step(keys)
        if g7.cleared:
            break
    check(g7.cleared, "3-2 脚本盲跑能跑到 144 列旗杆通关（第 {} 帧）".format(g7.frame))
    check(g7.lives == 3, "3-2 盲跑全程三命一条不掉（命={}）".format(g7.lives))
    check(g7.score > 5000, "3-2 盲跑拿得到五千分以上（分={}）".format(g7.score))

    g8 = Game(load_level("3-2"))
    for i in range(200):
        keys = set("D")
        if i % 45 < 6:
            keys.add(" ")
        g8.step(keys)
    check(len(g8.plain_lines()) == H and "3-2" in g8.hud(),
          "3-2 跑两百帧画面 15 行与 HUD 都在")

    # ---- v0.20.0：进度链接到 3-2 ----
    data = default_save()
    data, nxt = record_clear(data, "3-1", 18000)
    check(nxt == "3-2", "打完 3-1 解锁 3-2 悬空栈道")
    data, nxt = record_clear(data, "3-2", 19000)
    check(nxt is None, "3-2 是当前最后一关，后面没有下一关")
    check(level_name("3-2") == "3-2" and level_name(20) == "3-2", "存档里 20 / \"3-2\" 都归一到 3-2")
    check(SAVE_VERSION == 1, "存档格式还是 v1，不需要迁移")

    g9 = Game(load_level("1-1"))
    g9.save = {"version": 1, "best": 0, "unlocked": "3-2", "clears": 20, "coins": 0}
    g9.start_level()
    check(g9.level.name == "3-2", "--continue 能直接接着从 3-2 开始")

    g10 = Game(load_level("1-1"))
    g10.save = {"version": 1, "best": 0, "unlocked": "3-1", "clears": 19, "coins": 0}
    g10.start_level()
    check(g10.level.name == "3-1" and g10.level.has_vine,
          "老存档里 unlocked=3-1 照旧认得，3-1 的藤蔓也没变")
