# -*- coding: utf-8 -*-
"""自检用例组：v0.15：电源闸门（虚线砖 D + 开关块 Q）、炮台与炮弹（t / 0）与 2-6 断电工坊

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def _bare(lv_name, x, y, vx=0.0):
    """建一局，清掉所有敌人，把玩家摆到指定位置（测地形、闸门与炮台用）。"""
    g = Game(load_level(lv_name))
    g.entities = []
    p = g.player
    p.x, p.y, p.vx, p.vy = float(x), float(y), vx, 0.0
    return g, p


def _cells(lv, ch):
    return [(c, r) for r in range(H) for c in range(lv.width) if lv.at(c, r) == ch]


def _plain_lv(rows, col, row):
    """手工搓一关两行的测试关：把指定位置摆成一个字符，其余是空地。"""
    lines = [" " * 220 for _ in range(H)]
    lines[row] = " " * col + rows + " " * (220 - col - len(rows))
    return Level("测试", "\n".join(lines))


def _cannon_lv():
    """手工搓一关：地面上（第 11 行）悬着一座炮台，炮口正好在火球飞的那一行，
    好单独验「火球端炮台」这条规则，不被砖头挡掉。"""
    w = 40
    rows = [" " * w for _ in range(H)]
    rows[13] = "#" * w
    rows[14] = "#" * w
    rows[11] = " " * 18 + "t"
    return Level("测试", "\n".join(rows))


def _bump_switch(g, col, frames=24):
    """把玩家摆到开关块正下方，按住跳，直到把开关顶成「刚通电」（返回是否顶到）。"""
    p = g.player
    p.x, p.y = float(col) - 0.70, 12.05
    for _ in range(frames):
        g.step({" "})
        if g.power_t >= POWER_TIME - 0.2:
            return True
    return False


def _bot26(g, frames=1200):
    """只认地形 + 炮台 + 炮弹的机器人：会顶开关、会跳坑、会跳炮台、会躲炮弹。

    敌人和道具一律清掉，只留炮台，好让「闸门 + 炮台」这套地形本身被单独验证：
    能从 4 列一路跑到 132 列旗杆，说明两道闸门桥与三座炮台都没有把人卡死。
    """
    lv = g.level
    switches = _cells(lv, SWITCH_BLOCK)
    last = -1
    for i in range(frames):
        p = g.player
        keys = {"d", "D"}
        foot = int(math.floor(p.y + p.h + 0.05))
        rows = range(int(math.floor(p.y)), int(math.floor(p.y + p.h)) + 1)
        if p.on_ground:
            for (qc, qr) in switches:
                if abs(p.x - qc) < 0.45 and g.power_t <= 0.5:
                    keys.add(" ")
            for dx in (0.9, 1.4, 1.9):
                col = int(math.floor(p.x + p.w + dx))
                if not lv.solid(col, foot):
                    keys.add(" ")
                    break
            wall = int(math.floor(p.x + p.w + 1.0))
            if any(lv.solid(wall, r) for r in rows):
                keys.add(" ")
            if any(e.alive and 0.0 < e.x - p.x < 2.4 for e in g.entities if e.kind == "cannon"):
                keys.add(" ")
            if any(e.alive and abs(e.x - p.x) < 3.2 and abs(e.y - p.y) < 1.2
                   for e in g.entities if e.kind == "ball"):
                keys.add(" ")
        g.step(keys)
        last = i
        if g.cleared or g.over:
            break
    return last


def run(check):
    # ---- v0.15.0：电源闸门（虚线砖 D + 开关块 Q）----
    check(GATE not in SOLID, "虚线砖不在 SOLID 里：平时是空的，实不实心看通电")
    check(SWITCH_BLOCK in SOLID, "开关块本身是实心的方块，能顶、也能踩")
    check(GATE != SWITCH_BLOCK, "虚线砖与开关块是两个字符")
    check(GATE not in (LAVA, WATER, EMPTY), "虚线砖既不等于岩浆、也不是水或空")
    check("D" in COLORS and "H" in COLORS, "虚线砖的虚、实两种样子都有自己的颜色")
    check("Q" in COLORS, "开关块有自己的颜色（洋红 201）")
    check(Level("测试", "  \n  ").power_on is False, "普通 Level 默认不通电")
    check(len(_cells(load_level("1-1"), GATE)) == 0, "旧关卡 1-1 里没有虚线砖")
    check(len(_cells(load_level("2-5"), GATE)) == 0, "2-5 里也没有虚线砖（不回头改旧关）")

    # 手感：同一格虚线砖，通电之前踩不住、通电之后踩得住
    bare = _plain_lv("DDD", 5, 12)
    check(not bare.solid(5, 12) and not bare.solid(7, 12), "没通电时虚线砖不是实心")
    bare.power_on = True
    check(bare.solid(5, 12) and bare.solid(7, 12), "通电之后虚线砖变成实心")
    bare.power_on = False
    check(not bare.solid(6, 12), "断电之后又变回空的")

    # 顶开关：通电、计时、再顶续上、时间到断电
    g1, p1 = _bare("2-6", 17.3, 12.05)
    check(g1.power_t == 0.0 and g1.level.power_on is False, "开局是断电状态")
    check(_bump_switch(g1, 18), "从下面顶一下 18 列的开关块就通电")
    check(abs(g1.power_t - POWER_TIME) < 1.2, "顶一次通电约 {} 秒".format(int(POWER_TIME)))
    check("闸门通电" in g1.message, "顶开关时提示「闸门通电」")
    check(g1.level.solid(22, 13) and g1.level.solid(28, 13), "通电后 22-28 列的虚线桥踩得住")
    check("闸门通" in g1.hud(), "通电时 HUD 上有闸门倒计时")
    g1.player.x = 15.0        # 走开一点，免得一直站在开关底下又给顶上
    for _ in range(90):
        g1.step(set())
    check(0.0 < g1.power_t < POWER_TIME - 2.0, "通电时间在往下走")
    while g1.power_t > 2.5:
        g1.step(set())
    low = g1.power_t
    check(_bump_switch(g1, 18), "同一块开关顶完之后还在，可以再顶一次")
    check(g1.power_t > low + 3.0, "再顶一次把通电时间续回满")
    g1.player.x = 15.0
    for _ in range(int(POWER_TIME * FPS) + 20):
        g1.step(set())
    check(g1.power_t == 0.0 and g1.level.power_on is False, "时间一到自动断电")
    check("断电" in g1.message, "断电时提示「断电了」")
    check(not g1.level.solid(22, 13), "断电后虚线桥重新变虚")

    # 掉命重开：闸门也回到断电
    g2, p2 = _bare("2-6", 17.3, 12.05)
    _bump_switch(g2, 18)
    g2.lose_life("测试掉命")
    check(g2.power_t == 0.0 and g2.level.power_on is False, "掉命重开之后闸门重新断电")

    # ---- v0.15.0：炮台（t）与炮弹（0）----
    lv6 = load_level("2-6")
    cannons = [s for s in lv6.ent_specs if s[0] == "cannon"]
    check(len(cannons) == 3, "2-6 一共三座炮台")
    check(all(s[2] == 12 for s in cannons), "炮台都钉在第 12 行地面上")
    check(BALL != EMPTY and BALL not in SOLID, "炮弹的字符不是地形")
    check("0" in COLORS and "t" in COLORS, "炮弹与炮台都有自己的颜色")

    g3 = Game(load_level("2-6"))
    gun = [e for e in g3.entities if e.kind == "cannon"][0]
    x0, y0 = gun.x, gun.y
    p3 = g3.player
    p3.x, p3.y = 29.5, 12.05
    shot = None
    for _ in range(120):
        g3.step(set())
        if shot is None:
            bs = [e for e in g3.entities if e.kind == "ball"]
            if bs:
                shot = bs[0]
    check(gun.x == x0 and gun.y == y0, "炮台自己不会走、也不会掉下去")
    check(shot is not None, "玩家进到 16 格以内，炮台会开火")
    check(shot is not None and shot.vx < 0, "炮弹朝着玩家那一头飞（玩家在左边就往左飞")
    check(shot is not None and abs(shot.y - (y0 + 0.28)) < 0.05, "炮弹从炮口高度平飞")

    g4 = Game(load_level("2-6"))
    p4 = g4.player
    p4.x, p4.y = 4.0, 12.05      # 离 33 列炮台 29 格，超出 16 格射程
    for _ in range(120):
        g4.step(set())
    check(not any(e.kind == "ball" for e in g4.entities), "玩家离得比 16 格还远时炮台不开火")

    # 炮弹平飞、不吃重力；撞到实心方块就炸
    flat = _plain_lv("   #", 12, 12)
    ball = Ball(8.0, 12.28, 1)
    ys = []
    for _ in range(20):
        ball.update(flat, DT)
        ys.append(round(ball.y, 3))
    check(len(set(ys)) == 1, "炮弹水平直飞：20 帧里高度一点没变")
    for _ in range(80):
        ball.update(flat, DT)
    check(not ball.alive, "炮弹撞上实心方块就炸掉，不会穿墙")

    lone = Ball(5.0, 5.0, 1)
    for _ in range(int(BALL_LIFE * FPS) + 5):
        lone.update(_plain_lv("", 0, 0), DT)
    check(not lone.alive, "飞满 {} 秒没撞到东西的炮弹自己消失".format(int(BALL_LIFE)))

    # 炮弹打到人：小号直接掉命，大号掉形态
    g5 = Game(load_level("2-6"))
    p5 = g5.player
    p5.x, p5.y = 29.5, 12.05
    g5.entities.append(Ball(31.0, 12.28, -1))
    before = g5.lives
    for _ in range(30):
        g5.step(set())
        if g5.lives != before:
            break
    check(g5.lives == before - 1, "炮弹打中站着不动的小号玩家，直接掉一条命")

    g6 = Game(load_level("2-6"))
    p6 = g6.player
    p6.grow()
    p6.x, p6.y = 29.5, 11.4
    g6.entities = [e for e in g6.entities if e.kind != "cannon"]
    g6.entities.append(Ball(31.0, 12.28, -1))
    life0 = g6.lives
    for _ in range(30):
        g6.step(set())
    check(g6.lives == life0 and p6.big is False, "大号玩家被炮弹打中只掉形态，不掉命")

    # 无敌星：炸掉的是炮弹
    g7 = Game(load_level("2-6"))
    p7 = g7.player
    p7.star_t = STAR_TIME
    p7.x, p7.y = 29.5, 12.05
    g7.entities = [e for e in g7.entities if e.kind != "cannon"]
    g7.entities.append(Ball(31.0, 12.28, -1))
    sc0 = g7.score
    for _ in range(30):
        g7.step(set())
    check(g7.lives == 3 and g7.score >= sc0 + BALL_SCORE, "无敌星状态下撞上来的是炮弹自己炸掉")

    # 火球：能打掉炮弹，也能端掉炮台
    g8 = Game(load_level("2-6"))
    p8 = g8.player
    p8.become_fire()
    g8.entities = [Ball(20.0, 12.28, -1)]
    p8.x, p8.y = 15.0, 11.4
    p8.facing = 1
    g8.throw_fireball()
    for _ in range(60):
        g8.step({"f"})
    check(not any(e.kind == "ball" and e.alive for e in g8.entities), "玩家的火球能把炮弹打掉")

    g9 = Game(_cannon_lv())
    p9 = g9.player
    p9.become_fire()
    p9.x, p9.y = 13.0, 11.4
    p9.facing = 1
    gun9 = [e for e in g9.entities if e.kind == "cannon"][0]
    sc9 = g9.score
    g9.throw_fireball()
    for _ in range(80):
        g9.step({"f"})
    check(not gun9.alive, "火球能直接端掉一座炮台")
    check(g9.score >= sc9 + CANNON_SCORE, "端掉炮台给 {} 分".format(CANNON_SCORE))

    # 踩炮口也能端掉（+200 分）
    g10 = Game(load_level("2-6"))
    g10.entities = [e for e in g10.entities if e.kind == "cannon"]
    gun10 = g10.entities[0]
    p10 = g10.player
    p10.x, p10.y = 32.4, 9.6
    p10.vy = 8.0
    sc10 = g10.score
    for _ in range(40):
        g10.step({"d", "D"})
    check(not gun10.alive, "从上面踩到炮口能把炮台端掉")
    check(g10.score >= sc10 + CANNON_SCORE, "踩掉炮台照样给 {} 分".format(CANNON_SCORE))

    # 通电的虚线砖连炮弹也挡得住
    shield = _plain_lv("DDD", 20, 12)
    ball2 = Ball(14.0, 12.28, 1)
    for _ in range(40):
        ball2.update(shield, DT)
    check(ball2.alive and ball2.x < 20.0, "虚线砖没通电时，炮弹直接穿过去")
    shield.power_on = True
    for _ in range(40):
        ball2.update(shield, DT)
    check(not ball2.alive, "通电的虚线砖能把飞过来的炮弹挡下来")

    # ---- v0.15.0：2-6 断电工坊 ----
    lv = load_level("2-6")
    check(lv.width == 140, "2-6 宽度 140")
    check(lv.flag is not None and lv.flag[0] == 132, "2-6 第 132 列有旗杆")
    check(abs(lv.spawn[0] - 4.0) < 1e-9, "出生点在 4 列")
    sw = _cells(lv, SWITCH_BLOCK)
    check([c for (c, r) in sw] == [18, 41, 108], "三块开关分别在第 18 / 41 / 108 列")
    check(len(_cells(lv, GATE)) == 20, "2-6 一共 20 格虚线砖（7 + 6 + 7）")
    check(not lv.solid(22, 13) and not lv.solid(28, 13), "第一道闸门桥 22-28 列不通电时是虚空")
    check(lv.at(29, 13) == GROUND, "29 列接回实地")
    check(not lv.solid(63, 13) and not lv.solid(69, 13), "第二道坑 63-69 列是深坑（不用桥）")
    check(lv.at(70, 13) == GROUND, "70 列接回实地")
    check(not lv.solid(110, 13) and not lv.solid(116, 13), "第三道闸门桥 110-116 列不通电时是虚空")
    check(lv.at(117, 13) == GROUND, "117 列接回实地")
    check(all(lv.at(c, 9) == GATE for c in range(44, 50)), "44-49 列第 9 行是高处虚线平台")
    check(any(s[0] == "piranha" for s in lv.ent_specs), "2-6 有食人花")
    check(any(s[0] == "spiky" for s in lv.ent_specs), "2-6 有刺壳龟")
    check(any(s[0] == "hopper" for s in lv.ent_specs), "2-6 有跳跳板栗仔")
    check(any(ch == "V" for row in lv.rows for ch in row), "2-6 有星星块")
    check(any(ch == "h" for row in lv.rows for ch in row), "2-6 有隐藏砖")
    check(any(ch == "*" for row in lv.rows for ch in row), "2-6 有火焰花块")
    check(any(ch == "T" for row in lv.rows for ch in row), "2-6 有时钟块")

    # 不通电就跑上桥 = 掉下去
    g11, p11 = _bare("2-6", 20.0, 12.05)
    for _ in range(60):
        g11.step({"d", "D"})
    check(g11.lives == 2, "不通电就往前跑，会从 22 列的空桥掉下去掉一条命")

    # 通电之后跑过桥 = 稳稳到对岸
    g12, p12 = _bare("2-6", 17.3, 12.05)
    _bump_switch(g12, 18)
    for _ in range(70):
        g12.step({"d", "D"})
    check(g12.lives == 3 and p12.x > 29.0, "顶完开关一路跑，能踩着实心的虚线桥过 22-28 列")

    # 第三道桥同样：不顶 108 列的开关就过不去
    g13, p13 = _bare("2-6", 108.7, 12.05)
    for _ in range(30):
        g13.step({"d", "D"})
    check(g13.lives == 2, "第三道桥不顶开关也会掉下去")
    g14, p14 = _bare("2-6", 107.3, 12.05)
    _bump_switch(g14, 108)
    for _ in range(70):
        g14.step({"d", "D"})
    check(g14.lives == 3 and p14.x > 117.0, "顶完 108 列的开关能踩着桥过 110-116 列")

    # 高处虚线平台：断电时踩不住，通电时站得住
    g15, p15 = _bare("2-6", 46.0, 8.05)
    for _ in range(40):
        g15.step(set())
    check(p15.y > 9.0, "断电时人从高处虚线平台上掉下去")
    g16, p16 = _bare("2-6", 46.0, 8.05)
    g16.power_t = POWER_TIME
    g16.level.power_on = True
    for _ in range(40):
        g16.step(set())
    check(abs(p16.y - 8.05) < 0.1, "通电时人稳稳站在高处虚线平台上")

    # 整关：只认地形 + 炮台的机器人能跑到旗杆
    g17 = Game(load_level("2-6"))
    g17.entities = [e for e in g17.entities if e.kind == "cannon"]
    last = _bot26(g17)
    check(g17.cleared and g17.lives == 3,
          "只认地形 / 炮台 / 炮弹的机器人从 4 列一路跑到 132 列旗杆，一条命没掉")

    g18 = Game(load_level("2-6"))
    for i in range(200):
        keys = set("D")
        if i % 40 < 6:
            keys.add(" ")
        g18.step(keys)
    check(g18.frame >= 150 and len(g18.plain_lines()) == H and "2-6" in g18.hud(),
          "2-6 脚本跑了一百多帧不崩，画面 15 行与 HUD 都在")

    # ---- v0.15.0：进度链接到 2-6 ----
    data = default_save()
    data, nxt = record_clear(data, "2-5", 6000)
    check(nxt == "2-6", "打完 2-5 解锁 2-6 断电工坊")
    data, nxt = record_clear(data, "2-6", 7000)
    check(nxt == "2-7", "打完 2-6 解锁 2-7 锁厅回廊（v0.16.0 接上的一关）")

    g19 = Game(load_level("2-6"))
    g19.player.x = float(g19.level.flag[0]) + 2.0
    g19.step(set())
    check(g19.cleared and "已解锁 2-7" in g19.message, "打完 2-6 的提示里出现 2-7")

    g20 = Game(load_level("1-1"))
    g20.save = {"version": 1, "best": 0, "unlocked": "2-6", "clears": 15, "coins": 0}
    g20.start_level()
    check(g20.level.name == "2-6", "--continue 能直接接着从 2-6 开始")

    g21 = Game(load_level("1-1"))
    g21.save = {"version": 1, "best": 0, "unlocked": "2-5", "clears": 14, "coins": 0}
    g21.start_level()
    check(g21.level.name == "2-5" and g21.power_t == 0.0, "老存档里 unlocked=2-5 照旧认得，且闸门不通电")
