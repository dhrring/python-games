# -*- coding: utf-8 -*-
"""自检用例组：v0.12：弹簧踏板（Y）、跳跳板栗仔（J）与 2-3 弹簧高塔

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def _springs(lv):
    return [(c, r) for r in range(H) for c in range(lv.width) if lv.at(c, r) == SPRING]


def _run(lv_name, x, y, frames, keys, setup=None):
    """摆好位置跑若干帧，返回 (game, 过程中最高的那个 y)。"""
    g = Game(load_level(lv_name))
    p = g.player
    p.x, p.y = float(x), float(y)
    p.vy = 0.0
    p.vx = 0.0
    if setup is not None:
        setup(p)
    top = p.y
    for i in range(frames):
        k = keys(i) if callable(keys) else keys
        g.step(set(k))
        top = min(top, p.y)
    return g, top


def run(check):
    # ---- v0.12.0：弹簧踏板（Y） ----
    check(SPRING in SOLID, "弹簧踏板是实心方块，能站也能踩")
    check("Y" in COLORS and "J" in COLORS, "弹簧与跳跳板栗仔各有颜色")

    check(len(_springs(load_level("1-1"))) == 0, "旧关卡 1-1 里没有弹簧")
    check(len(_springs(load_level("2-1"))) == 0, "2-1 里没有弹簧")
    check(len(_springs(load_level("2-2"))) == 0, "2-2 里也没有弹簧（不回头改旧关）")
    check(not any(s[0] == "hopper" for s in load_level("1-1").ent_specs), "旧关卡 1-1 里没有跳跳板栗仔")

    lv = load_level("2-3")
    check(lv.width == 130, "2-3 宽度 130")
    check(lv.flag is not None, "2-3 存在旗杆")
    check(len(_springs(lv)) == 4, "2-3 一共铺了 4 个弹簧")
    check(lv.at(12, 13) == SPRING and lv.solid(12, 13), "第一个弹簧嵌在第 12 列地面里，能站")
    check(lv.at(56, 13) == SPRING and lv.at(84, 13) == SPRING, "两个坑边各有一个弹簧")
    check(not lv.solid(60, 13) and not lv.solid(90, 13), "2-3 的两道深坑底下是空的")
    check(any(s[0] == "hopper" for s in lv.ent_specs), "2-3 放了跳跳板栗仔")
    check(any(ch == "T" for row in lv.rows for ch in row), "2-3 有时钟块")
    check(any(ch == "h" for row in lv.rows for ch in row), "2-3 有隐藏砖")

    # 平地跑过弹簧会被弹起来
    g1, top1 = _run("2-3", 10.5, 12.05, 40, {"d", "D"})
    check(top1 < 9.0, "跑着经过弹簧会被弹到半空（最高 y 已越过 9）")
    check(g1.lives == 3, "被弹簧弹起来不会掉命")

    # 站着不动也会一直弹，弹不到普通跳的高度
    g2, top2 = _run("2-3", 12.2, 12.05, 60, set())
    check(top2 < 7.0, "站在弹簧上被弹起超过 5 格（最高 y 低于 7）")
    check(g2.lives == 3, "站在弹簧上干弹不掉命")

    # 同样的位置换到实地，普通起跳只到 9 出头
    g3, top3 = _run("1-1", 3.2, 12.05, 40, lambda i: {" "} if i < 4 else set())
    check(top3 > 8.5, "普通起跳只到 y≈9.2，比弹簧低一截")

    # 大号玩家踩弹簧照样弹
    g4, top4 = _run("2-3", 12.2, 12.05, 60, set(), setup=lambda p: p.grow())
    check(top4 < 7.2, "变大之后踩弹簧照样被弹起来")
    check(g4.player.h > 1.0, "变大后的身高没被弹簧弄坏")

    # 弹簧不弹小怪：板栗仔落在弹簧上照常站着走
    gm = Entity("goomba", 12.0, 10.0)
    lvl2 = load_level("2-3")
    for _ in range(40):
        gm.move(lvl2, DT)
    check(abs(gm.y - 12.04) < 0.2, "小怪踩上弹簧不会被弹飞，照常站住")

    # ---- v0.12.0：跳跳板栗仔（J） ----
    check(Entity("hopper", 0, 0).vx > Entity("goomba", 0, 0).vx, "跳跳板栗仔比板栗仔跑得快")
    h = Entity("hopper", 9.0, 12.0)
    lows = []
    for _ in range(90):
        h.update_hopper(lvl2, DT)
        lows.append(h.y)
    check(min(lows) < 11.0, "跳跳板栗仔会自己往上蹦")
    check(max(lows) <= 12.2, "跳跳板栗仔蹦完还是回到地面")
    check(abs(h.hop_t - h.hop_cd) < 0.2, "蹦完一次就重新按 HOP_CD 计时")

    # 踩头踩得死，还给分
    g5 = Game(load_level("2-3"))
    hop = [e for e in g5.entities if e.kind == "hopper"][0]
    hop.x, hop.y = 6.0, 12.0
    hop.vx = 0.0
    g5.player.x, g5.player.y = 6.1, 11.0
    g5.player.vy = 8.0
    g5.step(set())
    check(not hop.alive, "从上方踩下去能踩死跳跳板栗仔")
    check(g5.score >= 100 and g5.lives == 3, "踩死跳跳板栗仔 +100 分、自己不掉命")

    # 侧面撞上照样受伤
    g6 = Game(load_level("2-3"))
    hop6 = [e for e in g6.entities if e.kind == "hopper"][0]
    hop6.x, hop6.y = 6.0, 12.0
    hop6.vx = 0.0
    g6.player.x, g6.player.y = 5.4, 12.05
    g6.player.vy = 0.0
    g6.step(set())
    check(g6.lives == 2, "侧面撞上跳跳板栗仔会掉命")

    # 无敌星撞、火球打、龟壳撞，三种远程办法都能解决
    g7 = Game(load_level("2-3"))
    hop7 = [e for e in g7.entities if e.kind == "hopper"][0]
    hop7.x, hop7.y = 6.0, 12.0
    hop7.vx = 0.0
    g7.player.x, g7.player.y = 5.6, 12.05
    g7.player.star_t = 4.0
    g7.step({"d"})
    check(not hop7.alive, "无敌星状态下撞上跳跳板栗仔，倒的是它")

    g8 = Game(load_level("2-3"))
    hop8 = [e for e in g8.entities if e.kind == "hopper"][0]
    hop8.x, hop8.y = 6.0, 12.0
    hop8.vx = 0.0
    fb = Fireball(5.0, 12.1, 1)
    g8.entities.append(fb)
    g8.player.x, g8.player.y = 2.0, 12.05
    for _ in range(6):
        g8.step({"f"})
    check(not hop8.alive and not fb.alive, "火球打中跳跳板栗仔，一起消失")

    g9 = Game(load_level("2-3"))
    hop9 = [e for e in g9.entities if e.kind == "hopper"][0]
    hop9.x, hop9.y = 6.0, 12.0
    hop9.vx = 0.0
    sh = Entity("koopa", 4.5, 12.0)
    sh.to_shell()
    sh.kick(3.0)
    g9.entities.append(sh)
    g9.player.x, g9.player.y = 1.0, 12.05
    for _ in range(10):
        g9.step(set())
    check(not hop9.alive, "滑行的龟壳撞死跳跳板栗仔")

    # 画面：J 与 Y 都画得出来，旧关卡不会冒出这两个字符
    g10 = Game(load_level("2-3"))
    g10.cam = 0.0
    lines10 = "".join(g10.plain_lines())
    check("J" in lines10 and "Y" in lines10, "2-3 画面里有跳跳板栗仔 J 与弹簧 Y")
    check("J" not in "".join(Game(load_level("1-1")).plain_lines()) and
          "Y" not in "".join(Game(load_level("1-1")).plain_lines()), "1-1 画面里没有 J / Y")

    # ---- v0.12.0：2-3 弹簧高塔与进度链 ----
    g11, _ = _run("2-3", 53.0, 12.05, 80, {"d", "D"})
    check(g11.player.x > 66.0 and g11.lives == 3, "借坑边的弹簧一口气飞过第一道深坑")
    g12, _ = _run("2-3", 82.0, 12.05, 70, {"d", "D"})
    check(g12.player.x > 94.0 and g12.lives == 3, "第二道深坑同样弹得过去")
    g13, top13 = _run("2-3", 31.0, 12.05, 70, {"d", "D"})
    check(top13 < 8.0 and g13.score >= 300, "第二个弹簧能把人送上第 6 行的高台（顺路吃金币）")

    g14 = Game(load_level("2-3"))
    for i in range(200):
        keys = set("D")
        if i % 40 < 6:
            keys.add(" ")
        g14.step(keys)
    check("2-3" in g14.hud() and not g14.over, "2-3 脚本跑 200 帧不崩")

    data = default_save()
    data, nxt = record_clear(data, "2-3", 5000)
    check(nxt == "2-4", "打完 2-3 解锁 2-4 冰封花圃（v0.13.0 接上的一关）")

    g15 = Game(load_level("2-3"))
    g15.player.x = float(g15.level.flag[0]) + 2.0
    g15.step(set())
    check(g15.cleared and "2-4" in g15.message, "打完 2-3 的提示里出现 2-4")

    g16 = Game(load_level("1-1"))
    g16.save = {"version": 1, "best": 0, "unlocked": "2-3", "clears": 12, "coins": 0}
    g16.start_level()
    check(g16.level.name == "2-3", "--continue 能直接接着从 2-3 开始")
