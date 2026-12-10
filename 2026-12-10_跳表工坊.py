#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
跳表工坊（Skip List Workshop）—— 三层关卡的数据结构实验台

背景
    链表的查找只能一个一个往后走，O(n) 太慢；给链表加几层"快速通道"，
    上层节点稀疏、可以大步跳，下层节点最密、负责落地，就得到跳表。
    查找时从最高层出发，能往前就往前，走不动就往下一层，平均 O(log n)。

玩法
    结构由"抛硬币"决定：每个 key 的层数 = 1 + 连续出现正面（1 位）的次数，
    用一个确定性的哈希模拟硬币，所以同一个 key 每次都落在同一层，方便复盘。

关卡
    第 1 关 建塔：按给定的 8 个数字插入，插完看每层的链长。
    第 2 关 预言步数：对 3 个 key 先预测查找步数，再用「查」实测比对。
    第 3 关 退化对照：执行「退」，把跳表压成单层链表，再用「比」对照两版步数。

命令表
    插 <数>      插入一个 key（仅第 1 关）
    查 <数>      查找并报告走了几步
    扫 <数>      顺序扫描要几步（对照组）
    比 <数>      跳表版 vs 退化版的步数对照
    预 <数> <步> 第 2 关：预测某个 key 的查找步数
    表           打印各层链条
    层 <数>      查看某个 key 的层数
    退           把跳表压成单层（第 3 关用）
    提示 / 状态 / 下一关 / 帮助 / 退出

运行
    python3 2026-12-10_跳表工坊.py
    python3 2026-12-10_跳表工坊.py --check   # 自检，非交互
"""

import sys
import hashlib

MAX_LEVEL = 5
HELP_TEXT = """命令表：
  插 <数>       插入 key（仅第 1 关）
  查 <数>       查找，报告跳表步数
  扫 <数>       顺序扫描步数（对照组）
  比 <数>       跳表 vs 单层链表 的步数对照
  预 <数> <步>  第 2 关预测查找步数
  表            打印各层链条
  层 <数>       查看 key 的层数
  退            压成单层链表（第 3 关）
  提示 / 状态 / 下一关 / 帮助 / 退出"""


def h12(text):
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:12], 16)


class Node(object):
    __slots__ = ("key", "fwd")

    def __init__(self, key, level):
        self.key = key
        self.fwd = [None] * level


class SkipList(object):
    def __init__(self, flat=False, max_level=MAX_LEVEL):
        self.max_level = max_level
        self.flat = flat
        self.head = Node(None, max_level)
        self.size = 0

    def level_of(self, key):
        if self.flat:
            return 1
        h = h12("k{}".format(key))
        lv = 1
        while lv < self.max_level and ((h >> (lv - 1)) & 1):
            lv += 1
        return lv

    def insert(self, key):
        upd = [None] * self.max_level
        cur = self.head
        for i in range(self.max_level - 1, -1, -1):
            while cur.fwd[i] is not None and cur.fwd[i].key < key:
                cur = cur.fwd[i]
            upd[i] = cur
        nxt = cur.fwd[0]
        if nxt is not None and nxt.key == key:
            return False
        lv = self.level_of(key)
        node = Node(key, lv)
        for i in range(lv):
            node.fwd[i] = upd[i].fwd[i]
            upd[i].fwd[i] = node
        self.size += 1
        return True

    def search(self, key):
        cur = self.head
        steps = 0
        for i in range(self.max_level - 1, -1, -1):
            while cur.fwd[i] is not None and cur.fwd[i].key < key:
                cur = cur.fwd[i]
                steps += 1
        nxt = cur.fwd[0]
        if nxt is not None and nxt.key == key:
            steps += 1
            return True, steps
        return False, steps

    def keys(self):
        out = []
        cur = self.head.fwd[0]
        while cur is not None:
            out.append(cur.key)
            cur = cur.fwd[0]
        return out

    def heights(self):
        out = {}
        cur = self.head.fwd[0]
        while cur is not None:
            out[cur.key] = len(cur.fwd)
            cur = cur.fwd[0]
        return out

    def render(self):
        lines = []
        for i in range(self.max_level - 1, -1, -1):
            cells = []
            cur = self.head.fwd[i]
            while cur is not None:
                cells.append(str(cur.key))
                cur = cur.fwd[i]
            lines.append("L{} | {}".format(i + 1, " -> ".join(cells) if cells else "(空)"))
        return "\n".join(lines)


L1_KEYS = [12, 5, 27, 3, 41, 19, 8, 33]
L2_KEYS = [7, 14, 21, 28, 35, 42, 49, 56, 63, 70, 77, 84]
L2_TARGETS = [21, 63, 84]
L3_KEY = 63


class Game(object):
    def __init__(self):
        self.level = 1
        self.score = 0
        self.passed = {1: False, 2: False, 3: False}
        self.hints = {1: 3, 2: 3, 3: 3}
        self.list = SkipList()
        self.flat_list = None
        self.inserted = set()
        self.predicted = {}
        self.compared = False
        self.setup_level()

    def setup_level(self):
        self.list = SkipList()
        if self.level == 1:
            self.inserted = set()
        elif self.level == 2:
            for k in L2_KEYS:
                self.list.insert(k)
            self.predicted = {}
        elif self.level == 3:
            for k in L2_KEYS:
                self.list.insert(k)
            self.compared = False

    def build_flat(self):
        flat = SkipList(flat=True)
        for k in self.list.keys():
            flat.insert(k)
        self.flat_list = flat
        return flat

    def scan_steps(self, key, keys=None):
        ks = keys if keys is not None else self.list.keys()
        for idx, k in enumerate(ks):
            if k == key:
                return idx + 1
        return len(ks)

    def add(self, n):
        self.score = min(75, self.score + n)

    def cmd_insert(self, arg):
        if self.level != 1:
            print("这一关不用手动插入，列表已经建好了。")
            return
        try:
            key = int(arg)
        except ValueError:
            print("请输入整数。")
            return
        ok = self.list.insert(key)
        if ok:
            self.inserted.add(key)
            print("已插入 {}，层数 {}，当前 {} 个节点。".format(key, self.list.level_of(key), self.list.size))
        else:
            print("{} 已经在表里了。".format(key))
        need = set(L1_KEYS) - self.inserted
        if not need and not self.passed[1]:
            self.passed[1] = True
            self.add(25)
            print("\n第 1 关完成！八个数全部就位，得 25 分。")
            print(self.list.render())
            print("对比一下：这 8 个数顺序扫描平均要 4.5 步，跳表上面几层能直接跨过去。")

    def cmd_search(self, arg):
        try:
            key = int(arg)
        except ValueError:
            print("请输入整数。")
            return
        found, steps = self.list.search(key)
        if found:
            print("命中 {}：走了 {} 步（共 {} 个节点）。".format(key, steps, self.list.size))
        else:
            print("没找到 {}：走了 {} 步后落地到空位。".format(key, steps))
        if self.level == 2 and not self.passed[2]:
            self.check_predictions()

    def cmd_predict(self, arg):
        if self.level != 2:
            print("预测只在第 2 关有效。")
            return
        parts = arg.split()
        if len(parts) != 2:
            print("格式：预 <数> <步数>")
            return
        try:
            key, guess = int(parts[0]), int(parts[1])
        except ValueError:
            print("两个参数都要是整数。")
            return
        if key not in L2_TARGETS:
            print("要预测的是 {} 中的任意一个。".format("、".join(str(t) for t in L2_TARGETS)))
            return
        found, steps = self.list.search(key)
        self.predicted[key] = guess
        if guess == steps:
            print("对了！{} 确实走 {} 步。".format(key, steps))
        else:
            print("不对，{} 实际走 {} 步。".format(key, steps))
        self.check_predictions()

    def check_predictions(self):
        if self.passed[2]:
            return
        if not all(t in self.predicted for t in L2_TARGETS):
            return
        right = sum(1 for t in L2_TARGETS if self.predicted[t] == self.list.search(t)[1])
        if right == 3:
            self.passed[2] = True
            self.add(25)
            print("\n第 2 关完成！三题全中，得 25 分。")
        elif right:
            print("三题里对了 {} 题，全部猜中才过关（可以改答案重来）。".format(right))

    def cmd_compare(self, arg):
        if self.level != 3:
            print("对照实验在第 3 关。")
            return
        if self.flat_list is None:
            print("先执行「退」把表压成单层，再做对照。")
            return
        try:
            key = int(arg)
        except ValueError:
            print("请输入整数。")
            return
        f1, s1 = self.list.search(key)
        f2, s2 = self.flat_list.search(key)
        print("跳表版：{} 步（命中 {}）".format(s1, "是" if f1 else "否"))
        print("退化版：{} 步（命中 {}）".format(s2, "是" if f2 else "否"))
        if s2 > 0:
            print("压缩比：跳表只用退化版的 {:.0f}%".format(100.0 * s1 / s2))
        self.compared = True
        if not self.passed[3]:
            self.passed[3] = True
            self.add(25)
            print("\n第 3 关完成！差别看清楚了：层数不是装饰，是让上层能够大跨度跳跃。得 25 分。")

    def cmd_flat(self):
        if self.level != 3:
            print("退化实验在第 3 关。")
            return
        flat = self.build_flat()
        print("已压成单层链表，{} 个节点全在 L1，上层全空。".format(flat.size))
        print(flat.render())
        print("此时查找只能沿着 L1 一个一个往后挪，跳表退化成随机访问不了的链表。")

    def cmd_table(self):
        print(self.list.render())
        if self.flat_list is not None:
            print("—— 退化版 ——")
            print(self.flat_list.render())

    def cmd_height(self, arg):
        try:
            key = int(arg)
        except ValueError:
            print("请输入整数。")
            return
        hs = self.list.heights()
        if key in hs:
            print("{} 位于 L{}（最高层 L{}）。".format(key, hs[key], MAX_LEVEL))
        else:
            print("表里没有 {}。".format(key))

    def hint(self):
        if self.hints[self.level] <= 0:
            print("这一关的提示用完了。")
            return
        self.hints[self.level] -= 1
        tips = {
            1: "插入顺序不要求严格递增，跳表自己能维护顺序。插完用「表」看看高层是不是稀稀拉拉、L1 是不是密密麻麻。",
            2: "先「查 21」看到步数，再推别的。关键：从 L5 开始走，每跨一个节点算一步，最后落到目标再算一步。",
            3: "「退」之后整张表只剩 L1，再「比 63」就同时看到两版步数。可以再「比 21」「比 84」多比几个。",
        }
        print("提示（还剩 {} 次）：{}".format(self.hints[self.level], tips[self.level]))

    def status(self):
        print("第 {} 关 | 得分 {} / 75 | 节点 {} | 插入进度 {}/{}".format(
            self.level, self.score, self.list.size, len(self.inserted), len(L1_KEYS)))
        print("过关情况：" + "、".join("第{}关{}".format(k, "✔" if v else "✘") for k, v in self.passed.items()))

    def next_level(self):
        if not self.passed[self.level]:
            print("这一关还没过。")
            return
        if self.level >= 3:
            print("三关都过了，总分 {} / 75。".format(self.score))
            return
        self.level += 1
        self.setup_level()
        print("\n进入第 {} 关。".format(self.level))
        self.level_intro()

    def level_intro(self):
        if self.level == 1:
            print("第 1 关 建塔：依次插入 {}。".format("、".join(str(k) for k in L1_KEYS)))
        elif self.level == 2:
            print("第 2 关 预言步数：列表已建好（{} 个节点）。".format(len(L2_KEYS)))
            print("请对 {} 各预测一次步数，格式「预 21 5」，三题全中过关。".format("、".join(str(t) for t in L2_TARGETS)))
        elif self.level == 3:
            print("第 3 关 退化对照：先「退」压成单层，再「比 {}」看两版步数。".format(L3_KEY))

    def run(self):
        print("跳表工坊 —— 给链表装上快速通道\n")
        self.level_intro()
        print("输入「帮助」看命令表，「退出」结束。")
        while True:
            try:
                line = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                return
            if not line:
                continue
            parts = line.split(None, 1)
            cmd = parts[0]
            arg = parts[1] if len(parts) > 1 else ""
            if cmd in ("退出", "exit", "quit"):
                print("本次得分 {} / 75。".format(self.score))
                return
            elif cmd == "帮助":
                print(HELP_TEXT)
            elif cmd == "插":
                self.cmd_insert(arg)
            elif cmd == "查":
                self.cmd_search(arg)
            elif cmd == "扫":
                try:
                    key = int(arg)
                except ValueError:
                    print("请输入整数。")
                    continue
                print("顺序扫描 {} 步。".format(self.scan_steps(key)))
            elif cmd == "比":
                self.cmd_compare(arg)
            elif cmd == "预":
                self.cmd_predict(arg)
            elif cmd == "表":
                self.cmd_table()
            elif cmd == "层":
                self.cmd_height(arg)
            elif cmd == "退":
                self.cmd_flat()
            elif cmd == "提示":
                self.hint()
            elif cmd == "状态":
                self.status()
            elif cmd == "下一关":
                self.next_level()
            else:
                print("没有这个命令，「帮助」看一下。")


def run_checks():
    ok = 0
    fail = 0

    def chk(cond, name):
        nonlocal ok, fail
        if cond:
            ok += 1
            print("[OK] " + name)
        else:
            fail += 1
            print("[FAIL] " + name)

    sl = SkipList()
    for k in L2_KEYS:
        chk(sl.insert(k), "插入 {}".format(k))
    chk(sl.size == len(L2_KEYS), "节点数等于键数")
    chk(sl.keys() == sorted(L2_KEYS), "L1 顺序递增")
    hs = sl.heights()
    chk(all(hs[k] == SkipList().level_of(k) for k in L2_KEYS), "层数与哈希规则一致")
    chk(max(hs.values()) <= MAX_LEVEL and min(hs.values()) >= 1, "层数落在 1..5")
    bad = [k for k in range(0, 100) if sl.search(k)[0] != (k in set(L2_KEYS))]
    chk(not bad, "0..99 的命中判断全部正确")
    chk(sl.search(21)[1] >= 1, "命中时至少 1 步")
    chk(sl.insert(21) is False and sl.size == len(L2_KEYS), "重复插入被拒绝")

    flat = SkipList(flat=True)
    for k in L2_KEYS:
        flat.insert(k)
    fh = flat.heights()
    chk(all(v == 1 for v in fh.values()), "退化版全部单层")
    ranks = flat.keys()
    chk(all(flat.search(k)[1] == ranks.index(k) + 1 for k in L2_KEYS), "退化版步数等于名次")
    cmp_ok = all(sl.search(k)[1] <= flat.search(k)[1] for k in L2_KEYS)
    chk(cmp_ok, "跳表步数不大于退化版")
    chk(sl.render().count("L") >= 5, "渲染输出包含各层")

    g = Game()
    chk(g.level == 1 and g.score == 0, "初始状态")
    for k in L1_KEYS:
        g.cmd_insert(str(k))
    chk(g.passed[1], "第 1 关插入完毕自动过关")
    g.score = 0
    g.level = 2
    g.setup_level()
    answers = {t: g.list.search(t)[1] for t in L2_TARGETS}
    for t in L2_TARGETS:
        g.cmd_predict("{} {}".format(t, answers[t]))
    chk(g.passed[2], "第 2 关三题全中过关")
    g.level = 3
    g.setup_level()
    g.cmd_flat()
    g.cmd_compare(str(L3_KEY))
    chk(g.passed[3], "第 3 关对照后过关")
    print("\n自检完成：{} 项 OK，{} 项 FAIL".format(ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        sys.exit(run_checks())
    try:
        Game().run()
    except KeyboardInterrupt:
        print("\n再见。")
