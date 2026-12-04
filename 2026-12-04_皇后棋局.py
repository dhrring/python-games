#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
皇后棋局 —— N 皇后摆放挑战（纯标准库，python3 直接运行）

【这是什么】
  经典的国际象棋谜题：在 n×n 的棋盘上摆 n 个皇后，让它们谁也吃不到谁。
  皇后能横着吃、竖着吃、斜着吃，所以约束是：
    每一行恰好一个、每一列至多一个、每条斜线（两个方向）至多一个。

【怎么玩】
  运行：python3 2026-12-04_皇后棋局.py
  五个关卡依次是 4×4、5×5、6×6、7×7、8×8。
  用 place 摆子，摆满后用 check 提交；系统会逐条告诉你哪两个皇后打架。

【命令表】
  board             查看当前棋盘
  place 行 列       在（行,列）放一个皇后，行列都从 1 开始
  remove 行 列      拿走这一格的皇后
  check             提交布局，判定是否过关
  hint              提示某一行的一个合法落点（会扣分）
  reset             清空本关重摆
  status            查看进度、扣分情况与总分
  next              过关后进入下一关
  help              再看一遍命令
  q                 退出

【计分】
  每关满 25 分：用一次 hint 扣 5 分，交一次不合格的 check 扣 3 分，保底 5 分。
  五关合计满分 125 分。

【一点背景】
  n 皇后解的数量并不随 n 单调增长：n=4 有 2 解，n=5 有 10 解，
  n=6 反而只有 4 解，n=7 有 40 解，n=8 有 92 解。
  程序里的数字是用回溯法现场数出来的，没有写死；过关后会把本关总解数告诉你。
  8 皇后共有 92 种摆法，但本质上只有 12 种（其余都是旋转、镜像的变形）。
"""

import sys

LEVELS = [
    (4, "四后小院"),
    (5, "五后回廊"),
    (6, "六后花园"),
    (7, "七后长廊"),
    (8, "八后大殿"),
]

QS = "♛"
DOT = "·"


# ---------------------------------------------------------------- 基础算法
def count_solutions(n):
    """回溯统计 n 皇后解的个数。用位掩码记录列、两条斜线的占用。"""
    count = 0

    def rec(row, cols, diag1, diag2):
        nonlocal count
        if row == n:
            count += 1
            return
        for c in range(n):
            if (cols >> c) & 1:
                continue
            if (diag1 >> (row + c)) & 1:
                continue
            if (diag2 >> (row - c + n - 1)) & 1:
                continue
            rec(row + 1, cols | (1 << c),
                diag1 | (1 << (row + c)),
                diag2 | (1 << (row - c + n - 1)))

    rec(0, 0, 0, 0)
    return count


def one_solution(n):
    """返回一个解，形式为 {行: 列}（0 基）。找不到返回 None。"""
    def rec(row, cols, diag1, diag2, acc):
        if row == n:
            return dict(acc)
        for c in range(n):
            if (cols >> c) & 1 or (diag1 >> (row + c)) & 1 or (diag2 >> (row - c + n - 1)) & 1:
                continue
            acc[row] = c
            got = rec(row + 1, cols | (1 << c),
                      diag1 | (1 << (row + c)),
                      diag2 | (1 << (row - c + n - 1)), acc)
            if got:
                return got
            del acc[row]
        return None

    return rec(0, 0, 0, 0, {})


def conflicts(rows, n):
    """检查布局，返回冲突描述列表。rows 为 {行: 列}（0 基）。"""
    out = []
    items = sorted(rows.items())
    for i in range(len(items)):
        r1, c1 = items[i]
        if not (0 <= r1 < n and 0 <= c1 < n):
            out.append("第 %d 行第 %d 列越界" % (r1 + 1, c1 + 1))
            continue
        for j in range(i + 1, len(items)):
            r2, c2 = items[j]
            if c1 == c2:
                out.append("第 %d、%d 行同在第 %d 列" % (r1 + 1, r2 + 1, c1 + 1))
            elif abs(r1 - r2) == abs(c1 - c2):
                out.append("第 %d 行第 %d 列 与 第 %d 行第 %d 列 在同一条斜线上"
                           % (r1 + 1, c1 + 1, r2 + 1, c2 + 1))
    return out


def render(rows, n):
    """把布局画成字符棋盘。"""
    lines = ["    " + " ".join("%d" % (c + 1) for c in range(n))]
    for r in range(n):
        cells = []
        for c in range(n):
            cells.append(QS if rows.get(r) == c else DOT)
        lines.append("%2d  " % (r + 1) + " ".join(cells))
    return "\n".join(lines)


def score_for(hints, fails):
    """单关得分：25 起扣，hint 每个 5 分，失败提交每次 3 分，保底 5 分。"""
    return max(5, 25 - 5 * hints - 3 * fails)


# ---------------------------------------------------------------- 游戏主体
class QueenGame:
    def __init__(self):
        self.idx = 0
        self.rows = {}
        self.hints = 0
        self.fails = 0
        self.total = 0
        self.solved = False
        self.done = False
        self.solution_cache = {}

    @property
    def n(self):
        return LEVELS[self.idx][0]

    @property
    def name(self):
        return LEVELS[self.idx][1]

    def solutions(self):
        n = self.n
        if n not in self.solution_cache:
            self.solution_cache[n] = count_solutions(n)
        return self.solution_cache[n]

    def level_intro(self):
        n = self.n
        print()
        print("=" * 46)
        print("第 %d 关 / 共 %d 关 —— %s（%d×%d）" % (self.idx + 1, len(LEVELS), self.name, n, n))
        print("=" * 46)
        print("目标：在棋盘上放下 %d 个皇后，横、竖、斜都不互相攻击。" % n)
        print("提示：每行必须且只能有一个皇后，共 %d 行 %d 列。" % (n, n))
        print("命令：place 行 列 | board | check | hint | status | help")

    def show(self):
        print(render(self.rows, self.n))

    def do_place(self, a, b):
        n = self.n
        if not (0 <= a < n and 0 <= b < n):
            print("坐标超出棋盘，行列都应在 1..%d 之间。" % n)
            return
        if a in self.rows:
            print("第 %d 行已经有皇后了，先 remove 再放。" % (a + 1))
            return
        self.rows[a] = b
        print("已在第 %d 行第 %d 列放上皇后（当前 %d/%d）。" % (a + 1, b + 1, len(self.rows), n))

    def do_remove(self, a, b):
        if self.rows.get(a) == b:
            del self.rows[a]
            print("已拿走第 %d 行第 %d 列的皇后。" % (a + 1, b + 1))
        elif a in self.rows:
            print("第 %d 行的皇后在第 %d 列，不在这里。" % (a + 1, self.rows[a] + 1))
        else:
            print("第 %d 行没有皇后。" % (a + 1))

    def do_check(self):
        n = self.n
        if self.solved:
            print("本关已过关，输入 next 进入下一关。")
            return
        if len(self.rows) < n:
            self.fails += 1
            print("还没摆满：已有 %d 个皇后，还差 %d 个。本次提交记一次失误。"
                  % (len(self.rows), n - len(self.rows)))
            return
        bad = conflicts(self.rows, n)
        if bad:
            self.fails += 1
            print("不通过，共 %d 处冲突：" % len(bad))
            for line in bad[:8]:
                print("  × " + line)
            if len(bad) > 8:
                print("  …… 还有 %d 处" % (len(bad) - 8))
            print("（本次提交记一次失误，本关扣 3 分）")
            return
        got = score_for(self.hints, self.fails)
        self.solved = True
        self.total += got
        print("通过！%d 个皇后互不攻击，本关得 %d 分。" % (n, got))
        print("知识补充：%d 皇后一共有 %d 种摆法（本程序回溯统计）。" % (n, self.solutions()))
        print("当前总分 %d 分。输入 next 进入下一关。" % self.total)

    def do_hint(self):
        if self.solved:
            print("本关已过关，直接 next 吧。")
            return
        sol = one_solution(self.n)
        free = [r for r in range(self.n) if r not in self.rows]
        if not free:
            print("棋盘已摆满，直接用 check 提交吧。")
            return
        r = free[0]
        self.hints += 1
        print("提示：第 %d 行可以放在第 %d 列。（已用 %d 次提示，本关得分上限下降）"
              % (r + 1, sol[r] + 1, self.hints))

    def do_status(self):
        n = self.n
        print("关卡：%d/%d  %s（%d×%d）" % (self.idx + 1, len(LEVELS), self.name, n, n))
        print("已放皇后：%d/%d    提示次数：%d    失误次数：%d"
              % (len(self.rows), n, self.hints, self.fails))
        print("本关当前可得：%d 分    累计：%d 分" % (score_for(self.hints, self.fails), self.total))

    def do_next(self):
        if not self.solved:
            print("本关还没通过，先用 check 提交一个合法布局。")
            return
        if self.idx + 1 >= len(LEVELS):
            self.finish()
            return
        self.idx += 1
        self.rows = {}
        self.hints = 0
        self.fails = 0
        self.solved = False
        self.level_intro()

    def finish(self):
        self.done = True
        full = 25 * len(LEVELS)
        print()
        print("=" * 46)
        print("全部通关！总分 %d / %d。" % (self.total, full))
        rate = self.total / full
        if rate >= 0.95:
            print("评价：皇后区的不败传说。")
        elif rate >= 0.8:
            print("评价：布局高手，只剩一点小失误。")
        elif rate >= 0.6:
            print("评价：稳稳过关，可以试试不用提示重打一遍。")
        else:
            print("评价：过关就是胜利，多试几次会更快。")
        print("=" * 46)

    # -------------------------------------------------- 命令分发
    def handle(self, line):
        """处理一行输入；返回 False 表示要退出。"""
        parts = line.strip().split()
        if not parts:
            return True
        cmd = parts[0].lower()

        if cmd in ("q", "quit", "exit", "退出"):
            print("下次再来摆棋。")
            return False
        if cmd in ("help", "h", "帮助", "?"):
            print(HELP)
            return True
        if cmd in ("board", "b", "看棋", "棋盘"):
            self.show()
            return True
        if cmd in ("status", "s", "状态"):
            self.do_status()
            return True
        if cmd in ("check", "c", "提交"):
            self.do_check()
            return True
        if cmd in ("hint", "提示"):
            self.do_hint()
            return True
        if cmd in ("reset", "重来"):
            self.rows = {}
            print("已清空本关棋盘（提示与失误记录保留）。")
            return True
        if cmd in ("next", "n", "下一关"):
            self.do_next()
            return True
        if cmd in ("place", "p", "放"):
            if len(parts) != 3 or not (parts[1].isdigit() and parts[2].isdigit()):
                print("用法：place 行 列，例如 place 1 3")
                return True
            self.do_place(int(parts[1]) - 1, int(parts[2]) - 1)
            return True
        if cmd in ("remove", "r", "拿走"):
            if len(parts) != 3 or not (parts[1].isdigit() and parts[2].isdigit()):
                print("用法：remove 行 列，例如 remove 1 3")
                return True
            self.do_remove(int(parts[1]) - 1, int(parts[2]) - 1)
            return True
        print("没听懂「%s」，输入 help 看命令表。" % parts[0])
        return True


HELP = """命令表：
  board             查看当前棋盘
  place 行 列       放一个皇后（行列从 1 开始）
  remove 行 列      拿走皇后
  check             提交布局并判定
  hint              提示一个合法落点（扣 5 分）
  reset             清空本关
  status            查看进度与得分
  next              过关后进入下一关
  q                 退出"""


def play():
    print("皇后棋局 —— 五关 N 皇后")
    print("目标：让 n 个皇后互不攻击（不同行、不同列、不同斜线）。")
    print("输入 help 看命令，输入 q 退出。")
    g = QueenGame()
    g.level_intro()
    while True:
        try:
            line = input("\n> ")
        except (EOFError, KeyboardInterrupt):
            print()
            print("已退出。")
            break
        if not g.handle(line):
            break
        if g.done:
            break


# ---------------------------------------------------------------- 自检
def self_test():
    import io
    import contextlib
    rep = []

    def t(cond, name):
        rep.append((bool(cond), name))

    # 解数
    t(count_solutions(1) == 1, "1 皇后解数为 1")
    t(count_solutions(2) == 0, "2 皇后无解")
    t(count_solutions(3) == 0, "3 皇后无解")
    t(count_solutions(4) == 2, "4 皇后解数为 2")
    t(count_solutions(5) == 10, "5 皇后解数为 10")
    t(count_solutions(6) == 4, "6 皇后解数为 4")
    t(count_solutions(7) == 40, "7 皇后解数为 40")
    t(count_solutions(8) == 92, "8 皇后解数为 92")

    # 构造解合法
    for n in range(4, 9):
        sol = one_solution(n)
        t(sol is not None, "%d 皇后能构造出解" % n)
        t(len(sol) == n, "%d 皇后解的行数等于 n" % n)
        t(conflicts(sol, n) == [], "%d 皇后构造解零冲突" % n)
        t(sorted(sol.values()) == list(range(n)), "%d 皇后解恰好占满每列" % n)

    # 冲突检测
    t(conflicts({0: 0, 1: 0}, 2) != [], "同列被检出")
    t(conflicts({0: 0, 1: 1}, 2) != [], "主对角线被检出")
    t(conflicts({0: 1, 1: 0}, 2) != [], "副对角线被检出")
    t(conflicts({0: 0, 1: 2}, 4) == [], "不同行列斜线的两子不冲突")
    t(conflicts({0: 1, 1: 3, 2: 0, 3: 2}, 4) == [], "4 皇后经典解 [1,3,0,2] 合法")
    t(conflicts({0: 0, 2: 2, 4: 4}, 5) != [], "长斜线三子被检出")
    t(len(conflicts({0: 0, 1: 0, 2: 1}, 3)) >= 2, "多处冲突全部报出")
    t(conflicts({0: 9}, 4) != [], "越界坐标被检出")

    # 渲染
    out = render({0: 0, 1: 2}, 4)
    t(out.count(QS) == 2, "棋盘画出两个皇后")
    t(out.count(DOT) == 14, "4×4 棋盘其余 14 格是空点")
    t("1 2 3 4" in out, "棋盘带列号")
    t(out.splitlines()[-1].startswith(" 4"), "棋盘带行号")
    t(render({}, 5).count(DOT) == 25, "空棋盘 25 个空点")

    # 计分
    t(score_for(0, 0) == 25, "零扣分得 25")
    t(score_for(1, 0) == 20, "一次提示得 20")
    t(score_for(0, 1) == 22, "一次失误得 22")
    t(score_for(2, 1) == 12, "两次提示加一次失误得 12")
    t(score_for(9, 9) == 5, "扣到底保底 5 分")
    t(25 * len(LEVELS) == 125, "五关满分 125")
    t([n for n, _ in LEVELS] == [4, 5, 6, 7, 8], "关卡 n 递增 4..8")

    # 流程（屏蔽游戏正文输出，只统计断言）
    import io as _io
    import contextlib as _ctx
    buf = _io.StringIO()
    with _ctx.redirect_stdout(buf):
        g = QueenGame()
        t(g.n == 4 and g.idx == 0, "开局是 4 皇后")
        g.handle("place 1 1")
        t(g.rows == {0: 0}, "place 生效")
        g.handle("place 1 2")
        t(g.rows == {0: 0}, "同一行重复放置被拒绝")
        g.handle("place 9 9")
        t(g.rows == {0: 0}, "越界放置被拒绝")
        g.handle("remove 1 2")
        t(g.rows == {0: 0}, "拿错格子不生效")
        g.handle("remove 1 1")
        t(g.rows == {}, "remove 生效")
        g.handle("check")
        t(g.fails == 1 and not g.solved, "未摆满提交记失误且不过关")
        for r, c in [(0, 1), (1, 3), (2, 0), (3, 2)]:
            g.handle("place %d %d" % (r + 1, c + 1))
        g.handle("check")
        t(g.solved and g.total == 22, "摆出正解过关并按失误扣分")
        g.handle("next")
        t(g.idx == 1 and g.rows == {} and g.fails == 0, "next 进入下一关并重置")
        t(g.n == 5, "第二关是 5 皇后")
        g.handle("hint")
        t(g.hints == 1, "hint 计次")
        g.handle("status")
        g.handle("next")
        t(g.idx == 1, "未过关不能 next")
        t(g.handle("q") is False, "q 触发退出")
        for bad in ["", "乱敲", "place", "place a b", "remove 1"]:
            t(g.handle(bad) is True, "异常输入不崩溃：%r" % bad)

    ok = sum(1 for c, _ in rep if c)
    bad = [(c, n) for c, n in rep if not c]
    for c, name in rep:
        if not c:
            print("FAIL:", name)
    print("%d 项 OK，%d 项 FAIL" % (ok, len(rep) - ok))
    return 0 if not bad else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("--check", "--test"):
        sys.exit(self_test())
    play()
