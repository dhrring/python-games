#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
迷宫寻路器（Dijkstra 最短代价路）—— 终端交互小游戏 / 纯标准库

【它是什么】
你是背着药箱的送货员，要从 S 走到 G。地不是平的：
     .  草地   走一步耗 1
     ~  泥地   走一步耗 3
     ^  陡坡   走一步耗 6
     #  墙     走不了
你每走一步，把「踩进去那格」的代价记进账。走得越省越好。

【怎么玩】
    python3 2026-12-01_迷宫寻路器.py
进入后按提示输入命令：

    look          看地图（@ 是你，S 起点，G 终点）
    w / a / s / d 上 / 左 / 下 / 右走一步
    hint          让系统告诉你「下一步该往哪走」（用最优路径指路）
    opt           直接公布最优总代价与路线（本关封顶 10 分）
    restart       回到起点，代价清零
    next          下一关
    status        看当前代价、步数、最优值差多少
    help          再看一遍帮助
    q             退出

【计分（每关 25 分）】
    代价 = 最优            → 25 分
    ≤ 最优 × 1.15          → 20 分
    ≤ 最优 × 1.40          → 12 分
    更差                   → 5 分
    用过 opt 看答案        → 本关封顶 10 分

【自检】
    python3 2026-12-01_迷宫寻路器.py --check

【实现说明】
    最优路径用 Dijkstra：以「进入格子的代价」为边权，用 heapq 做优先队列。
"""
import sys
import heapq

WALL = "#"
START = "S"
GOAL = "G"
STEP_COST = {".": 1, "~": 3, "^": 6, START: 1, GOAL: 1}

MOVES = {"w": (-1, 0), "a": (0, -1), "s": (1, 0), "d": (0, 1)}
ARROW = {(-1, 0): "上", (0, -1): "左", (1, 0): "下", (0, 1): "右"}

LEVELS = [
    {
        "name": "后院小径",
        "grid": [
            "#########",
            "#S..~~..#",
            "#.##..#.#",
            "#....#..#",
            "#.~~.#..#",
            "#....#.G#",
            "#########",
        ],
    },
    {
        "name": "菜地泥泞",
        "grid": [
            "#############",
            "#S...~~~...G#",
            "#.#.#.#.#.#.#",
            "#...~...~...#",
            "#.#.#.#.#.#.#",
            "#~~~...~~~..#",
            "#.#.#.#.#.#.#",
            "#.....~.....#",
            "#############",
        ],
    },
    {
        "name": "山坡陡道",
        "grid": [
            "###############",
            "#S..^..~~~...G#",
            "#.#^#.#.#.#.#.#",
            "#..^..~..^....#",
            "#.#^#.#.#^#.#.#",
            "#~~~..^..^..~~#",
            "#.#.#.#.#^#.#.#",
            "#..^..~..^....#",
            "#.#^#.#.#.#.#.#",
            "#.....~~~.....#",
            "###############",
        ],
    },
    {
        "name": "全城配送",
        "grid": [
            "#################",
            "#S....~~..^^....#",
            "#.##.#..#..#.##.#",
            "#..~.#.~~.#..#.G#",
            "#.#~.#.^#.#..#..#",
            "#.#~~~.^#.~~.#..#",
            "#.#.#..#.^#..#..#",
            "#...#..#.^#.~~..#",
            "#.###..#.^#..#..#",
            "#......~~^...~~.#",
            "#################",
        ],
    },
]


# ---------------------------------------------------------------- 地图与寻路


def parse_level(level):
    grid = [list(r) for r in level["grid"]]
    start = goal = None
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == START:
                start = (y, x)
            elif ch == GOAL:
                goal = (y, x)
    return grid, start, goal


def passable(grid, y, x):
    return 0 <= y < len(grid) and 0 <= x < len(grid[0]) and grid[y][x] != WALL


def entry_cost(grid, y, x):
    return STEP_COST.get(grid[y][x], 1)


def dijkstra(grid, start):
    """返回 (dist 字典, prev 字典)，dist 为从 start 出发、按进入格计费的累计代价。"""
    dist = {start: 0}
    prev = {start: None}
    pq = [(0, start)]
    while pq:
        d, (y, x) = heapq.heappop(pq)
        if d > dist.get((y, x), float("inf")):
            continue
        for dy, dx in MOVES.values():
            ny, nx = y + dy, x + dx
            if not passable(grid, ny, nx):
                continue
            nd = d + entry_cost(grid, ny, nx)
            if nd < dist.get((ny, nx), float("inf")):
                dist[(ny, nx)] = nd
                prev[(ny, nx)] = (y, x)
                heapq.heappush(pq, (nd, (ny, nx)))
    return dist, prev


def build_path(prev, start, goal):
    if goal not in prev:
        return None
    path = []
    cur = goal
    while cur is not None:
        path.append(cur)
        cur = prev[cur]
    path.reverse()
    if not path or path[0] != start:
        return None
    return path


def next_step_toward(grid, cur, goal):
    """从 cur 出发，返回最优路线的第一步方向（'w'/'a'/'s'/'d'）。"""
    dist, prev = dijkstra(grid, cur)
    if goal not in dist:
        return None
    path = build_path(prev, cur, goal)
    if not path or len(path) < 2:
        return None
    dy = path[1][0] - cur[0]
    dx = path[1][1] - cur[1]
    for key, delta in MOVES.items():
        if delta == (dy, dx):
            return key
    return None


def route_text(path):
    if not path:
        return ""
    out = []
    for i in range(1, len(path)):
        dy = path[i][0] - path[i - 1][0]
        dx = path[i][1] - path[i - 1][1]
        out.append(ARROW[(dy, dx)])
    # 压缩连续同向
    packed = []
    for s in out:
        if packed and packed[-1][0] == s:
            packed[-1][1] += 1
        else:
            packed.append([s, 1])
    return " ".join("{}{}".format(s, n) for s, n in packed)


def draw_grid(grid, pos, path=None):
    marks = set(path or [])
    for y, row in enumerate(grid):
        line = []
        for x, ch in enumerate(row):
            if pos == (y, x):
                line.append("@")
            elif (y, x) in marks and ch in (".", "~", "^"):
                line.append("*")
            else:
                line.append(ch)
        print("     " + "".join(line))
    print()


# ---------------------------------------------------------------- 游戏主循环

INTRO = """\
============================================================
  迷宫寻路器 · Dijkstra                （输入 help 看命令）
============================================================
从 S 走到 G。草地 . 耗 1，泥地 ~ 耗 3，陡坡 ^ 耗 6，墙 # 不可走。
每走一步，把踩进去那格的代价记进账。总代价越低越好。
"""


def play(levels=LEVELS):
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    print(INTRO)
    total = 0
    idx = 0
    finished = [False] * len(levels)

    while idx < len(levels):
        level = levels[idx]
        grid, start, goal = parse_level(level)
        dist, prev = dijkstra(grid, start)
        opt_cost = dist.get(goal)
        opt_path = build_path(prev, start, goal)
        pos = start
        cost = 0
        steps = 0
        used_opt = False
        used_hint = 0
        scored = False

        print("=" * 62)
        print("  第 {}/{} 关：{}".format(idx + 1, len(levels), level["name"]))
        print("=" * 62)
        draw_grid(grid, pos)

        while True:
            if pos == goal and not scored:
                pts = 25
                if opt_cost:
                    ratio = cost / float(opt_cost)
                    pts = 25 if ratio <= 1.0 + 1e-9 else 20 if ratio <= 1.15 else 12 if ratio <= 1.40 else 5
                if used_opt:
                    pts = min(pts, 10)
                total += pts
                scored = True
                finished[idx] = True
                print("   到达 G！你的总代价 {}，最优 {}，走了 {} 步。".format(cost, opt_cost, steps))
                print("   本关得分：{}（累计 {}）".format(pts, total))
                print("   最优路线示范：" + route_text(opt_path))
                print("   输入 next 进入下一关。")

            try:
                raw = input("走位 > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n收工，明天再送。")
                return total
            if not raw:
                continue
            cmd = raw.lower()
            if len(cmd) > 1 and all(c in "wasd" for c in cmd):
                keys = list(cmd)
            else:
                keys = [cmd]

            if cmd in ("q", "quit", "exit"):
                print("收工，明天再送。")
                return total

            elif cmd in ("help", "h", "?"):
                print("""
   look            重新画地图
   w/a/s/d         上/左/下/右走一步（可一次输入 wasd 连走）
   hint            提示下一步该往哪走
   opt             公布最优总代价与路线（本关封顶 10 分）
   restart         回到起点
   status          当前代价 / 步数 / 与最优差距
   next            下一关
   q               退出
""")
                continue

            elif cmd == "look":
                draw_grid(grid, pos)
                continue

            elif cmd == "status":
                gap = (cost - opt_cost) if opt_cost else 0
                print("   位置 {}，已走 {} 步，累计代价 {}；理论最优 {}（差 {}）。".format(
                    pos, steps, cost, opt_cost, gap))
                continue

            elif cmd == "restart":
                pos, cost, steps, scored = start, 0, 0, False
                print("   已回到起点 S，代价清零。")
                draw_grid(grid, pos)
                continue

            elif cmd == "hint":
                if pos == goal:
                    print("   已经到啦，不用再走了。")
                    continue
                key = next_step_toward(grid, pos, goal)
                if not key:
                    print("   这里到不了 G —— 得先 restart 重来。")
                    continue
                used_hint += 1
                print("   建议向【{}】走（{}）。从当前位置算，最优还要 {} 代价。".format(
                    ARROW[MOVES[key]], key, dijkstra(grid, pos)[0].get(goal, -1)))
                continue

            elif cmd == "opt":
                if not used_opt:
                    used_opt = True
                    print("   你请求了答案，本关最高只能拿 10 分。")
                print("   最优总代价：{}，路线：{}".format(opt_cost, route_text(opt_path)))
                continue

            elif cmd == "next":
                if not scored:
                    print("   还没到 G 呢。")
                    continue
                idx += 1
                break

            else:
                moved_any = False
                for k in keys:
                    if k not in MOVES:
                        print("   没听懂「{}」，输入 help。".format(raw))
                        break
                    if pos == goal:
                        print("   已经到 G 了，输入 next 继续。")
                        break
                    dy, dx = MOVES[k]
                    ny, nx = pos[0] + dy, pos[1] + dx
                    if not passable(grid, ny, nx):
                        print("   那边是墙（{}），走不过去。".format(grid[ny][nx] if 0 <= ny < len(grid) and 0 <= nx < len(grid[0]) else "界外"))
                        break
                    pos = (ny, nx)
                    cost += entry_cost(grid, ny, nx)
                    steps += 1
                    moved_any = True
                if moved_any:
                    print("   位置 {}，代价 {}，步数 {}。".format(pos, cost, steps))
                    draw_grid(grid, pos)

    print("=" * 62)
    print("  四关走完，总分 {} / {}。".format(total, 25 * len(levels)))
    print("  Dijkstra 每次只问一句：到这一格，最省的走法是多少？")
    print("=" * 62)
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

    # 小型手算地图
    g = [list("#####"), list("#S.G#"), list("#####")]
    grid, s, goal = g, (1, 1), (1, 3)
    chk(passable(grid, 1, 1) and not passable(grid, 0, 0), "可走判定正确")
    chk(entry_cost(grid, 1, 3) == 1, "普通格代价 1")
    d, p = dijkstra(grid, s)
    chk(d[goal] == 2, "直走两格代价 = 2")
    chk(build_path(p, s, goal) == [(1, 1), (1, 2), (1, 3)], "路径重建正确")

    # 泥地绕路 vs 直穿：绕路更省
    g2 = [list("#######"), list("#S~~~G#"), list("#.....#"), list("#######")]
    d2, p2 = dijkstra(g2, (1, 1))
    chk(d2[(1, 5)] == 1 + 1 + 3 + 1, "绕开泥地：下1 + 右3 + 上1 = 6")
    path2 = build_path(p2, (1, 1), (1, 5))
    chk(path2 and all(g2[y][x] != "~" for y, x in path2[1:-1]), "最优路径避开全部泥地")

    # 不可达
    g3 = [list("#####"), list("#S#G#"), list("#####")]
    d3, _ = dijkstra(g3, (1, 1))
    chk((1, 3) not in d3, "被墙隔断时不可达")
    chk(build_path({(1, 1): None}, (1, 1), (1, 3)) is None, "不可达时路径为 None")

    # 每一步提示都在最优路径上
    lv = LEVELS[1]
    grid1, s1, g1 = parse_level(lv)
    dist1, prev1 = dijkstra(grid1, s1)
    path1 = build_path(prev1, s1, g1)
    chk(path1 is not None, "第2关可解")
    cur = s1
    walked = 0
    while cur != g1:
        key = next_step_toward(grid1, cur, g1)
        if key is None:
            break
        dy, dx = MOVES[key]
        cur = (cur[0] + dy, cur[1] + dx)
        walked += 1
        if walked > 500:
            break
    chk(cur == g1, "一路跟着 hint 能走到 G")
    chk(walked + 1 == len(path1), "hint 走出的步数 = 最优路径长度")

    # 关卡结构
    for i, lv2 in enumerate(LEVELS):
        grid2, s2, g2 = parse_level(lv2)
        rows = len(grid2)
        cols = len(grid2[0])
        chk(all(len(r) == cols for r in lv2["grid"]), "第{}关 每行等宽".format(i + 1))
        chk(sum(r.count(START) for r in lv2["grid"]) == 1, "第{}关 只有一个 S".format(i + 1))
        chk(sum(r.count(GOAL) for r in lv2["grid"]) == 1, "第{}关 只有一个 G".format(i + 1))
        chk(s2 is not None and g2 is not None, "第{}关 起点终点可解析".format(i + 1))
        chk(all(set(r) <= set("#.~^SG") for r in lv2["grid"]), "第{}关 字符集合合法".format(i + 1))
        dd, pp = dijkstra(grid2, s2)
        chk(g2 in dd and build_path(pp, s2, g2) is not None, "第{}关 最优路存在".format(i + 1))
        pth = build_path(pp, s2, g2)
        manual = sum(entry_cost(grid2, y, x) for y, x in pth[1:])
        chk(manual == dd[g2], "第{}关 路径累加代价 = Dijkstra 值".format(i + 1))
        chk(all(grid2[pth[k][0]][pth[k][1]] != WALL for k in range(len(pth))), "第{}关 最优路不穿墙".format(i + 1))
        chk(rows >= 5 and cols >= 7, "第{}关 地图尺寸合理".format(i + 1))

    # 单步移动与代价累计（模拟玩家按键）
    grid4, s4, g4 = parse_level(LEVELS[0])
    pos = s4
    cost = 0
    for k in "dddddd":
        dy, dx = MOVES[k]
        if passable(grid4, pos[0] + dy, pos[1] + dx):
            pos = (pos[0] + dy, pos[1] + dx)
            cost += entry_cost(grid4, *pos)
    dist4, _ = dijkstra(grid4, s4)
    chk(cost == dist4.get(pos), "玩家走出来的代价与最短路值一致（沿最优方向走）")

    # 计分档位
    optc = 100.0
    def sc(c):
        r = c / optc
        return 25 if r <= 1.0 + 1e-9 else 20 if r <= 1.15 else 12 if r <= 1.40 else 5
    chk(sc(100) == 25 and sc(114) == 20 and sc(130) == 12 and sc(200) == 5, "四档计分边界正确")

    print()
    print("{} 项 OK，{} 项 FAIL".format(ok, fail))
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if self_check() else 1)
    play()
