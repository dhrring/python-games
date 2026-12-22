# -*- coding: utf-8 -*-
"""自检用例组：v0.9：刺壳龟、存档进度与 1-9 尖刺回廊

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math
import os
import tempfile


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def run(check):
    # ---- v0.9.0：刺壳龟（踩不得，只能火球或龟壳） ----
    g110 = Game(load_level("1-1"))
    sp110 = Entity("spiky", 12.0, 11.5)
    g110.entities = [sp110]
    p110 = g110.player
    p110.x, p110.y, p110.vy = 12.0, 11.4, 6.0
    p110.invuln = 0.0
    lives110 = g110.lives
    g110.handle_entities(0.0)
    check(sp110.alive, "踩刺壳龟它不会死")
    check(g110.lives == lives110 - 1, "小号踩刺壳龟直接掉命")

    g111 = Game(load_level("1-1"))
    sp111 = Entity("spiky", 12.0, 11.5)
    g111.entities = [sp111]
    p111 = g111.player
    p111.x, p111.y = 12.0, 10.6
    p111.big = True
    p111.h = 1.6
    p111.invuln = 0.0
    lives111 = g111.lives
    g111.handle_entities(0.0)
    check(not p111.big and g111.lives == lives111, "大号踩刺壳龟只掉形态不掉命")

    g112 = Game(load_level("1-1"))
    sp112 = Entity("spiky", 12.0, 12.1)
    g112.entities = [sp112, Fireball(9.0, 12.2, 1)]
    score112 = g112.score
    for _ in range(40):
        g112.handle_entities(0.02)
        if not sp112.alive:
            break
    check(not sp112.alive, "火球能打掉刺壳龟")
    check(g112.score == score112 + SPIKY_SCORE, "打掉刺壳龟加 100 分")

    g113 = Game(load_level("1-1"))
    sp113 = Entity("spiky", 14.0, 11.5)
    sh113 = Entity("koopa", 11.6, 11.6)
    sh113.to_shell()
    sh113.kick(10.0)
    sh113.vx = SHELL_SPEED
    g113.entities = [sp113, sh113]
    score113 = g113.score
    for _ in range(30):
        g113.handle_entities(0.02)
        if not sp113.alive:
            break
    check(not sp113.alive, "滑行的龟壳能撞掉刺壳龟")
    check(g113.score == score113 + SPIKY_SCORE, "龟壳撞掉刺壳龟加 100 分")

    g114 = Game(load_level("1-1"))
    sp114 = Entity("spiky", 12.0, 11.5)
    g114.entities = [sp114]
    check(any(SPIKY in "".join(row) for row in g114.plain_lines()), "画面里画出了刺壳龟 S")
    check("S" in COLORS, "刺壳龟有自己的颜色")

    lv115 = load_level("1-8")
    check(all(s[0] != "spiky" for s in lv115.ent_specs), "旧关卡 1-8 不会凭空冒出刺壳龟")

    sp116 = Entity("spiky", 20.0, 11.5)
    g116 = Game(load_level("1-1"))
    g116.entities = [sp116]
    g116.player.x = 0.0
    g116.player.y = 99.0
    for _ in range(90):
        g116.handle_entities(DT)
        if sp116.x > 26.0 or not sp116.alive:
            break
    check(sp116.alive and abs(sp116.y + sp116.h - 13.0) < 0.2, "刺壳龟自己走路、落地不穿地板")

    # ---- v0.9.0：1-9 尖刺回廊 ----
    lv117 = load_level("1-9")
    check(lv117.width == 110, "1-9 宽度 110")
    check(lv117.flag is not None, "1-9 存在旗杆")
    check(any(s[0] == "spiky" for s in lv117.ent_specs), "1-9 放置了刺壳龟")
    check(lv117.solid(20, 10) and not lv117.solid(20, 11), "1-9 上层砖廊在第 10 行")
    check(not lv117.solid(33, 13), "1-9 第一道深渊是空的")
    check(not lv117.solid(77, 13), "1-9 第二道深渊是空的")
    lv118 = load_level("1-8")
    check(lv118.warps.get((85, 11)) == ("1-9", 3, 11), "1-8 第 85 列的水管通向 1-9")
    check(lv118.at(85, 11) == PIPE_IN, "1-8 第 85 列画着亮绿水管")

    g119 = Game(load_level("1-8"))
    g119.player.x = 85.0
    g119.player.y = 11.0
    g119.player.on_ground = True
    g119.try_warp()
    check(g119.level.name == "1-9", "站上 1-8 的水管按 s 能进 1-9")
    check(abs(g119.player.x - 3.0) < 0.01, "进 1-9 落在第 3 列")

    g120 = Game(load_level("1-9"))
    for i in range(180):
        keys120 = set("D")
        if i % 40 < 6:
            keys120.add(" ")
        g120.step(keys120)
    check("1-9" in g120.hud() and not g120.over, "1-9 脚本跑 180 帧不崩")

    check(all(lv117.solid(c, 13) for c in range(3, 30)), "1-9 开局是一段连续地面")
    check(not any(lv117.solid(c, 12) for c in range(3, 30)), "1-9 开局地面上没有挡路的实心方块")

    # ---- v0.9.0：存档与进度（save.json，v1 格式 + 旧格式迁移） ----
    base122 = default_save()
    check(base122["unlocked"] == "1-1" and base122["best"] == 0, "默认存档从 1-1 开始、最高分 0")
    check(SAVE_VERSION == 1 and base122["version"] == 1, "存档版本号为 1")

    tmpdir123 = tempfile.mkdtemp()
    miss123 = os.path.join(tmpdir123, "没有这个文件.json")
    check(load_save(miss123)["unlocked"] == "1-1", "没有存档文件时退回默认存档")

    path124 = os.path.join(tmpdir123, "save.json")
    data124 = {"version": 1, "best": 500, "unlocked": "1-5", "clears": 2, "coins": 0}
    check(write_save(data124, path124), "存档能写进 save.json")
    check(load_save(path124)["unlocked"] == "1-5", "写进去的进度能读回来")
    check(load_save(path124)["best"] == 500, "写进去的最高分能读回来")

    path125 = os.path.join(tmpdir123, "legacy.json")
    with open(path125, "w", encoding="utf-8") as f:
        f.write('{"level": 3, "high": 900}')
    saved125 = load_save(path125)
    check(saved125["unlocked"] == "1-3", "旧存档 {level: 3} 迁移成 1-3")
    check(saved125["best"] == 900 and saved125["version"] == 1, "旧存档的高分一并迁移")

    path126 = os.path.join(tmpdir123, "num.json")
    with open(path126, "w", encoding="utf-8") as f:
        f.write("4")
    check(load_save(path126)["unlocked"] == "1-4", "整份只有一个数字的存档也能认出关卡")

    path127 = os.path.join(tmpdir123, "bad.json")
    with open(path127, "w", encoding="utf-8") as f:
        f.write("{这不是 JSON")
    check(load_save(path127)["unlocked"] == "1-1", "坏存档不抛异常、退回默认值")

    data128 = default_save()
    data128, nxt128 = record_clear(data128, "1-1", 1234)
    check(nxt128 == "1-2" and data128["unlocked"] == "1-2", "通关 1-1 解锁 1-2")
    check(data128["best"] == 1234 and data128["clears"] == 1, "通关刷新最高分与通关次数")
    data129, nxt129 = record_clear(data128, "1-9", 800)
    check(nxt129 is None and data129["unlocked"] == "1-2", "1-9 是最后一关，没有下一关可解锁")
    check(data129["best"] == 1234, "低分通关不会把最高分改小")

    path130 = os.path.join(tmpdir123, "play.json")
    g130 = Game(load_level("1-1"))
    g130.save_file = path130
    g130.player.x = float(g130.level.flag[0]) + 2.0
    g130.step(set())
    check(g130.cleared, "走到旗杆就算通关")
    check(load_save(path130)["unlocked"] == "1-2", "通关后进度自动落盘、解锁 1-2")
    check(g130.save["clears"] == 1, "通关记录写进了内存里的存档")

    g131 = Game(load_level("1-9"))
    g131.player.x = float(g131.level.flag[0]) + 2.0
    g131.step(set())
    check(g131.cleared and "全部通关" in g131.message, "打完 1-9 提示世界 1 全部通关")

    g132 = Game(load_level("1-1"))
    g132.save = {"version": 1, "best": 2500, "unlocked": "1-5", "clears": 3, "coins": 0}
    g132.start_level()
    check(g132.level.name == "1-5", "--continue 从存档解锁的关卡开始")
    check("最高 002500" in g132.hud(), "HUD 显示历史最高分")

    g133 = Game(load_level("1-1"))
    check("最高" not in g133.hud(), "还没通关过就不显示最高分")
