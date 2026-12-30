# -*- coding: utf-8 -*-
"""自检用例组：v0.16：钥匙与锁门（k / N / n）、锤子兄弟（A）与飞锤（y）、2-7 锁厅回廊

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def _bare(lv_name, x, y, vx=0.0):
    """建一局，清掉所有敌人，把玩家摆到指定位置（测地形、钥匙与锁门用）。"""
    g = Game(load_level(lv_name))
    g.entities = []
    p = g.player
    p.x, p.y, p.vx, p.vy = float(x), float(y), vx, 0.0
    return g, p


def _cells(lv, ch):
    return [(c, r) for r in range(H) for c in range(lv.width) if lv.at(c, r) == ch]


def _door_lv(door_col=20, keypos=None, second_door=None):
    """手工搓一关：地面上竖一列 9-12 行的锁门（可选再竖第二列），可以摆一把钥匙。"""
    w = 44
    rows = [" " * w for _ in range(H)]
    rows[13] = "#" * w
    rows[14] = "#" * w
    for col in (door_col, second_door):
        if col is None:
            continue
        for r in (9, 10, 11, 12):
            rows[r] = rows[r][:col] + "N" + rows[r][col + 1:]
    if keypos:
        c, r = keypos
        rows[r] = rows[r][:c] + "k" + rows[r][c + 1:]
    return Level("测试", "\n".join(rows))


def _bot27(frames=2600):
    """只认地形的机器人：一路往右跑，前面不是实地 / 有墙就跳。

    所有敌人清掉，专门验证「三道锁门 + 两道深坑 + 两级台阶 + 四级台阶」本身跑得通：
    钥匙摆在路线上，机器人走到门前会自己把门顶开。
    """
    g = Game(load_level("2-7"))
    g.entities = []
    lv = g.level
    last = -1
    for i in range(frames):
        p = g.player
        keys = {"d", "D"}
        foot = int(math.floor(p.y + p.h + 0.05))
        rows = range(int(math.floor(p.y)), int(math.floor(p.y + p.h)) + 1)
        if p.on_ground:
            for dx in (0.9, 1.4, 1.9):
                col = int(math.floor(p.x + p.w + dx))
                if not lv.solid(col, foot):
                    keys.add(" ")
                    break
            wall = int(math.floor(p.x + p.w + 1.0))
            if any(lv.solid(wall, r) for r in rows):
                keys.add(" ")
        g.step(keys)
        last = i
        if g.cleared or g.over:
            break
    return g, last


def run(check):
    # ---- v0.16.0：钥匙（k）与锁门（N / n）----
    check(LOCK in SOLID, "锁门是实心地形：没钥匙就是被它挡住")
    check(LOCK_OPEN not in SOLID, "打开的门不再实心，谁都能过去")
    check(KEY not in SOLID, "钥匙不是地形，只是一件摆在地上的收集物")
    check(LOCK != LOCK_OPEN and KEY != LOCK and KEY != LOCK_OPEN, "三个字符互不重复")
    check("N" in COLORS and "n" in COLORS and "k" in COLORS, "锁门 / 开门 / 钥匙都有自己的颜色")
    check("A" in COLORS and "y" in COLORS, "锤子兄弟与飞锤也有自己的颜色")
    check(Level("测试", "  \n  ").key_total == 0, "普通 Level 默认一把钥匙都没有")
    check(len(_cells(load_level("1-1"), LOCK)) == 0, "旧关卡 1-1 里没有锁门")
    check(len(_cells(load_level("2-6"), LOCK)) == 0, "2-6 里也没有锁门（不回头改旧关）")
    check(len(_cells(load_level("1-1"), KEY)) == 0, "旧关卡 1-1 里没有钥匙")
    check(not any(s[0] == "hammer" for s in load_level("2-6").ent_specs), "2-6 里没有锤子兄弟")

    # 没钥匙：门就是挡住
    g1, p1 = _bare("1-1", 17.0, 12.05)
    g1.level = _door_lv()
    g1.respawn()
    p1 = g1.player
    p1.x, p1.y = 17.0, 12.05
    for _ in range(40):
        g1.step({"d"})
    check(p1.x + p1.w < 20.1, "身上没有钥匙，走到锁门前就被挡住")
    check(g1.level.solid(20, 11) and g1.level.at(20, 11) == LOCK, "被挡住的这一帧门还是锁着的")
    check(g1.keys == 0 and g1.lives == 3, "光撞门不会掉命，也不会凭空多出钥匙")

    # 有钥匙：贴上去消耗一把、整列门打开、人走得过去
    gate = _door_lv()
    gt = Game(gate)
    gt.entities = []
    tp = gt.player
    tp.x, tp.y = 19.2, 12.05
    gt.keys = 1
    sc0 = gt.score
    for _ in range(10):
        gt.step({"d"})
    check(all(gt.level.at(20, r) == LOCK_OPEN for r in (9, 10, 11, 12)),
          "用一把钥匙把这一列门从头到尾打开（都变成 n）")
    check(gt.keys == 0, "开一扇门消耗一把钥匙")
    check(gt.score >= sc0 + DOOR_SCORE, "开锁门给 {} 分".format(DOOR_SCORE))
    check("钥匙" in gt.message, "开门时提示里写明钥匙")
    check(not gt.level.solid(20, 11), "打开的门不再实心")
    for _ in range(40):
        gt.step({"d"})
    check(gt.player.x > 20.5, "门开之后可以一路走过去")
    check(len(gt.plain_lines()) == H, "开门之后画面照样是 15 行")

    # 两扇门只开一扇
    two = _door_lv(second_door=30)
    g2 = Game(two)
    g2.entities = []
    g2.keys = 1
    p2 = g2.player
    p2.x, p2.y = 19.2, 12.05
    for _ in range(10):
        g2.step({"d"})
    check(g2.level.solid(30, 11), "只开贴上去的那一扇，另一扇门还好好的锁着")

    # 捡钥匙：走上去就捡，一件 200 分
    kd = _door_lv(keypos=(10, 12))
    g3 = Game(kd)
    g3.entities = []
    p3 = g3.player
    p3.x, p3.y = 8.4, 12.05
    sc3 = g3.score
    for _ in range(20):
        g3.step({"d"})
    check(g3.keys == 1, "走上去就把钥匙捡起来")
    check(g3.level.at(10, 12) == EMPTY, "捡过的那一格钥匙消失")
    check(g3.score >= sc3 + KEY_SCORE, "捡一把钥匙给 {} 分".format(KEY_SCORE))
    check("钥匙" in g3.message, "捡到钥匙时有提示")

    # 钥匙在人头顶上方一格：走过去就捡不到
    kd2 = _door_lv(keypos=(10, 11))
    g4 = Game(kd2)
    g4.entities = []
    p4 = g4.player
    p4.x, p4.y = 8.4, 12.05
    for _ in range(30):
        g4.step({"d"})
    check(g4.keys == 0 and g4.level.at(10, 11) == KEY, "头顶上方那一格的钥匙走不过去就捡不到")

    # 掉命重开：钥匙与门都退回原样
    kd3 = _door_lv(keypos=(10, 12))
    g5 = Game(kd3)
    g5.entities = []
    p5 = g5.player
    p5.x, p5.y = 8.4, 12.05
    for _ in range(130):
        g5.step({"d"})
    check(g5.keys == 0 and g5.level.at(20, 11) == LOCK_OPEN, "捡完钥匙、开完门，状态是「手里 0 把、门开着」")
    g5.lose_life("测试掉命")
    check(g5.level.at(20, 11) == LOCK, "掉命之后门重新锁上")
    check(g5.level.at(10, 12) == KEY, "掉命之后捡过的钥匙又摆回原位")
    check(g5.keys == 0, "掉命之后手里一把钥匙都没有")

    # 换关：钥匙计数按关清零
    g6 = Game(load_level("2-7"))
    g6.keys = 2
    g6.enter_level("1-1", 4, 11)
    check(g6.keys == 0, "换关之后钥匙计数清零（钥匙不跨关带走）")

    # HUD：有钥匙的关卡才写「钥匙」
    check("钥匙" in Game(load_level("2-7")).hud(), "2-7 的 HUD 上写着手里有几把钥匙")
    check("钥匙" not in Game(load_level("1-1")).hud(), "1-1 的 HUD 上没有钥匙这一项")

    # ---- v0.16.0：锤子兄弟（A）与飞锤（y）----
    lv7 = load_level("2-7")
    bros = [s for s in lv7.ent_specs if s[0] == "hammer"]
    check(len(bros) == 3, "2-7 一共三只锤子兄弟")
    check([c for (k, c, r) in bros] == [26, 86, 96], "三只锤子兄弟站在 26 / 86 / 96 列")
    check(HAMMER not in SOLID, "飞锤不是地形，不挡路")
    check(Hammer(10.0, 5.0, 1).vy == HAMMER_VY and HAMMER_VY < 0, "飞锤出生时是往上抛的")
    check(abs(Hammer(10.0, 5.0, 1).vx - HAMMER_VX) < 1e-9, "朝右甩的飞锤水平速度是正的")
    check(Hammer(10.0, 5.0, -1).vx < 0, "朝左甩的飞锤水平速度是负的")

    # 它会走来走去，但不掉下地面
    g7 = Game(lv7)
    bro = [e for e in g7.entities if e.kind == "hammer"][0]
    g7.entities = [bro]
    xs, ys = [], []
    p7 = g7.player
    p7.x, p7.y = 4.0, 12.05
    for _ in range(120):
        g7.step(set())
        xs.append(round(bro.x, 3))
        ys.append(round(bro.y, 3))
    check(len(set(xs)) > 1, "锤子兄弟会走来走去")
    check(min(xs) >= bro.left_limit - 1e-6 and max(xs) <= bro.right_limit + 1e-6,
          "它只在自己出生点左右 ±{} 格的地头上走动".format(int(HAMMER_PATROL)))
    check(max(ys) - min(ys) < 0.05 and abs(bro.y - 12.0) < 0.5, "锤子兄弟稳稳站在地面上，不会掉下去")

    # 进到射程内就甩锤，甩出来的是 y
    g8 = Game(lv7)
    bro8 = [e for e in g8.entities if e.kind == "hammer"][0]
    g8.entities = [bro8]
    p8 = g8.player
    p8.x, p8.y = bro8.x - 5.0, 12.05
    hammers = []
    for _ in range(120):
        g8.step(set())
        hammers = [e for e in g8.entities if e.kind == "hammerproj"]
        if hammers:
            break
    check(hammers, "玩家进到 11 格以内，锤子兄弟会甩飞锤")
    check(hammers and hammers[0].vx < 0, "飞锤朝着玩家那边飞（玩家在左边就往左甩）")
    check(hammers and abs(hammers[0].y - (bro8.y + 0.05)) < 0.6, "飞锤是从锤子兄弟身上甩出来的")

    # 超出 11 格不甩
    g9 = Game(lv7)
    bro9 = [e for e in g9.entities if e.kind == "hammer"][0]
    g9.entities = [bro9]
    p9 = g9.player
    p9.x, p9.y = bro9.x - 20.0, 12.05
    for _ in range(150):
        g9.step(set())
    check(not any(e.kind == "hammerproj" for e in g9.entities), "玩家离得比 11 格还远时锤子兄弟不甩锤")

    # 抛物线：先升后落，砸到地面就碎
    gray = _door_lv()
    fly = Hammer(6.0, 10.0, 1)
    ys2 = []
    for _ in range(60):
        fly.update(gray, DT)
        ys2.append(round(fly.y, 3))
        if not fly.alive:
            break
    check(min(ys2) < 10.0, "飞锤先往上抛（高度比出生时更高）")
    check(not fly.alive, "飞锤砸到地面 / 墙就碎掉，不会在地上弹来弹去")
    fly2 = Hammer(5.0, 2.0, 1)
    for _ in range(int(HAMMER_LIFE * FPS) + 5):
        fly2.update(_door_lv(), DT)
    check(not fly2.alive, "飞满 {} 秒还没落地的飞锤自己消失".format(int(HAMMER_LIFE)))

    # 飞锤打到人：小号掉命、大号掉形态；无敌星状态下碎的是锤子
    g10 = Game(load_level("1-1"))
    g10.entities = []
    p10 = g10.player
    p10.x, p10.y = 5.0, 12.05
    g10.entities.append(Hammer(6.0, 11.9, -1))
    life10 = g10.lives
    for _ in range(30):
        g10.step(set())
        if g10.lives != life10:
            break
    check(g10.lives == life10 - 1, "飞锤砸中站着不动的小号玩家，直接掉一条命")

    g11 = Game(load_level("1-1"))
    g11.entities = []
    p11 = g11.player
    p11.grow()
    p11.x, p11.y = 5.0, 11.35
    g11.entities.append(Hammer(6.4, 11.3, -1))
    life11 = g11.lives
    for _ in range(30):
        g11.step(set())
    check(g11.lives == life11 and p11.big is False, "大号玩家被飞锤砸中只掉形态，不掉命")

    g12 = Game(load_level("1-1"))
    g12.entities = []
    p12 = g12.player
    p12.star_t = STAR_TIME
    p12.x, p12.y = 5.0, 12.05
    g12.entities.append(Hammer(6.0, 11.9, -1))
    sc12 = g12.score
    for _ in range(30):
        g12.step(set())
    check(g12.lives == 3 and g12.score >= sc12 + HAMMER_HIT_SCORE,
          "无敌星状态下撞上来的是飞锤自己碎掉")

    # 踩头端掉锤子兄弟（+200 分）；侧撞是自己受伤
    g13 = Game(load_level("2-7"))
    bro13 = [e for e in g13.entities if e.kind == "hammer"][0]
    g13.entities = [bro13]
    p13 = g13.player
    p13.x, p13.y = bro13.x + 0.3, bro13.y - 1.05
    p13.vy = 6.0
    sc13 = g13.score
    for _ in range(20):
        g13.step(set())
        if not bro13.alive:
            break
    check(not bro13.alive, "从上面踩到锤子兄弟的头，它就倒下了")
    check(g13.score >= sc13 + HAMMER_SCORE, "踩掉锤子兄弟给 {} 分".format(HAMMER_SCORE))

    g14 = Game(load_level("2-7"))
    bro14 = [e for e in g14.entities if e.kind == "hammer"][0]
    g14.entities = [bro14]
    p14 = g14.player
    p14.x, p14.y = bro14.x - 0.6, 12.05
    for _ in range(10):
        g14.step({"d"})
        if g14.lives < 3:
            break
    check(g14.lives == 2, "从侧面撞上锤子兄弟是自己掉一条命")
    check(bro14.alive, "撞上去的时候锤子兄弟自己没事")

    # 无敌星硬撞：倒的是锤子兄弟；滑行龟壳也能撞
    g15 = Game(load_level("2-7"))
    bro15 = [e for e in g15.entities if e.kind == "hammer"][0]
    g15.entities = [bro15]
    p15 = g15.player
    p15.star_t = STAR_TIME
    p15.x, p15.y = bro15.x - 0.6, 12.05
    sc15 = g15.score
    for _ in range(10):
        g15.step({"d"})
        if not bro15.alive:
            break
    check(not bro15.alive and g15.lives == 3, "无敌星状态下撞锤子兄弟，倒的是它")

    g16 = Game(load_level("2-7"))
    bro16 = [e for e in g16.entities if e.kind == "hammer"][0]
    g16.entities = [bro16]
    p16 = g16.player
    p16.x, p16.y = 4.0, 12.05
    shell = Entity("koopa", bro16.x - 3.0, 12.0)
    shell.to_shell()
    shell.kick(bro16.x - 5.0)
    g16.entities.append(shell)
    for _ in range(60):
        g16.step(set())
        if not bro16.alive:
            break
    check(not bro16.alive, "滑行龟壳撞上锤子兄弟也能把它撞倒")

    # 火球：能端掉锤子兄弟，也能打掉飞锤
    g17 = Game(load_level("2-7"))
    bro17 = [e for e in g17.entities if e.kind == "hammer"][0]
    g17.entities = [bro17, Fireball(bro17.x - 0.4, bro17.y + 0.1, 1)]
    p17 = g17.player
    p17.x, p17.y = 4.0, 12.05
    sc17 = g17.score
    for _ in range(3):
        g17.step(set())
    check(not bro17.alive, "火球打中锤子兄弟，整只端掉")
    check(g17.score >= sc17 + HAMMER_SCORE, "火球端掉锤子兄弟给 {} 分".format(HAMMER_SCORE))

    g18 = Game(load_level("1-1"))
    g18.entities = []
    p18 = g18.player
    p18.become_fire()
    p18.x, p18.y = 5.0, 11.35
    p18.facing = 1
    g18.entities.append(Hammer(7.0, 11.95, -1))
    sc18 = g18.score
    g18.throw_fireball()
    for _ in range(40):
        g18.step({"f"})
    check(not any(e.kind == "hammerproj" and e.alive for e in g18.entities), "玩家的火球能打掉飞锤")
    check(g18.score >= sc18 + HAMMER_HIT_SCORE, "打掉飞锤给 {} 分".format(HAMMER_HIT_SCORE))

    # ---- v0.16.0：2-7 锁厅回廊 ----
    lv = load_level("2-7")
    check(lv.width == 160, "2-7 宽度 160")
    check(lv.flag is not None and lv.flag[0] == 152, "2-7 第 152 列有旗杆")
    check(abs(lv.spawn[0] - 4.0) < 1e-9, "出生点在 4 列")
    check(lv.key_total == 3, "2-7 一共摆了三把钥匙")
    keys_cells = _cells(lv, KEY)
    check(sorted(c for (c, r) in keys_cells) == [12, 62, 110],
          "三把钥匙分别在第 12 / 62 / 110 列")
    check(all(lv.at(c, r) == KEY for (c, r) in [(12, 12), (62, 10), (110, 12)]),
          "12 列在地上、62 列在砖台上、110 列在第二道坑之后")
    door_cols = sorted(set(c for (c, r) in _cells(lv, LOCK)))
    check(door_cols == [32, 80, 126], "三道锁门分别在第 32 / 80 / 126 列")
    check(all(lv.solid(col, r) for col in door_cols for r in range(5, 13)),
          "每道门都是第 5-12 行封死的竖门，跳不过去")
    check(lv.at(32, 13) == GROUND, "门底下还是地面，进门走的是同一层")
    check(not lv.solid(46, 13) and lv.at(50, 13) == GROUND, "第一道坑 44-49 列，50 列接回实地")
    check(not lv.solid(102, 13) and lv.at(106, 13) == GROUND, "第二道坑 100-105 列，106 列接回实地")
    check(lv.at(60, 11) == BRICK and lv.at(70, 11) != BRICK, "58-65 列第 11 行是那截高处砖台")
    check(lv.at(56, 12) == GROUND and lv.at(58, 11) == BRICK, "56-58 列的两级台阶接上了砖台")
    check(any(s[0] == "goomba" for s in lv.ent_specs), "2-7 有板栗仔")
    check(any(s[0] == "hopper" for s in lv.ent_specs), "2-7 有跳跳板栗仔")
    check(any(s[0] == "spiky" for s in lv.ent_specs), "2-7 有刺壳龟")
    check(any(s[0] == "koopa" for s in lv.ent_specs), "2-7 有乌龟")
    check(any(ch == "V" for row in lv.rows for ch in row), "2-7 有星星块")
    check(any(ch == "h" for row in lv.rows for ch in row), "2-7 有隐藏砖")
    check(any(ch == "*" for row in lv.rows for ch in row), "2-7 有火焰花块")
    check(any(ch == "T" for row in lv.rows for ch in row), "2-7 有时钟块")

    # 站在砖台下的地上够不着 62 列那把钥匙（它就在第 10 行）
    g19, p19 = _bare("2-7", 62.0, 12.05)
    for _ in range(12):
        g19.step(set())
    check(g19.keys == 0 and g19.level.at(62, 10) == KEY,
          "站在砖台底下捡不到钥匙，得先爬上台阶")

    # 三道门分别要钥匙：没钥匙跑满 200 帧也过不去第一道
    g20, p20 = _bare("2-7", 24.0, 12.05)
    for _ in range(200):
        g20.step({"d"})
    check(p20.x + p20.w < 32.1 and g20.lives == 3, "没捡到钥匙，跑到 32 列第一道门前就停住")

    # 整关：只认地形的机器人自己捡齐三把钥匙、开三道门、跑到 152 列旗杆
    g21, last21 = _bot27()
    check(g21.cleared and g21.lives == 3,
          "只认地形的机器人从 4 列一路捡钥匙开门、跑到 152 列旗杆，一条命没掉")
    check(g21.level.key_total == 3 and g21.keys == 0, "跑到旗杆时三把钥匙都用掉了")
    check(all(g21.level.at(c, r) == LOCK_OPEN for c in (32, 80, 126) for r in range(5, 13)),
          "三道门最后全是开着的")

    g22 = Game(load_level("2-7"))
    for i in range(200):
        keys = set("D")
        if i % 40 < 6:
            keys.add(" ")
        g22.step(keys)
    check(g22.frame >= 150 and len(g22.plain_lines()) == H and "2-7" in g22.hud(),
          "2-7 脚本跑了两百帧不崩，画面 15 行与 HUD 都在")

    # ---- v0.16.0：进度链接到 2-7（v0.17.0 起已接上 2-8）----
    data = default_save()
    data, nxt = record_clear(data, "2-6", 7000)
    check(nxt == "2-7", "打完 2-6 解锁 2-7 锁厅回廊")
    data, nxt = record_clear(data, "2-7", 8000)
    check(nxt == "2-8", "打完 2-7 解锁 2-8 推石火廊")

    g23 = Game(load_level("2-7"))
    g23.player.x = float(g23.level.flag[0]) + 2.0
    g23.step(set())
    check(g23.cleared and "已解锁 2-8" in g23.message, "打完 2-7 提示里出现 2-8")

    g24 = Game(load_level("1-1"))
    g24.save = {"version": 1, "best": 0, "unlocked": "2-7", "clears": 16, "coins": 0}
    g24.start_level()
    check(g24.level.name == "2-7", "--continue 能直接接着从 2-7 开始")

    g25 = Game(load_level("1-1"))
    g25.save = {"version": 1, "best": 0, "unlocked": "2-6", "clears": 15, "coins": 0}
    g25.start_level()
    check(g25.level.name == "2-6" and g25.keys == 0 and g25.level.key_total == 0,
          "老存档里 unlocked=2-6 照旧认得，2-6 也没有钥匙这套")
