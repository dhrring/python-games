# -*- coding: utf-8 -*-
"""自检用例组：v0.17：可推石柱（&）、岩浆喷口（j / 火柱）与 2-8 推石火廊

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def _bare(lv_name, x, y, vx=0.0):
    """建一局，清掉所有敌人，把玩家摆到指定位置（测地形与推石柱用）。"""
    g = Game(load_level(lv_name))
    g.entities = []
    p = g.player
    p.x, p.y, p.vx, p.vy = float(x), float(y), vx, 0.0
    return g, p


def _mk(rows, w=44):
    """按「一行一串字符」搓一关：第 13、14 行默认是地面，方便反复造地形场景。"""
    out = []
    for i in range(H):
        text = rows[i] if i < len(rows) else " "
        out.append(text + " " * (w - len(text)))
    return Level("测试", "\n".join(out))


def _flat(w=44, ground="#"):
    rows = [" " * w for _ in range(H)]
    rows[13] = ground * w
    rows[14] = ground * w
    return rows


def _stones(lv):
    return sorted((c, r) for r in range(H) for c in range(lv.width) if lv.at(c, r) == PUSH)


def _bot28(frames=3000):
    """只认地形的机器人：一路往右跑，前面不是实地 / 有墙就跳。

    敌人清空，专门验证「两段 2 格高走廊 + 四根石柱 + 两道深坑 + 一道岩浆」跑得通；
    走廊里它走到石柱前面会被挡住，于是按住右键把整根推出去。
    """
    g = Game(load_level("2-8"))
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
    # ---- v0.17.0：可推石柱（&）----
    check(PUSH in SOLID, "石柱是实心地形：不推它就走不过去")
    check(LAVA not in SOLID and PUSH != LAVA, "岩浆还是不实心的死地，石柱跟它不是一回事")
    check(PUSH != JET and JET not in SOLID, "岩浆喷口不是地形，石柱与喷口也不是一个字符")
    check("&" in COLORS and "j" in COLORS, "石柱与喷口都有自己的颜色")
    check(not Level("测试", "  \n  ").has_push, "普通 Level 默认没有可推石柱")
    check(len(_stones(load_level("1-1"))) == 0, "旧关卡 1-1 里一根石柱都没有")
    check(len(_stones(load_level("2-7"))) == 0, "2-7 里也没有石柱（不回头改旧关）")
    check(not load_level("2-7").has_push, "2-7 的推石逻辑整段跳过")
    check(not any(s[0] == "jet" for s in load_level("2-7").ent_specs), "2-7 里没有岩浆喷口")

    # 推一格格：站在地上朝石柱走，整根往那个方向挪一格
    rows = _flat()
    rows[11] = " " * 10 + "&" + " " * 33
    rows[12] = " " * 10 + "&" + " " * 33
    lv = _mk(rows)
    check(lv.has_push and _stones(lv) == [(10, 11), (10, 12)], "搓出来的关认得这根两格高石柱")
    g1 = Game(lv)
    g1.entities = []
    p1 = g1.player
    p1.x, p1.y = 8.6, 12.05
    for _ in range(60):
        g1.step({"d"})
    st1 = _stones(g1.level)
    cols1 = sorted(set(c for (c, r) in st1))
    check(cols1 and min(cols1) > 10, "朝石柱按右，整根石柱被推着往右走")
    check(len(cols1) == 1 and all((cols1[0], r) in st1 for r in (11, 12)),
          "推走的石柱还是整整齐齐两格高，不会只剩半根")
    check(p1.x > 11.0, "石柱让开之后玩家能跟着往前走")
    check("推" in g1.message, "推石柱时有一句提示")

    # 目标格是墙 / 岩浆 / 水：推不动，人就被挡住
    g2, p2 = _bare("1-1", 8.6, 12.05)
    rows2 = _flat()
    rows2[11] = " " * 10 + "&" + "#" + " " * 32
    rows2[12] = " " * 10 + "&" + "#" + " " * 32
    g2.level = _mk(rows2)
    g2.respawn()
    p2 = g2.player
    p2.x, p2.y = 8.6, 12.05
    for _ in range(40):
        g2.step({"d"})
    check(_stones(g2.level) == [(10, 11), (10, 12)], "石柱顶到墙上就推不动了")
    check(p2.x + p2.w < 10.1, "推不动的石柱照样挡着人，不会把人塞进石块里")

    g3, p3 = _bare("1-1", 8.6, 12.05)
    rows3 = _flat()
    rows3[12] = " " * 10 + "&L" + " " * 32
    rows3[13] = "#" * 11 + "L" + "#" * 32
    rows3[14] = rows3[13]
    g3.level = _mk(rows3)
    g3.respawn()
    p3 = g3.player
    p3.x, p3.y = 8.6, 12.05
    for _ in range(30):
        g3.step({"d"})
    check(g3.level.at(10, 12) == PUSH and g3.level.at(11, 12) == LAVA,
          "石柱不会被推进岩浆里（推之前就拦住）")
    check(g3.lives == 3, "推不动的时候不掉命也不扣分")

    # 空中推不动（推石柱要求脚踩在地上）
    rows4 = _flat()
    rows4[11] = " " * 10 + "&" + " " * 33
    rows4[12] = " " * 10 + "&" + " " * 33
    g4 = Game(_mk(rows4))
    g4.entities = []
    p4 = g4.player
    p4.x, p4.y = 9.5, 12.05
    p4.on_ground = True
    check(g4.push_stones({"d"}) is True and _stones(g4.level) == [(11, 11), (11, 12)],
          "脚沾地的时候一推就动（用来对照下面那条）")
    g4.respawn()
    p4 = g4.player
    p4.x, p4.y = 9.5, 12.05
    p4.on_ground = False
    check(g4.push_stones({"d"}) is False and _stones(g4.level) == [(10, 11), (10, 12)],
          "脚没沾地的时候推不动石柱")

    # 悬空石柱整根往下掉；砸到小怪就碾倒它
    rows5 = _flat()
    rows5[11] = " " * 10 + "&" + " " * 33
    lv5 = _mk(rows5)
    g5 = Game(lv5)
    g5.entities = [Entity("goomba", 10.0, 12.0)]
    sc5 = g5.score
    for _ in range(30):
        g5.step(set())
    check(_stones(g5.level) == [(10, 12)], "脚下悬空的石柱会整根落下来")
    check(not g5.entities[0].alive, "落下来的石柱把底下的板栗仔碾倒了")
    check(g5.score >= sc5 + PUSH_SCORE, "石柱碾倒一只小怪给 {} 分".format(PUSH_SCORE))
    check("石柱" in g5.message, "碾倒小怪时提示里写着石柱")

    # 掉进岩浆就熔掉
    rows6 = _flat()
    rows6[13] = "#" * 10 + "L" + "#" * 33
    rows6[14] = rows6[13]
    rows6[12] = " " * 10 + "&" + " " * 33
    lv6 = _mk(rows6)
    g6 = Game(lv6)
    g6.entities = []
    for _ in range(20):
        g6.step(set())
    check(_stones(g6.level) == [], "石柱掉进岩浆里就熔掉了")
    check("岩浆" in g6.message, "熔掉的那一下提示里写着岩浆")

    # 人正好在下面：石柱压住不动，不砸人
    rows7 = _flat()
    rows7[11] = " " * 10 + "&" + " " * 33
    lv7 = _mk(rows7)
    g7 = Game(lv7)
    g7.entities = []
    p7 = g7.player
    p7.x, p7.y = 10.0, 12.05
    for _ in range(30):
        g7.step(set())
    check(_stones(g7.level) == [(10, 11)], "人站在下面时，石柱压在他头顶停住")
    check(g7.lives == 3, "石柱不会把人砸掉一条命")

    # 掉命重开：推走的石柱整根摆回原位
    g8 = Game(load_level("2-8"))
    g8.entities = []
    p8 = g8.player
    p8.x, p8.y = 16.5, 12.05
    for _ in range(90):
        g8.step({"d"})
    moved = _stones(g8.level)
    check(moved != g8.level.push_specs and g8.level.at(18, 12) != PUSH,
          "推过之后 18 列那根石柱已经不在原地了")
    g8.lose_life("测试掉命")
    check(_stones(g8.level) == sorted(g8.level.push_specs), "掉命重开时所有石柱回到原始位置")
    check(g8.lives == 2, "掉命之后命数照常减一")

    # 炮弹被石柱挡下来：石柱挡在人和炮台之间，人一根头发都不掉
    rows9 = _flat(58)
    rows9[11] = " " * 10 + "&" + " " * 47
    rows9[12] = " " * 10 + "&" + " " * 47
    g9 = Game(_mk(rows9, 58))
    g9.entities = [Entity("cannon", 16.0, 12.0)]
    p9 = g9.player
    p9.x, p9.y = 5.0, 12.05
    balls9 = 0
    for _ in range(240):
        g9.step(set())
        balls9 = max(balls9, len([e for e in g9.entities if e.kind == "ball"]))
    check(balls9 >= 1, "炮台照样开火（炮弹打出来了）")
    check(g9.lives == 3, "炮弹撞在石柱上炸掉，站在石柱后面的人是安全的")
    check(_stones(g9.level) == [(10, 11), (10, 12)], "挡炮弹的时候石柱自己一动不动")

    # 推着石柱把炮台顶掉
    rows10 = _flat(58)
    rows10[11] = " " * 10 + "&" + " " * 47
    rows10[12] = " " * 10 + "&" + " " * 47
    g10 = Game(_mk(rows10, 58))
    cannon10 = Entity("cannon", 13.0, 12.0)
    g10.entities = [cannon10]
    p10 = g10.player
    p10.x, p10.y = 6.0, 12.05
    sc10 = g10.score
    for _ in range(120):
        g10.step({"d"})
        if not cannon10.alive:
            break
    check(not cannon10.alive, "石柱一路推过去，把炮台顶倒了")
    check(g10.score >= sc10 + CANNON_SCORE, "石柱碾倒炮台给 {} 分".format(CANNON_SCORE))

    # ---- v0.17.0：岩浆喷口（j）与火柱 ----
    jet = Entity("jet", 20.0, 12.0)
    check(JET not in SOLID, "喷口本身不是地形，缩回去的时候那一格照样能走")
    hs = []
    jet.t = 0.0
    for _ in range(int(JET_CYCLE * FPS) + 6):
        hs.append(jet.jet_height())
        jet.update_jet(None, DT)
    check(max(hs) <= JET_H + 1e-9 and min(hs) >= 0.0, "火柱高度只在 0 到 {} 格之间".format(JET_H))
    check(max(hs) >= JET_H - 1e-6, "火柱能冲到顶（{} 格高）".format(JET_H))
    check(min(hs) <= 0.05, "火柱会完全缩回喷口里（这一列重新变成空气）")
    check(abs(max(hs) - JET_H) < 1e-6 and abs(JET_CYCLE - (JET_IDLE + JET_RISE + JET_HOLD + JET_FALL)) < 1e-9,
          "火柱周期由「歇 / 升 / 停 / 缩」四段拼成")
    jet2 = Entity("jet", 20.0, 12.0)
    jet2.t = JET_IDLE + JET_RISE + JET_HOLD * 0.5
    check(abs(jet2.jet_height() - JET_H) < 1e-9, "升到顶之后竖直停在半空，不是一冲就没")
    check(abs(jet2.jet_top() - (12.0 + 1.0 - JET_H)) < 1e-9, "火柱顶端从喷口往上量当前高度")
    jet3 = Entity("jet", 21.0, 12.0)
    jet4 = Entity("jet", 20.0, 12.0)
    check(abs(jet3.t - jet4.t) > 1e-6, "两口喷口的相位按列号错开，不会一齐喷")

    # 火柱碰到人就是一次受伤；无敌星状态下不算数
    lv11 = load_level("2-8")
    g11 = Game(lv11)
    g11.entities = [e for e in g11.entities if e.kind == "jet"][:1]
    jet11 = g11.entities[0]
    jet11.t = 0.0
    p11 = g11.player
    p11.x, p11.y = jet11.x + 0.1, 12.05
    life11 = g11.lives
    for _ in range(200):
        g11.step(set())
        if g11.lives != life11:
            break
    check(g11.lives == life11 - 1, "火柱喷到站在喷口上的小号玩家，直接掉一条命")

    g12 = Game(load_level("2-8"))
    g12.entities = [e for e in g12.entities if e.kind == "jet"][:1]
    jet12 = g12.entities[0]
    jet12.t = 0.0
    p12 = g12.player
    p12.star_t = 30.0
    p12.x, p12.y = jet12.x + 0.1, 12.05
    for _ in range(200):
        g12.step(set())
    check(g12.lives == 3, "无敌星状态下火柱烧不动人")

    # 火柱打不掉：火球、龟壳、无敌星都不影响它
    g13 = Game(load_level("2-8"))
    g13.entities = [e for e in g13.entities if e.kind == "jet"][:1]
    jet13 = g13.entities[0]
    jet13.t = JET_IDLE + JET_RISE + JET_HOLD * 0.5
    p13 = g13.player
    p13.x, p13.y = 4.0, 12.05
    fb13 = Fireball(jet13.x - 1.0, 11.4, 1)
    g13.entities.append(fb13)
    for _ in range(20):
        g13.step(set())
    check(jet13.alive, "火球穿过去也打不掉喷口 / 火柱")
    check(fb13.alive or fb13.x > jet13.x, "火球不会被火柱挡住，照常往前飞")

    # 画面：火柱在的时候喷口上方是一柱岩浆
    g14 = Game(load_level("2-8"))
    j14 = [e for e in g14.entities if e.kind == "jet"][0]
    j14.t = JET_IDLE + JET_RISE + 0.1
    p14 = g14.player
    p14.x, p14.y = 50.0, 12.05
    g14.cam = 46.0
    lines14 = g14.plain_lines()
    col14 = int(j14.x) - 46
    check(lines14[int(math.floor(j14.jet_top()))][col14] == LAVA,
          "火柱顶到哪儿，画面上那一格就是岩浆")
    check(lines14[12][col14] == LAVA, "喷口那一格也被火柱占着")
    check(len(lines14) == H, "有火柱的画面照样是 15 行")

    # ---- v0.17.0：2-8 推石火廊 ----
    lv17 = load_level("2-8")
    check(lv17.width == 168, "2-8 宽度 168")
    check(lv17.flag is not None and lv17.flag[0] == 160, "2-8 第 160 列有旗杆")
    check(abs(lv17.spawn[0] - 4.0) < 1e-9, "出生点在 4 列")
    check(_stones(lv17) == [(18, 11), (18, 12), (37, 11), (37, 12), (75, 11), (75, 12),
                            (104, 11), (104, 12)], "2-8 四根两格高石柱分别在 18 / 37 / 75 / 104 列")
    check(all(lv17.at(c, 10) == BRICK for c in range(16, 27)), "第一段走廊 16-26 列第 10 行是天花板")
    check(all(lv17.at(c, 10) == BRICK for c in range(68, 83)), "第三段走廊 68-82 列第 10 行也是天花板")
    check(all(not lv17.solid(c, 12) for c in (20, 24)) and lv17.at(20, 10) == BRICK,
          "走廊里只有 11-12 两格高，跳不过那根两格高的石柱")
    check(all(not lv17.solid(c, 13) for c in range(28, 34)) and lv17.at(34, 13) == GROUND,
          "28-33 列是 6 格宽深坑，34 列接回实地")
    check(all(lv17.at(c, 13) == LAVA for c in range(46, 52)) and lv17.at(52, 13) == GROUND,
          "46-51 列是 6 格宽岩浆沟")
    check(all(not lv17.solid(c, 13) for c in range(114, 117)) and lv17.at(117, 13) == GROUND,
          "114-116 列是 3 格宽小坑，直接跳")
    check(all(lv17.at(c, 9) == BRICK for c in range(123, 130)), "123-129 列第 9 行是那截高台")
    check(lv17.at(120, 12) == GROUND and lv17.at(122, 10) == GROUND, "120-122 列三级台阶接上高台")
    check(lv17.at(152, 12) == GROUND and lv17.at(155, 9) == GROUND, "152 列起四级台阶，最高一级在第 9 行")
    cannons = [s for s in lv17.ent_specs if s[0] == "cannon"]
    check([c for (k, c, r) in cannons] == [42, 109], "2-8 两座炮台在 42 / 109 列")
    jets = [s for s in lv17.ent_specs if s[0] == "jet"]
    check([c for (k, c, r) in jets] == [56, 61, 94, 99], "2-8 四口岩浆喷口在 56 / 61 / 94 / 99 列")
    check(all(r == 12 for (k, c, r) in jets), "四口喷口都摆在第 12 行，正对着走道")
    kinds = [s[0] for s in lv17.ent_specs]
    check(kinds.count("goomba") == 4, "2-8 有四只板栗仔")
    check("spiky" in kinds and "hopper" in kinds, "2-8 还有刺壳龟与跳跳板栗仔")
    check(any(ch == "V" for row in lv17.rows for ch in row), "2-8 有星星块")
    check(any(ch == "T" for row in lv17.rows for ch in row), "2-8 有时钟块")
    check(any(ch == "h" for row in lv17.rows for ch in row), "2-8 有隐藏砖")

    # 走廊里没推石柱：跑满 300 帧也过不去第一段
    g15, p15 = _bare("2-8", 14.0, 12.05)
    for _ in range(300):
        g15.step(set())
    check(p15.x + p15.w < 18.1, "站在走廊里不朝石柱走，就过不去那根石柱")

    # 整关：只认地形的机器人推石柱、跳坑、跨岩浆，一路跑到 160 列旗杆
    g16, last16 = _bot28()
    check(g16.cleared and g16.lives == 3,
          "只认地形的机器人推着石柱跑完 2-8，一条命没掉")
    check(last16 < 1200, "整关跑完用的帧数在合理范围内（实为第 {} 帧）".format(last16 + 1))
    check(g16.level.at(18, 12) != PUSH, "跑完之后 18 列那根石柱已经被推走")

    g17 = Game(load_level("2-8"))
    for i in range(200):
        keys = set("D")
        if i % 40 < 6:
            keys.add(" ")
        g17.step(keys)
    check(g17.frame >= 150 and len(g17.plain_lines()) == H and "2-8" in g17.hud(),
          "2-8 脚本跑了两百帧不崩，画面 15 行与 HUD 都在")

    # ---- v0.17.0：进度链接到 2-8 ----
    data = default_save()
    data, nxt = record_clear(data, "2-7", 8000)
    check(nxt == "2-8", "打完 2-7 解锁 2-8 推石火廊")
    data, nxt = record_clear(data, "2-8", 9000)
    check(nxt == "2-9", "打完 2-8 解锁 2-9 熔炉终端")
    check(next_level("2-7") == "2-8" and next_level("2-8") == "2-9",
          "2-8 排在 2-7 后面，是第十七关（序号 16），后面接 2-9")

    g18 = Game(load_level("2-8"))
    g18.player.x = float(g18.level.flag[0]) + 2.0
    g18.step(set())
    check(g18.cleared and "已解锁 2-9" in g18.message, "打完 2-8 提示已解锁 2-9")

    g19 = Game(load_level("1-1"))
    g19.save = {"version": 1, "best": 0, "unlocked": "2-8", "clears": 17, "coins": 0}
    g19.start_level()
    check(g19.level.name == "2-8", "--continue 能直接接着从 2-8 开始")

    g20 = Game(load_level("1-1"))
    g20.save = {"version": 1, "best": 0, "unlocked": "2-7", "clears": 16, "coins": 0}
    g20.start_level()
    check(g20.level.name == "2-7" and g20.keys == 0 and g20.level.key_total == 3,
          "老存档里 unlocked=2-7 照旧认得，2-7 的三把钥匙与三道门也没变")