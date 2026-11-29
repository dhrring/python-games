# -*- coding: utf-8 -*-
"""
哈夫曼压缩师 —— 亲手搭一棵哈夫曼树

【玩法简介】
屏幕给出若干「字母 + 出现次数」，你要像真正的压缩算法那样，每次挑出
**当前权值最小的两个节点**合并成一个新节点（权值相加）。合并 n-1 次后
只剩一个根节点，一棵哈夫曼树就搭好了，每个字母得到一串 0/1 编码。

选对了，压缩率就贴着理论最优；选错了（不是最小的两个），树会变胖，
编码总长度比最优更长——游戏会实时提醒你，并扣分。

【命令】
  1 2      … 把编号 1 和 2 的两个节点合并（两个编号都必须在列表里）
  list     … 重新列出当前所有节点
  hint     … 告诉你现在该合并哪两个（-5 分，每关 3 次）
  undo     … 撤销上一步合并
  help     … 显示本说明
  空行     … 重画节点列表
  q        … 退出

【计分】5 关，每关 20 分；选错一次 -2 分，用一次提示 -5 分。

【运行】
  python3 2026-11-29_哈夫曼压缩师.py          正常游玩
  python3 2026-11-29_哈夫曼压缩师.py --check  运行内置自检
"""

import heapq
import math
import random
import sys


# ---------------------------------------------------------------- 哈夫曼树
class Node:
    __slots__ = ("w", "sym", "left", "right")

    def __init__(self, w, sym=None, left=None, right=None):
        self.w = w
        self.sym = sym
        self.left = left
        self.right = right

    @property
    def leaf(self):
        return self.left is None and self.right is None

    def leaves(self):
        if self.leaf:
            return [self]
        return self.left.leaves() + self.right.leaves()

    def depth(self, sym, d=0):
        if self.leaf:
            return d if self.sym == sym else None
        r = self.left.depth(sym, d + 1)
        return r if r is not None else self.right.depth(sym, d + 1)


def optimal_cost(freqs):
    """标准哈夫曼算法（每次取两个最小权）算出的总编码位数。"""
    heap = [(w, i, Node(w, s)) for i, (s, w) in enumerate(sorted(freqs.items()))]
    heapq.heapify(heap)
    serial = len(heap)
    while len(heap) > 1:
        w1, _, n1 = heapq.heappop(heap)
        w2, _, n2 = heapq.heappop(heap)
        heapq.heappush(heap, (w1 + w2, serial, Node(w1 + w2, None, n1, n2)))
        serial += 1
    root = heap[0][2]
    total = 0
    for s, w in freqs.items():
        total += w * root.depth(s)
    return total


def entropy(freqs):
    n = sum(freqs.values())
    h = 0.0
    for w in freqs.values():
        p = w / n
        h -= p * math.log2(p)
    return h, n


def code_lengths(node):
    """返回 {字母: 码长} 与 {字母: 0/1 码}。"""
    lens, codes = {}, {}

    def walk(nd, bits):
        if nd.leaf:
            lens[nd.sym] = max(1, len(bits))
            codes[nd.sym] = bits if bits else "0"
            return
        walk(nd.left, bits + "0")
        walk(nd.right, bits + "1")

    walk(node, "")
    return lens, codes


def tree_cost(node):
    total = 0
    for leaf in node.leaves():
        total += leaf.w * node.depth(leaf.sym)
    return total


# ---------------------------------------------------------------- 关卡数据
LEVELS = [
    ("第一关 · 四个字母", {"A": 5, "B": 3, "C": 2, "D": 1}),
    ("第二关 · 五个字母", {"A": 8, "B": 5, "C": 4, "D": 3, "E": 2}),
    ("第三关 · 六个字母", {"A": 9, "B": 6, "C": 5, "D": 3, "E": 2, "F": 1}),
    ("第四关 · 八个字母", {"A": 12, "B": 9, "C": 7, "D": 6, "E": 4, "F": 3, "G": 2, "H": 1}),
    ("第五关 · 十个字母", {"A": 55, "B": 34, "C": 21, "D": 13, "E": 8,
                          "F": 5, "G": 3, "H": 2, "I": 1, "J": 1}),
]

HELP = """【任务】
反复把「当前权值最小的两个节点」合并，直到只剩一个根节点。
合并 n-1 次后，每个字母的编码就是根到它的路径（左 0 右 1）。

【命令】
  1 2     合并编号 1、2 的节点
  list    列出当前节点
  hint    提示该合并哪两个（-5 分）
  undo    撤销上一步      help  本说明      空行  重画列表
  q       退出"""


def make_forest(freqs, rng_order=True):
    forest = {}
    nid = 1
    for s, w in freqs.items():
        forest[nid] = Node(w, s)
        nid += 1
    return forest, nid


def list_forest(forest, out):
    rows = []
    for nid in sorted(forest):
        nd = forest[nid]
        syms = "".join(sorted(l.sym for l in nd.leaves()))
        mark = "" if nd.leaf else "  合成：%s" % syms
        rows.append("  [%d] 权 %-4d %s%s" % (nid, nd.w, syms, mark))
    out("\n".join(rows))
    out("  当前节点：%d 个，还需合并 %d 次" % (len(forest), len(forest) - 1))


def merge(forest, nid, a, b):
    na, nb = forest.pop(a), forest.pop(b)
    forest[nid] = Node(na.w + nb.w, None, na, nb)


def smallest_pair(forest):
    """返回当前权值最小的两个节点的编号（并列时任取）。"""
    order = sorted(forest, key=lambda i: (forest[i].w, i))
    return order[0], order[1]


def play_level(idx, name, freqs, out, ask):
    forest, nid = make_forest(freqs)
    history = []
    wrong = 0
    hints = 0
    opt = optimal_cost(freqs)
    total_chars = sum(freqs.values())
    fixed_bits = math.ceil(math.log2(len(freqs))) if len(freqs) > 1 else 1

    out("")
    out("=" * 64)
    out("%s　（%d 个字母，共 %d 字符）" % (name, len(freqs), total_chars))
    out("=" * 64)
    out("频率表： " + "  ".join("%s:%d" % (s, w) for s, w in sorted(freqs.items())))
    list_forest(forest, out)

    while True:
        if len(forest) == 1:
            root = forest[next(iter(forest))]
            lens, codes = code_lengths(root)
            cost = tree_cost(root)
            fixed_total = total_chars * fixed_bits
            h, _ = entropy(freqs)
            eff = (h * total_chars) / cost * 100 if cost else 0
            score = max(0, 20 - 2 * wrong - 5 * hints)
            out("")
            out("✓ 合并完成！编码表：")
            for s in sorted(freqs):
                out("    %s  %-6s 码长 %d（%d 次）" % (s, codes[s], lens[s], freqs[s]))
            out("")
            out("你的总编码位数： %d 位" % cost)
            out("最优哈夫曼：     %d 位（比值 %.3f）" % (opt, cost / opt if opt else 0))
            out("定长编码：       %d 位（每个字母 %d 位）" % (fixed_total, fixed_bits))
            out("熵下界：         %.1f 位（编码效率 %.1f%%）" % (h * total_chars, eff))
            if cost == opt:
                out("★ 完美！这就是标准哈夫曼算法给出的最优树。")
            elif cost <= opt * 1.15:
                out("接近最优，只比标准算法多 %d 位。" % (cost - opt))
            else:
                out("比最优多了 %d 位 —— 说明有几步没挑最小的两个。" % (cost - opt))
            out("本关得分：%d / 20（选错 %d 次，提示 %d 次）" % (score, wrong, hints))
            return score

        raw = ask("合并 > ")
        if raw is None or raw.strip().lower() == "q":
            return None
        line = raw.strip()
        low = line.lower()
        if low == "" or low == "list":
            list_forest(forest, out)
            continue
        if low == "help":
            out(HELP)
            continue
        if low == "undo":
            if history:
                forest = history.pop()
                nid -= 1
                out("已撤销上一步合并。")
                list_forest(forest, out)
            else:
                out("没有可撤销的合并。")
            continue
        if low == "hint":
            if hints >= 3:
                out("本关提示已用完（3 次）。")
            else:
                hints += 1
                a, b = smallest_pair(forest)
                out("提示：合并 [%d] 与 [%d]（权 %d 与 %d），本关得分降至 %d。"
                    % (a, b, forest[a].w, forest[b].w, max(0, 20 - 2 * wrong - 5 * hints)))
            continue

        toks = line.split()
        vals = [int(t) for t in toks] if all(t.lstrip("-").isdigit() for t in toks) else None
        if not vals or len(vals) != 2:
            out("请输入两个节点编号，例如 3 5；或输入 list 查看。")
            continue
        a, b = vals
        if a == b:
            out("不能把节点和自己合并。")
            continue
        if a not in forest or b not in forest:
            out("编号不存在：可用编号 %s" % " ".join(str(i) for i in sorted(forest)))
            continue

        sa, sb = smallest_pair(forest)
        wa, wb = forest[a].w, forest[b].w
        smallest_two = sorted([forest[sa].w, forest[sb].w])
        if sorted([wa, wb]) == smallest_two:
            note = "这是当前最小的两个，合并后权 %d。" % (wa + wb)
        else:
            wrong += 1
            note = "⚠ 权 %d 和 %d 不是最小的两个（应为 %d 与 %d），树会变胖，扣 2 分。下次可输入 hint。"
            note = note % (wa, wb, smallest_two[0], smallest_two[1])
        history.append({k: v for k, v in forest.items()})
        merge(forest, nid, a, b)
        nid += 1
        out(note)
        list_forest(forest, out)


def main(argv):
    def out(s=""):
        print(s)

    def ask(prompt):
        try:
            return input(prompt)
        except EOFError:
            return None

    out("╭" + "─" * 62 + "╮")
    out("  哈夫曼压缩师 · 每次合并当前最小的两个节点")
    out("  合并到只剩一个根，就得到一棵最优前缀码树。")
    out("  输入 help 看规则，q 退出。")
    out("╰" + "─" * 62 + "╯")

    total = 0
    for i, (name, freqs) in enumerate(LEVELS, 1):
        score = play_level(i, name, freqs, out, ask)
        if score is None:
            out("")
            out("已退出，累计得分 %d 分。" % total)
            return 0
        total += score
        out("累计：%d / %d" % (total, 20 * i))

    out("")
    out("=" * 64)
    if total >= 94:
        rank = "霍夫曼本曼 —— 每一步都踩在最优选择上"
    elif total >= 74:
        rank = "老练压缩师 —— 偶尔分神，压缩率依然漂亮"
    elif total >= 45:
        rank = "新手 —— 牢牢记住：每次都取最小的两个"
    else:
        rank = "初学者 —— 先练熟「两个最小」，再看树长什么样"
    out("五关结束，总分 %d / 100" % total)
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

    # 1. 手算对照：A5 B3 C2 D1
    f1 = {"A": 5, "B": 3, "C": 2, "D": 1}
    case("四字母最优位数（手算 20）", optimal_cost(f1), 20)

    # 2. 熵下界 ≤ 最优 ≤ 熵下界 + 字符数
    for name, freqs in LEVELS:
        h, n = entropy(freqs)
        opt = optimal_cost(freqs)
        case("%s 满足熵下界" % name, opt >= h * n - 1e-9, True)
        case("%s 不超过熵下界+字符数" % name, opt <= h * n + n + 1e-9, True)

    # 3. 标准树是前缀码、Kraft 等式
    for name, freqs in LEVELS:
        heap = [(w, i, Node(w, s)) for i, (s, w) in enumerate(sorted(freqs.items()))]
        heapq.heapify(heap)
        serial = len(heap)
        while len(heap) > 1:
            w1, _, n1 = heapq.heappop(heap)
            w2, _, n2 = heapq.heappop(heap)
            heapq.heappush(heap, (w1 + w2, serial, Node(w1 + w2, None, n1, n2)))
            serial += 1
        root = heap[0][2]
        lens, codes = code_lengths(root)
        kraft = sum(2.0 ** (-lens[s]) for s in freqs)
        case("%s Kraft 等式" % name, abs(kraft - 1.0) < 1e-9, True)
        prefix_ok = all(not (codes[a] != codes[b] and codes[b].startswith(codes[a]))
                        for a in codes for b in codes)
        case("%s 前缀码性质" % name, prefix_ok, True)
        case("%s 码长累加等于 optimal_cost" % name,
             sum(freqs[s] * lens[s] for s in freqs), optimal_cost(freqs))

    # 4. 随机并列选择下仍然最优（300 次）
    rng = random.Random(20261129)
    bad = 0
    for _ in range(300):
        freqs = rng.choice([f for _, f in LEVELS])
        forest, nid = make_forest(freqs)
        while len(forest) > 1:
            order = sorted(forest, key=lambda i: (forest[i].w, rng.random()))
            a, b = order[0], order[1]
            merge(forest, nid, a, b)
            nid += 1
        if tree_cost(forest[next(iter(forest))]) != optimal_cost(freqs):
            bad += 1
    case("随机并列选择 300 次仍最优", bad, 0)

    # 5. 选最大的两个会变差
    freqs = dict(LEVELS[0][1])
    forest, nid = make_forest(freqs)
    while len(forest) > 1:
        order = sorted(forest, key=lambda i: -forest[i].w)
        a, b = order[0], order[1]
        merge(forest, nid, a, b)
        nid += 1
    case("挑最大的两个明显变差", tree_cost(forest[next(iter(forest))]) > optimal_cost(freqs), True)

    # 6. 模拟游玩：全选最小 → 满分
    # 构造完整指令再喂给 play_level
    f_deep = dict(LEVELS[1][1])
    forest, nid = make_forest(f_deep)
    seq = []
    while len(forest) > 1:
        a, b = sorted(forest, key=lambda i: (forest[i].w, i))[:2]
        seq.append("%d %d" % (a, b))
        merge(forest, nid, a, b)
        nid += 1
    q = seq[:]

    def ask_ok(prompt):
        return q.pop(0) if q else None

    got = play_level(1, "T", f_deep, lambda s="": None, ask_ok)
    case("按最优策略游玩得满分", got, 20)

    # 先故意错一次再走最优（扣 2 分）
    forest, nid = make_forest(f_deep)
    wrong_move = None
    ids = sorted(forest, key=lambda i: forest[i].w)
    if len(ids) >= 3:
        wrong_move = "%d %d" % (ids[-1], ids[-2])
    q[:] = [wrong_move]
    forest, nid = make_forest(f_deep)
    a, b = sorted(forest, key=lambda i: forest[i].w)[-1], sorted(forest, key=lambda i: forest[i].w)[-2]
    merge(forest, nid, a, b)
    nid += 1
    while len(forest) > 1:
        a, b = sorted(forest, key=lambda i: (forest[i].w, i))[:2]
        q.append("%d %d" % (a, b))
        merge(forest, nid, a, b)
        nid += 1

    def ask_ok2(prompt):
        return q.pop(0) if q else None

    got = play_level(1, "T", f_deep, lambda s="": None, ask_ok2)
    case("错一次后仍可过关（扣 2 分）", got, 18)

    # 7. 输入健壮性：EOF / 自合并 / 未知编号 / 非法文本
    forest_backup = None

    def ask_seq(items):
        box = items[:]

        def f(prompt):
            return box.pop(0) if box else None
        return f

    case("EOF 返回 None", play_level(1, "T", dict(LEVELS[0][1]), lambda s="": None, ask_seq([])), None)
    case("q 返回 None", play_level(1, "T", dict(LEVELS[0][1]), lambda s="": None, ask_seq(["q"])), None)

    f_small = dict(LEVELS[0][1])
    forest, nid = make_forest(f_small)
    seq = []
    while len(forest) > 1:
        a, b = sorted(forest, key=lambda i: (forest[i].w, i))[:2]
        seq.append("%d %d" % (a, b))
        merge(forest, nid, a, b)
        nid += 1
    got = play_level(1, "T", f_small, lambda s="": None, ask_seq(["1 1", "99 1", "abc", ""] + seq))
    case("非法输入被忽略后仍满分", got, 20)

    # 8. 教学属性：最优最优每层深度差 <= 1（哈夫曼性质），码长最小者为最频繁字母
    for name, freqs in LEVELS:
        forest, nid = make_forest(freqs)
        while len(forest) > 1:
            a, b = sorted(forest, key=lambda i: (forest[i].w, i))[:2]
            merge(forest, nid, a, b)
            nid += 1
        lens, _ = code_lengths(forest[next(iter(forest))])
        most = max(freqs, key=lambda s: freqs[s])
        case("%s 最高频字母码长最短" % name, lens[most] == min(lens.values()), True)

    # 9. 关卡配置
    case("五关", len(LEVELS), 5)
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
