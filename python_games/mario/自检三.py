# -*- coding: utf-8 -*-
"""自检用例组：v0.6：水下关、游泳与鱼

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def run(check):
    # ---- v0.6.0：水下关 1-6、游泳物理与鱼 ----
    lv55 = load_level("1-6")
    check(lv55.width == 100, "1-6 宽度 100")
    check(lv55.flag is not None, "1-6 存在旗杆")
    check(sum(r.count(WATER) for r in lv55.rows) > 800, "1-6 铺满整片水格")
    check(not lv55.solid(10, 9), "水格不实心，可以自由穿过")
    check(not lv55.solid(31, 14) and not lv55.solid(63, 14), "1-6 两处深沟没有海床")
    check(len([s for s in lv55.ent_specs if s[0] == "cheep"]) >= 6, "1-6 至少 6 条鱼")
    check(all(WATER not in "".join(r) for r in load_level("1-1").rows), "旧关卡 1-1 完全没有水格")

    g56 = Game(load_level("1-6"))
    g56.step(set())
    check(g56.player.in_water, "1-6 出生点就在水里")

    g57 = Game(load_level("1-6"))
    g57.player.x = 5.0
    g57.player.y = 6.0
    drive(g57, set(), 25)
    check(abs(g57.player.vy - FALL_MAX_W) < 0.05, "水中下沉速度封顶 5.5（陆地是 26）")

    g58 = Game(load_level("1-6"))
    drive(g58, set("d"), 60)
    check(g58.player.vx <= WALK_MAX * WATER_DRAG + 0.05,
          "水中走路速度打折（实测 {:.2f}）".format(g58.player.vx))

    g59 = Game(load_level("1-6"))
    g59.player.x = 5.0
    g59.player.y = 12.0
    y59 = g59.player.y
    drive(g59, set(" "), 30)
    check(y59 - g59.player.y > 2.0, "按住空格能连续蹬水上浮（上浮 {:.2f} 格）".format(y59 - g59.player.y))
    check(g59.player.in_water, "上浮过程仍在水里")

    g60 = Game(load_level("1-6"))
    g60.player.x = 5.0
    g60.player.y = 5.0
    breached = False
    for _ in range(40):
        g60.step(set(" "))
        if not g60.player.in_water:
            breached = True
            break
    check(breached, "游出水面后立刻脱离游泳状态")

    fish61 = Entity("cheep", 20.0, 9.0)
    g61 = Game(load_level("1-6"))
    g61.entities = [fish61]
    xs61 = []
    ys61 = []
    for _ in range(150):
        g61.step(set())
        xs61.append(fish61.x)
        ys61.append(fish61.y)
    check(max(xs61) - min(xs61) > 3.0, "鱼在水平方向上来回巡游（跨度 {:.2f} 格）".format(max(xs61) - min(xs61)))
    check(max(ys61) - min(ys61) > 1.0, "鱼上下起伏（振幅 {:.2f} 格）".format((max(ys61) - min(ys61)) / 2))
    check(fish61.x - 20.0 < FISH_RANGE + 0.1 and fish61.x - 20.0 > -FISH_RANGE - 0.1,
          "鱼不会游出巡逻半径 3 格")

    fish62 = Entity("cheep", 20.0, 10.0)
    g62 = Game(load_level("1-6"))
    g62.entities = [fish62]
    g62.player.x = 20.02
    g62.player.y = 8.0
    g62.player.vy = 4.0
    s62 = g62.score
    for _ in range(20):
        g62.step(set())
    check(not fish62.alive and g62.score == s62 + 100, "从上方踩头干掉鱼并加 100 分")
    check(g62.lives == 3, "踩鱼不掉命")

    g63 = Game(load_level("1-6"))
    g63.player.become_fire()
    g63.player.x = 8.0
    g63.player.y = 9.0
    fish63 = Entity("cheep", 16.0, 9.0)
    fish63.vx = 0.0
    g63.entities = [fish63]
    for i in range(40):
        g63.step(set("f") if i == 0 else set())
    check(not fish63.alive, "水里的火球走直线，能打中鱼")

    g64 = Game(load_level("1-6"))
    fish64 = Entity("cheep", 12.0, 12.4)
    fish64.vx = 0.0
    fish64.t = 0.0
    g64.entities = [fish64]
    g64.player.x = 11.4
    g64.player.y = 12.05
    g64.handle_entities(DT)
    check(g64.lives == 2, "从侧面撞到鱼会掉一条命")

    lv65 = load_level("1-5")
    check(sum(r.count(WATER) for r in lv65.rows) > 0, "1-5 最后一道深渊底部有一口水塘")
    check((83, 12) in lv65.warps, "水塘里挂了通往 1-6 的入水口")

    g66 = Game(load_level("1-5"))
    g66.player.x = 84.0
    g66.player.y = 12.0
    g66.step(set("s"))
    check(g66.level.name == "1-6", "泡在 1-5 水塘里按 s 潜入 1-6")

    g67 = Game(load_level("1-5"))
    g67.player.x = 84.0
    g67.player.y = 12.0
    for _ in range(3):
        g67.step(set())
    check(g67.level.name == "1-5", "不按 s 不会被水塘带走")

    lines68 = Game(load_level("1-6")).plain_lines()
    check(any(WATER in ln for ln in lines68), "画面能画出水")
    check(any(FISH in ln for ln in lines68), "画面能画出鱼")

    g69 = Game(load_level("1-6"))
    for i in range(150):
        keys = set("D")
        if i % 45 < 8:
            keys.add(" ")
        g69.step(keys)
    check("1-6" in g69.hud() and not g69.over, "1-6 脚本跑 150 帧不崩")

    g70 = Game(load_level("1-6"))
    sink70 = 0
    cleared70 = False
    for _ in range(2000):
        p70 = g70.player
        keys = set("D")
        if p70.vx < 1.0 and sink70 == 0:
            sink70 = 28          # 撞到垂下来的石柱：停止蹬水，沉下去绕过去
        if sink70 > 0:
            sink70 -= 1
        elif p70.y > 9.0 or p70.vy > 2.0:
            keys.add(" ")
        g70.step(keys)
        if g70.cleared or g70.over:
            cleared70 = g70.cleared
            break
    check(cleared70 and g70.lives == 3, "自动脚本潜水绕过石柱、游完 1-6 并通关")
