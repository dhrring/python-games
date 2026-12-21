# -*- coding: utf-8 -*-
"""自检用例组：v0.4～v0.5：火焰花火球、升降台

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def run(check):
    # ---- v0.4.0：火焰花、火球与 1-4 火球走廊 ----
    lv32 = load_level("1-4")
    check(lv32.width == 96, "1-4 宽度 96")
    check(lv32.flag is not None, "1-4 存在旗杆")
    check(any(FIRE_BLOCK in "".join(row) for row in lv32.rows), "1-4 摆有火焰花块")

    lv33 = load_level("1-1")
    check(any(FIRE_BLOCK in "".join(row) for row in lv33.rows), "1-1 也放了一朵火焰花块")

    g34 = Game(load_level("1-4"))
    g34.player.x = 12.2
    g34.player.y = 9.55
    g34.player.vy = -12.0
    for _ in range(20):
        g34.step(set())
    check(len([e for e in g34.entities if e.kind == "flower"]) >= 1, "顶火焰花块弹出火焰花")

    g35 = Game(load_level("1-1"))
    g35.player.x = 20.4
    g35.player.y = 12.2
    g35.entities = [Entity("flower", 20.0, 11.6)]
    score35 = g35.score
    for _ in range(10):
        g35.step(set())
    check(g35.player.fire and g35.player.big, "吃到火焰花变成火球形态")
    check(g35.score == score35 + 200, "吃火焰花加 200 分")

    g36 = Game(load_level("1-1"))
    for _ in range(5):
        g36.step(set("f"))
    check(len([e for e in g36.entities if e.kind == "fire"]) == 0, "没吃火焰花按 f 不出火球")

    g37 = Game(load_level("1-2"))
    g37.player.become_fire()
    g37.step(set("f"))
    fires37 = [e for e in g37.entities if e.kind == "fire"]
    check(len(fires37) == 1 and fires37[0].vx > 0, "火球形态按 f 发出朝右的火球")
    for _ in range(9):
        g37.step(set("f"))
    check(len([e for e in g37.entities if e.kind == "fire"]) == 1, "冷却 0.35 秒内连按只出一发")

    g38 = Game(load_level("1-4"))
    g38.player.become_fire()
    g38.entities = [Entity("goomba", 20.0, 12.0)]
    g38.player.x = 14.0
    g38.player.y = 12.05
    score38 = g38.score
    for i in range(40):
        g38.step(set("f") if i == 0 else set())
    check(not g38.entities[0].alive, "火球打中板栗仔直接消灭")
    check(g38.score == score38 + 100, "火球击杀加 100 分")

    fb39 = Fireball(45.5, 10.5, 1)
    lv39 = load_level("1-1")
    for _ in range(22):
        fb39.update(lv39, DT)
    check(fb39.alive and fb39.y < 12.0, "火球落地后反弹升高")

    g40 = Game(load_level("1-2"))
    g40.player.become_fire()
    g40.player.x = 84.0
    g40.player.y = 12.05
    g40.step(set("f"))
    for _ in range(20):
        g40.step(set())
    fires40 = [e for e in g40.entities if e.kind == "fire"]
    check(len(fires40) >= 1 and all(not e.alive for e in fires40), "火球撞到水管即消失")

    fb41 = Fireball(6.0, 12.5, 1)
    lv41 = load_level("1-1")
    for _ in range(120):
        fb41.update(lv41, DT)
    check(not fb41.alive, "火球存活 2.6 秒后自动消失")

    g42 = Game(load_level("1-1"))
    g42.player.become_fire()
    g42.hurt()
    check(not g42.player.fire and g42.player.big and g42.lives == 3,
          "火球形态挨打掉回大号状态，不掉命")

    g43 = Game(load_level("1-2"))
    g43.player.x = 88.1
    g43.player.y = 10.05
    g43.step(set("s"))
    check(g43.level.name == "1-4", "1-2 的亮绿水管通向 1-4")

    g44 = Game(load_level("1-4"))
    for i in range(60):
        keys = set("D")
        if i % 30 < 6:
            keys.add(" ")
        g44.step(keys)
    check(g44.level.name == "1-4" and not g44.over, "1-4 脚本跑 60 帧不崩")
    check("1-4" in g44.hud(), "HUD 显示当前世界为 1-4")

    g45 = Game(load_level("1-4"))
    g45.player.become_fire()
    g45.step(set("f"))
    for _ in range(6):
        g45.step(set())
    check(any("@" in ln for ln in g45.plain_lines()), "画面能画出飞行中的火球")

    # ---- v0.5.0：升降台与 1-5 空中升降梯 ----
    lv46 = load_level("1-5")
    check(lv46.width == 110, "1-5 宽度 110")
    check(lv46.flag is not None, "1-5 存在旗杆")
    check(len(lv46.lift_specs) >= 4, "1-5 摆有 4 台以上升降台")
    check(not lv46.solid(35, 13) and not lv46.solid(60, 13) and not lv46.solid(88, 13),
          "1-5 三处深渊都没有地面")
    check(not lv46.solid(35, 12), "升降台不是关卡实体（画面外不影响碰撞）")
    check(len(load_level("1-1").lift_specs) == 0, "旧关卡 1-1 没有升降台")

    lf47 = Lift(10, 6, 12, 4.0)
    check(abs(lf47.y - 6.0) < 0.01, "升降台从最高点出发")
    lf47.tick(2.0)
    check(abs(lf47.y - 12.0) < 0.01, "升降台 2 秒后走到最低点")
    lf47.tick(2.0)
    check(abs(lf47.y - 6.0) < 0.01, "再过 2 秒回到最高点")

    g48 = Game(load_level("1-5"))
    g48.player.x = 35.0
    g48.player.y = 6.0
    for _ in range(45):
        g48.step(set())
    check(g48.player.riding is not None and g48.player.on_ground, "从空中落下站上升降台")
    y48 = g48.player.y
    for _ in range(30):
        g48.step(set())
    lift48 = g48.player.riding
    check(lift48 is not None and abs(g48.player.y - (lift48.y - g48.player.h)) < 0.05,
          "站在升降台上一秒不差地贴着台面")
    check(abs(g48.player.y - y48) > 0.2, "被升降台带着走了（高度变化 {:.2f}）".format(abs(g48.player.y - y48)))
    check(g48.lives == 3, "被升降台带着走不会掉命")

    g49 = Game(load_level("1-5"))
    g49.lifts = [Lift(35, 11, 11, 4.0)]
    g49.player.x = 35.2
    g49.player.y = 12.0
    g49.player.on_ground = True
    for i in range(40):
        g49.step(set(" ") if i == 0 else set())
    check(g49.player.riding is not None and abs(g49.player.y + g49.player.h - 11.0) < 0.06,
          "从下方跳起能穿过台面，落下时被接住")

    g50 = Game(load_level("1-5"))
    g50.player.x = 20.0
    g50.player.y = 12.05
    drive(g50, set("d"), 130)
    check(g50.lives == 2, "跑出地面掉进深渊扣一条命")

    g51 = Game(load_level("1-4"))
    g51.player.x = 66.1
    g51.player.y = 10.05
    g51.step(set("s"))
    check(g51.level.name == "1-5", "1-4 的亮绿水管通向 1-5")

    g52 = Game(load_level("1-5"))
    check(any("=" in ln for ln in g52.plain_lines()), "画面能画出升降台")

    g53 = Game(load_level("1-5"))
    for i in range(90):
        keys = set("D")
        if i % 30 < 5:
            keys.add(" ")
        g53.step(keys)
    check("1-5" in g53.hud() and not g53.over, "1-5 脚本跑 90 帧不崩")

    g54 = Game(load_level("1-5"))
    crossed = False
    for i in range(1200):
        p = g54.player
        keys = set("D")
        if p.on_ground:
            row = int(math.floor(p.y + p.h + 0.02))
            ahead = p.x + p.w + 0.7
            support = g54.level.solid(int(ahead), row)
            for lf in g54.lifts:
                if lf.x - 0.2 <= ahead <= lf.x + lf.w and abs(lf.y - row) < 1.3:
                    support = True
            if (not support) or p.vx < 1.0:
                keys.add(" ")
        g54.step(keys)
        if g54.cleared or g54.over:
            crossed = g54.cleared
            break
    check(crossed and g54.lives == 3, "自动脚本踩着升降台跨过三处深渊并通关")
