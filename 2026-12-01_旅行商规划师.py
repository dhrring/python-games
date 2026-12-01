#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
旅行商规划师（TSP 分支限界）—— 终端交互小游戏 / 纯标准库

【它是什么】
你是驿站的调度员，每天要骑马从总站 A 出发，把信件送到其余所有城镇，最后回到 A。
每一段路程的耗时按「曼哈顿距离」计算（只能沿东西或南北方向走，所以 |dx|+|dy|）。
你的任务是给出一个访问顺序，让总耗时尽量短。

【怎么玩】
    python3 2026-12-01_旅行商规划师.py
进入后按提示输入命令（命令不区分大小写）：

    map              在地图上标出各城镇坐标，并打印距离矩阵
    visit ACBDEA     设置你的路线（必须从 A 出发、把每个城镇各走一次、回到 A）
    cost             查看当前路线的总耗时与逐段明细
    hint             让系统用「最近邻」贪心给一条参考路线（会用掉一次提示）
    opt              直接公布最优路线（视为求助，本关最高只能拿 10 分）
    submit           提交当前路线并结算本关得分
    next             进入下一关（需要连续确认两次）
    help             再看一遍帮助
    q                退出

【计分】
    与最优解的差距 0%      → 25 分
    差距 ≤ 10%             → 20 分
    差距 ≤ 25%             → 12 分
    差距 > 25%             → 5 分
    用过 opt 求助          → 本关封顶 10 分

【自检】
    python3 2026-12-01_旅行商规划师.py --check

【实现说明】
    最优解用「分支限界」求：深度优先枚举，用「剩余节点最小生成树」当下界剪枝；
    自检里再用 Held-Karp 状态压缩动态规划独立算一遍，两者必须完全一致。
"""
import sys
import random
import itertools

# ---------------------------------------------------------------- 基础工具


def dist_matrix(points):
    """曼哈顿距离矩阵。points 是 [(name, x, y), ...]"""
    n = len(points)
    d = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            d[i][j] = abs(points[i][1] - points[j][1]) + abs(points[i][2] - points[j][2])
    return d


def route_cost(d, order):
    return sum(d[order[i]][order[i + 1]] for i in range(len(order) - 1))


# ---------------------------------------------------------------- 分支限界


def mst_cost(d, nodes):
    """Prim 最小生成树权值。nodes 为顶点下标列表。"""
    if len(nodes) <= 1:
        return 0
    inside = {nodes[0]}
    total = 0
    while len(inside) < len(nodes):
        best = None
        for a in inside:
            for b in nodes:
                if b not in inside:
                    w = d[a][b]
                    if best is None or w < best[0]:
                        best = (w, b)
        total += best[0]
        inside.add(best[1])
    return total


def lower_bound(d, current, remaining, start=0):
    """下界：剩余要走的路径是「current 起、穿过所有 remaining、终于 start」，
    它必然包含一棵覆盖 {current, *remaining, start} 的生成树，
    所以生成树的最小权值就是剩余代价的下界。"""
    nodes = []
    for v in [current] + list(remaining) + [start]:
        if v not in nodes:
            nodes.append(v)
    return mst_cost(d, nodes)


def branch_and_bound(d, start=0):
    """返回 (最优代价, 最优路线, 展开节点数)。路线以 start 开头并回到 start。"""
    n = len(d)
    best = [float("inf"), None]
    nodes_expanded = [0]
    path = [start]

    def dfs(cur, visited, cost):
        nodes_expanded[0] += 1
        if len(path) == n:
            total = cost + d[cur][start]
            if total < best[0]:
                best[0] = total
                best[1] = path[:] + [start]
            return
        if cost + lower_bound(d, cur, [v for v in range(n) if v not in visited]) >= best[0]:
            return
        cands = sorted((v for v in range(n) if v not in visited), key=lambda v: d[cur][v])
        for v in cands:
            if cost + d[cur][v] >= best[0]:
                continue
            path.append(v)
            visited.add(v)
            dfs(v, visited, cost + d[cur][v])
            visited.discard(v)
            path.pop()

    dfs(start, {start}, 0)
    return best[0], best[1], nodes_expanded[0]


def held_karp(d, start=0):
    """状态压缩 DP，用于独立校验分支限界的结果。"""
    n = len(d)
    others = [v for v in range(n) if v != start]
    idx = {v: i for i, v in enumerate(others)}
    INF = float("inf")
    dp = [[INF] * len(others) for _ in range(1 << len(others))]
    for v in others:
        dp[1 << idx[v]][idx[v]] = d[start][v]
    for mask in range(1 << len(others)):
        for last in range(len(others)):
            if dp[mask][last] == INF:
                continue
            for nxt in range(len(others)):
                if mask & (1 << nxt):
                    continue
                nm = mask | (1 << nxt)
                nd = dp[mask][last] + d[others[last]][others[nxt]]
                if nd < dp[nm][nxt]:
                    dp[nm][nxt] = nd
    full = (1 << len(others)) - 1
    return min(dp[full][i] + d[others[i]][start] for i in range(len(others)))


def nearest_neighbor(d, start=0):
    n = len(d)
    unvisited = set(range(n)) - {start}
    route = [start]
    cur = start
    while unvisited:
        nxt = min(unvisited, key=lambda v: d[cur][v])
        route.append(nxt)
        unvisited.discard(nxt)
        cur = nxt
    route.append(start)
    return route


# ---------------------------------------------------------------- 关卡数据

LEVELS = [
    {
        "name": "小驿站",
        "points": [("A", 0, 0), ("B", 3, 2), ("C", 7, 1), ("D", 5, 6), ("E", 1, 5)],
    },
    {
        "name": "五镇环线",
        "points": [("A", 0, 0), ("B", 4, 0), ("C", 9, 3), ("D", 6, 8), ("E", 1, 7), ("F", 2, 3)],
    },
    {
        "name": "山区邮路",
        "points": [("A", 2, 2), ("B", 8, 1), ("C", 12, 6), ("D", 9, 10),
                   ("E", 3, 11), ("F", 0, 7), ("G", 6, 6)],
    },
    {
        "name": "七城急件",
        "points": [("A", 0, 4), ("B", 3, 0), ("C", 7, 0), ("D", 11, 3),
                   ("E", 9, 8), ("F", 4, 9), ("G", 1, 8), ("H", 5, 4)],
    },
    {
        "name": "省会全局",
        "points": [("A", 4, 4), ("B", 0, 0), ("C", 6, 0), ("D", 12, 2),
                   ("E", 14, 8), ("F", 9, 12), ("G", 3, 11), ("H", 0, 7), ("I", 7, 6)],
    },
]


def level_info(level):
    points = level["points"]
    d = dist_matrix(points)
    opt_cost, opt_route, nodes = branch_and_bound(d, 0)
    names = [p[0] for p in points]
    return {
        "points": points,
        "d": d,
        "names": names,
        "opt_cost": opt_cost,
        "opt_route": opt_route,
        "nodes": nodes,
        "nn": nearest_neighbor(d, 0),
    }


# ---------------------------------------------------------------- 显示


def draw_map(points, route=None):
    xs = [p[1] for p in points]
    ys = [p[2] for p in points]
    w = max(xs) + 1
    h = max(ys) + 1
    grid = [["·"] * (w + 1) for _ in range(h + 1)]
    for name, x, y in points:
        grid[y][x] = name
    print("   地图（x 向右，y 向下）")
    for y in range(h + 1):
        print("   {:2d} ".format(y) + " ".join(grid[y]))
    print("      " + " ".join("{:2d}".format(x) if x % 2 == 0 or x == w else "  " for x in range(w + 1)))
    if route:
        print("   路线：" + " → ".join(route))
    print()


def draw_matrix(names, d):
    print("   距离矩阵（曼哈顿距离，单位：刻）")
    print("       " + " ".join("{:>4s}".format(n) for n in names))
    for i, n in enumerate(names):
        row = " ".join("{:>4d}".format(d[i][j]) for j in range(len(names)))
        print("   {:>3s}  {}".format(n, row))
    print()


def draw_breakdown(names, d, route):
    total = 0
    print("   逐段明细：")
    for i in range(len(route) - 1):
        seg = d[names.index(route[i])][names.index(route[i + 1])]
        total += seg
        print("     {} → {}  {:>3d} 刻   累计 {:>3d}".format(route[i], route[i + 1], seg, total))
    print("   总耗时：{} 刻".format(total))
    return total


def score_for(cost, opt, used_opt):
    gap = (cost - opt) / float(opt) if opt else 0.0
    if used_opt:
        return 10, gap
    if gap <= 1e-9:
        return 25, gap
    if gap <= 0.10:
        return 20, gap
    if gap <= 0.25:
        return 12, gap
    return 5, gap


# ---------------------------------------------------------------- 游戏主循环


INTRO = """\
============================================================
  旅行商规划师 · TSP 分支限界            （输入 help 看命令）
============================================================
你是驿站调度员。从 A 出发，把信件送给每个城镇一次，再回到 A。
每段耗时 = 两城的曼哈顿距离（|dx| + |dy|），越短越好。
"""


def play(levels=LEVELS):
    print(INTRO)
    total = 0
    idx = 0
    solved = [False] * len(levels)
    while idx < len(levels):
        level = levels[idx]
        info = level_info(level)
        names = info["names"]
        d = info["d"]
        route = None
        used_opt = False
        used_hint = False
        done = False
        print("=" * 60)
        print("  第 {} 关：{}   城镇：{}".format(idx + 1, level["name"], "、".join(names)))
        print("=" * 60)
        draw_map(info["points"])

        while True:
            try:
                raw = input("指挥 > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见，驿站的门随时开着。")
                return total
            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0].lower()

            if cmd in ("q", "quit", "exit"):
                print("再见，驿站的门随时开着。")
                return total

            elif cmd in ("help", "h", "?"):
                print("""
   map              看地图与距离矩阵
   visit ACBDEA     设置路线（A 起、A 止，中间每个城镇各一次）
   cost             当前路线逐段耗时
   hint             最近邻贪心给参考路线
   opt              公布最优路线（本关封顶 10 分）
   submit           结算本关
   next             下一关（需确认两次）
   q                退出
""")

            elif cmd == "map":
                draw_map(info["points"], route)
                draw_matrix(names, d)

            elif cmd == "visit":
                if len(parts) < 2:
                    print("   用法：visit ACBDEA（字母串，不要空格）")
                    continue
                text = parts[1].upper()
                seq = list(text)
                bad = [c for c in seq if c not in names]
                if bad:
                    print("   出现了不存在的城镇：{}".format("、".join(bad)))
                    continue
                if seq[0] != "A" or seq[-1] != "A":
                    print("   路线必须从 A 出发、回到 A。")
                    continue
                middle = seq[1:-1]
                if sorted(middle) != sorted(n for n in names if n != "A"):
                    print("   中间必须把其余城镇各经过一次，不能漏、不能重复。")
                    print("   需要经过：" + "、".join(n for n in names if n != "A"))
                    continue
                if any(seq[i] == seq[i + 1] for i in range(len(seq) - 1)):
                    print("   不能原地停留，相邻两站不能相同。")
                    continue
                route = seq
                print("   已记录路线：" + " → ".join(route))
                print("   总耗时 {} 刻。".format(route_cost(d, [names.index(c) for c in route])))

            elif cmd == "cost":
                if not route:
                    print("   还没设置路线，先用 visit 命令。")
                    continue
                draw_breakdown(names, d, route)

            elif cmd == "hint":
                used_hint = True
                nn = info["nn"]
                nn_route = [names[i] for i in nn]
                print("   最近邻贪心：" + " → ".join(nn_route))
                print("   总耗时 {} 刻（最优 {} 刻）。".format(route_cost(d, nn), info["opt_cost"]))

            elif cmd == "opt":
                if not used_opt:
                    used_opt = True
                    print("   你请求了答案，本关最高只能拿 10 分。")
                opt_route = [names[i] for i in info["opt_route"]]
                print("   最优路线：" + " → ".join(opt_route))
                print("   总耗时：{} 刻。".format(info["opt_cost"]))

            elif cmd == "submit":
                if not route:
                    print("   先用 visit 设置路线再提交。")
                    continue
                cost = route_cost(d, [names.index(c) for c in route])
                pts, gap = score_for(cost, info["opt_cost"], used_opt)
                if not done:
                    total += pts
                    done = True
                    solved[idx] = True
                print("   你的耗时 {} 刻，最优 {} 刻，差距 {:.1f}%。".format(cost, info["opt_cost"], gap * 100))
                print("   本关得分：{} 分（累计 {} 分）".format(pts, total))
                if used_hint:
                    print("   提示：分支限界只展开了 {} 个节点就锁定了最优解——".format(info["nodes"]))
                    print("        它并不是把所有排列都试一遍，而是用下界提前砍掉了没希望的分支。")

            elif cmd == "next":
                if not solved[idx]:
                    print("   还没交卷呢，先 submit。")
                    continue
                print("   确认进入下一关？再输入一次 next 确认。")
                try:
                    again = input("确认 > ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    print("\n已退出。")
                    return total
                if again == "next":
                    idx += 1
                    break
                print("   留在本关。")

            else:
                print("   没听懂「{}」，输入 help 看看能用什么。".format(raw))

    print("=" * 60)
    print("  全部 {} 关完成，总分 {} / {}".format(len(levels), total, 25 * len(levels)))
    print("=" * 60)
    return total


# ---------------------------------------------------------------- 自检


def self_check():
    ok = fail = 0

    def chk(cond, msg):
        nonlocal ok, fail
        if cond:
            ok += 1
            print("[OK]   " + msg)
        else:
            fail += 1
            print("[FAIL] " + msg)

    pts = [("A", 0, 0), ("B", 3, 4), ("C", 6, 0)]
    d = dist_matrix(pts)
    chk(d[0][1] == 7 and d[1][2] == 7 and d[0][0] == 0, "曼哈顿距离矩阵正确（3,4 → 7）")
    chk(d == [list(r) for r in zip(*d)], "距离矩阵对称")

    chk(route_cost(d, [0, 1, 2, 0]) == 7 + 7 + 6, "路线代价按段求和")

    opt, route, nodes = branch_and_bound(d, 0)
    chk(opt == 20, "三城三角形最优 = 20（15/15/10 之外的最小环）")
    chk(route[0] == 0 and route[-1] == 0 and sorted(route[:-1]) == [0, 1, 2], "最优路线是完整回路")

    # 随机实例：分支限界 vs 状态压缩 DP
    matches = 0
    rnd = random.Random(20261201)
    for t in range(12):
        n = rnd.randint(3, 8)
        ps = [("P%d" % i, rnd.randint(0, 20), rnd.randint(0, 20)) for i in range(n)]
        dd = dist_matrix(ps)
        b1, r1, _ = branch_and_bound(dd, 0)
        b2 = held_karp(dd, 0)
        if abs(b1 - b2) < 1e-9 and abs(route_cost(dd, r1) - b1) < 1e-9:
            matches += 1
    chk(matches == 12, "12 组随机实例：分支限界 = Held-Karp，且路线代价对得上")

    # 下界不能超过真实最优
    bad = 0
    for t in range(10):
        n = rnd.randint(3, 7)
        ps = [("P%d" % i, rnd.randint(0, 15), rnd.randint(0, 15)) for i in range(n)]
        dd = dist_matrix(ps)
        best = held_karp(dd, 0)
        if lower_bound(dd, 0, list(range(1, n))) > best + 1e-9:
            bad += 1
    chk(bad == 0, "下界从不高于真实最优（否则会剪掉正确解）")

    nn = nearest_neighbor(d, 0)
    chk(nn[0] == 0 and nn[-1] == 0 and len(nn) == 4, "最近邻返回合法回路")
    chk(route_cost(d, nn) >= opt - 1e-9, "最近邻不优于最优（常识校验）")

    # 每一关
    for i, lv in enumerate(LEVELS):
        info = level_info(lv)
        n = len(lv["points"])
        chk(len(info["opt_route"]) == n + 1, "第{}关 最优路线长度 = 城数+1".format(i + 1))
        chk(held_karp(info["d"], 0) == info["opt_cost"], "第{}关 分支限界与 DP 结果一致".format(i + 1))
        chk(info["nodes"] >= 1, "第{}关 节点展开数记录正常".format(i + 1))
        chk(len(set(p[0] for p in lv["points"])) == n, "第{}关 城镇名不重复".format(i + 1))

    # 计分
    optc = 100
    chk(score_for(100, optc, False)[0] == 25, "零差距得 25 分")
    chk(score_for(109, optc, False)[0] == 20, "9% 差距得 20 分")
    chk(score_for(120, optc, False)[0] == 12, "20% 差距得 12 分")
    chk(score_for(150, optc, False)[0] == 5, "50% 差距得 5 分")
    chk(score_for(100, optc, True)[0] == 10, "求助后封顶 10 分")

    # 全排列暴力核对第一关
    info0 = level_info(LEVELS[0])
    names = info0["names"]
    brute = min(route_cost(info0["d"], [0] + list(p) + [0])
                for p in itertools.permutations(range(1, len(names))))
    chk(brute == info0["opt_cost"], "第一关最优解与全排列暴力一致")

    # 关卡规模递增
    chk([len(l["points"]) for l in LEVELS] == [5, 6, 7, 8, 9], "五关城镇数依次为 5~9")

    print()
    print("{} 项 OK，{} 项 FAIL".format(ok, fail))
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if self_check() else 1)
    play()
