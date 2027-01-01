# -*- coding: utf-8 -*-
"""自检用例组：v0.18：传送带（[ 向左 / ] 向右）、库巴第二形态（狂暴）与 2-9 熔炉终端

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def _bare(lv_name, x, y, vx=0.0):
    """建一局，清掉所有敌人，把玩家摆到指定位置。"""
    g = Game(load_level(lv_name))
    g.entities = []
    p = g.player
    p.x, p.y, p.vx, p.vy = float(x), float(y), vx, 0.0
    return g, p


def _mk(rows, w=44):
    """按「一行一串字符」搓一关：第 13、14 行默认是地面。"""
    out = []
    for i in range(H):
        text = rows[i] if i < len(rows) else " "
        out.append(text + " " * (w - len(text)))
    return Level("测试", "\n".join(out))


def _flat(w=44):
    rows = [" " * w for _ in range(H)]
    rows[13] = "#" * w
    rows[14] = "#" * w
    return rows


def _belt_level(ch, w=44):
    """一条整行铺满 ch 的传送带，底下仍是普通地面。"""
    rows = _flat(w)
    rows[13] = ch * w
    return _mk(rows)


def _boss_game():
    """搓一关平地放一只库巴，其余敌人清空，专门测血量与形态。"""
    lv = _mk(_flat())
    g = Game(lv)
    g.entities = []
    b = Entity("boss", 20.0, 12.0 + 1 - BOSS_H)
    g.entities.append(b)
    p = g.player
    p.x, p.y = 10.0, 12.05
    return g, b, p


def run(check):
    # ---- v0.18.0：传送带（[ / ]）----
    check(BELT_L in SOLID and BELT_R in SOLID, "两种传送带都是实心地面：站得住")
    check(LAVA not in SOLID and BELT_L != LAVA, "传送带跟岩浆不是一回事，踩上去不会掉命")
    check(len({BELT_L, BELT_R, ICE, PUSH, GATE}) == 5, "传送带与冰面 / 石柱 / 虚线砖互不重复")
    check("[" in COLORS and "]" in COLORS, "左右两种传送带都有自己的颜色")
    check(not Level("测试", "  \n  ").has_belt, "普通 Level 默认没有传送带")
    check(not load_level("1-1").has_belt, "旧关卡 1-1 里一格传送带都没有")
    check(not load_level("2-8").has_belt, "上一关 2-8 也没有传送带（不回头改旧关）")

    # 站着不动也会被皮带拖着走：顺流往右、逆流往左
    g1, p1 = _bare("1-1", 0.0, 0.0)
    g1.level = _belt_level(BELT_R)
    p1.x, p1.y, p1.vx = 10.0, 12.05, 0.0
    for _ in range(30):
        g1.step(set())
    check(p1.on_ground and BELT_R in SOLID, "人稳稳站在传送带上（皮带算地面）")
    check(11.9 < p1.x < 12.6, "顺流传送带把人往右送（1 秒约 2.2 格，实为 {:.2f} 格）".format(p1.x - 10.0))

    g2, p2 = _bare("1-1", 0.0, 0.0)
    g2.level = _belt_level(BELT_L)
    p2.x, p2.y, p2.vx = 20.0, 12.05, 0.0
    for _ in range(30):
        g2.step(set())
    check(17.3 < p2.x < 18.1, "逆流传送带把人往左拖（1 秒约 2.2 格，实为 {:.2f} 格）".format(p2.x - 20.0))

    # 顺着跑更快、逆着跑更慢
    g3, p3 = _bare("1-1", 0.0, 0.0)
    p3.x, p3.y = 5.0, 12.05
    for _ in range(30):
        g3.step({"d", "D"})
    plain = p3.x - 5.0

    g4, p4 = _bare("1-1", 0.0, 0.0)
    g4.level = _belt_level(BELT_R)
    p4.x, p4.y = 5.0, 12.05
    for _ in range(30):
        g4.step({"d", "D"})
    with_belt = p4.x - 5.0

    g5, p5 = _bare("1-1", 0.0, 0.0)
    g5.level = _belt_level(BELT_L)
    p5.x, p5.y = 5.0, 12.05
    for _ in range(30):
        g5.step({"d", "D"})
    against = p5.x - 5.0
    check(with_belt > plain + 1.5, "顺着皮带跑比平地快一截（{:.2f} vs {:.2f} 格）".format(with_belt, plain))
    check(against < plain - 1.5, "逆着皮带跑明显被拖慢（{:.2f} vs {:.2f} 格）".format(against, plain))

    # 人在空中时皮带不算数
    g6, p6 = _bare("1-1", 0.0, 0.0)
    g6.level = _belt_level(BELT_R)
    p6.x, p6.y, p6.vy = 10.0, 6.0, 0.0
    check(p6.belt_speed(g6.level) == 0.0, "人悬在半空时不查脚下皮带（air 里没有拖力）")

    # 皮带把人顶到墙前就停住，不会把人挤进方块
    rows = _flat()
    rows[13] = "]" * 10 + "#" * 4
    rows[12] = " " * 14
    rows[12] = rows[12][:10] + "B" * 4 + rows[12][12:]
    g7, p7 = _bare("1-1", 0.0, 0.0)
    g7.level = _mk(rows)
    p7.x, p7.y = 8.0, 12.05
    for _ in range(60):
        g7.step(set())
    check(p7.x + p7.w <= 10.05 and p7.y + p7.h <= 13.0,
          "顺着皮带撞上墙就停在墙前，不会穿进方块里")

    # ---- v0.18.0：库巴第二形态（狂暴）----
    g8, b8, _p8 = _boss_game()
    check(getattr(b8, "phase", 1) == 1 and b8.hp == BOSS_HP,
          "库巴开局是第一形态，{} 点血".format(BOSS_HP))
    for _ in range(BOSS_HP):
        b8.hit_cd = 0.0
        kill = b8.hit()
    check(not kill and b8.alive, "第一形态血打空不倒下，人还活着")
    check(b8.phase == 2, "第一形态血打空之后变身成第二形态")
    check(b8.hp == BOSS2_HP and b8.h == BOSS2_H, "第二形态血条重来 ({}) 点、个头长到 {:.1f} 格".format(
        BOSS2_HP, BOSS2_H))
    check(abs(b8.vx) == BOSS2_SPEED and BOSS2_SPEED > BOSS_SPEED,
          "第二形态走得比第一形态快（{:.1f} vs {:.1f} 格/秒）".format(BOSS2_SPEED, BOSS_SPEED))
    check(b8.hit_cd > 1.0, "变身那一下给玩家一点喘息（短暂无敌），不会立刻连扣")

    kills = []
    for _ in range(BOSS2_HP):
        b8.hit_cd = 0.0
        kills.append(b8.hit())
    check(kills[-1] and not b8.alive, "第二形态 {} 点血打空才真的倒下".format(BOSS2_HP))

    # 会蹦：计时一到就原地起跳
    g9, b9, _p9 = _boss_game()
    b9.phase = 2
    b9.jump_t = 0.0
    b9.on_ground = True
    b9.vy = 0.0
    b9.update_boss(g9.level, DT)
    check(b9.vy < -BOSS2_JUMP * 0.9, "第二形态计时一到就原地蹦起来（vy={:.1f}）".format(b9.vy))

    # 一次吐三颗火球
    g10, b10, p10 = _boss_game()
    b10.phase = 2
    p10.x, p10.y = 14.0, 12.05
    b10.fire_t = 0.0
    g10.entities = [b10]
    g10.step(set())
    fires = [e for e in g10.entities if e.kind == "bossfire"]
    check(len(fires) == 3, "第二形态一次朝玩家吐三颗火球（实为 {} 颗）".format(len(fires)))
    check(len({round(f.vy, 1) for f in fires}) >= 2, "三颗火球的初速不一样，走成一条扇形")

    g11, b11, p11 = _boss_game()
    p11.x, p11.y = 14.0, 12.05
    b11.fire_t = 0.0
    g11.entities = [b11]
    g11.step(set())
    check(len([e for e in g11.entities if e.kind == "bossfire"]) == 1, "第一形态还是一次只吐一颗")

    # 分数与提示按形态结算
    g12, b12, _p12 = _boss_game()
    g12.score = 0
    g12.boss_hit(b12)
    check(g12.score == BOSS_HIT_SCORE, "打中第一形态一下 +{} 分".format(BOSS_HIT_SCORE))
    for _ in range(BOSS_HP - 1):
        b12.hit_cd = 0.0
        g12.boss_hit(b12)
    check("狂暴" in g12.message, "第一形态打空时提示「变身狂暴形态」")
    g12.score = 0
    b12.hit_cd = 0.0
    g12.boss_hit(b12)
    check(g12.score == BOSS2_HIT_SCORE and BOSS2_HIT_SCORE > BOSS_HIT_SCORE,
          "打中第二形态一下 +{} 分，比第一形态更值钱".format(BOSS2_HIT_SCORE))
    g12.score = 0
    for _ in range(BOSS2_HP):
        b12.hit_cd = 0.0
        g12.boss_hit(b12)
    check(g12.score >= BOSS2_SCORE and "打倒了" in g12.message,
          "整场 Boss 战打完 +{} 分并提示打倒".format(BOSS2_SCORE))

    # HUD 与画面按形态区分
    g13, b13, _p13 = _boss_game()
    check("库巴 {}/{}".format(BOSS_HP, BOSS_HP) in g13.hud(), "第一形态的 HUD 写「库巴 5/5」")
    b13.become_rage()
    check("库巴·狂暴 {}/{}".format(BOSS2_HP, BOSS2_HP) in g13.hud(), "第二形态的 HUD 写「库巴·狂暴 3/3」")
    rows_z = sum(line.count(BOSS) for line in g13.plain_lines())
    check(rows_z >= 6, "第二形态画成两列三行（画面里至少有 6 个 Z）")
    check(len(g13.plain_lines()) == H, "库巴变身之后画面还是 15 行")

    # ---- v0.18.0：新关卡 2-9 熔炉终端 ----
    lv9 = load_level("2-9")
    check(lv9.width == 176, "2-9 宽 176 格")
    check(lv9.flag and lv9.flag[0] == 166, "2-9 的旗杆在 166 列")
    check(lv9.spawn[0] == 4.0, "2-9 的出生点在 4 列")
    check(lv9.has_belt and not lv9.has_push, "2-9 有传送带、没有石柱")
    check(all(lv9.at(c, 13) == BELT_R for c in range(15, 28)), "15-27 列第 13 行是顺流传送带")
    check(all(lv9.at(c, 13) == BELT_L for c in range(31, 40)), "31-39 列第 13 行是逆流传送带")
    check(all(lv9.at(c, 13) == BELT_R for c in (42, 43)), "42-43 列沟前还有一小段顺流带")
    check(all(lv9.at(c, 11) == BELT_R for c in range(68, 77)), "68-76 列第 11 行是那条传送带桥")
    check(all(lv9.at(c, 13) == LAVA for c in range(66, 79)), "传送带桥底下 66-78 列全是岩浆")
    check(all(lv9.at(c, 13) == LAVA for c in range(45, 51)), "45-50 列是一道岩浆沟")
    jets9 = [c for (k, c, r) in lv9.ent_specs if k == "jet"]
    check(jets9 == [55, 60], "2-9 两口岩浆喷口在 55 / 60 列")
    kinds9 = [k for (k, c, r) in lv9.ent_specs]
    check(kinds9.count("goomba") == 5, "2-9 有五只板栗仔（传送带上两只、喷口前后各一只）")
    check("spiky" in kinds9 and "hammer" in kinds9 and kinds9.count("boss") == 1,
          "2-9 还有刺壳龟、锤子兄弟与一只库巴")
    boss9 = [s for s in lv9.ent_specs if s[0] == "boss"][0]
    check(boss9[1] == 140.0, "库巴站在 140 列的决斗场上")
    check(lv9.at(92, 9) == CLOCK_BLOCK and lv9.at(112, 9) == FIRE_BLOCK and lv9.at(115, 9) == STAR_BLOCK,
          "92 列时钟块、112 列火焰花块、115 列星星块都在")
    check(lv9.at(26, 9) == QBLOCK and lv9.at(95, 10) == "h", "问号块与隐藏砖也在")
    check(lv9.at(120, 12) == GROUND and lv9.at(122, 10) == GROUND, "120-122 列三级台阶接上决斗场")

    # 逆流带实测：按住奔跑也照样被拖慢，跑到 40 列才是实地
    g14, p14 = _bare("2-9", 30.0, 12.05)
    for _ in range(45):
        g14.step({"d", "D"})
    check(p14.x < 30.0 + RUN_MAX * 1.5, "在逆流带上按住奔跑，1.5 秒也走不出 {}".format(RUN_MAX * 1.5))

    # 传送带桥：从 65 列起跳落到皮带上，站着不动被送到对岸
    g15, p15 = _bare("2-9", 64.0, 12.05)
    g15.step({"d", "D", " "})
    landed = False
    for _ in range(120):
        g15.step(set() if landed else {"d", "D"})
        if p15.on_ground and 67.0 <= p15.x <= 77.0:
            landed = True
            break
    check(landed, "跳上传送带桥之后能稳稳站住（脚下是皮带不是岩浆）")
    x_land = p15.x
    for _ in range(45):
        g15.step(set())
    check(p15.x > x_land + 2.5 and g15.lives == 3,
          "站在桥上什么都不按，皮带自己把人往前送 {:.1f} 格".format(p15.x - x_land))

    # 旗杆被库巴压着：它没倒下就不算通关
    g16 = Game(load_level("2-9"))
    g16.player.x = float(g16.level.flag[0]) + 2.0
    g16.step(set())
    check(not g16.cleared and "先打倒库巴" in g16.message, "2-9 库巴还活着时摸旗杆只提示先打倒它")
    for e in g16.entities:
        if e.kind == "boss":
            e.alive = False
    g16.step(set())
    check(g16.cleared, "库巴倒下之后旗杆才升得起来")
    check("已解锁 3-1" in g16.message, "打完 2-9 解锁世界 3 第一关 3-1（v0.19.0 起 2-9 不再是最后一关）")

    # 脚本跑两百帧不崩
    g17 = Game(load_level("2-9"))
    for i in range(200):
        keys = set("D")
        if i % 40 < 6:
            keys.add(" ")
        g17.step(keys)
    check(g17.frame >= 150 and len(g17.plain_lines()) == H and "2-9" in g17.hud(),
          "2-9 脚本跑了两百帧不崩，画面 15 行与 HUD 都在")

    # ---- v0.18.0：进度链接到 2-9 ----
    data = default_save()
    data, nxt = record_clear(data, "2-8", 9000)
    check(nxt == "2-9", "打完 2-8 解锁 2-9 熔炉终端")
    data, nxt = record_clear(data, "2-9", 12000)
    check(nxt == "3-1", "打完 2-9 解锁 3-1 藤蔓石窟")
    check(next_level("2-8") == "2-9" and next_level("2-9") == "3-1",
          "2-9 排在 2-8 后面，是第十八关（序号 17），后面还接 3-1")

    g18 = Game(load_level("1-1"))
    g18.save = {"version": 1, "best": 0, "unlocked": "2-9", "clears": 18, "coins": 0}
    g18.start_level()
    check(g18.level.name == "2-9", "--continue 能直接接着从 2-9 开始")

    g19 = Game(load_level("1-1"))
    g19.save = {"version": 1, "best": 0, "unlocked": "2-8", "clears": 17, "coins": 0}
    g19.start_level()
    check(g19.level.name == "2-8" and g19.level.at(18, 12) == PUSH,
          "老存档里 unlocked=2-8 照旧认得，2-8 的石柱也没变")
    check(SAVE_VERSION == 1, "存档格式还是 v1，不需要迁移")
