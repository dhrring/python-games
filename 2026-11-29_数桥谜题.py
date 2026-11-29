# -*- coding: utf-8 -*-
"""
数桥谜题 —— Hashi（桥）逻辑谜题终端版

【玩法简介】
棋盘上散布着一圈带数字的小岛（用字母 A、B、C… 标出，数字是它的「桥数需求」）。
你要在水平或垂直方向把岛与岛之间架桥，规则只有四条：

  1. 桥只能水平或垂直，两端都必须是岛，中间不能夹着别的岛；
  2. 一对岛之间最多 2 座桥（画成双线即 2 座）；
  3. 每座岛的桥数必须**正好等于**它的数字；
  4. 所有岛最后必须连成一片（不能分成几块），且桥与桥不能交叉。

把每座岛的需求都填满、全部连通即过关。每关的谜题由程序生成并经过
求解器验证——**保证有且只有唯一解**。

【命令】
  AB        … 在 A、B 两岛之间架 1 座桥（也可写成 A B）
  AB 2      … 架 2 座桥（写 AB 0 则拆掉这对岛之间的桥）
  need      … 显示每座岛还差几座桥
  undo      … 撤销上一步
  hint      … 在一条正确的边上自动架桥（-5 分，可用 3 次/关）
  reset     … 清空重来本关
  help      … 显示本说明
  空行      … 重画棋盘
  q         … 退出

【计分】5 关，每关 20 分，用一次提示扣 5 分。

【运行】
  python3 2026-11-29_数桥谜题.py          正常游玩
  python3 2026-11-29_数桥谜题.py --check  运行内置自检
"""

import itertools
import random
import sys

# ---------------------------------------------------------------- 谜题结构
def build_edges(islands):
    """返回 (可连边列表, 交叉关系表)。

     可连边：同处一行或一列、且中间没有别的岛。
     交叉：一条横桥与一条竖桥在内部相交（Hashi 不允许）。
    """
    labs = sorted(islands)
    edges = []
    for a, b in itertools.combinations(labs, 2):
        (r1, c1), (r2, c2) = islands[a], islands[b]
        if r1 == r2 and c1 != c2:
            lo, hi = min(c1, c2), max(c1, c2)
            if any(islands[k][0] == r1 and lo < islands[k][1] < hi for k in labs):
                continue
            edges.append((a, b))
        elif c1 == c2 and r1 != r2:
            lo, hi = min(r1, r2), max(r1, r2)
            if any(islands[k][1] == c1 and lo < islands[k][0] < hi for k in labs):
                continue
            edges.append((a, b))
    cross = {}
    for e1 in edges:
        (r1, c1), (r2, c2) = islands[e1[0]], islands[e1[1]]
        horiz = (r1 == r2)
        for e2 in edges:
            if e1 == e2:
                continue
            (r3, c3), (r4, c4) = islands[e2[0]], islands[e2[1]]
            if (r3 == r4) == horiz:
                continue
            if horiz:                        # e1 横，e2 竖
                rh, cl, cr = r1, min(c1, c2), max(c1, c2)
                cv, rlo, rhi = c3, min(r3, r4), max(r3, r4)
            else:                            # e1 竖，e2 横
                rh, cl, cr = r3, min(c3, c4), max(c3, c4)
                cv, rlo, rhi = c1, min(r1, r2), max(r1, r2)
            if cl < cv < cr and rlo < rh < rhi:
                cross.setdefault(e1, set()).add(e2)
                cross.setdefault(e2, set()).add(e1)
    return edges, cross


def solve(islands, need, edges, cross, limit=2):
    """回溯求解，返回解列表（每个解是 {边: 桥数}，只含 >0 的边）。"""
    labs = sorted(islands)
    idx = {e: i for i, e in enumerate(edges)}
    adj = {k: [] for k in labs}
    for i, (a, b) in enumerate(edges):
        adj[a].append(i)
        adj[b].append(i)
    order = sorted(range(len(edges)), key=lambda i: min(need[edges[i][0]], need[edges[i][1]]))
    assign = [0] * len(edges)
    deg = {k: 0 for k in labs}
    sols = []

    def connected():
        parent = {k: k for k in labs}

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x

        for i, (a, b) in enumerate(edges):
            if assign[i] > 0:
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[ra] = rb
        return len({find(k) for k in labs}) == 1

    def dfs(pos):
        if len(sols) >= limit:
            return
        if pos == len(order):
            if all(deg[k] == need[k] for k in labs) and connected():
                sols.append({edges[i]: assign[i] for i in range(len(edges)) if assign[i] > 0})
            return
        i = order[pos]
        a, b = edges[i]
        for x in (a, b):
            rest = need[x] - deg[x]
            if rest < 0:
                return
            cap = sum(2 for j in adj[x] if j not in order[:pos])
            if rest > cap:
                return
        for cnt in (2, 1, 0):
            if deg[a] + cnt > need[a] or deg[b] + cnt > need[b]:
                continue
            if cnt > 0 and any(assign[idx[e2]] > 0 for e2 in cross.get((a, b), ())):
                continue
            assign[i] = cnt
            deg[a] += cnt
            deg[b] += cnt
            dfs(pos + 1)
            assign[i] = 0
            deg[a] -= cnt
            deg[b] -= cnt

    dfs(0)
    return sols


def generate(n, rng, tries=400):
    """按格点布局随机生成一个「唯一解」的谜题。返回 (islands, need, edges, cross, solution)。"""
    for _ in range(tries):
        krow = rng.choice([2, 3])
        kcol = rng.choice([2, 3, 4])
        if krow * kcol < n or n < krow + kcol - 1:
            continue
        rows = sorted(rng.sample(range(0, 8), krow))
        cols = sorted(rng.sample(range(0, 9), kcol))
        if any(rows[i + 1] - rows[i] < 2 for i in range(krow - 1)):
            continue
        if any(cols[i + 1] - cols[i] < 2 for i in range(kcol - 1)):
            continue
        cells = [(r, c) for r in rows for c in cols]
        pos = rng.sample(cells, n)
        islands = {chr(65 + i): pos[i] for i in range(n)}
        edges, cross = build_edges(islands)
        labs = sorted(islands)
        if len(edges) < n:
            continue
        # 先按随机生成树保证连通
        parent = {k: k for k in labs}

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x

        shuffled = edges[:]
        rng.shuffle(shuffled)
        tree = []
        for e in shuffled:
            ra, rb = find(e[0]), find(e[1])
            if ra != rb:
                parent[ra] = rb
                tree.append(e)
        if len(tree) != n - 1:
            continue
        need = {k: 0 for k in labs}
        bridges = {}
        for e in tree:
            bridges[e] = 1
            need[e[0]] += 1
            need[e[1]] += 1
        # 再加一些桥提高约束（更容易唯一）
        extra = rng.randint(1, n)
        guard = 0
        while extra > 0 and guard < 60:
            guard += 1
            e = rng.choice(edges)
            a, b = e
            if bridges.get(e, 0) >= 2:
                continue
            add = 1 if bridges.get(e, 0) == 1 else rng.choice([1, 1, 2])
            if need[a] + add > 7 or need[b] + add > 7:
                continue
            if any(bridges.get(e2, 0) > 0 for e2 in cross.get(e, ())):
                continue
            bridges[e] = bridges.get(e, 0) + add
            need[a] += add
            need[b] += add
            extra -= 1
        if max(need.values()) > 7 or min(need.values()) < 1:
            continue
        sols = solve(islands, need, edges, cross, 2)
        if len(sols) != 1 or sols[0] != bridges:
            continue
        return islands, need, edges, cross, bridges
    return None


# ---------------------------------------------------------------- 显示
def draw(islands, bridges, height, width):
    """把岛屿与桥画成字符画：每行一座岛位，每个岛位占 3 列。"""
    h = height
    w = width * 3
    canvas = [[" "] * w for _ in range(h)]
    for (a, b), cnt in bridges.items():
        p1, p2 = islands[a], islands[b]
        if cnt <= 0:
            continue
        if p1[0] == p2[0]:                       # 横桥
            row = p1[0]
            lo, hi = sorted((p1[1], p2[1]))
            for x in range(lo * 3 + 1, hi * 3):
                canvas[row][x] = "─" if cnt == 1 else "═"
        else:                                    # 竖桥
            col = p1[1]
            top, bot = sorted((p1[0], p2[0]))
            for y in range(top + 1, bot):
                if cnt == 1:
                    canvas[y][col * 3] = "│"
                else:
                    left = col * 3 - 1 if col > 0 else col * 3
                    right = col * 3 + 1 if col * 3 + 1 < w else col * 3
                    canvas[y][left] = "║"
                    canvas[y][right] = "║"
    for lab, (r, c) in islands.items():
        canvas[r][c * 3] = lab
    return "\n".join("".join(row).rstrip() for row in canvas)


def span(islands):
    return (max(r for r, c in islands.values()) + 1, max(c for r, c in islands.values()) + 1)


class Puzzle:
    def __init__(self, islands, need, edges, cross, solution, name):
        self.islands = islands
        self.need = need
        self.edges = edges
        self.cross = cross
        self.solution = solution
        self.name = name
        self.height, self.width = span(islands)
        self.reset()

    def reset(self):
        self.bridges = {}
        self.history = []
        self.hints_used = 0

    def degree(self, lab):
        d = 0
        for (a, b), cnt in self.bridges.items():
            if a == lab or b == lab:
                d += cnt
        return d

    def connected(self):
        labs = sorted(self.islands)
        parent = {k: k for k in labs}

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x

        for (a, b), cnt in self.bridges.items():
            if cnt > 0:
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[ra] = rb
        return len({find(k) for k in labs}) == 1

    def solved(self):
        return all(self.degree(k) == self.need[k] for k in self.islands) and self.connected()

    def set_bridge(self, a, b, cnt):
        """设置桥数，返回 (ok, 消息)。"""
        e = tuple(sorted((a, b)))
        if e not in [tuple(sorted(x)) for x in self.edges]:
            return False, "%s 与 %s 之间不能架桥（不在同行/同列，或中间夹着别的岛）。" % (a, b)
        if cnt not in (0, 1, 2):
            return False, "桥数只能是 0、1、2。"
        old = self.bridges.get(e, 0)
        if cnt == old:
            return False, "%s-%s 现在本来就是 %d 座桥。" % (a, b, old)
        total = {}
        for k in (a, b):
            total[k] = self.degree(k) - (old if e in self.bridges else 0) + cnt
        for k in (a, b):
            if total[k] > self.need[k]:
                return False, "%s 只需要 %d 座桥，这样会变成 %d 座，超了。" % (k, self.need[k], total[k])
        if cnt > 0:
            for e2 in self.cross.get(e, ()):
                if self.bridges.get(tuple(sorted(e2)), 0) > 0:
                    return False, "%s-%s 的桥会和 %s-%s 的桥交叉，不允许。" % (a, b, e2[0], e2[1])
        self.history.append((dict(self.bridges),))
        if cnt == 0:
            self.bridges.pop(e, None)
        else:
            self.bridges[e] = cnt
        return True, "%s-%s 现在 %d 座桥。" % (a, b, cnt)

    def undo(self):
        if not self.history:
            return False
        self.bridges = self.history.pop()[0]
        return True

    def remaining(self):
        return {k: self.need[k] - self.degree(k) for k in self.islands}

    def hint(self):
        """在一条与正解不符的边上架桥，返回该边或 None。"""
        for e, cnt in self.solution.items():
            if self.bridges.get(e, 0) != cnt:
                self.set_bridge(e[0], e[1], cnt)
                self.hints_used += 1
                self.history = self.history[:-1]  # 提示不计入撤销
                return "%s-%s → %d 座桥" % (e[0], e[1], cnt)
        return None


def legend(p):
    parts = []
    rem = p.remaining()
    for k in sorted(p.islands):
        parts.append("%s=%d%s" % (k, p.need[k], "" if rem[k] == 0 else "(还差%d)" % rem[k]))
    return "  ".join(parts)


HELP = """【规则速记】
  · 桥只能横/竖，两端是岛，中间不许夹岛
  · 一对岛最多 2 座桥（双线表示 2 座）
  · 每座岛的桥数必须正好等于它的数字
  · 全岛必须连成一片，桥不许交叉

【命令】
  AB      在 A、B 之间架 1 座桥（A B 也行）
  AB 2    架 2 座桥；AB 0 拆掉这条桥
  need    显示每座岛还差几座
  undo    撤销上一步      hint  自动架一条正确的桥（-5 分）
  reset   清空重来        空行  重画棋盘        q  退出"""


def show(p, out):
    out("")
    out("=" * 64)
    out("%s" % p.name)
    out("=" * 64)
    out(draw(p.islands, p.bridges, p.height, p.width))
    out("")
    out(legend(p))
    out("已架 %d 对桥（本关共有 %d 条可连边）" % (len(p.bridges), len(p.edges)) if p.bridges
        else "还没有架桥（共 %d 条可连边）" % len(p.edges))
    if p.solved():
        out("全部连通且需求已满 —— 过关！")


def parse_cmd(line, islands):
    """解析一行指令，返回 (a, b, cnt) 或 None（空）或 False（看不懂）。"""
    toks = line.split()
    if not toks:
        return None

    def pair(a, b):
        if len(a) == 1 and len(b) == 1 and a in islands and b in islands and a != b:
            return True
        return False

    if len(toks) == 1:
        raw = toks[0].upper()
        if len(raw) == 2 and pair(raw[0], raw[1]):
            return (raw[0], raw[1], 1)
        if len(raw) == 3 and raw[2].isdigit() and pair(raw[0], raw[1]):
            return (raw[0], raw[1], int(raw[2]))
        return False
    if len(toks) == 2:
        a, b = toks[0].upper(), toks[1].upper()
        if pair(a, b):
            return (a, b, 1)
        if len(a) == 2 and b.isdigit() and pair(a[0], a[1]):
            return (a[0], a[1], int(b))
        return False
    if len(toks) == 3:
        a, b, c = toks[0].upper(), toks[1].upper(), toks[2]
        if pair(a, b) and c.isdigit():
            return (a, b, int(c))
    return False


def play_level(idx, p, out, ask):
    score = 20
    show(p, out)
    while True:
        if p.solved():
            score = max(0, score)
            out("★ 过关！本关得分 %d" % score)
            return score
        raw = ask("指令 > ")
        if raw is None or raw.strip().lower() == "q":
            return None
        line = raw.strip()
        low = line.lower()
        if low == "":
            show(p, out)
            continue
        if low == "help":
            out(HELP)
            continue
        if low == "need":
            out(legend(p))
            continue
        if low == "undo":
            out("已撤销上一步。" if p.undo() else "没有可撤销的操作。")
            show(p, out)
            continue
        if low == "reset":
            p.reset()
            out("已清空本关所有桥（提示扣分保留）。")
            show(p, out)
            continue
        if low == "hint":
            if p.hints_used >= 3:
                out("本关提示已用完（3 次）。")
            else:
                got = p.hint()
                score -= 5
                if got is None:
                    out("本关的桥都已经架好了，无需提示。")
                    score += 5
                else:
                    out("提示：%s（本关可得 %d 分）" % (got, max(0, score)))
                show(p, out)
                continue

        parsed = parse_cmd(line, p.islands)
        if parsed is False:
            out("看不懂这条指令，可用：AB、AB 2、need、undo、hint、reset、help、q")
            continue
        if parsed is None:
            continue
        a, b, cnt = parsed
        ok, msg = p.set_bridge(a, b, cnt)
        out(msg)
        if ok:
            show(p, out)


LEVELS = [
    ("第一关 · 五岛初桥", 5),
    ("第二关 · 六岛连环", 6),
    ("第三关 · 七岛纵横", 7),
    ("第四关 · 八岛迷宫", 8),
    ("第五关 · 九岛总桥", 9),
]


def build_levels(seed=20261129):
    rng = random.Random(seed)
    puzzles = []
    for name, n in LEVELS:
        data = None
        for _ in range(400):
            data = generate(n, rng)
            if data:
                break
        if not data:
            return None
        islands, need, edges, cross, sol = data
        puzzles.append(Puzzle(islands, need, edges, cross, sol, name))
    return puzzles


def main(argv):
    def out(s=""):
        print(s)

    def ask(prompt):
        try:
            return input(prompt)
        except EOFError:
            return None

    out("╭" + "─" * 62 + "╮")
    out("  数桥谜题 Hashi · 把岛用桥连成一片")
    out("  每座岛的桥数必须正好等于它的数字，全岛连通即过关。")
    out("  输入 help 看规则与命令，q 退出。")
    out("╰" + "─" * 62 + "╯")

    puzzles = build_levels()
    if not puzzles:
        out("谜题生成失败，请重试。")
        return 1
    total = 0
    for i, p in enumerate(puzzles, 1):
        score = play_level(i, p, out, ask)
        if score is None:
            out("")
            out("已退出，累计得分 %d 分。" % total)
            return 0
        total += score
        out("累计：%d / %d" % (total, 20 * i))

    out("")
    out("=" * 64)
    if total >= 90:
        rank = "桥梁工程师 —— 一眼看穿需求组合"
    elif total >= 70:
        rank = "熟练画桥人 —— 偶尔需要提示也无妨"
    elif total >= 45:
        rank = "学徒 —— 先把「需求恰好」当成硬约束"
    else:
        rank = "起步 —— 记得先架树状骨架，再补双桥"
    out("五关全部结束，总分 %d / 100" % total)
    out("评级：%s" % rank)
    return 0


# ---------------------------------------------------------------- 自检
def check():
    ok = True

    def case(name, got, want):
        nonlocal ok
        good = got == want
        ok = ok and good
        print("%s %s（实际 %r，期望 %r）" % ("[OK]  " if good else "[FAIL]", name, got, want))

    # 1. 连边规则：中间夹岛不成边
    isl = {"A": (0, 0), "B": (0, 2), "C": (0, 4)}
    edges, _ = build_edges(isl)
    case("同行夹岛不成边", ("A", "C") in edges, False)
    case("相邻两岛成边", ("A", "B") in edges and ("B", "C") in edges, True)
    isl2 = {"A": (0, 0), "B": (2, 0), "C": (0, 3)}
    edges2, _ = build_edges(isl2)
    case("斜向不成边", ("B", "C") in edges2, False)

    # 2. 求解器：方形四岛 2,2,2,2 至少两个解（说明它在枚举而非只找一个）
    sq = {"A": (0, 0), "B": (0, 3), "C": (3, 0), "D": (3, 3)}
    need = {k: 2 for k in sq}
    e, cr = build_edges(sq)
    sols = solve(sq, need, e, cr, 2)
    one = {("A", "B"): 1, ("A", "C"): 1, ("B", "D"): 1, ("C", "D"): 1}
    case("方形唯一连通解（排除两两成双的分块解）", sols, [one])
    tp = Puzzle(sq, need, e, cr, one, "T")
    tp.bridges = dict(one)
    case("四条单桥方案连通", tp.connected(), True)
    tp.bridges = {("A", "B"): 2, ("C", "D"): 2}
    case("两两成双方案不连通", tp.connected(), False)

    # 3. 交叉规则：X 形四岛唯一可能解被交叉禁止，故 0 解
    xs = {"A": (1, 0), "B": (1, 4), "C": (0, 2), "D": (2, 2)}
    n1 = {k: 1 for k in xs}
    e2, cr2 = build_edges(xs)
    case("交叉桥被判无解", len(solve(xs, n1, e2, cr2, 2)), 0)

    # 4. 简单唯一解：两岛各需 1
    two = {"A": (0, 0), "B": (0, 3)}
    n2 = {"A": 1, "B": 1}
    e3, cr3 = build_edges(two)
    case("两岛唯一解", solve(two, n2, e3, cr3, 2), [{("A", "B"): 1}])

    # 5. 生成关卡：唯一解、与存储解一致、连通、无交叉
    puzzles = build_levels()
    case("生成五关", puzzles is not None and len(puzzles), 5)
    if puzzles:
        for p in puzzles:
            sols = solve(p.islands, p.need, p.edges, p.cross, 2)
            case("%s 唯一解" % p.name, len(sols), 1)
            case("%s 解与存档一致" % p.name, sols[0], p.solution)
            case("%s 需求与解吻合" % p.name,
                 all(sum(c for (a, b), c in p.solution.items() if k in (a, b)) == p.need[k] for k in p.islands), True)
            case("%s 无交叉" % p.name,
                 all(p.solution.get(e, 0) == 0 or p.solution.get(e2, 0) == 0
                     for e in p.solution for e2 in p.cross.get(e, ())), True)
            t = Puzzle(p.islands, p.need, p.edges, p.cross, p.solution, p.name)
            t.bridges = dict(p.solution)
            case("%s 存档解可判胜" % p.name, t.solved(), True)

    # 6. 显示：岛屿字母落在画布正确位置，双桥显示为双线
    t = Puzzle({"A": (0, 0), "B": (0, 2), "C": (2, 0)}, {"A": 2, "B": 2, "C": 2},
               [("A", "B"), ("A", "C"), ("B", "C")], {}, {("A", "B"): 2}, "T")
    t.bridges = {("A", "B"): 2}
    canvas = draw(t.islands, t.bridges, t.height, t.width)
    case("画布含 A", canvas.split("\n")[0].startswith("A"), True)
    case("双桥画双线", "═" in canvas, True)
    t.bridges = {("A", "B"): 1}
    case("单桥画单线", "─" in draw(t.islands, t.bridges, t.height, t.width), True)

    # 7. 规则交互
    case("超需求被拒", Puzzle({"A": (0, 0), "B": (0, 2)}, {"A": 1, "B": 1},
                             [("A", "B")], {}, {("A", "B"): 1}, "T").set_bridge("A", "B", 2)[0], False)
    t2 = Puzzle({"A": (0, 0), "B": (0, 2)}, {"A": 1, "B": 1}, [("A", "B")], {}, {("A", "B"): 1}, "T")
    case("非法边被拒", t2.set_bridge("A", "Z", 1)[0], False)
    case("合法架桥成功", t2.set_bridge("A", "B", 1)[0], True)
    case("架桥后判过关", t2.solved(), True)
    t2.set_bridge("A", "B", 0)
    case("拆桥后不过关", t2.solved(), False)
    case("撤销恢复", (t2.undo(), t2.bridges.get(("A", "B"))), (True, 1))

    # 8. 指令解析
    labs = {"A", "B", "C"}
    case("解析 AB", parse_cmd("AB", labs), ("A", "B", 1))
    case("解析 A B 2", parse_cmd("a b 2", labs), ("A", "B", 2))
    case("解析 AB2", parse_cmd("ab2", labs), ("A", "B", 2))
    case("未知岛", parse_cmd("AZ", labs), False)
    case("空指令", parse_cmd("   ", labs), None)

    # 9. 模拟游玩：按正解输入应满分过关
    if puzzles:
        p = puzzles[0]
        cmds = ["%s%s%d" % (e[0], e[1], c) for e, c in sorted(p.solution.items())]
        log = cmds[:]

        def fake_ask(prompt):
            return log.pop(0) if log else None

        got = play_level(1, p, lambda s="": None, fake_ask)
        case("按正解输入过关", got, 20)

        p.reset()
        log[:] = ["hint"] + cmds

        def fake_ask2(prompt):
            return log.pop(0) if log else None

        got = play_level(1, p, lambda s="": None, fake_ask2)
        case("用提示后仍可过关（扣 5 分）", got, 15)

        p.reset()
        log[:] = []

        def fake_ask3(prompt):
            return log.pop(0) if log else None

        case("EOF 退出返回 None", play_level(1, p, lambda s="": None, fake_ask3), None)

    # 10. 关卡配置
    case("五关难度递增", [n for _, n in LEVELS], [5, 6, 7, 8, 9])
    case("满分合计", 5 * 20, 100)

    print("")
    print("自检通过 ✅" if ok else "自检失败 ❌")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    try:
        sys.exit(main(sys.argv))
    except (EOFError, KeyboardInterrupt):
        print("\n已退出。")
    except BrokenPipeError:
        sys.stdout.close()
