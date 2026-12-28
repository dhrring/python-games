# -*- coding: utf-8 -*-
"""自检用例组：v0.14：强制卷轴（scroll）、岩浆（L）与 2-5 熔岩奔逃

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def _bare(lv_name, x, y, vx=0.0):
    """建一局，清掉所有敌人，把玩家摆到指定位置（测地形、卷轴与岩浆用）。"""
    g = Game(load_level(lv_name))
    g.entities = []
    p = g.player
    p.x, p.y, p.vx, p.vy = float(x), float(y), vx, 0.0
    return g, p


def _lava_cells(lv):
    return [(c, r) for r in range(H) for c in range(lv.width) if lv.at(c, r) == LAVA]


def _jump_run(lv_name, x, y, jump_frame, frames, vx=None):
    """带着初速往右跑，在第 jump_frame 帧按一次跳，落点看能不能越过岩浆坑。"""
    g, p = _bare(lv_name, x, y, RUN_MAX if vx is None else vx)
    for i in range(frames):
        keys = {"d", "D"}
        if i == jump_frame:
            keys.add(" ")
        g.step(keys)
    return g, p


def _bot(lv_name, frames=2400):
    """一条只认地形的笨机器人：一路助跑，前面一格不是实地就跳。

    它不会打怪、不会踩台，正好用来验证「卷轴 + 岩浆」这套地形本身跑得通：
    能靠一路助跑从出生点跑到旗杆，说明卷轴没有压到人跑不过去。
    """
    g = Game(load_level(lv_name))
    g.entities = []
    last = -1
    for i in range(frames):
        p = g.player
        keys = {"d", "D"}
        foot = int(math.floor(p.y + p.h + 0.05))
        for dx in (0.8, 1.6, 2.4):
            col = int(math.floor(p.x + p.w + dx))
            if p.on_ground and not g.level.solid(col, foot):
                keys.add(" ")
                break
        # 前面是一堵墙（水管、台阶）也跳一下，不然会顶在那儿等人被卷轴追上
        rows = range(int(math.floor(p.y)), int(math.floor(p.y + p.h)) + 1)
        wall = int(math.floor(p.x + p.w + 1.0))
        if p.on_ground and any(g.level.solid(wall, r) for r in rows):
            keys.add(" ")
        g.step(keys)
        last = i
        if g.cleared or g.over:
            break
    return g, last


def run(check):
    # ---- v0.14.0：岩浆（L） ----
    check(LAVA not in SOLID, "岩浆不是实心地形：踩不上去，一碰就掉命")
    check(LAVA != WATER, "岩浆不是水格，不会切到游泳物理")
    check("L" in COLORS, "岩浆有自己的颜色（202 橙红）")
    check(Level("测试", "  \n  ").scroll_speed == 0.0, "普通 Level 默认不卷轴")
    check(len(_lava_cells(load_level("1-1"))) == 0, "旧关卡 1-1 里没有岩浆")
    check(len(_lava_cells(load_level("2-4"))) == 0, "2-4 里也没有岩浆（不回头改旧关）")
    check(load_level("1-1").scroll_speed == 0.0, "旧关卡 1-1 不卷轴")
    check(load_level("2-4").scroll_speed == 0.0, "2-4 也不卷轴")

    # 掉进岩浆：不是掉出画面，而是碰到就掉命，提示里说得清楚
    g1, p1 = _bare("2-5", 42.0, 11.0)
    for _ in range(20):
        g1.step(set())
    check(g1.lives == 2, "落到岩浆上掉一条命")
    check("岩浆" in g1.message, "掉命提示里写明是掉进岩浆")
    check(abs(g1.player.x - 25.0) < 1.0, "掉进岩浆之后回到出生点")

    # 旧关卡不会被岩浆误伤
    g2, p2 = _bare("1-1", 4.0, 12.05)
    for _ in range(120):
        g2.step(set())
    check(g2.lives == 3, "1-1 站着不动 4 秒照样三条命（没有岩浆也没有卷轴）")

    # ---- v0.14.0：强制卷轴 ----
    g3, p3 = _bare("2-5", 25.0, 12.05)
    for _ in range(30):
        g3.step(set())
    check(3.0 < g3.scroll_x < 3.8, "呆着不动 1 秒，卷轴自己往右推了约 3.4 格")
    check(g3.cam >= g3.scroll_x - 1e-9, "镜头不会落在卷轴后面")
    check(g3.lives == 3, "才推 1 秒还没追上人")

    g4, p4 = _bare("2-5", 25.0, 12.05)
    for i in range(600):
        g4.step(set())
        if g4.lives != 3:
            break
    check(g4.lives == 2, "站着发呆约 7 秒会被卷轴追上、掉一条命")
    check("卷轴" in g4.message, "掉命提示里写明是被卷轴挤出画面")
    check(abs(g4.player.x - 25.0) < 1.0 and g4.scroll_x == 0.0,
          "掉命之后回到出生点，卷轴从零重新推")

    g5, p5 = _bare("2-5", 25.0, 12.05)
    for _ in range(40):
        g5.step({"d", "D"})
    check(g5.lives == 3 and p5.x - g5.cam > 20.0, "按住 Shift 一路跑，卷轴追不上人（人始终在画面中间）")
    check("卷轴" in Game(load_level("2-5")).hud(), "2-5 的 HUD 上写着卷轴速度")
    check("卷轴" not in Game(load_level("1-1")).hud(), "1-1 的 HUD 上没有卷轴这一项")

    # ---- v0.14.0：2-5 熔岩奔逃 ----
    lv = load_level("2-5")
    check(lv.width == 150, "2-5 宽度 150")
    check(abs(lv.scroll_speed - 3.4) < 1e-9, "2-5 的卷轴速度是 3.4 格/秒")
    check(lv.flag is not None and lv.flag[0] == 138, "2-5 第 138 列有旗杆")
    check(abs(lv.spawn[0] - 25.0) < 1e-9, "出生点在 25 列，身后留了一段跑道")
    check(len(_lava_cells(lv)) == 38, "2-5 一共 38 格岩浆（三道坑各占两行）")
    check(not lv.solid(42, 13) and not lv.solid(42, 14), "第一道坑 40-45 列不是实心")
    check(lv.at(46, 13) == GROUND, "46 列接回实地")
    check(not lv.solid(65, 13) and lv.at(69, 13) == GROUND, "第二道坑 62-68 列，69 列接回实地")
    check(not lv.solid(102, 13) and lv.at(106, 13) == GROUND, "第三道坑 100-105 列，106 列接回实地")
    check(len(lv.mover_specs) == 1 and lv.mover_specs[0][0] == 61,
          "第二道坑上方 61 列有一条横移台可选摆渡")
    check(any(s[0] == "piranha" for s in lv.ent_specs), "2-5 有食人花")
    check(any(s[0] == "hopper" for s in lv.ent_specs), "2-5 有跳跳板栗仔")
    check(any(s[0] == "spiky" for s in lv.ent_specs), "2-5 有刺壳龟")
    check(any(ch == "V" for row in lv.rows for ch in row), "2-5 有星星块")
    check(any(ch == "h" for row in lv.rows for ch in row), "2-5 有隐藏砖")
    check(any(ch == "*" for row in lv.rows for ch in row), "2-5 有火焰花块")

    # 三道坑各跑一次：只要在坑边起跳，一路助跑就都能过
    g6, p6 = _jump_run("2-5", 38.0, 12.05, 3, 60)
    check(p6.x > 46.0 and g6.lives == 3, "第一道坑 40-45 助跑一跳就过")
    g7, p7 = _jump_run("2-5", 60.0, 12.05, 2, 60)
    check(p7.x > 69.0 and g7.lives == 3, "第二道坑 62-68 助跑一跳就过")
    g8, p8 = _jump_run("2-5", 98.5, 12.05, 2, 60)
    check(p8.x > 106.0 and g8.lives == 3, "第三道坑 100-105 助跑一跳就过")

    g9, last9 = _bot("2-5")
    check(g9.cleared and g9.lives == 3,
          "只认地形的机器人一路助跑能从 25 列跑到 138 列旗杆（卷轴没把人压死）")

    g10 = Game(load_level("2-5"))
    for i in range(200):
        keys = set("D")
        if i % 40 < 6:
            keys.add(" ")
        g10.step(keys)
    # 这里只验「跑满 200 帧不崩、画面与 HUD 都还在」：岩浆关对闭着眼乱跑着的机器人
    # 本来就不友好，掉命与结束都不算错
    check(g10.frame >= 150 and len(g10.plain_lines()) == H and "2-5" in g10.hud(),
          "2-5 脚本跑了一百多帧不崩，画面 15 行与 HUD 都在")

    # ---- v0.14.0：进度链接到 2-5（v0.15.0 起 2-5 之后还有 2-6）----
    data = default_save()
    data, nxt = record_clear(data, "2-4", 5000)
    check(nxt == "2-5", "打完 2-4 解锁 2-5 熔岩奔逃")
    data, nxt = record_clear(data, "2-5", 6000)
    check(nxt == "2-6", "打完 2-5 解锁 2-6 断电工坊")

    g11 = Game(load_level("2-5"))
    g11.player.x = float(g11.level.flag[0]) + 2.0
    g11.step(set())
    check(g11.cleared and "已解锁 2-6" in g11.message, "打完 2-5 的提示里出现 2-6")

    g12 = Game(load_level("1-1"))
    g12.save = {"version": 1, "best": 0, "unlocked": "2-5", "clears": 14, "coins": 0}
    g12.start_level()
    check(g12.level.name == "2-5", "--continue 能直接接着从 2-5 开始")

    g13 = Game(load_level("1-1"))
    g13.save = {"version": 1, "best": 0, "unlocked": "2-4", "clears": 13, "coins": 0}
    g13.start_level()
    check(g13.level.name == "2-4" and g13.scroll_speed == 0.0, "老存档里 unlocked=2-4 照旧认得，且不卷轴")
