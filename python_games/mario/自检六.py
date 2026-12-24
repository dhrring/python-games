# -*- coding: utf-8 -*-
"""自检用例组：v0.10：无敌星、2-1 星尘浮桥与世界 2 进度链

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math
import os
import tempfile


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def run(check):
    # ---- v0.10.0：无敌星（V 星星块 → * 无敌星） ----
    check(STAR_BLOCK in SOLID, "星星块是可以顶的实心方块")
    check("V" in COLORS, "星星块有自己的颜色")

    lv201 = load_level("1-1")
    check(not any(ch == "V" for row in lv201.rows for ch in row), "旧关卡 1-1 里没有星星块")

    # 顶星星块：块变成 X，弹出一颗星
    g202 = Game(load_level("1-1"))
    g202.level.put(8, 9, "V")
    g202.bump(9, 8)
    check(g202.level.at(8, 9) == USED, "顶过的星星块变成用过的 X")
    stars202 = [e for e in g202.entities if e.kind == "star"]
    check(len(stars202) == 1, "顶星星块弹出一颗无敌星")

    star203 = Star(12.0, 5.0)
    check(star203.kind == "star" and abs(star203.w - 0.8) < 1e-9, "无敌星有自己的尺寸")

    g204 = Game(load_level("1-1"))
    st204 = Star(5.0, 5.0)
    g204.entities = [st204]
    g204.player.x, g204.player.y = 0.0, 0.0
    for _ in range(60):
        st204.update(g204.level, DT)
        if st204.on_ground:
            break
    check(st204.on_ground and abs(st204.y + st204.h - 13.0) < 0.2, "无敌星自己落地、停在第 13 行")
    check(st204.vy < 0.0, "无敌星落地之后会往上弹")

    g205 = Game(load_level("1-1"))
    st205 = Star(8.0, 11.0)
    g205.entities = [st205]
    g205.player.x, g205.player.y = 0.0, 0.0
    for _ in range(80):
        st205.update(g205.level, DT)
    check(st205.x != 8.0 and st205.alive, "无敌星会自己横向弹跳")

    st206 = Star(8.0, 11.0)
    st206.life = 0.2
    g206 = Game(load_level("1-1"))
    for _ in range(20):
        st206.update(g206.level, DT)
    check(not st206.alive, "无敌星待满时间就自己消失")

    st207 = Star(24.0, 11.0)
    g207 = Game(load_level("2-1"))
    for _ in range(120):
        st207.update(g207.level, DT)
    check(not st207.alive, "无敌星掉进 2-1 的深渊就消失")

    # 吃星：进入无敌状态、加分、星消失
    g208 = Game(load_level("1-1"))
    st208 = Star(11.5, 11.5)
    g208.entities = [st208]
    g208.player.x, g208.player.y = 11.5, 11.5
    g208.player.vy = 0.0
    score208 = g208.score
    g208.handle_entities(0.0)
    check(not st208.alive, "吃到无敌星，星就不在场上")
    check(abs(g208.player.star_t - STAR_TIME) < 1e-9, "吃到无敌星后进入 4.5 秒无敌")
    check(g208.score == score208 + STAR_SCORE, "吃到无敌星加 1000 分")
    check("无敌" in g208.hud(), "HUD 显示无敌倒计时")

    # 无敌倒计时会往下走
    g209 = Game(load_level("1-1"))
    g209.player.star_t = STAR_TIME
    for _ in range(30):
        g209.step(set())
    check(g209.player.star_t < STAR_TIME, "无敌时间每帧往下减")

    # 无敌时撞板栗仔：板栗仔倒下，自己不掉命
    g210 = Game(load_level("1-1"))
    gm210 = Entity("goomba", 12.0, 11.5)
    g210.entities = [gm210]
    p210 = g210.player
    p210.x, p210.y, p210.vy = 12.0, 11.5, 0.0
    p210.star_t = STAR_TIME
    lives210 = g210.lives
    score210 = g210.score
    g210.handle_entities(0.0)
    check(not gm210.alive, "无敌状态下侧撞板栗仔，板栗仔倒下")
    check(g210.lives == lives210 and g210.score == score210 + STAR_KILL, "无敌撞倒敌人加分、自己不掉命")

    # 无敌时撞刺壳龟：刺壳龟也倒（平时踩不得）
    g211 = Game(load_level("1-1"))
    sp211 = Entity("spiky", 12.0, 11.5)
    g211.entities = [sp211]
    p211 = g211.player
    p211.x, p211.y = 12.0, 11.5
    p211.star_t = STAR_TIME
    lives211 = g211.lives
    g211.handle_entities(0.0)
    check(not sp211.alive, "无敌状态下能撞倒刺壳龟")
    check(g211.lives == lives211, "无敌撞刺壳龟不掉命")

    # 无敌时挨库巴的火球也不掉血
    g212 = Game(load_level("1-1"))
    g212.player.star_t = STAR_TIME
    g212.player.invuln = 0.0
    g212.hurt()
    check(g212.lives == 3 and not g212.player.big, "无敌状态下 hurt() 完全不起作用")

    # 无敌过期后照常受伤
    g213 = Game(load_level("1-1"))
    gm213 = Entity("goomba", 12.0, 11.5)
    g213.entities = [gm213]
    p213 = g213.player
    p213.x, p213.y, p213.vy = 12.0, 11.5, 0.0
    p213.star_t = 0.0
    lives213 = g213.lives
    g213.handle_entities(0.0)
    check(g213.lives == lives213 - 1, "无敌过期之后再撞板栗仔照常掉命")

    # 无敌状态撞库巴也算一次命中
    g214 = Game(load_level("1-7"))
    boss214 = [e for e in g214.entities if e.kind == "boss"][0]
    boss214.hit_cd = 0.0
    p214 = g214.player
    p214.x, p214.y = boss214.x, boss214.y + 0.2
    p214.star_t = STAR_TIME
    hp214 = boss214.hp
    g214.handle_entities(0.0)
    check(boss214.hp == hp214 - 1, "无敌状态撞上库巴也扣它 1 点血")

    # 画面里画得出星
    g215 = Game(load_level("1-1"))
    g215.entities = [Star(11.5, 11.5)]
    check("*" in "".join(g215.plain_lines()), "画面里画出了无敌星 *")

    # ---- v0.10.0：2-1 星尘浮桥 ----
    lv216 = load_level("2-1")
    check(lv216.width == 120, "2-1 宽度 120")
    check(lv216.flag is not None, "2-1 存在旗杆")
    check(not lv216.solid(24, 13), "2-1 第一道深渊是空的")
    check(not lv216.solid(54, 13), "2-1 第二道深渊是空的")
    check(not lv216.solid(90, 13), "2-1 第三道深渊是空的")
    check(sum(1 for row in lv216.rows for ch in row if ch == "V") >= 3, "2-1 至少摆了三颗星星块")
    check(len(lv216.lift_specs) == 1 and len(lv216.mover_specs) == 2, "2-1 有一台升降台、两台横移台")
    check(any(s[0] == "spiky" for s in lv216.ent_specs), "2-1 放了刺壳龟")
    check(any(s[0] == "para" for s in lv216.ent_specs), "2-1 放了飞行龟")

    g217 = Game(load_level("2-1"))
    for i in range(180):
        keys217 = set("D")
        if i % 40 < 6:
            keys217.add(" ")
        g217.step(keys217)
    check("2-1" in g217.hud() and not g217.over, "2-1 脚本跑 180 帧不崩")

    # ---- v0.10.0：进度链条 1-9 → 2-1（v0.11.0 起 2-1 后面又接了 2-2） ----
    data218 = default_save()
    data218, nxt218 = record_clear(data218, "2-1", 3000)
    check(nxt218 == "2-2", "打完 2-1 解锁 2-2 断桥工坊")
    check(data218["unlocked"] == "2-2", "解锁进度往前走走到 2-2")

    g219 = Game(load_level("2-1"))
    g219.player.x = float(g219.level.flag[0]) + 2.0
    g219.step(set())
    check(g219.cleared and "2-2" in g219.message, "打完 2-1 提示已解锁 2-2")

    g220 = Game(load_level("1-1"))
    g220.save = {"version": 1, "best": 0, "unlocked": "2-1", "clears": 9, "coins": 0}
    g220.start_level()
    check(g220.level.name == "2-1", "--continue 能直接接着从 2-1 开始")
