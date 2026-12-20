# -*- coding: utf-8 -*-
"""终端马里奥的自检用例集（python3 马里奥.py --check 时由引擎加载）。

从引擎里拆出来单独维护：测试用例会一直变长，而引擎主体保持单入口、零依赖。
用例里引用的引擎符号由 run() 从传入的引擎模块统一注入，正文写法与原先完全一致。
"""

import math


NAMES = ("load_level", "Game", "Entity", "Fireball", "Lift", "BossFire", "drive", "clamp",
         "H", "W", "DT", "WATER", "FISH", "FIRE_BLOCK", "PIPE_IN", "USED",
         "WALK_MAX", "RUN_MAX", "FALL_MAX_W", "WATER_DRAG", "FISH_RANGE", "FISH_AMP",
         "BOSS", "BOSS_HP", "BOSS_H", "BOSS_HIT_SCORE", "BOSS_SCORE",
         "CLOCK_BLOCK", "CLOCK_TIME", "ONEUP_COINS")


def run(M):
    """M 是引擎模块（运行时传入 __main__），把里面的符号注入本模块全局后跑全部用例。"""
    for name in NAMES:
        globals()[name] = getattr(M, name)
    ok = 0
    bad = 0

    def check(cond, name):
        nonlocal ok, bad
        if cond:
            ok += 1
            print("  OK  " + name)
        else:
            bad += 1
            print("  FAIL " + name)

    print("自检开始")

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
    check(boss76.hp == BOSS_HP - 1, "从上方踩库巴扣 1 点血")
    check(g76.lives == 3, "踩库巴不掉命")

    boss77 = Entity("boss", 40.0, 11.0)
    killed77 = False
    for _ in range(BOSS_HP):
        boss77.hit_cd = 0.0
        killed77 = boss77.hit()
    check(killed77 and not boss77.alive and boss77.hp <= 0, "打满 5 下库巴倒下")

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

    print("自检完成：{} 项 OK，{} 项 FAIL".format(ok, bad))
    return 0 if bad == 0 else 1

