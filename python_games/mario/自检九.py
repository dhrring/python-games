# -*- coding: utf-8 -*-
"""自检用例组：v0.13：冰面（I）、食人花（p）与 2-4 冰封花圃

用例正文由 自检.py 的 run() 通过 check 回调驱动，引擎符号由 prepare() 注入。
"""

import math


def prepare(g):
    """把 自检.py 注入好的引擎符号搬进本模块，正文才能像原来那样直接引用。"""
    globals().update(g)


def _ice_cells(lv):
    return [(c, r) for r in range(H) for c in range(lv.width) if lv.at(c, r) == ICE]


def _piranhas(lv):
    return [s for s in lv.ent_specs if s[0] == "piranha"]


def _bare(lv_name, x, y, vx=0.0):
    """建一局，清掉所有敌人，把玩家摆到指定位置（测地形与冰面用）。"""
    g = Game(load_level(lv_name))
    g.entities = []
    p = g.player
    p.x, p.y, p.vx, p.vy = float(x), float(y), vx, 0.0
    return g, p


def _slide(lv_name, x, y):
    """按住奔跑 20 帧然后完全松手，返回松手之后又滑出去多远。"""
    g, p = _bare(lv_name, x, y)
    for _ in range(20):
        g.step({"d", "D"})
    x0 = p.x
    for _ in range(120):
        g.step(set())
    return p.x - x0


def _accel(lv_name, x, y):
    """从静止按住奔跑 20 帧，返回这 20 帧走了多远（看起步快慢）。"""
    g, p = _bare(lv_name, x, y)
    x0 = p.x
    for _ in range(20):
        g.step({"d", "D"})
    return p.x - x0


def _jump_run(lv_name, x, y, frames, jump_from, jump_to=3, vx=None):
    """带着初速往右跑，在 [jump_from, jump_to) 这几帧按跳。"""
    g, p = _bare(lv_name, x, y, RUN_MAX if vx is None else vx)
    for i in range(frames):
        keys = {"d", "D"}
        if jump_from <= i < jump_to:
            keys.add(" ")
        g.step(keys)
    return g, p


def _one_piranha(lv_name):
    """只留一朵食人花，方便单独测它的作息。"""
    g = Game(load_level(lv_name))
    pr = [e for e in g.entities if e.kind == "piranha"][0]
    g.entities = [pr]
    return g, pr


def run(check):
    # ---- v0.13.0：冰面（I） ----
    check(ICE in SOLID, "冰面是实心地形，踩得住")
    check("I" in COLORS and "p" in COLORS, "冰面与食人花各有颜色")
    check(len(_ice_cells(load_level("1-1"))) == 0, "旧关卡 1-1 里没有冰面")
    check(len(_ice_cells(load_level("2-3"))) == 0, "2-3 弹簧高塔里也没有冰面（不回头改旧关）")
    check(not _piranhas(load_level("1-1")), "旧关卡 1-1 里没有食人花")
    check(not _piranhas(load_level("2-3")), "2-3 里也没有食人花")

    ice_slide = _slide("2-4", 14.0, 12.05)
    ground_slide = _slide("1-1", 4.0, 12.05)
    check(ice_slide > ground_slide + 1.5, "冰上松开键会滑出去很远（冰 4.6 格 vs 实地 1.9 格）")
    check(_accel("2-4", 14.0, 12.05) < _accel("1-1", 4.0, 12.05), "冰上起步比实地慢半拍")

    g_ice, p_ice = _bare("2-4", 14.0, 12.05)
    for _ in range(3):
        g_ice.step(set())
    check(p_ice.on_ice, "站在冰面上 on_ice 为真")
    g_grd, p_grd = _bare("2-3", 8.0, 12.05)
    for _ in range(3):
        g_grd.step(set())
    check(not p_grd.on_ice, "站在普通地面上 on_ice 为假（冰面逻辑不外溢）")

    # ---- v0.13.0：食人花（p） ----
    g1, pr1 = _one_piranha("2-4")
    g1.player.x, g1.player.y = 5.0, 12.05
    states, ys = [], []
    for _ in range(180):
        g1.step(set())
        states.append(pr1.state)
        ys.append(pr1.y)
    check(states[0] == "hidden", "食人花开局缩在管子里")
    check("out" in states, "等一会儿它会探出头来")
    check("lowering" in states and "hidden" in states[states.index("out") + 1:],
          "探完头还会自己缩回去")
    check(abs(min(ys) - pr1.base_y) < 1e-6 and max(ys) > pr1.base_y + 0.9,
          "探头时脑袋就在管口上方那一格，缩回去时整个人埋进管子")
    check(g1.lives == 3, "光是探头缩头不会伤人")

    # 玩家贴在管口旁边：它就不冒头
    g2, pr2 = _one_piranha("2-4")
    g2.player.x, g2.player.y = 20.6, 12.05
    for _ in range(240):
        g2.step(set())
    check(pr2.state == "hidden" and pr2.out is False, "玩家贴着管子时食人花一直不冒头")
    check(g2.lives == 3, "贴管子等着也不会掉命")

    # 花头踩不得：从上面落下来照样受伤，花一点事没有
    g3, pr3 = _one_piranha("2-4")
    pr3.state, pr3.timer, pr3.y = "out", 1.4, pr3.base_y
    g3.player.x, g3.player.y, g3.player.vy = pr3.x + 0.1, pr3.base_y - 1.0, 8.0
    g3.step(set())
    check(g3.lives == 2, "踩食人花是玩家自己掉命")
    check(pr3.alive, "踩一下食人花毫发无损")

    # 火球能在它探头的时候打掉（从管口高度平射）
    g4, pr4 = _one_piranha("2-4")
    pr4.state, pr4.timer, pr4.y = "out", 1.4, pr4.base_y
    fb = Fireball(pr4.x - 1.4, pr4.base_y, 1)
    g4.entities.append(fb)
    g4.player.x, g4.player.y = 5.0, 12.05
    for _ in range(8):
        g4.step(set())
    check(not pr4.alive and not fb.alive, "火球打中探头食人花，花和火球一起消失")
    check(g4.score >= PIRANHA_SCORE, "打掉一朵食人花拿到 PIRANHA_SCORE 分")

    # 无敌星撞上去，倒的是花
    g5, pr5 = _one_piranha("2-4")
    pr5.state, pr5.timer, pr5.y = "out", 1.4, pr5.base_y
    g5.player.x, g5.player.y = pr5.x - 0.65, pr5.base_y + 0.02
    g5.player.star_t = 4.0
    g5.step({"d"})
    check(not pr5.alive and g5.lives == 3, "无敌星状态下撞食人花，倒的是花、自己不掉命")

    # 缩在管子里时既撞不到、也画不出来
    g6, pr6 = _one_piranha("2-4")
    pr6.state, pr6.y, pr6.timer = "hidden", pr6.base_y + pr6.drop, 1.0
    g6.player.x, g6.player.y = 5.0, 12.05
    g6.cam = 15.0
    check("p" not in "".join(g6.plain_lines()), "缩在管子里的食人花不画出来")
    pr6.state, pr6.y = "out", pr6.base_y
    check("p" in "".join(g6.plain_lines()), "探出头来的食人花画成 p")
    check("p" not in "".join(Game(load_level("1-1")).plain_lines()), "1-1 画面里没有 p")

    # ---- v0.13.0：2-4 冰封花圃与进度链 ----
    lv = load_level("2-4")
    check(lv.width == 130, "2-4 宽度 130")
    check(lv.flag is not None and lv.flag[0] == 120, "2-4 第 120 列有旗杆")
    check(len(_ice_cells(lv)) == 52, "2-4 一共铺了 52 格冰面")
    check(len(_piranhas(lv)) == 4, "2-4 在水管口上蹲了 4 朵食人花")
    check(not lv.solid(36, 13) and not lv.solid(36, 14), "34-38 列是第一道坑")
    check(not lv.solid(61, 13) and not lv.solid(61, 14), "59-63 列是第二道坑")
    check(lv.at(22, 10) == EMPTY and lv.at(22, 12) == PIPE, "食人花那一格不占地形，水管照旧实心")
    check(any(ch == "*" for row in lv.rows for ch in row), "2-4 有火焰花块（拿火球对付花）")
    check(any(ch == "h" for row in lv.rows for ch in row), "2-4 有隐藏砖")
    check(any(ch == "T" for row in lv.rows for ch in row), "2-4 有时钟块")
    check(any(s[0] == "spiky" for s in lv.ent_specs), "2-4 有刺壳龟")
    check(any(s[0] == "hopper" for s in lv.ent_specs), "2-4 有跳跳板栗仔")

    # 两条路线实测：助跑跳得过两道坑；管子缩着花的时候跳得过去
    g7, p7 = _jump_run("2-4", 31.0, 12.05, 60, 2, 3)
    check(p7.x > 39.0 and g7.lives == 3, "从冰面尽头助跑起跳，越过 34-38 列的坑")
    g8, p8 = _jump_run("2-4", 56.0, 12.05, 60, 2, 3)
    check(p8.x > 64.0 and g8.lives == 3, "越过 59-63 列的第二道坑")
    g9, p9 = _jump_run("2-4", 19.0, 12.05, 50, 3, 4)
    check(p9.x > 24.0 and g9.lives == 3, "花缩着的时候一跳就过 22 列的水管")

    g10 = Game(load_level("2-4"))
    for i in range(200):
        keys = set("D")
        if i % 40 < 6:
            keys.add(" ")
        g10.step(keys)
    check("2-4" in g10.hud() and not g10.over, "2-4 脚本跑 200 帧不崩")

    data = default_save()
    data, nxt = record_clear(data, "2-4", 5000)
    check(nxt == "2-5", "打完 2-4 解锁 2-5 熔岩奔逃（v0.14.0 接上的一关）")

    g11 = Game(load_level("2-4"))
    g11.player.x = float(g11.level.flag[0]) + 2.0
    g11.step(set())
    check(g11.cleared and "2-5" in g11.message, "打完 2-4 的提示里出现 2-5")

    g12 = Game(load_level("1-1"))
    g12.save = {"version": 1, "best": 0, "unlocked": "2-4", "clears": 13, "coins": 0}
    g12.start_level()
    check(g12.level.name == "2-4", "--continue 能直接接着从 2-4 开始")
