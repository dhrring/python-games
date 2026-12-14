#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AVL 旋转台

往一棵 AVL 树里一个个塞数字。每次插完先看有没有人站歪了（平衡因子 ±2），
判断是 LL / LR / RR / RL 哪一种，然后扳手一转，树自己站直。

运行：  python3 2026-12-14_AVL旋转台.py
自检：  python3 2026-12-14_AVL旋转台.py --check

平衡因子 bf = 左子树高度 - 右子树高度，只能是 -1、0、1。
歪了就看「哪边高、高的那棵子树又偏哪边」：
  LL  左边高、左边那棵又偏左   → 对着失衡点右旋一次
  RR  右边高、右边那棵又偏右   → 对着失衡点左旋一次
  LR  左边高、左边那棵偏右     → 先把它左旋，再整体右旋
  RL  右边高、右边那棵偏左     → 先把它右旋，再整体左旋
"""

import sys


class Node:
    __slots__ = ("key", "left", "right", "h")

    def __init__(self, key):
        self.key = key
        self.left = None
        self.right = None
        self.h = 1


def height(n):
    return n.h if n else 0


def update(n):
    if n:
        n.h = 1 + max(height(n.left), height(n.right))


def bf(n):
    return height(n.left) - height(n.right)


def insert(node, key):
    """只插不管平衡，歪了留给玩家判断。"""
    if node is None:
        return Node(key)
    if key < node.key:
        node.left = insert(node.left, key)
    elif key > node.key:
        node.right = insert(node.right, key)
    else:
        return node
    update(node)
    return node


def inorder(node, out=None):
    if out is None:
        out = []
    if node is None:
        return out
    inorder(node.left, out)
    out.append(node.key)
    inorder(node.right, out)
    return out


def max_bf(node):
    if node is None:
        return 0
    return max(abs(bf(node)), max_bf(node.left), max_bf(node.right))


def find_unbalanced(root):
    """找最深的那个失衡点（插入只会让最近的那个祖先失衡）。"""
    best = None
    stack = [(root, 0)]
    while stack:
        n, d = stack.pop()
        if n is None:
            continue
        if abs(bf(n)) >= 2 and (best is None or d > best[1]):
            best = (n, d)
        stack.append((n.left, d + 1))
        stack.append((n.right, d + 1))
    return best[0] if best else None


def rotate_kind(n):
    if bf(n) > 0:
        if bf(n.left) >= 0:
            return "LL"
        return "LR"
    if bf(n.right) <= 0:
        return "RR"
    return "RL"


def rotate_right(n):
    m = n.left
    n.left = m.right
    m.right = n
    update(n)
    update(m)
    return m


def rotate_left(n):
    m = n.right
    n.right = m.left
    m.left = n
    update(n)
    update(m)
    return m


def apply_rotation(n, kind):
    if kind == "LL":
        return rotate_right(n)
    if kind == "RR":
        return rotate_left(n)
    if kind == "LR":
        n.left = rotate_left(n.left)
        return rotate_right(n)
    if kind == "RL":
        n.right = rotate_right(n.right)
        return rotate_left(n)
    raise ValueError("未知的失衡型：{}".format(kind))


def fix_by_key(root, key):
    if root is None:
        return None
    if root.key == key:
        kind = rotate_kind(root)
        return apply_rotation(root, kind)
    if key < root.key:
        root.left = fix_by_key(root.left, key)
    else:
        root.right = fix_by_key(root.right, key)
    update(root)
    return root


def tree_lines(node, indent=0, tag="根"):
    if node is None:
        return []
    lines = tree_lines(node.right, indent + 1, "右 ")
    sign = "{:+d}".format(bf(node))
    lines.append("{}{}{} [bf={}]".format("    " * indent, tag, node.key, sign))
    lines += tree_lines(node.left, indent + 1, "左 ")
    return lines


LEVELS = [
    {
        "title": "第一关：右边一路右",
        "setup": [30, 40],
        "task": "现在树上已经有 30（根）和 40（右边）。你再插一个 50，然后判断歪法。",
        "insert": [50],
        "questions": [
            "失衡点在哪一侧偏哪一侧？答 LL / LR / RR / RL",
            "旋转之后，整棵树的根变成哪个数？",
        ],
        "answers": ["RR", "40"],
        "hint": "50 一路往右走，30 的右子树越来越高，bf 变成 -2 —— 右边高、右边那棵也偏右，就是 RR，对它左旋一次。",
    },
    {
        "title": "第二关：左边一路左",
        "setup": [50, 30],
        "task": "树上是 50（根）和 30（左边）。你再插一个 20。",
        "insert": [20],
        "questions": [
            "这次是哪一种失衡？答 LL / LR / RR / RL",
            "旋转之后，整棵树的根变成哪个数？",
        ],
        "answers": ["LL", "30"],
        "hint": "20 顺着 50→30 一路往左，50 的 bf 变成 +2 —— 左边高、左边那棵也偏左，LL，对 50 右旋一次，30 顶上来。",
    },
    {
        "title": "第三关：拐了个弯",
        "setup": [50, 30, 70, 40],
        "task": "树上已经有 50（根）、30 左、70 右、40 挂在 30 的右边。你再插一个 35。",
        "insert": [35],
        "questions": [
            "这次是哪一种失衡？答 LL / LR / RR / RL（说的是 30 那个点）",
            "修完之后，30 这一支的新根是哪个数？",
        ],
        "answers": ["RL", "35"],
        "hint": "35 挂在 40 的左边，30 的 bf 变成 -2：先往右走（到 40）再往左走（到 35），是 RL。先对 40 右旋把 35 顶起来，再对 30 左旋。",
    },
]


class Game:
    def __init__(self):
        self.level = 0
        self.score = 0.0
        self.root = None
        self.pending = []
        self.answered = []
        self.load(0)

    def load(self, i):
        self.level = i
        self.root = None
        self.pending = list(LEVELS[i]["insert"])
        for k in LEVELS[i]["setup"]:
            self.root = insert(self.root, k)
        self.answered = [False] * len(LEVELS[i]["answers"])

    @property
    def cfg(self):
        return LEVELS[self.level]

    def banner(self):
        print()
        print("=" * 60)
        print("  {}".format(self.cfg["title"]))
        print("  {}".format(self.cfg["task"]))
        print("  总分 {:.1f} / 75".format(self.score))
        print("=" * 60)
        print("  当前树：")
        for line in tree_lines(self.root):
            print("    " + line)
        for q in self.cfg["questions"]:
            print("  · " + q)

    def warn(self):
        bad = find_unbalanced(self.root)
        if bad is not None:
            print("  ⚠ 节点 {} 已经歪了（bf={}），先答题把它扳回来。".format(
                bad.key, "{:+d}".format(bf(bad))))
            return True
        return False

    def do_insert(self, parts):
        if len(parts) != 1:
            print("用法：插 35")
            return
        try:
            key = int(parts[0])
        except ValueError:
            print("✗ 「{}」不是整数。".format(parts[0]))
            return
        if key in inorder(self.root):
            print("✗ {} 已经在树里了，AVL 不存重复键。".format(key))
            return
        if self.warn():
            print("✗ 树还没修好，先「答」把失衡点处理掉。")
            return
        self.root = insert(self.root, key)
        print("✓ 插入 {}。".format(key))
        print("  当前树：")
        for line in tree_lines(self.root):
            print("    " + line)
        bad = find_unbalanced(self.root)
        if bad is None:
            print("  现在还稳，bf 全部在 ±1 以内，累计最大值 {}".format(max_bf(self.root)))
        else:
            side = "左子树比右子树高 {} 层".format(bf(bad)) if bf(bad) > 0 else "右子树比左子树高 {} 层".format(-bf(bad))
            print("  ⚠ 节点 {} 失衡了，bf={}（{}）。".format(bad.key, "{:+d}".format(bf(bad)), side))
            print("  往哪儿偏、偏成哪一种，你自己看「看」里的树，再答。")

    def do_look(self):
        print("  当前树：")
        for line in tree_lines(self.root):
            print("    " + line)
        print("  中序：" + " ".join(str(k) for k in inorder(self.root)))
        print("  最大 |bf| = {}".format(max_bf(self.root)))

    def do_answer(self, parts):
        target = [str(t).upper() for t in self.cfg["answers"]]
        if len(parts) != len(target):
            print("这关要答 {} 个空，你给了 {} 个。".format(len(target), len(parts)))
            for i, q in enumerate(self.cfg["questions"]):
                print("  {}. {}".format(i + 1, q))
            return
        gained = 0.0
        per = 25.0 / len(target)
        for i, raw in enumerate(parts):
            if self.answered[i]:
                print("第 {} 空早就答对了，跳过。".format(i + 1))
                continue
            guess = raw.strip().upper()
            if guess != target[i]:
                print("✗ 第 {} 空「{}」不对。".format(i + 1, raw))
                continue
            self.answered[i] = True
            gained += per
            print("✓ 第 {} 空对了：{}。+{:.1f} 分。".format(i + 1, target[i], per))
            if i == 0:
                bad = find_unbalanced(self.root)
                if bad is not None:
                    print("  扳手一转，对 {} 做 {} 处理：".format(bad.key, target[0]))
                    self.root = fix_by_key(self.root, bad.key)
                    for line in tree_lines(self.root):
                        print("    " + line)
                    print("  最大 |bf| = {}，{}".format(
                        max_bf(self.root), "已经站直" if max_bf(self.root) <= 1 else "还有问题"))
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
        print("本关待插：" + (" ".join(str(k) for k in self.pending) if self.pending else "已插完"))

    def next_level(self):
        if self.level + 1 >= len(LEVELS):
            print()
            print("★ 三关全通，总分 {:.1f} / 75。".format(self.score))
            print("★ 判断只看两跳：从失衡点往哪边走（左/右），再从那棵子树往哪边走（左/右）。")
            print("  同向（LL、RR）转一次，拐弯（LR、RL）转两次；两次旋转的顺序是先内后外。")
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
        print("  插 <数>     往树里插一个整数")
        print("  看          打印树、中序序列和最大平衡因子")
        print("  答 ...      按顺序填空（型别 + 新根），多个空用空格隔开")
        print("  状态        当前关卡与得分")
        print("  下一关      跳过本关")
        print("  提示        本关思路")
        print("  帮助        这份命令表")
        print("  退出        结束游戏")
        print()


def play():
    game = Game()
    print()
    print("AVL 旋转台 —— 插一个数，看谁站歪了，再扳回来")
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
        elif cmd in ("插", "insert"):
            game.do_insert(args)
        elif cmd in ("看", "show"):
            game.do_look()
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
    r = None
    for k in [30, 40, 50]:
        r = insert(r, k)
    items.append(("插完 30/40/50 后 30 失衡", find_unbalanced(r).key == 30))
    items.append(("bf(30) = -2", bf(find_unbalanced(r)) == -2))
    items.append(("判型 RR", rotate_kind(find_unbalanced(r)) == "RR"))

    fixed = fix_by_key(r, 30)
    items.append(("修完根是 40", fixed.key == 40))
    items.append(("中序仍是 30 40 50", inorder(fixed) == [30, 40, 50]))
    items.append(("修完全平衡", max_bf(fixed) <= 1))
    items.append(("高度 2", height(fixed) == 2))

    r2 = None
    for k in [50, 30, 20]:
        r2 = insert(r2, k)
    items.append(("50/30/20 是 LL", rotate_kind(find_unbalanced(r2)) == "LL"))
    f2 = fix_by_key(r2, 50)
    items.append(("LL 修完根 30", f2.key == 30))
    items.append(("LL 修完中序 20 30 50", inorder(f2) == [20, 30, 50]))
    items.append(("LL 修完全平衡", max_bf(f2) <= 1))

    r3 = None
    for k in [50, 30, 70, 40, 35]:
        r3 = insert(r3, k)
    bad3 = find_unbalanced(r3)
    items.append(("50/30/70/40/35 失衡点是 30", bad3.key == 30))
    items.append(("bf(30) = -2", bf(bad3) == -2))
    items.append(("判型 RL", rotate_kind(bad3) == "RL"))
    f3 = fix_by_key(r3, 30)
    items.append(("RL 修完整棵根还是 50", f3.key == 50))
    items.append(("RL 修完 30 这一支的根是 35", f3.left.key == 35))
    items.append(("RL 修完中序七个数有序", inorder(f3) == [30, 35, 40, 50, 70]))
    items.append(("RL 修完全平衡", max_bf(f3) <= 1))

    items.append(("LL 旋转保持中序", inorder(apply_rotation(ins_seed([30, 20, 10]), "LL")) == [10, 20, 30]))
    items.append(("LR 双旋保持中序", inorder(apply_rotation(ins_seed([30, 10, 20]), "LR")) == [10, 20, 30]))
    items.append(("RL 双旋保持中序", inorder(apply_rotation(ins_seed([10, 30, 20]), "RL")) == [10, 20, 30]))

    tree = ins_seed([50, 30, 70, 20, 40, 10])
    items.append(("六节点树在 50 处 LL 失衡", rotate_kind(find_unbalanced(tree)) == "LL" and find_unbalanced(tree).key == 50))
    tree2 = fix_by_key(tree, 50)
    items.append(("修完六节点树完全平衡", max_bf(tree2) <= 1))
    items.append(("修完六节点树高度 3", height(tree2) == 3))
    items.append(("修完六节点树根变 30", tree2.key == 30))

    items.append(("L1 答案 RR/40", LEVELS[0]["answers"] == ["RR", "40"]))
    items.append(("L2 答案 LL/30", LEVELS[1]["answers"] == ["LL", "30"]))
    items.append(("L3 答案 RL/35", LEVELS[2]["answers"] == ["RL", "35"]))

    g = Game()
    items.append(("开局第 1 关", g.level == 0 and g.score == 0.0))
    items.append(("开局树有 30 和 40", inorder(g.root) == [30, 40]))
    items.append(("三关合计 75", sum(25 for _ in LEVELS) == 75))

    good = 0
    for name, passed in items:
        if passed:
            good += 1
        else:
            print("FAIL: " + name)
    print("自检完成：{} 项 OK，{} 项 FAIL".format(good, len(items) - good))
    return len(items) - good


def ins_seed(keys):
    node = None
    for k in keys:
        node = insert(node, k)
    return node


def main():
    if "--check" in sys.argv:
        return 1 if check() else 0
    play()
    return 0


if __name__ == "__main__":
    sys.exit(main())