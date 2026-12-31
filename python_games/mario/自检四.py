# -*- coding: utf-8 -*-
"""自检用例组：v0.7～v0.8：库巴 Boss、时钟、横移台与飞行龟

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def run(check):
    # ---- v0.7.0：库巴 Boss、时钟、1UP 与 1-7 城堡终局 ----
    lv71 = load_level("1-7")
    check(lv71.width == 80, "1-7 宽度 80")
    check(lv71.flag is not None, "1-7 存在旗杆")
    check(any(s[0] == "boss" for s in lv71.ent_specs), "1-7 放置了库巴")
    check(not lv71.solid(25, 13) and lv71.solid(25, 11), "1-7 熔岩沟上空架着薄桥")
    check(any(CLOCK_BLOCK in "".join(r) for r in lv71.rows), "1-7 摆有时钟块")
    check(all(WATER not in "".join(r) for r in lv71.rows), "1-7 没有水格")

    g72 = Game(load_level("1-7"))
    boss72 = [e for e in g72.entities if e.kind == "boss"][0]
    check(boss72.hp == BOSS_HP, "库巴初始 5 点血")
    check(abs(boss72.h - BOSS_H) < 0.01, "库巴两格高")
    y72 = boss72.y
    for _ in range(60):
        g72.step(set())
    check(abs(boss72.y + boss72.h - 13.0) < 0.05, "库巴站在地板上不会掉下去")
    check(abs(boss72.y - y72) < 0.05, "库巴没有穿地板也没有上浮")

    g73 = Game(load_level("1-7"))
    boss73 = Entity("boss", 40.0, 11.0)
    g73.entities = [boss73]
    g73.player.x = 34.0
    g73.player.y = 12.05
    shots73 = 0
    for _ in range(200):
        g73.step(set())
        shots73 = max(shots73, len([e for e in g73.entities if e.kind == "bossfire"]))
    check(shots73 >= 1, "库巴会朝玩家吐火球")

    bf74 = BossFire(30.0, 11.0, 1)
    g74 = Game(load_level("1-7"))
    g74.entities = [bf74]
    g74.player.x = 31.3
    g74.player.y = 12.05
    for _ in range(8):
        g74.step(set())
    check(g74.lives == 2, "库巴的火球打到玩家会掉一条命")

    g75 = Game(load_level("1-7"))
    boss75 = Entity("boss", 40.0, 11.0)
    boss75.vx = 0.0
    g75.entities = [boss75]
    g75.player.become_fire()
    g75.player.x = 35.0
    g75.player.y = 12.05
    s75 = g75.score
    for i in range(40):
        g75.step(set("f") if i == 0 else set())
    check(boss75.hp == BOSS_HP - 1, "火球打中库巴扣 1 点血")
    check(g75.score >= s75 + BOSS_HIT_SCORE, "打中库巴加 200 分")

    g76 = Game(load_level("1-7"))
    boss76 = Entity("boss", 40.0, 11.0)
    boss76.vx = 0.0
    g76.entities = [boss76]
    g76.player.x = 40.0
    g76.player.y = 9.0
    g76.player.vy = 6.0
    for _ in range(10):
        g76.step(set())
    check(boss76.hp == BOSS_HP - 1, "从上方踩库巴才 1 点血")
    check(g76.lives == 3, "踩库巴不掉命")

    boss77 = Entity("boss", 40.0, 11.0)
    kill77 = False
    for _ in range(BOSS_HP):
        boss77.hit_cd = 0.0
        kill77 = boss77.hit()
    check(not kill77 and boss77.alive and boss77.phase == 2 and boss77.hp == BOSS2_HP,
          "打满 5 下第一形态库巴变身狂暴形态（血条重来，v0.18.0 起是两段）")

    g78 = Game(load_level("1-7"))
    g78.player.x = 76.0
    g78.step(set())
    check(not g78.cleared and "库巴" in g78.message, "库巴没倒下时旗杆升不起来")
    for e in g78.entities:
        if e.kind == "boss":
            e.alive = False
    g78.step(set())
    check(g78.cleared, "库巴倒下后到旗杆即通关")
    check(not Game(load_level("1-1")).has_live_boss(), "旧关卡没有 Boss，旗杆判定不变")

    lv80 = load_level("1-7")
    g80 = Game(lv80)
    g80.bump(9, 14)
    check(lv80.at(14, 9) == USED, "顶时钟块后变成已用方块")
    check(len([e for e in g80.entities if e.kind == "clock"]) == 1, "顶时钟块掉出一只时钟")

    g81 = Game(load_level("1-7"))
    g81.entities = [Entity("clock", 20.0, 11.5)]
    g81.player.x = 20.0
    g81.player.y = 12.05
    t81 = g81.time_left
    s81 = g81.score
    for _ in range(10):
        g81.step(set())
    check(g81.time_left >= t81 + CLOCK_TIME - 1.0, "吃到时钟时间 +50 秒")
    check(g81.score >= s81 + 200, "吃到时钟额外加 200 分")

    g82 = Game(load_level("1-1"))
    g82.coins = ONEUP_COINS - 1
    g82.lives = 3
    g82.add_coin(1)
    check(g82.lives == 4 and g82.coins == 0, "金币满 100 枚自动 1UP")
    g83 = Game(load_level("1-1"))
    g83.coins = 10
    g83.add_coin(1)
    check(g83.coins == 11 and g83.lives == 3, "没到 100 枚时不额外加命")

    g84 = Game(load_level("1-6"))
    g84.player.x = 89.5
    g84.player.y = 11.5
    g84.step(set("s"))
    check(g84.level.name == "1-7", "1-6 水里按 s 潜进 1-7 城堡")

    lines85 = Game(load_level("1-7")).plain_lines()
    check(any(BOSS in ln for ln in lines85), "画面能画出库巴")
    check(any(CLOCK_BLOCK in ln for ln in lines85), "画面能画出时钟块")
    check("库巴 5/5" in Game(load_level("1-7")).hud(), "HUD 显示库巴血量 5/5")

    g86 = Game(load_level("1-7"))
    for i in range(90):
        keys = set("D")
        if i % 30 < 5:
            keys.add(" ")
        g86.step(keys)
    check("1-7" in g86.hud() and g86.lives >= 0, "1-7 脚本跑 90 帧不崩")

    # ---- v0.8.0：横移台、飞行龟与 1-8 横移吊桥 ----
    lv90 = load_level("1-8")
    check(lv90.width == 120, "1-8 宽度 120")
    check(lv90.flag is not None, "1-8 存在旗杆")
    check(len(lv90.mover_specs) == 4, "1-8 摆了 4 台横移台")
    check(not lv90.solid(25, 13) and lv90.solid(19, 13), "1-8 第一道坑是真空的")
    check(any(s[0] == "para" for s in lv90.ent_specs), "1-8 放了飞行龟")

    mv91 = Mover(20.0, 11, 4, 6, 4.0)
    check(abs(mv91.pos_at(0.0) - 20.0) < 0.01, "横移台起点在左端")
    check(abs(mv91.pos_at(2.0) - 26.0) < 0.01, "横移台半个周期走到右端")
    check(abs(mv91.pos_at(4.0) - 20.0) < 0.01, "横移台一个周期回到左端")

    g92 = Game(load_level("1-8"))
    mv92 = g92.movers[0]
    g92.player.x = mv92.x + 1.0
    g92.player.y = mv92.y - 0.95 - 0.02
    g92.player.vy = 2.0
    for _ in range(12):
        g92.step(set())
    check(g92.player.riding is mv92 and g92.player.on_ground, "落到横移台上被接住")
    x92, mx92 = g92.player.x, mv92.x
    for _ in range(20):
        g92.step(set())
    check(abs((g92.player.x - x92) - (mv92.x - mx92)) < 0.08 and g92.player.riding is mv92,
          "站在横移台上被带着横走")
    for _ in range(24):
        g92.step(set("d"))
    check(g92.player.riding is None, "走出横移台就不再随台面走")

    g93 = Game(load_level("1-8"))
    mv93 = g93.movers[0]
    g93.player.x = mv93.x + 0.5
    g93.player.y = mv93.y + 0.6
    g93.player.vy = -12.0
    g93.player.on_ground = False
    for _ in range(8):
        g93.step(set())
    check(g93.player.y < mv93.y - 1.0, "从下方跳起能穿过横移台")

    lines94 = Game(load_level("1-8")).plain_lines()
    check(MOVER in "".join(lines94), "画面能画出横移台")
    check(PARA in "".join(lines94), "画面能画出飞行龟")
    check(len(load_level("1-1").mover_specs) == 0, "旧关卡没有横移台")

    g95 = Game(load_level("1-8"))
    para95 = Entity("para", 40.0, 9.0)
    g95.entities = [para95]
    ys95 = []
    for _ in range(40):
        g95.step(set())
        ys95.append(para95.y)
    check(para95.alive and max(ys95) - min(ys95) > 0.6, "飞行龟在空中起伏而不落地")

    g96 = Game(load_level("1-8"))
    para96 = Entity("para", 40.0, 9.0)
    g96.entities = [para96]
    g96.player.x = para96.x
    g96.player.y = para96.y - 1.0
    g96.player.vy = 6.0
    s96 = g96.score
    for _ in range(16):
        g96.step(set())
    check(para96.kind == "koopa" and para96.state == "walk", "踩飞行龟后就地变成普通乌龟")
    check(g96.score == s96 + 100 and g96.lives == 3, "踩飞行龟加 100 分不掉命")

    g97 = Game(load_level("1-8"))
    para97 = Entity("para", 40.0, 9.0)
    g97.entities = [para97]
    g97.player.x = para97.x
    g97.player.y = para97.y + 0.1
    g97.player.vy = 0.0
    for _ in range(6):
        g97.step(set())
    check(g97.lives == 2, "从侧面撞飞行龟会受伤")

    g98 = Game(load_level("1-8"))
    para98 = Entity("para", 40.0, 12.0)
    g98.entities = [para98, Fireball(35.0, 12.0, 1)]
    g98.player.x = 3.0
    g98.player.y = 11.0
    for _ in range(30):
        g98.step(set())
    check(not para98.alive, "火球能直接干掉飞行龟")

    lv99 = load_level("1-7")
    check(lv99.warps.get((68, 12)) == ("1-8", 3, 11), "1-7 第 68 列的水管通向 1-8")

    g100 = Game(load_level("1-7"))
    g100.player.x = 68.0
    g100.player.y = 11.05
    for _ in range(6):
        g100.step(set())
    g100.step(set("s"))
    check(g100.level.name == "1-8", "站在 1-7 水管顶按 s 进入 1-8")

    g101 = Game(load_level("1-8"))
    mv101 = g101.movers[0]
    jumped101 = False
    crossed101 = False
    for i in range(260):
        p101 = g101.player
        keys101 = set()
        if p101.riding is mv101:
            if mv101.x + mv101.w >= 31.2:
                keys101 = set("D")
        elif p101.on_ground:
            cols101 = [int(p101.x + p101.w + 0.6), int(p101.x + p101.w + 1.2)]
            if any(g101.level.solid(c, 13) for c in cols101) and p101.x < 16.5:
                keys101 = set("D")
            elif not jumped101 and mv101.x < 23.0:
                keys101 = set("D ")
                jumped101 = True
        else:
            keys101 = set("D")
        g101.step(keys101)
        if g101.cleared or g101.lives < 3:
            break
        if g101.player.x > 33.0 and g101.player.on_ground and g101.player.riding is None:
            crossed101 = True
            break
    check(crossed101 and g101.lives == 3, "自动脚本踩着横移台跨过第一道坑")

    g102 = Game(load_level("1-8"))
    for i in range(220):
        keys102 = set("D")
        if i % 40 < 6:
            keys102.add(" ")
        g102.step(keys102)
    check("1-8" in g102.hud() and g102.lives >= 0, "1-8 脚本跑 220 帧不崩")