#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图着色师 —— 用最少的颜色，让相邻街区不同色

玩法
----
屏幕会给出一张"地图"：若干区域（街区/省份），以及它们之间的相邻关系。
你要给每个区域涂一种颜色，要求**任意两个相邻区域颜色不同**，
并且尽量用**最少的颜色**——用色越接近理论最小值，得分越高。

命令
----
  map                查看地图与当前上色情况
  color 区域 颜色     给某个区域上色（颜色：红/橙/黄/绿/蓝/紫，写"无"可擦除）
  check              提交本关答案（未涂满或相邻同色会被打回）
  hint               索要提示（会锁定本关最高 12 分）
  reset              清空本关所有颜色重新来过
  status             查看关卡与总分
  next               进入下一关（需先通过本关）
  help / q           帮助 / 退出

评分
----
每关满 25 分：用色数 = 理论最小值 25 分，多 1 色 20 分，多 2 色 12 分，更多 5 分。
共 5 关，满分 125。

直接运行：  python3 2026-12-03_图着色师.py
跑自检：    python3 2026-12-03_图着色师.py --check
"""

import sys

COLORS = ["红", "橙", "黄", "绿", "蓝", "紫"]
COLOR_ALIAS = {"red": "红", "orange": "橙", "yellow": "黄", "green": "绿", "blue": "蓝", "purple": "紫"}

LEVELS = [
    {
        "name": "口袋公园",
        "desc": "四个小公园围成一圈，首尾也相邻。",
        "regions": ["东园", "南园", "西园", "北园"],
        "edges": [("东园", "南园"), ("南园", "西园"), ("西园", "北园"), ("北园", "东园")],
    },
    {
        "name": "三角老城",
        "desc": "三条主街两两相交，另有一块飞地贴在东、南两条街上。",
        "regions": ["东区", "南区", "西区", "飞地"],
        "edges": [("东区", "南区"), ("南区", "西区"), ("西区", "东区"), ("飞地", "东区"), ("飞地", "南区")],
    },
    {
        "name": "五角广场",
        "desc": "五块地块围成五边形，正中还有一块中心广场，与五块都相邻。",
        "regions": ["A角", "B角", "C角", "D角", "E角", "中心"],
        "edges": [("A角", "B角"), ("B角", "C角"), ("C角", "D角"), ("D角", "E角"), ("E角", "A角")]
                 + [("中心", r) for r in ["A角", "B角", "C角", "D角", "E角"]],
    },
    {
        "name": "双环城",
        "desc": "内环五块、外环五块，内外对应相邻，中心块压住整个内环。",
        "regions": ["内1", "内2", "内3", "内4", "内5",
                    "外1", "外2", "外3", "外4", "外5", "中心"],
        "edges": [("内1", "内2"), ("内2", "内3"), ("内3", "内4"), ("内4", "内5"), ("内5", "内1"),
                  ("外1", "外2"), ("外2", "外3"), ("外3", "外4"), ("外4", "外5"), ("外5", "外1"),
                  ("内1", "外1"), ("内2", "外2"), ("内3", "外3"), ("内4", "外4"), ("内5", "外5")]
                 + [("中心", "内%d" % i) for i in range(1, 6)],
    },
    {
        "name": "省界难题",
        "desc": "四个省份两两接壤，外加一条窄走廊从东省伸进内地，走廊两侧都贴着省份。",
        "regions": ["甲省", "乙省", "丙省", "丁省", "走廊"],
        "edges": [("甲省", "乙省"), ("乙省", "丙省"), ("丙省", "丁省"), ("丁省", "甲省"),
                  ("甲省", "丙省"), ("乙省", "丁省"),
                  ("走廊", "甲省"), ("走廊", "乙省"), ("走廊", "丙省")],
    },
]


def build(level):
    idx = {r: i for i, r in enumerate(level["regions"])}
    edges = [(idx[a], idx[b]) for a, b in level["edges"]]
    adj = [set() for _ in level["regions"]]
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    return idx, edges, adj


def chromatic_number(n, edges):
    """回溯法求色数（图很小，n<=12）"""
    if n == 0:
        return 0
    adj = [set() for _ in range(n)]
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    order = sorted(range(n), key=lambda v: (-len(adj[v]), v))
    color = [-1] * n
    best = [n]

    def bt(i, k, used):
        if used >= best[0]:
            return
        if i == n:
            best[0] = used
            return
        v = order[i]
        taken = set()
        for u in adj[v]:
            if color[u] >= 0:
                taken.add(color[u])
        for c in range(min(used + 1, k)):
            if c in taken:
                continue
            color[v] = c
            bt(i + 1, k, max(used, c + 1))
            color[v] = -1

    for k in range(1, n + 1):
        if k >= best[0]:
            break
        bt(0, k, 0)
    return best[0]


def conflicts(assign, edges):
    bad = []
    for a, b in edges:
        if assign[a] and assign[a] == assign[b]:
            bad.append((a, b))
    return bad


def score_for(used, optimum, hinted):
    if used <= optimum:
        s = 25
    elif used == optimum + 1:
        s = 20
    elif used == optimum + 2:
        s = 12
    else:
        s = 5
    if hinted:
        s = min(s, 12)
    return s


def show_map(level, assign, optimum_known):
    print("\n【%s】%s" % (level["name"], level["desc"]))
    print("-" * 46)
    for r, c in zip(level["regions"], assign):
        nb = [x for a, b in level["edges"] for x in ((b,) if a == r else ((a,) if b == r else ()))]
        print("  %-4s 颜色:%-4s  相邻: %s" % (r, c if c else "——", "、".join(nb) if nb else "无"))
    used = len({c for c in assign if c})
    print("-" * 46)
    print("  已用颜色数: %d" % used)
    if optimum_known:
        print("  本关理论最少: %d 色" % optimum_known)


def play():
    print("=" * 50)
    print("            图 着 色 师")
    print("=" * 50)
    print("给相邻区域涂不同颜色，并且尽量少用颜色。输入 help 看玩法。\n")
    total = 0
    for li, level in enumerate(LEVELS):
        idx, edges, adj = build(level)
        n = len(level["regions"])
        opt = chromatic_number(n, edges)
        assign = [""] * n
        hinted = False
        tries = 0
        print("\n第 %d 关 / 共 %d 关：%s" % (li + 1, len(LEVELS), level["name"]))
        print("区域有：%s" % "、".join(level["regions"]))
        print("输入 map 看地图，color 区域 颜色 上色。\n")
        while True:
            try:
                raw = input("着色> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n已退出。")
                return
            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0].lower()
            if cmd in ("q", "quit", "exit", "退出"):
                print("已退出，下次再来涂色。")
                return
            if cmd in ("help", "h", "?"):
                print("命令：map 看地图 / color 区域 颜色 / check 提交 / hint 提示 / reset 重来 / status / next / q")
                continue
            if cmd == "map":
                show_map(level, assign, hinted)
                continue
            if cmd == "status":
                print("当前第 %d 关，总分 %d / %d" % (li + 1, total, len(LEVELS) * 25))
                continue
            if cmd == "reset":
                assign = [""] * n
                print("已清空本关颜色。")
                continue
            if cmd == "hint":
                hinted = True
                print("提示：这张图至少需要 %d 种颜色。" % opt)
                deg = sorted(range(n), key=lambda v: -len(adj[v]))[:2]
                print("      邻居最多的是 %s（%d 个），先定它再定别人会轻松很多。"
                      % ("、".join(level["regions"][v] for v in deg), len(adj[deg[0]])))
                continue
            if cmd == "color":
                if len(parts) < 3:
                    print("用法：color 区域 颜色   （如 color 东园 红）")
                    continue
                rname, cname = parts[1], parts[2]
                if rname not in idx:
                    print("没有这个区域：%s" % rname)
                    continue
                if cname in ("无", "擦除", "clear", "-"):
                    assign[idx[rname]] = ""
                    print("%s 已擦除颜色。" % rname)
                    continue
                cname = COLOR_ALIAS.get(cname, cname)
                if cname not in COLORS:
                    print("可用颜色：%s" % "、".join(COLORS))
                    continue
                assign[idx[rname]] = cname
                print("%s 涂成 %s。" % (rname, cname))
                continue
            if cmd == "check":
                tries += 1
                missing = [level["regions"][i] for i, c in enumerate(assign) if not c]
                if missing:
                    print("还有区域没上色：%s" % "、".join(missing))
                    continue
                bad = conflicts(assign, edges)
                if bad:
                    print("相邻同色了：%s" % "；".join("%s-%s 都是%s" % (level["regions"][a], level["regions"][b], assign[a]) for a, b in bad))
                    print("（可直接 color 改掉其中一个。）")
                    continue
                used = len({c for c in assign if c})
                sc = score_for(used, opt, hinted)
                total += sc
                print("通过！用了 %d 种颜色（理论最少 %d），本关得 %d 分。" % (used, opt, sc))
                print("当前总分：%d" % total)
                if li == len(LEVELS) - 1:
                    print("\n全部通关！总分 %d / %d" % (total, len(LEVELS) * 25))
                    print("评价：%s" % ("配色大师，一色不多。" if total >= 115 else ("合格的地图师。" if total >= 85 else "还能再省几管颜料。")))
                    return
                print("输入 next 进入下一关。")
                while True:
                    try:
                        nxt = input("继续> ").strip().lower()
                    except (EOFError, KeyboardInterrupt):
                        print("\n已退出。")
                        return
                    if nxt in ("next", "n", ""):
                        break
                    if nxt in ("q", "quit", "exit", "退出"):
                        print("已退出。")
                        return
                    if nxt in ("status", "s"):
                        print("总分 %d / %d" % (total, len(LEVELS) * 25))
                    else:
                        print("输入 next 继续，q 退出。")
                break
            print("不认识的命令，输入 help 看看。")


def check():
    ok = fail = 0

    def t(cond, msg):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("FAIL:", msg)

    t(chromatic_number(0, []) == 0, "空图")
    t(chromatic_number(1, []) == 1, "单点")
    t(chromatic_number(4, [(0, 1), (1, 2), (2, 3), (3, 0)]) == 2, "C4 应为 2")
    t(chromatic_number(5, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0)]) == 3, "C5 应为 3")
    t(chromatic_number(4, [(i, j) for i in range(4) for j in range(i + 1, 4)]) == 4, "K4 应为 4")
    # 彼得森图 3 色
    pet = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0),
           (0, 5), (1, 6), (2, 7), (3, 8), (4, 9),
           (5, 7), (7, 9), (9, 6), (6, 8), (8, 5)]
    t(chromatic_number(10, pet) == 3, "彼得森图应为 3")

    opts = []
    for lv in LEVELS:
        idx, edges, adj = build(lv)
        n = len(lv["regions"])
        chi = chromatic_number(n, edges)
        opts.append(chi)
        t(chi >= 2, "%s 色数应>=2" % lv["name"])
        t(chi <= 4, "%s 四色定理内" % lv["name"])
        # 每条边两端都在列表里
        for a, b in lv["edges"]:
            t(a in idx and b in idx, "%s 边端点存在" % lv["name"])
        # 邻接对称
        for v in range(n):
            for u in adj[v]:
                t(v in adj[u], "邻接对称")
    t(opts == [2, 3, 4, 4, 4], "关卡色数序列 2/3/4/4/4，实际 %s" % opts)

    t(score_for(2, 2, False) == 25, "最优 25")
    t(score_for(3, 2, False) == 20, "多一色 20")
    t(score_for(4, 2, False) == 12, "多两色 12")
    t(score_for(6, 2, False) == 5, "更多 5")
    t(score_for(2, 2, True) == 12, "提示封顶 12")

    idx, edges, adj = build(LEVELS[0])
    t(conflicts(["红", "红", "", ""], edges) == [(0, 1)], "冲突检测")
    t(conflicts(["红", "蓝", "红", "蓝"], edges) == [], "C4 交替合法")
    t(len(LEVELS) * 25 == 125, "满分 125")
    print("%d 项 OK，%d 项 FAIL" % (ok, fail))
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    play()
