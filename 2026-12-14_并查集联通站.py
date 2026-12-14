#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""并查集联通站

一座城市有 8 个站点，你要用并查集（union-find）把铁路连起来，
一边连一边回答：现在有几坨、哪条边会绕成环、路径压缩到底省了几跳。

运行：  python3 2026-12-14_并查集联通站.py
自检：  python3 2026-12-14_并查集联通站.py --check

并查集就两件事：
  find(x)   —— 一路往上找，最后停在的那个点就是这坨的「根」。
  union(a,b)—— 把 b 的根挂到 a 的根下面，两坨并成一坨。
如果 a、b 本来就在同一坨（根相同），这条边一接上就会绕成环。
"""

import sys

NAMES = "ABCDEFGHIJKLMNOP"


def to_index(ch):
    ch = ch.strip().upper()
    if len(ch) != 1 or ch not in NAMES:
        raise ValueError("站点名用一个字母，比如 A、B")
    return NAMES.index(ch)


class DSU:
    """朴素并查集：总是把后一个根挂到前一个根下，所以连成链会很长。"""

    def __init__(self, n):
        self.n = n
        self.parent = list(range(n))
        self.size = [1] * n
        self.by_size = False

    def find(self, x):
        path = []
        while self.parent[x] != x:
            path.append(x)
            x = self.parent[x]
        return x, path

    def union(self, a, b):
        ra, path_a = self.find(a)
        rb, path_b = self.find(b)
        if ra == rb:
            return False, path_a, path_b
        if self.by_size and self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        return True, path_a, path_b

    def depth(self, x):
        steps = 0
        while self.parent[x] != x:
            x = self.parent[x]
            steps += 1
        return steps

    def comps(self):
        roots = set()
        for i in range(self.n):
            roots.add(self.find(i)[0])
        return len(roots)

    def compress(self, x):
        root, path = self.find(x)
        for y in path:
            self.parent[y] = root
        return root, len(path)

    def members(self, root):
        return [i for i in range(self.n) if self.find(i)[0] == root]

    def tree_lines(self):
        lines = []
        roots = [i for i in range(self.n) if self.parent[i] == i]
        for r in roots:
            lines.append("[{}] 这一坨 {} 个站点".format(NAMES[r], len(self.members(r))))
            level = [r]
            dep = 0
            while level:
                nxt = []
                for node in level:
                    for i in range(self.n):
                        if self.parent[i] == node and i != node:
                            nxt.append(i)
                if nxt:
                    lines.append("    " * (dep + 1) + "  ".join(NAMES[i] for i in nxt))
                level = nxt
                dep += 1
        return lines

    def dump(self):
        cells = []
        for i in range(self.n):
            cells.append("{}({}→{})".format(NAMES[i], "根" if self.parent[i] == i else "父", NAMES[self.parent[i]]))
        return "  ".join(cells)


LEVELS = [
    {
        "title": "第一关：数连通分量",
        "n": 8,
        "setup": ["AB", "CD", "AC", "EF"],
        "task": "依次连上 AB、CD、AC、EF（开局已帮你连好）。",
        "questions": [
            "现在一共有几个连通分量？",
            "F 的根是哪个站点？",
        ],
        "answers": ["4", "E"],
        "hint": "8 个点，4 条边都没成环，每连一条独立边就少一坨。union 的时候后一个挂到前一个下面，所以 F 的父是 E、E 是根。",
    },
    {
        "title": "第二关：这条边会成环吗",
        "n": 5,
        "setup": ["AB", "BC", "DE"],
        "task": "现在 A-B-C 连成一条、D-E 连成一条。你要判断：再加一条 CA 会怎样。",
        "questions": [
            "再加一条 C-A，会绕成一个环吗？（答 会 / 不会）",
            "在加这条边之前，图里有几个连通分量？",
        ],
        "answers": ["会", "3"],
        "hint": "C 顺着 B 一路往上能找到 A，说明 C 和 A 早就同一坨了，接上去必然成环。加之前是 ABC、D、E 三坨。",
    },
    {
        "title": "第三关：一条一条连，几条会被拒",
        "n": 6,
        "setup": [],
        "task": "六个站，边表固定为 AB、BC、DE、EF、AD、CF，请按这个顺序自己「连」，每连一条顺手看一眼分量数。",
        "questions": [
            "六条边全过完，有几条边会因为成环被拒掉？",
            "全过完之后，还剩几个连通分量？",
        ],
        "answers": ["1", "1"],
        "hint": "六个点想连成一坨至少需要五条边，前五条刚好铺成一棵没有环的树，第六条的端点一定同根 —— 所以拒一条、剩一坨。用欧拉公式：树是 点数 = 边数 + 1。",
    },
]


class Game:
    def __init__(self):
        self.level = 0
        self.score = 0.0
        self.dsu = None
        self.answered = []
        self.load(0)

    def load(self, i):
        cfg = LEVELS[i]
        self.level = i
        self.dsu = DSU(cfg["n"])
        for edge in cfg["setup"]:
            a, b = to_index(edge[0]), to_index(edge[1])
            self.dsu.union(a, b)
        self.answered = [False] * len(cfg["answers"])

    @property
    def cfg(self):
        return LEVELS[self.level]

    def banner(self):
        print()
        print("=" * 62)
        print("  {}".format(self.cfg["title"]))
        print("  站点：" + " ".join(NAMES[i] for i in range(self.cfg["n"])))
        print("  局面：" + self.dsu.dump())
        print("  任务：" + self.cfg["task"])
        print("  总分 {:.1f} / 75".format(self.score))
        print("=" * 62)
        for q in self.cfg["questions"]:
            print("  · " + q)
        print("  用「答 ...」按顺序填写，多个空用空格隔开。")

    def do_connect(self, parts):
        if len(parts) != 2:
            print("用法：连 A B")
            return
        try:
            a, b = to_index(parts[0]), to_index(parts[1])
        except ValueError as e:
            print("✗ " + str(e))
            return
        if a == b:
            print("✗ 自己连自己没有意义。")
            return
        ok, pa, pb = self.dsu.union(a, b)
        if not ok:
            root = self.dsu.find(a)[0]
            path_a = " → ".join(NAMES[y] for y in [a] + pa)
            print("✗ {} 和 {} 早就同根（都是 {}，{} 的爬根路径 {}），这条边会绕成环。".format(
                NAMES[a], NAMES[b], NAMES[root], NAMES[a], path_a))
        else:
            print("✓ {} 和 {} 接上了。现在 {} 个连通分量。".format(
                NAMES[a], NAMES[b], self.dsu.comps()))

    def do_query(self, parts):
        if len(parts) != 1:
            print("用法：查 A")
            return
        try:
            x = to_index(parts[0])
        except ValueError as e:
            print("✗ " + str(e))
            return
        root, path = self.dsu.find(x)
        if not path:
            print("{} 自己就是根。".format(NAMES[x]))
            return
        chain = " → ".join(NAMES[y] for y in [x] + path)
        print("{} 往上爬：{}（根是 {}，共 {} 跳）".format(NAMES[x], chain, NAMES[root], len(path)))

    def do_compress(self, parts):
        if len(parts) != 1:
            print("用法：压 E")
            return
        try:
            x = to_index(parts[0])
        except ValueError as e:
            print("✗ " + str(e))
            return
        root, moved = self.dsu.compress(x)
        if moved == 0:
            print("{} 已经在根上，没东西可压。".format(NAMES[x]))
        else:
            print("✓ 把路径上 {} 个站点（{} 自身和往上 {} 个）全部直接挂到根 {} 下。".format(
                moved, NAMES[x], moved - 1, NAMES[root]))

    def do_look(self):
        print("父指针：" + self.dsu.dump())
        print("连通分量：{} 个".format(self.dsu.comps()))

    def do_tree(self):
        for line in self.dsu.tree_lines():
            print(line)

    def do_answer(self, parts):
        target = [str(t).upper() for t in self.cfg["answers"]]
        if len(parts) != len(target):
            print("这关要答 {} 个空，你给了 {} 个。顺序是：".format(len(target), len(parts)))
            for i, q in enumerate(self.cfg["questions"]):
                print("  {}. {}".format(i + 1, q))
            return
        gained = 0.0
        for i, raw in enumerate(parts):
            if self.answered[i]:
                print("第 {} 空之前已经答对了，跳过。".format(i + 1))
                continue
            guess = raw.strip().upper()
            if guess == target[i]:
                self.answered[i] = True
                gained += 12.5
                print("✓ 第 {} 空对了：{}。+12.5 分。".format(i + 1, target[i]))
            else:
                print("✗ 第 {} 空「{}」不对，再想想。".format(i + 1, raw))
        if gained:
            self.score += gained
            print("当前总分 {:.1f} / 75".format(self.score))
        if all(self.answered):
            self.next_level()

    def do_status(self):
        marks = []
        for i, done in enumerate(self.answered):
            marks.append("{}:{}".format(i + 1, "✓" if done else "?"))

        print("关卡 {}/3，总分 {:.1f} / 75，答题进度 {}".format(
            self.level + 1, self.score, "  ".join(marks)))

    def next_level(self):
        if self.level + 1 >= len(LEVELS):
            print()
            print("★ 三关全通，总分 {:.1f} / 75。".format(self.score))
            print("★ 并查集就这两行：一路往上找到根，把一坨的根挂到另一坨的根下面。")
            print("  路径压缩只是把「往上」这一段提前拍平，查询从 O(链长) 变成 O(1)。")
            return "done"
        print()
        print("✓ 本关结束，进入下一关。")
        self.load(self.level + 1)
        self.banner()
        return "next"

    def do_hint(self):
        print("提示：" + self.cfg["hint"])

    def do_help(self):
        print()
        print("命令表")
        print("  连 A B      把 A、B 接上；本来同根就提示会成环")
        print("  查 A       看看 A 往上爬的完整路径和根")
        print("  压 A       对 A 做路径压缩")
        print("  看          打印父指针和连通分量数")
        print("  树          按层打印每棵树")
        print("  答 ...      按顺序填空，多个空用空格隔开")
        print("  状态        当前关卡与得分")
        print("  下一关      跳过本关")
        print("  提示        本关思路")
        print("  帮助        这份命令表")
        print("  退出        结束游戏")
        print()


def play():
    game = Game()
    print()
    print("并查集联通站 —— 八个站点，一条一条接")
    print("输入「帮助」看命令，输入「退出」离开。")
    game.banner()
    while True:
        try:
            line = input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            print("本局得分 {:.1f} / 75，再见。".format(game.score))
            return
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        cmd = parts[0].lower()
        args = parts[1:]
        if cmd in ("退出", "exit", "quit"):
            print("本局得分 {:.1f} / 75，再见。".format(game.score))
            return
        elif cmd in ("帮助", "help", "?"):
            game.do_help()
        elif cmd == "连":
            game.do_connect(args)
        elif cmd in ("查", "find"):
            game.do_query(args)
        elif cmd in ("压",):
            game.do_compress(args)
        elif cmd in ("看", "show"):
            game.do_look()
        elif cmd in ("树", "tree"):
            game.do_tree()
        elif cmd in ("答", "a"):
            game.do_answer(args)
        elif cmd in ("状态", "status"):
            game.do_status()
        elif cmd == "下一关":
            if game.next_level() == "done":
                return
        elif cmd in ("提示", "hint"):
            game.do_hint()
        else:
            print("不认识这个命令，输入「帮助」看看。")


def check():
    items = []
    d = DSU(8)
    items.append(("初始 8 个分量", d.comps() == 8))
    items.append(("初始自己就是根", d.find(0)[0] == 0 and d.find(0)[1] == []))

    ok, _, _ = d.union(0, 1)
    items.append(("AB 能连上", ok))
    items.append(("A 成为根", d.find(1)[0] == 0))
    items.append(("B 深度 1", d.depth(1) == 1))

    ok, _, _ = d.union(0, 1)
    items.append(("再连 AB 判成环", ok is False))

    d.union(2, 3)
    d.union(0, 2)
    items.append(("借道连 A 和 C", d.find(3)[0] == 0))
    items.append(("A B C D 一坨、8 个点剩 5 坨", d.comps() == 5))

    chain = DSU(5)
    for a, b in [(0, 1), (1, 2), (2, 3), (3, 4)]:
        chain.union(a, b)
    items.append(("朴素合并一律挂到根，B 深度只有 1", chain.depth(1) == 1))
    items.append(("顺次连带后深度仍是 1，E 直接挂 A 下", chain.depth(4) == 1))
    items.append(("E 的父就是根 A", chain.parent[4] == 0))
    root, moved = chain.compress(4)
    items.append(("星形结构下压缩只动 1 个点", moved == 1))
    items.append(("压缩后深度不变", chain.depth(4) == 1))
    items.append(("根仍是 A", root == 0 and chain.find(4)[0] == 0))
    items.append(("压缩不改分量数", chain.comps() == 1))

    d2 = DSU(6)
    d2.union(0, 1)
    d2.union(1, 2)
    d2.union(3, 4)
    items.append(("AB BC DE 加孤立 F 共三坨", d2.comps() == 3))
    same = d2.find(0)[0] == d2.find(2)[0]
    items.append(("A 与 C 同根", same))
    items.append(("A 与 D 不同根", d2.find(0)[0] != d2.find(3)[0]))

    items.append(("L1 答案 4/E", LEVELS[0]["answers"] == ["4", "E"]))
    items.append(("L2 答案 会/3", LEVELS[1]["answers"] == ["会", "3"]))
    items.append(("L3 答案 1/1", LEVELS[2]["answers"] == ["1", "1"]))

    walk = DSU(6)
    accepted = 0
    rejected = 0
    for edge in ["AB", "BC", "DE", "EF", "AD", "CF"]:
        ok, _, _ = walk.union(to_index(edge[0]), to_index(edge[1]))
        if ok:
            accepted += 1
        else:
            rejected += 1
    items.append(("L3 边表只拒 1 条", rejected == 1))
    items.append(("L3 边表接受 5 条", accepted == 5))
    items.append(("L3 走完只剩 1 坨", walk.comps() == 1))
    items.append(("L3 成环的是第 6 条 CF", walk.find(2)[0] == walk.find(5)[0]))

    g = Game()
    items.append(("开局 L1 已连好 4 条边", g.dsu.comps() == 4))
    items.append(("开局 L1 F 的根是 E", g.dsu.find(5)[0] == 4))

    good = 0
    for name, passed in items:
        if passed:
            good += 1
        else:
            print("FAIL: " + name)
    print("自检完成：{} 项 OK，{} 项 FAIL".format(good, len(items) - good))
    return len(items) - good


def main():
    if "--check" in sys.argv:
        return 1 if check() else 0
    play()
    return 0


if __name__ == "__main__":
    sys.exit(main())