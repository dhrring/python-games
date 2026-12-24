# -*- coding: utf-8 -*-
"""自检用例组：v0.11：会碎的砖（C）与 2-2 断桥工坊

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def run(check):
    # ---- v0.11.0：会碎的砖（C） ----
    check(CRUMBLE in SOLID, "碎砖一开始是实心方块，能站")
    check("C" in COLORS and "x" in COLORS, "碎砖和裂开状态各有颜色")

    check(len(load_level("1-1").crumble_specs) == 0, "旧关卡 1-1 里没有碎砖")
    check(len(load_level("2-1").crumble_specs) == 0, "2-1 里也没有碎砖（不回头改旧关）")

    lv = load_level("2-2")
    check(lv.width == 130, "2-2 宽度 130")
    check(lv.flag is not None, "2-2 存在旗杆")
    check(len(lv.crumble_specs) >= 20, "2-2 铺了二十多块碎砖")
    check(lv.solid(20, 13) and lv.solid(26, 13), "2-2 第一道断桥一开始是实心的")
    check(lv.at(22, 13) == CRUMBLE and lv.at(22, 14) == CRUMBLE, "2-2 第一道坑铺的是两层碎砖")
    check(not lv.solid(52, 13), "2-2 第二道坑底下是空的")
    check(not lv.solid(86, 13), "2-2 第三道坑底下是空的")
    check(any(s[0] == "spiky" for s in lv.ent_specs), "2-2 放了刺壳龟")
    check(any(ch == "T" for row in lv.rows for ch in row), "2-2 有时钟块")
    check(any(ch == "*" for row in lv.rows for ch in row), "2-2 有火焰花块")

    g1 = Game(load_level("2-2"))
    check(len(g1.crumbles) == len(g1.level.crumble_specs), "开一局就按关卡生成等量碎砖对象")
    check(len(Game(load_level("1-1")).crumbles) == 0, "1-1 一局里一块碎砖都没有")

    # 踩上去开始裂
    cr = g1.crumbles[0]
    check(cr.touch() is True and cr.cracks(), "踩一下碎砖就开始裂")
    check(cr.touch() is False, "同一块砖不会因为再踩一次而重新计时")

    # 时间到了就塌
    for _ in range(int(math.ceil(CRUMBLE_TIME / DT)) + 2):
        cr.update(g1, DT)
    check(cr.broken and g1.level.at(cr.col, cr.row) == EMPTY, "裂满时间碎砖就塌成空格")
    check(not g1.level.solid(cr.col, cr.row), "塌掉的碎砖不再实心")

    # 过一会儿自己长回来
    for _ in range(int(math.ceil(CRUMBLE_BACK / DT)) + 4):
        cr.update(g1, DT)
    check((not cr.broken) and g1.level.at(cr.col, cr.row) == CRUMBLE, "碎砖过几秒自己长回来")
    check(g1.level.solid(cr.col, cr.row), "长回来的碎砖又能站了")
    check(cr.touch() is True, "长回来之后还能再踩裂一次")

    # 人卡在那一格里的时候不长回来
    g2 = Game(load_level("2-2"))
    cr2 = [c for c in g2.crumbles if c.col == 20 and c.row == 13][0]
    cr2.touch()
    for _ in range(int(math.ceil(CRUMBLE_TIME / DT)) + 2):
        cr2.update(g2, DT)
    check(cr2.broken, "第 20 列的碎砖先塌掉")
    g2.player.x, g2.player.y = 20.2, 12.6      # 身体正好占着 (20,13) 这一格
    for _ in range(int(math.ceil(CRUMBLE_BACK / DT)) + 4):
        cr2.update(g2, DT)
    check(g2.level.at(20, 13) == EMPTY, "人还在那一格里的时候，碎砖不长回来")
    g2.player.x, g2.player.y = 20.2, 6.0       # 人走开
    for _ in range(10):
        cr2.update(g2, DT)
    check(g2.level.at(20, 13) == CRUMBLE, "人走开之后碎砖长回来")

    # 跑着过桥：一口气冲出 8 格碎砖桥
    g3 = Game(load_level("2-2"))
    g3.player.x, g3.player.y = 19.2, 12.0
    g3.player.vy = 0.0
    for _ in range(45):
        g3.step({"d", "D"})
    check(g3.player.x > 27.0 and g3.lives == 3, "按住跑能一口气冲过第一道碎砖桥")

    # 站在桥上不动：桥塌下去，人跟着掉坑
    g4 = Game(load_level("2-2"))
    g4.player.x, g4.player.y = 21.2, 12.0
    g4.player.vy = 0.0
    for _ in range(150):
        g4.step(set())
    check(g4.lives == 2, "站在碎砖桥上不动，桥塌了就会掉下去丢命")
    check(g4.level.solid(21, 13), "重新开跑时塌掉的碎砖桥又长回来了")

    # 小怪站在碎砖上也会跟着掉（在 1-1 里临时铺一块孤立的碎砖来试）
    g5 = Game(load_level("1-1"))
    g5.level.put(3, 11, CRUMBLE)
    cr5 = Crumble(3, 11)
    g5.crumbles = [cr5]
    gm = Entity("goomba", 3.0, 10.0)
    for _ in range(10):
        gm.move(g5.level, DT)
    check(g5.level.at(3, 11) == CRUMBLE and gm.y < 11.0, "小怪先站在碎砖上")
    cr5.touch()
    for _ in range(int(math.ceil(CRUMBLE_TIME / DT)) + 2):
        cr5.update(g5, DT)
    for _ in range(120):
        gm.move(g5.level, DT)
    check(gm.y > 11.5, "碎砖塌掉之后，站在上面的小怪也掉了下去")

    # 画面：正在裂的砖画成 x，没踩过的还是 C
    g6 = Game(load_level("2-2"))
    check("C" in "".join(g6.plain_lines()), "碎砖在画面里画成 C")
    cr6 = [c for c in g6.crumbles if c.col == 10 and c.row == 11][0]
    cr6.x, cr6.y = 10.0, 11.0
    g6.cam = 0.0
    cr6.touch()
    check("x" in "".join(g6.plain_lines()), "正在裂的碎砖在画面里画成 x")
    check("x" not in "".join(Game(load_level("1-1")).plain_lines()), "1-1 画面里不会出现 x")

    # ---- v0.11.0：2-2 断桥工坊与进度链 ----
    g7 = Game(load_level("2-2"))
    for i in range(200):
        keys = set("D")
        if i % 40 < 6:
            keys.add(" ")
        g7.step(keys)
    check("2-2" in g7.hud() and not g7.over, "2-2 脚本跑 200 帧不崩")

    data = default_save()
    data, nxt = record_clear(data, "2-2", 5000)
    check(nxt is None, "2-2 是当前最后一关，后面没有下一关")

    g8 = Game(load_level("2-2"))
    g8.player.x = float(g8.level.flag[0]) + 2.0
    g8.step(set())
    check(g8.cleared and "全部关卡通关" in g8.message, "打完 2-2 提示全部关卡通关")

    g9 = Game(load_level("1-1"))
    g9.save = {"version": 1, "best": 0, "unlocked": "2-2", "clears": 10, "coins": 0}
    g9.start_level()
    check(g9.level.name == "2-2", "--continue 能直接接着从 2-2 开始")
