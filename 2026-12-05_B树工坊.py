#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B 树工坊 —— 用插入顺序捏出一棵指定的树（纯标准库）

同样的键，换个插入顺序，长出来的 B 树就不一样。你的任务不是写代码，
而是「安排插入顺序」，让这棵树达到关卡要求的高度与形状。

运行方式：
    python3 2026-12-05_B树工坊.py          # 开始玩
    python3 2026-12-05_B树工坊.py --check  # 跑自检（约 40 项断言）

规则：最小度数 t 决定容量——每个节点最多 2t-1 个键，除根之外的节点
至少 t-1 个键；节点满了就中间那个键往上冒，左右各裂成一半。
本作三关分别是 t=2 与 t=3。

命令表：
    insert 5        插入一个键（重复的键会被拒绝）
    find 5          查一个键在不在树里，并显示查到它的路径
    show            重新画出当前的树
    keys            看还有哪些键没插
    reset           清空，重新开始本关（扣 2 分）
    hint            要一条思路提示（扣 3 分）
    status          看关卡、进度、得分
    next            达标后进入下一关
    help            再显示一遍命令表
    q               退出

计分：每关 25 分。键插齐但结构不达标算一次失败，扣 5 分；reset 扣 2；
hint 扣 3；最低 5 分。满分 75。
"""

import contextlib
import io
import random
import sys

# ----------------------------------------------------------------------------
# B 树（CLRS 版插入：下降途中预先分裂满节点）
# ----------------------------------------------------------------------------

class Node:
    __slots__ = ("keys", "children", "leaf")

    def __init__(self, leaf=True):
        self.keys = []
        self.children = []
        self.leaf = leaf


class BTree:
    def __init__(self, t):
        if t < 2:
            raise ValueError("最小度数 t 至少是 2")
        self.t = t
        self.root = Node(True)
        self.count = 0

    # --- 查询 ---
    def _search(self, node, key, path):
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        path.append(node)
        if i < len(node.keys) and key == node.keys[i]:
            return node, i
        if node.leaf:
            return None, -1
        return self._search(node.children[i], key, path)

    def search(self, key):
        path = []
        node, idx = self._search(self.root, key, path)
        return node, idx, path

    def __contains__(self, key):
        return self.search(key)[0] is not None

    # --- 插入 ---
    def _split(self, parent, i):
        t = self.t
        y = parent.children[i]
        z = Node(y.leaf)
        median = y.keys[t - 1]
        z.keys = y.keys[t:]
        y.keys = y.keys[:t - 1]
        if not y.leaf:
            z.children = y.children[t:]
            y.children = y.children[:t]
        parent.keys.insert(i, median)
        parent.children.insert(i + 1, z)

    def _insert_nonfull(self, node, key):
        i = len(node.keys) - 1
        if node.leaf:
            node.keys.append(key)
            while i >= 0 and node.keys[i] > key:
                node.keys[i + 1] = node.keys[i]
                i -= 1
            node.keys[i + 1] = key
            return
        while i >= 0 and key < node.keys[i]:
            i -= 1
        i += 1
        if len(node.children[i].keys) == 2 * self.t - 1:
            self._split(node, i)
            if key > node.keys[i]:
                i += 1
        self._insert_nonfull(node.children[i], key)

    def insert(self, key):
        """返回 True 表示插入成功，False 表示键已存在。"""
        if key in self:
            return False
        root = self.root
        if len(root.keys) == 2 * self.t - 1:
            new = Node(False)
            new.children.append(root)
            self.root = new
            self._split(new, 0)
            self._insert_nonfull(new, key)
        else:
            self._insert_nonfull(root, key)
        self.count += 1
        return True

    # --- 结构查询 ---
    def height(self):
        h = 1
        node = self.root
        while not node.leaf:
            node = node.children[0]
            h += 1
        return h

    def leaves(self):
        out = []
        stack = [self.root]
        while stack:
            node = stack.pop()
            if node.leaf:
                out.append(node)
            else:
                stack.extend(node.children)
        return out

    def inorder(self):
        out = []
        def walk(node):
            for i, k in enumerate(node.keys):
                if not node.leaf:
                    walk(node.children[i])
                out.append(k)
            if not node.leaf:
                walk(node.children[len(node.keys)])
        walk(self.root)
        return out

    def check_invariants(self):
        """结构是否合法：键有序、叶子同深、容量不越界。返回 (ok, 原因)。"""
        depths = set()

        def walk(node, depth, low, high):
            if node.keys != sorted(node.keys):
                return "节点内键无序：%r" % (node.keys,)
            if len(set(node.keys)) != len(node.keys):
                return "节点内有重复键：%r" % (node.keys,)
            if not node.leaf:
                if len(node.children) != len(node.keys) + 1:
                    return "子节点数量与键数量不匹配"
            if node.leaf:
                depths.add(depth)
                return None
            for j, key in enumerate(node.keys):
                if not (low < key < high):
                    return "键 %d 超出区间 (%s, %s)" % (key, low, high)
            bounds = [low] + list(node.keys) + [high]
            for j, child in enumerate(node.children):
                err = walk(child, depth + 1, bounds[j], bounds[j + 1])
                if err:
                    return err
            return None

        err = walk(self.root, 1, float("-inf"), float("inf"))
        if err:
            return False, err
        if len(depths) != 1:
            return False, "叶子深度不一致：%r" % (sorted(depths),)
        if not self.root.keys:
            return False, "根节点为空"
        nodes = [self.root]
        i = 0
        while i < len(nodes):
            node = nodes[i]
            i += 1
            nodes.extend(node.children)
        for node in nodes:
            if node is self.root:
                if len(node.keys) > 2 * self.t - 1:
                    return False, "根节点键太多"
            else:
                if not (self.t - 1 <= len(node.keys) <= 2 * self.t - 1):
                    return False, "节点键数越界：%d" % len(node.keys)
        return True, ""

    def render(self):
        lines = []

        def walk(node, depth):
            tag = "根" if node is self.root else ("叶" if node.leaf else "枝")
            body = " ".join("%-2d" % k for k in node.keys)
            lines.append("%s[%s] %s" % ("    " * depth, tag, body.rstrip()))
            for child in node.children:
                walk(child, depth + 1)

        walk(self.root, 0)
        return "\n".join(lines)


# ----------------------------------------------------------------------------
# 关卡
# ----------------------------------------------------------------------------

def all_leaves_ge(tr, n):
    return all(len(leaf.keys) >= n for leaf in tr.leaves())


MISSIONS = [
    {
        "n": 1,
        "t": 2,
        "keys": [1, 2, 3, 4, 5],
        "goal": "树高 2，且根节点只有 1 个键",
        "cond": lambda tr: tr.height() == 2 and len(tr.root.keys) == 1,
        "hint": "让根先攒满 3 个键，再插第 4 个——根一分裂，高度就变 2、根只剩 1 个键。",
        "note": "t=2 时每个节点最多 3 个键。",
    },
    {
        "n": 2,
        "t": 2,
        "keys": list(range(1, 9)),
        "goal": "树高 2，根节点恰好 2 个键，且每片叶子至少有 2 个键",
        "cond": lambda tr: (tr.height() == 2 and len(tr.root.keys) == 2
                            and all_leaves_ge(tr, 2)),
        "hint": "8 个键、根 2 个键 → 正好 3 片叶子、每片 2+2+2。中间那个键最先插，会决定谁是分界线。",
        "note": "根有 2 个键就有 3 个孩子，8 个键刚好能让每片叶子都不空。",
    },
    {
        "n": 3,
        "t": 3,
        "keys": list(range(1, 10)),
        "goal": "树高 2，根节点 1 个键，且每片叶子至少有 2 个键",
        "cond": lambda tr: (tr.height() == 2 and len(tr.root.keys) == 1
                            and all_leaves_ge(tr, 2)),
        "hint": "t=3 时一个节点装 5 个键。先让根装满 5 个键，第 6 个键会把它一分为二。",
        "note": "t=3 时每个节点最多 5 个键、最少 2 个键。",
    },
]

HELP = """------------- 命令表 -------------
insert 5        插入键 5
find 5          查 5 在不在树里（显示查找路径）
show            重新画树
keys            还有哪些键没插
reset           清空重来本关（-2 分）
hint            要思路提示（-3 分）
status          看进度
next            达标后进下一关
help            命令表
q               退出
----------------------------------"""


def progress_bar(done, total):
    filled = "#" * done
    return "  [%s%s] %d/%d" % (filled, "." * (total - done), done, total)


def play():
    print("=" * 62)
    print("  B 树工坊 —— 顺序不同，树形不同")
    print("=" * 62)
    print("你的任务：按自己的顺序把指定的键插进去，把树捏成关卡要求的样子。")
    print("输入 help 看命令表。\n")

    score = 0
    idx = 0
    while True:
        if idx >= len(MISSIONS):
            print("=" * 62)
            print("三关全部达标！总分 %d / 75。" % score)
            if score >= 70:
                print("评价：你已经在用分裂点思考了，这是 DBA 的手感。")
            elif score >= 45:
                print("评价：结构摸清了，偶尔要 reset 两回。")
            else:
                print("评价：先记住一件事——根满了才分裂，高度是被分裂顶上去的。")
            print("=" * 62)
            return
        ms = MISSIONS[idx]
        tr = BTree(ms["t"])
        remaining = list(ms["keys"])
        cap = 25
        print("\n" + "-" * 62)
        print("第 %d 关｜t=%d，插入键 %s" % (ms["n"], ms["t"], "、".join(map(str, ms["keys"]))))
        print("-" * 62)
        print("目标：%s" % ms["goal"])
        print("说明：%s" % ms["note"])
        print(progress_bar(0, len(ms["keys"])))

        while True:
            try:
                raw = input("\n指令> ").strip()
            except EOFError:
                print()
                return
            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0].lower()

            if cmd in ("q", "quit", "exit", "退出"):
                print("收工。当前总分 %d 分。" % score)
                return
            if cmd == "help":
                print(HELP)
                continue
            if cmd == "show":
                print(tr.render())
                print("  高度 %d｜键数 %d｜各叶键数 %s"
                      % (tr.height(), tr.count,
                         "、".join(str(len(l.keys)) for l in tr.leaves())))
                continue
            if cmd == "keys":
                print("  未插的键：%s" % ("、".join(map(str, remaining)) or "（已插完）"))
                continue
            if cmd == "status":
                print("  第 %d 关｜已插 %d/%d｜高度 %d｜根键数 %d｜本关上限 %d｜累计 %d"
                      % (idx + 1, tr.count, len(ms["keys"]), tr.height(),
                         len(tr.root.keys), cap, score))
                continue
            if cmd == "reset":
                tr = BTree(ms["t"])
                remaining = list(ms["keys"])
                cap = max(5, cap - 2)
                print("  已清空，本关上限降到 %d。" % cap)
                continue
            if cmd == "hint":
                cap = max(5, cap - 3)
                print("  提示：%s（本关上限降到 %d）" % (ms["hint"], cap))
                continue
            if cmd in ("insert", "i"):
                if len(parts) < 2:
                    print("  用法：insert 5")
                    continue
                try:
                    key = int(parts[1])
                except ValueError:
                    print("  只能插整数键。")
                    continue
                if key not in ms["keys"]:
                    print("  这一关只允许插 %s。" % "、".join(map(str, ms["keys"])))
                    continue
                if key not in remaining:
                    print("  %d 已经插过了，B 树不留重复键。" % key)
                    continue
                tr.insert(key)
                remaining.remove(key)
                print(progress_bar(tr.count, len(ms["keys"])))
                print(tr.render())
                if not remaining:
                    ok, msg = tr.check_invariants()
                    if not ok:
                        print("  结构本身就不合法：%s（请 reset）" % msg)
                        cap = max(5, cap - 5)
                        continue
                    if ms["cond"](tr):
                        print("  ✓ 达标！%s" % ms["goal"])
                        score += cap
                        print("  本关得 %d 分，累计 %d 分。输入 next 进入下一关。" % (cap, score))
                        while True:
                            try:
                                nxt = input("> ").strip().lower()
                            except EOFError:
                                return
                            if nxt in ("next", "n", ""):
                                break
                            if nxt in ("q", "quit", "exit"):
                                return
                        idx += 1
                        break
                    cap = max(5, cap - 5)
                    print("  ✗ 键插齐了，但结构不达标：现在高 %d、根 %d 个键、叶子键数 %s。"
                          % (tr.height(), len(tr.root.keys),
                             "、".join(str(len(l.keys)) for l in tr.leaves())))
                    print("  要重排就 reset（上限已降到 %d）。" % cap)
                continue
            if cmd == "find":
                if len(parts) < 2:
                    print("  用法：find 5")
                    continue
                try:
                    key = int(parts[1])
                except ValueError:
                    print("  只能查整数键。")
                    continue
                node, pos, path = tr.search(key)
                route = " → ".join("[%s]" % " ".join(map(str, n.keys)) for n in path)
                if node is None:
                    print("  没找到 %d。走过的路径：%s" % (key, route))
                else:
                    print("  找到 %d，在第 %d 个位置。路径：%s" % (key, pos + 1, route))
                continue
            if cmd == "next":
                print("  还没达标，next 无效。")
                continue
            print("  不认识的指令，输入 help 看看。")


# ----------------------------------------------------------------------------
# 自检
# ----------------------------------------------------------------------------

def self_test():
    ok = 0
    fail = 0

    def check(name, cond, extra=""):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("  FAIL: %s %s" % (name, extra))

    # 基础：升序插入 1..4，t=2
    tr = BTree(2)
    for k in (1, 2, 3):
        tr.insert(k)
    check("3 个键还在根里", tr.root.leaf and tr.root.keys == [1, 2, 3])
    check("此时高度 1", tr.height() == 1)
    tr.insert(4)
    check("第 4 个键顶出分裂", not tr.root.leaf)
    check("分裂后根是 [2]", tr.root.keys == [2], tr.root.keys)
    check("分裂后高度 2", tr.height() == 2)
    check("分裂后两片叶子", len(tr.root.children) == 2)
    check("左叶 [1] 右叶 [3,4]",
          tr.root.children[0].keys == [1] and tr.root.children[1].keys == [3, 4])

    # 重复键被拒
    check("重复键返回 False", tr.insert(3) is False)
    check("重复键不改变键数", tr.count == 4)

    # 大量随机插入后的结构不变量
    rng = random.Random(20261205)
    for t in (2, 3, 4):
        for trial in range(4):
            tr = BTree(t)
            keys = list(range(1, 41))
            rng.shuffle(keys)
            for k in keys:
                tr.insert(k)
            good, why = tr.check_invariants()
            check("t=%d 第%d轮不变量" % (t, trial + 1), good, why)
            check("t=%d 第%d轮中序有序" % (t, trial + 1), tr.inorder() == sorted(keys))
            check("t=%d 第%d轮键数" % (t, trial + 1), tr.count == 40)
            check("t=%d 第%d轮全都能查到" % (t, trial + 1),
                  all(k in tr for k in keys))
            check("t=%d 第%d轮查不到越界键" % (t, trial + 1),
                  not any(k in tr for k in (0, 41, 100)))

    # 极端：升序、逆序各插入 1..50，结构仍合法
    for order in ("asc", "desc"):
        tr = BTree(2)
        seq = list(range(1, 51)) if order == "asc" else list(range(50, 0, -1))
        for k in seq:
            tr.insert(k)
        good, why = tr.check_invariants()
        check("%s 插入 50 个不变量" % order, good, why)
        check("%s 插入 50 个中序" % order, tr.inorder() == list(range(1, 51)))

    # 查找路径：第一个元素应是根
    tr = BTree(2)
    for k in range(1, 10):
        tr.insert(k)
    node, pos, path = tr.search(5)
    check("查找命中", node is not None and node.keys[pos] == 5)
    check("路径从根开始", path[0] is tr.root)
    check("路径长度等于高度", len(path) == tr.height(), "%d vs %d" % (len(path), tr.height()))
    node, pos, path = tr.search(99)
    check("查不到返回 None", node is None)

    # 渲染
    text = tr.render()
    check("渲染含根标记", "[根]" in text)
    check("渲染含所有键", all(str(k) in text for k in range(1, 10)))
    check("渲染含叶标记", "叶" in text)

    # t 太小要报错
    try:
        BTree(1)
        check("t=1 报错", False)
    except ValueError:
        check("t=1 报错", True)

    # 关卡：条件在空树上为假
    for ms in MISSIONS:
        check("第%d关空树不达标" % ms["n"], ms["cond"](BTree(ms["t"])) is False)

    # 关卡：给定顺序可达标（见证解）
    witness = [
        [3, 1, 2, 4, 5],
        [1, 3, 4, 2, 6, 7, 5, 8],
        [1, 2, 4, 6, 8, 3, 5, 7, 9],
    ]
    for ms, order in zip(MISSIONS, witness):
        tr = BTree(ms["t"])
        for k in order:
            tr.insert(k)
        good, why = tr.check_invariants()
        check("第%d关见证解合法" % ms["n"], good, why)
        check("第%d关见证解达标" % ms["n"], ms["cond"](tr) is True,
              "高%d 根%d 叶%s" % (tr.height(), len(tr.root.keys),
                                 [len(l.keys) for l in tr.leaves()]))
        check("第%d关键齐" % ms["n"], tr.inorder() == sorted(ms["keys"]))

    # 反例：升序插入并不达标（说明关卡不是白给）
    for mi, upto in ((1, 8), (2, 10)):
        ms = MISSIONS[mi]
        tr = BTree(ms["t"])
        for k in range(1, upto):
            tr.insert(k)
        check("升序 1..%d 不满足第%d关" % (upto - 1, ms["n"]),
              ms["cond"](tr) is False,
              "高%d 根%d 叶%s" % (tr.height(), len(tr.root.keys),
                                 [len(l.keys) for l in tr.leaves()]))

    # 完整对局：三关按见证解通关 → 75 分
    script = []
    for ms, order in zip(MISSIONS, witness):
        script += ["insert %d" % k for k in order]
        script += ["next"]
    script.append("q")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("\n".join(script) + "\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    out = buf.getvalue()
    check("三关满分 75", "总分 75 / 75" in out, out[-300:])

    # 完整对局：升序插第一关也能过（第一关的宽容度），但不该一开始就过
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("insert 1\ninsert 2\ninsert 3\ninsert 4\ninsert 5\nnext\nq\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    out = buf.getvalue()
    check("升序 1..5 过第一关", "本关得 25 分" in out, out[-300:])

    # 未插齐时 next 无效
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("insert 1\nnext\nq\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    check("未插齐 next 无效", "next 无效" in buf.getvalue())

    # 非法键与重复键
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("insert 9\ninsert abc\ninsert 1\ninsert 1\nq\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    out = buf.getvalue()
    check("越界键被拒", "只允许插" in out)
    check("非整数键被拒", "只能插整数" in out)
    check("重复键被拒", "已经插过了" in out)

    # reset 扣分、hint 扣分后仍可通关
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("hint\nreset\ninsert 3\ninsert 1\ninsert 2\n"
                                "insert 4\ninsert 5\nnext\nq\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    out = buf.getvalue()
    check("hint+reset 后本关 20 分", "本关得 20 分" in out, out[-400:])

    # 达标失败：第二关升序插满 1..8，键齐但结构不对，扣 5 并提示 reset
    script = ["insert %d" % k for k in witness[0]] + ["next"]
    script += ["insert %d" % k for k in range(1, 9)] + ["q"]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("\n".join(script) + "\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    out = buf.getvalue()
    check("结构不达标提示", "结构不达标" in out)

    print("%d 项 OK，%d 项 FAIL" % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(self_test())
    try:
        play()
    except KeyboardInterrupt:
        print("\n已中断。")
