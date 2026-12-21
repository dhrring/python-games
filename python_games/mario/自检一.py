# -*- coding: utf-8 -*-
"""自检用例组：v0.1～v0.3：基础物理、关卡与龟壳三态

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def run(check):
    lv = load_level("1-1")
    check(lv.width == 210, "1-1 宽度 210")
    check(len(lv.rows) == H, "1-1 高度 15")
    check(lv.flag is not None, "1-1 存在旗杆")
    check(lv.solid(5, 13), "地面在 row 13 是实体")
    check(not lv.solid(97, 13), "坑洞 96-98 无实体")
    check(lv.coins_total >= 6, "关卡金币不少于 6 枚")

    g = Game(lv)
    drive(g, set(), 6)
    check(abs(g.player.y + g.player.h - 13.0) < 0.05, "出生点落地在 row 13")

    g2 = Game(load_level("1-1"))
    drive(g2, set("d"), 60)
    check(WALK_MAX - 0.2 < g2.player.vx <= WALK_MAX + 0.05, "走路速度封顶 5.5")

    g3 = Game(load_level("1-1"))
    drive(g3, set("D"), 60)
    check(g3.player.vx > 7.5, "按住 Shift 奔跑速度超过 7.5")

    lv4 = load_level("1-1")
    g4 = Game(lv4)
    g4.player.x = 28.4
    g4.player.y = 11.6
    g4.player.h = 0.95
    g4.player.w = 0.72
    drive(g4, set("d"), 20)
    check(g4.player.x + g4.player.w < 30.05, "撞水管被挡住")
    check(g4.player.vx == 0.0, "撞墙后横向速度归零")

    lv5 = load_level("1-1")
    g5 = Game(lv5)
    g5.player.x = 5.0
    g5.player.y = 12.0
    top = 12.0
    for i in range(60):
        keys = set(" ") if i < 1 else set()
        g5.step(keys)
        top = min(top, g5.player.y)
    height = 12.0 - top
    check(2.3 < height < 3.0, "原地跳最高约 2.6 格（实测 {:.2f}）".format(height))

    lv6 = load_level("1-1")
    g6 = Game(lv6)
    g6.player.x = 5.0
    g6.player.y = 5.0
    drive(g6, set(), 40)
    check(abs(g6.player.y + g6.player.h - 13.0) < 0.06, "从空中下落停在地面")

    lv7 = load_level("1-1")
    g7 = Game(lv7)
    g7.bump(9, 22)
    check(lv7.at(22, 9) == "X", "撞问号块后变成已用砖块")
    check(g7.coins == 1 and g7.score == 100, "问号块给 1 枚金币与 100 分")

    lv8 = load_level("1-1")
    g8 = Game(lv8)
    coins_before = g8.coins
    g8.player.x = 22.2
    g8.player.y = 9.55
    g8.player.vy = -12.0
    for _ in range(25):
        g8.step(set())
    check(g8.coins == coins_before + 1, "跳起用头顶撞到问号块")

    lv9 = load_level("1-1")
    g9 = Game(lv9)
    g9.entities = [Entity("goomba", 26.0, 12.0)]
    g9.player.x = 26.02
    g9.player.y = 10.4
    g9.player.vy = 6.0
    score_before = g9.score
    for _ in range(12):
        g9.step(set())
    check(not g9.entities[0].alive, "从上方踩死板栗仔")
    check(g9.score == score_before + 100, "踩敌加 100 分")
    check(g9.lives == 3, "踩敌不掉命")

    lv10 = load_level("1-1")
    g10 = Game(lv10)
    g10.player.x = 18.2
    g10.player.y = 9.55
    g10.player.vy = -12.0
    for _ in range(20):
        g10.step(set())
    mushes = [e for e in g10.entities if e.kind == "mushroom"]
    check(len(mushes) >= 1, "撞蘑菇块生成蘑菇")

    lv11 = load_level("1-1")
    g11 = Game(lv11)
    g11.player.x = 150.0
    g11.step(set())
    check(abs(g11.cam - clamp(150.0 - W * 0.4, 0, lv11.width - W)) < 0.01, "镜头跟随并夹紧边界")

    lv12 = load_level("1-1")
    g12 = Game(lv12)
    lines = g12.plain_lines()
    check(all(len(l) == W for l in lines), "每帧渲染行宽都是 60")
    check(len(lines) == H, "每帧渲染 15 行")

    lv13 = load_level("1-1")
    g13 = Game(lv13)
    g13.player.x = 189.4
    g13.step(set())
    check(g13.cleared, "到达旗杆判定通关")

    g14 = Game(load_level("1-1"))
    script = []
    for i in range(300):
        keys = set("D")
        if i % 40 < 6:
            keys.add(" ")
        g14.step(keys)
    check(g14.player.x > 10.0, "脚本跑 300 帧后确实前进")
    check(not g14.over or g14.lives <= 3, "脚本运行不抛异常")

    lv15 = load_level("1-1")
    g15 = Game(lv15)
    g15.player.grow()
    check(g15.player.h > 1.5 and g15.player.big, "变大后身高 1.6")
    g15.hurt()
    check(g15.player.big is False and g15.lives == 3, "变大挨打只掉形态不掉命")

    lv16 = load_level("1-2")
    check(lv16.width == 140, "1-2 宽度 140")
    check(lv16.flag is not None, "1-2 存在旗杆")
    check(len([s for s in lv16.ent_specs if s[0] == "koopa"]) >= 4, "1-2 至少 4 只乌龟")

    lv17 = load_level("1-1")
    g17 = Game(lv17)
    check(len([e for e in g17.entities if e.kind == "koopa"]) >= 3, "1-1 同时放入 3 只乌龟")

    g18 = Game(load_level("1-2"))
    g18.entities = [Entity("koopa", 20.0, 12.0)]
    g18.player.x = 20.02
    g18.player.y = 10.2
    g18.player.vy = 6.0
    for _ in range(10):
        g18.step(set())
    check(g18.entities[0].state == "shell", "踩乌龟后缩成龟壳")
    check(abs(g18.entities[0].h - 0.55) < 0.01, "龟壳高度 0.55")
    check(g18.lives == 3, "踩乌龟不掉命")

    g19 = Game(load_level("1-2"))
    g19.entities = [Entity("koopa", 30.0, 12.0)]
    g19.entities[0].to_shell()
    g19.player.x = 29.0
    g19.player.y = 12.0
    for _ in range(20):
        g19.step(set("d"))
    check(g19.entities[0].state == "slide" and g19.entities[0].vx > 0, "从左侧碰壳，壳被踢向右")

    g20 = Game(load_level("1-2"))
    sh = Entity("koopa", 38.0, 12.0)
    sh.to_shell()
    sh.kick(2.0)
    g20.entities = [sh] + [Entity("goomba", float(x), 12.0) for x in (40, 41, 42)]
    g20.player.x = 2.0
    score0 = g20.score
    for _ in range(40):
        g20.step(set())
    dead = sum(1 for e in g20.entities if e.kind == "goomba" and not e.alive)
    check(dead == 3, "滑行龟壳连撞三只板栗仔（实测 {} 只）".format(dead))
    check(g20.score == score0 + 300, "连撞三只各加 100 分")

    g21 = Game(load_level("1-2"))
    shell21 = Entity("koopa", 30.0, 12.0)
    shell21.to_shell()
    shell21.kick(2.0)
    shell21.y = 12.0
    shell21.x = 30.0
    g21.entities = [shell21]
    g21.player.x = 30.1
    g21.player.y = 11.4
    g21.player.vy = 6.0
    for _ in range(6):
        g21.step(set())
    check(g21.entities[0].state == "shell" and g21.entities[0].vx == 0.0, "踩住滑行的龟壳让它停下")

    g22 = Game(load_level("1-2"))
    lines22 = g22.plain_lines()
    check(any("K" in ln for ln in lines22), "画面能画出乌龟")


    lv23 = load_level("1-1")
    has_u = any(PIPE_IN in "".join(r) for r in ["".join(row) for row in lv23.rows])
    check(has_u, "1-1 存在可钻入水管 U")
    check((30, 11) in lv23.warps, "1-1 的 U 管顶挂上了 warp 目标")

    lv24 = load_level("1-3")
    check(lv24.width == 120, "1-3 宽度 120")
    check(len(lv24.warps) >= 2, "1-3 出口管有 warp 目标")
    check(lv24.solid(10, 0) and lv24.solid(10, 1), "1-3 有砖砌天花板")

    g25 = Game(load_level("1-1"))
    g25.player.x = 30.1
    g25.player.y = 10.05
    g25.player.vy = 0.0
    g25.step(set("s"))
    check(g25.level.name == "1-3", "站在 U 管顶按 s 钻进地下 1-3")
    check(abs(g25.player.x - 4.0) < 0.01, "传送落点在 1-3 第 4 列")

    g26 = Game(load_level("1-1"))
    g26.player.x = 30.1
    g26.player.y = 10.05
    g26.player.vy = 0.0
    g26.step(set())
    check(g26.level.name == "1-1", "不按 s 就不会传送（防止误触）")

    g27 = Game(load_level("1-1"))
    g27.score = 1234
    g27.coins = 7
    g27.player.x = 30.1
    g27.player.y = 10.05
    g27.player.vy = 0.0
    g27.step(set("s"))
    check(g27.score == 1234 and g27.coins == 7 and g27.lives == 3, "传送保留分数、金币与命数")

    g28 = Game(load_level("1-3"))
    g28.player.x = 108.1
    g28.player.y = 10.05
    g28.player.vy = 0.0
    g28.step(set("s"))
    check(g28.level.name == "1-1", "1-3 出口管钻回 1-1")
    check(abs(g28.player.x - 132.0) < 0.01, "回到 1-1 的第 132 列")

    lv29 = load_level("1-1")
    check(not lv29.solid(71, 9), "隐藏砖块一开始不实心")
    g29 = Game(lv29)
    lines29 = g29.plain_lines()
    check(not any("h" in ln for ln in lines29), "隐藏砖块画面上看不见")

    lv30 = load_level("1-1")
    g30 = Game(lv30)
    g30.player.x = 71.1
    g30.player.y = 12.0
    g30.player.vy = -14.0
    c0 = g30.coins
    for _ in range(20):
        g30.step(set())
    check(lv30.at(71, 9) == USED, "顶到的隐藏砖现形并变成已用块")
    check(g30.coins == c0 + 1, "顶出隐藏砖拿到 1 枚金币")

    g31 = Game(load_level("1-3"))
    for i in range(60):
        keys = set("D")
        if i % 30 < 6:
            keys.add(" ")
        g31.step(keys)
    check(g31.level.name == "1-3" and not g31.over, "1-3 脚本跑 60 帧不崩")
    check("1-3" in g31.hud(), "HUD 显示当前世界为 1-3")
