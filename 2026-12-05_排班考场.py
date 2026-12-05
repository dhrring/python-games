#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""排班考场 —— 把人和岗位一一配对（纯标准库）

n 个人、n 个岗位，每人只能占一个岗，每个岗只能一个人。表里是培训成本，
要把总成本压到最低。你手动配对，系统用匈牙利算法算出真正的最优解对比。

运行方式：
    python3 2026-12-05_排班考场.py          # 开始玩
    python3 2026-12-05_排班考场.py --check  # 跑自检（约 40 项断言）

命令表：
    show            重新打印成本表
    pair 姓名 岗位   把某人排到某岗（可反复改，后来的覆盖先前的）
    unassign 姓名   撤掉某人的岗位
    clear           清空全部安排
    check           提交当前安排，和最优解比总成本
    hint            透露最优解里的一对（本关扣 4 分）
    solve           直接看完整最优解（本关记 0 分）
    status          看当前关卡、已排成本、得分
    next            通过后进入下一关
    help            再显示一遍命令表
    q               退出

计分：每关 25 分。总成本等于最优 → 25；不超过最优的 110% → 12；否则 5。
满分 75。
"""

import contextlib
import io
import itertools
import random
import sys
import unicodedata

# ----------------------------------------------------------------------------
# 匈牙利算法（Kuhn-Munkres，O(n^3)）
# ----------------------------------------------------------------------------

def hungarian(cost):
    """返回 (安排列表, 最小总成本)。安排列表第 i 项是第 i 行分配给哪一列。"""
    n = len(cost)
    if n == 0:
        return [], 0
    INF = float("inf")
    u = [0] * (n + 1)      # 行势
    v = [0] * (n + 1)      # 列势
    p = [0] * (n + 1)      # p[j] = 匹配到列 j 的行号（1 起）
    way = [0] * (n + 1)

    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = INF
            j1 = -1
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1

    assign = [0] * n
    for j in range(1, n + 1):
        assign[p[j] - 1] = j - 1
    total = sum(cost[i][assign[i]] for i in range(n))
    return assign, total


def brute_force(cost):
    """穷举所有排列求最小成本，只用于小规模校验。"""
    n = len(cost)
    best, best_p = None, None
    for perm in itertools.permutations(range(n)):
        total = sum(cost[i][perm[i]] for i in range(n))
        if best is None or total < best:
            best, best_p = total, list(perm)
    return best_p, best


# ----------------------------------------------------------------------------
# 关卡
# ----------------------------------------------------------------------------

LEVELS = [
    {
        "title": "第一场：街角咖啡馆",
        "people": ["丁浩睿", "赵敏", "钱进", "孙悦"],
        "posts": ["收银", "拉花", "补货", "清洁"],
        "cost": [
            [4, 9, 3, 8],
            [7, 2, 6, 5],
            [6, 8, 9, 2],
            [5, 4, 7, 3],
        ],
        "brief": "四个人四个岗。别看谁最小就抢谁，抢完可能剩下很贵的配对。",
    },
    {
        "title": "第二场：快递分拣站",
        "people": ["甲", "乙", "丙", "丁", "戊"],
        "posts": ["早班", "中班", "晚班", "夜班", "机动"],
        "cost": [
            [9, 2, 7, 4, 6],
            [3, 8, 1, 6, 5],
            [7, 4, 9, 2, 8],
            [5, 6, 3, 9, 1],
            [2, 7, 5, 1, 4],
        ],
        "brief": "五个岗，有一列（夜班）整体便宜，但只有一个，得算清楚让给谁。",
    },
    {
        "title": "第三场：期末监考表",
        "people": ["张老师", "王老师", "李老师", "陈老师", "刘老师", "周老师"],
        "posts": ["一号楼", "二号楼", "三号楼", "实验楼", "体育馆", "备用"],
        "cost": [
            [6, 3, 8, 5, 9, 2],
            [4, 9, 2, 7, 5, 8],
            [8, 5, 6, 3, 2, 9],
            [3, 7, 4, 9, 6, 5],
            [9, 2, 5, 6, 4, 7],
            [5, 8, 9, 2, 3, 4],
        ],
        "brief": "六乘六，眼睛已经看不过来了——这时候交给算法，你负责验证。",
    },
]


def level_opt(lv):
    assign, total = hungarian(lv["cost"])
    return assign, total


def dwidth(text):
    """中文按两格宽算，终端里才对得齐。"""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def pad(text, width):
    return text + " " * max(0, width - dwidth(text))


def render_table(lv, pairs):
    people, posts, cost = lv["people"], lv["posts"], lv["cost"]
    pj = {q: j for j, q in enumerate(posts)}
    taken = {pj[q]: name for name, q in pairs.items() if q in pj}
    cells = []
    for i, name in enumerate(people):
        row = []
        for j in range(len(posts)):
            mark = "✓" if taken.get(j) == name else ""
            row.append("%d%s" % (cost[i][j], mark))
        cells.append(row)
    colw = [max([dwidth(posts[j])] + [dwidth(cells[i][j]) for i in range(len(people))]) + 2
            for j in range(len(posts))]
    namew = max(dwidth(n) for n in people) + 2
    lines = ["成本表（越小越省）",
             " " * namew + "".join(pad(posts[j], colw[j]) for j in range(len(posts)))]
    for i, name in enumerate(people):
        lines.append(pad(name, namew) + "".join(pad(cells[i][j], colw[j])
                                                for j in range(len(posts))))
    return "\n".join(lines)


def total_cost(lv, pairs):
    pi = {p: i for i, p in enumerate(lv["people"])}
    pj = {q: j for j, q in enumerate(lv["posts"])}
    return sum(lv["cost"][pi[n]][pj[q]] for n, q in pairs.items())


def judge(lv, pairs):
    """返回 (得分, 评语)。"""
    if len(pairs) < len(lv["people"]):
        return None, "还没排完：%d/%d 人。" % (len(pairs), len(lv["people"]))
    mine = total_cost(lv, pairs)
    _, best = level_opt(lv)
    if mine == best:
        return 25, "最优解！总成本 %d，一分没浪费。" % mine
    if mine <= best * 1.1:
        return 12, "很接近了：你 %d，最优 %d，差 %d。" % (mine, best, mine - best)
    return 5, "偏贵：你 %d，最优 %d，多花了 %d。" % (mine, best, mine - best)


HELP = """------------- 命令表 -------------
show            重新打印成本表
pair 姓名 岗位   排一个人（例：pair 赵敏 拉花）
unassign 姓名   撤掉某人的岗位
clear           清空全部安排
check           提交并判定
hint            透露最优解里的一对（扣 4 分）
solve           直接看最优解（本关 0 分）
status          看进度
next            通过后进入下一关
help            命令表
q               退出
----------------------------------"""


def play():
    print("=" * 62)
    print("  排班考场 —— 匈牙利算法在旁边盯着你")
    print("=" * 62)
    print("人数 = 岗位数，一人一岗。表格里是培训成本，目标是把总和压到最低。")
    print("输入 help 看命令表。\n")

    score = 0
    idx = 0
    while True:
        if idx >= len(LEVELS):
            print("=" * 62)
            print("三场全部排完！总分 %d / 75。" % score)
            if score >= 70:
                print("评价：人形匈牙利算法，配对一次到位。")
            elif score >= 45:
                print("评价：排得不错，偶尔被局部最优骗一下。")
            else:
                print("评价：先把「每行最小值直接抢」这个错误念头扔掉再试。")
            print("=" * 62)
            return
        lv = LEVELS[idx]
        pairs = {}
        cap = 25
        print("\n" + "-" * 62)
        print("第 %d 关｜%s" % (idx + 1, lv["title"]))
        print("-" * 62)
        print(lv["brief"])
        print(render_table(lv, pairs))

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
                print(render_table(lv, pairs))
                continue
            if cmd == "status":
                print("  第 %d 关｜已排 %d/%d 人｜当前成本 %s｜本关上限 %d 分｜累计 %d 分"
                      % (idx + 1, len(pairs), len(lv["people"]),
                         total_cost(lv, pairs) if pairs else "—", cap, score))
                continue
            if cmd == "clear":
                pairs.clear()
                print("  已清空。")
                continue
            if cmd == "unassign":
                if len(parts) < 2 or parts[1] not in pairs:
                    print("  这个人没排岗。")
                else:
                    pairs.pop(parts[1])
                    print("  已撤掉 %s 的岗位。" % parts[1])
                continue
            if cmd == "pair":
                if len(parts) < 3:
                    print("  用法：pair 姓名 岗位")
                    continue
                name, post = parts[1], parts[2]
                if name not in lv["people"]:
                    print("  没有这个人。可用：%s" % "、".join(lv["people"]))
                    continue
                if post not in lv["posts"]:
                    print("  没有这个岗。可用：%s" % "、".join(lv["posts"]))
                    continue
                for other, q in list(pairs.items()):
                    if q == post and other != name:
                        print("  %s 已经占着 %s 了，先 unassign %s。" % (other, post, other))
                        break
                else:
                    old = pairs.get(name)
                    pairs[name] = post
                    if old and old != post:
                        print("  %s：%s → %s（覆盖）" % (name, old, post))
                    else:
                        print("  %s → %s，成本 %d。当前总计 %d。"
                              % (name, post,
                                 lv["cost"][lv["people"].index(name)][lv["posts"].index(post)],
                                 total_cost(lv, pairs)))
                continue
            if cmd == "hint":
                if cap > 8:
                    cap = max(5, cap - 4)
                assign, _ = level_opt(lv)
                i = len(pairs) % len(lv["people"])
                print("  最优解里有这么一对：%s → %s（成本 %d）。本关上限降到 %d。"
                      % (lv["people"][i], lv["posts"][assign[i]],
                         lv["cost"][i][assign[i]], cap))
                continue
            if cmd == "solve":
                assign, best = level_opt(lv)
                print("  最优解（总成本 %d）：" % best)
                for i, name in enumerate(lv["people"]):
                    print("    %s → %s（%d）" % (name, lv["posts"][assign[i]], lv["cost"][i][assign[i]]))
                print("  本关记 0 分。输入 next 继续。")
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
            if cmd == "check":
                got, msg = judge(lv, pairs)
                if got is None:
                    print("  " + msg)
                    continue
                print("  " + msg)
                score += min(got, cap)
                print("  本关得 %d 分，累计 %d 分。输入 next 进入下一关。"
                      % (min(got, cap), score))
                while True:
                    try:
                        nxt = input("> ").strip().lower()
                    except EOFError:
                        return
                    if nxt in ("next", "n", ""):
                        break
                    if nxt in ("q", "quit", "exit"):
                        return
                    print("  输入 next 继续（或 q 退出）。")
                idx += 1
                break
            if cmd == "next":
                print("  还没通过这一关。")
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

    # 基础用例
    a, t = hungarian([[1, 2], [2, 1]])
    check("2x2 交叉最优", t == 2 and sorted(a) == [0, 1], "%r %r" % (a, t))
    a, t = hungarian([[0, 0, 0], [0, 0, 0], [0, 0, 0]])
    check("全零矩阵成本为 0", t == 0)
    a, t = hungarian([[5]])
    check("1x1", t == 5 and a == [0])
    check("空矩阵", hungarian([]) == ([], 0))
    a, t = hungarian([[1, 9], [9, 1]])
    check("对角最优", t == 2 and a == [0, 1], "%r %r" % (a, t))
    a, t = hungarian([[9, 1], [1, 9]])
    check("反对角最优", t == 2 and a == [1, 0], "%r %r" % (a, t))

    # 随机矩阵与穷举对照（固定种子，可复现）
    rng = random.Random(20261205)
    for trial in range(24):
        n = rng.choice([2, 3, 4, 5])
        mat = [[rng.randint(0, 20) for _ in range(n)] for _ in range(n)]
        _, got = hungarian(mat)
        _, want = brute_force(mat)
        check("随机 %d 阶第 %d 例" % (n, trial + 1), got == want, "%r vs %r" % (got, want))
        assign, _ = hungarian(mat)
        check("随机 %d 阶第 %d 例排列合法" % (n, trial + 1), sorted(assign) == list(range(n)))

    # 负成本也能处理（理论上不该出现，但算法不该怕）
    a, t = hungarian([[-1, 2], [2, -1]])
    check("负成本", t == -2)

    # 关卡矩阵：最优值硬编码，双算法互证
    hard = [None, None, None]
    for i, lv in enumerate(LEVELS):
        assign, best = level_opt(lv)
        _, bf = brute_force(lv["cost"])
        check("第%d关 匈牙利=穷举" % (i + 1), best == bf, "%r vs %r" % (best, bf))
        check("第%d关 排列合法" % (i + 1), sorted(assign) == list(range(len(lv["people"]))))
        hard[i] = best
    check("第一关最优 12", hard[0] == 12, hard[0])
    check("第二关最优 8", hard[1] == 8, hard[1])
    check("第三关最优 13", hard[2] == 13, hard[2])

    # 判分：最优 / 接近 / 太贵 / 未排完
    lv = LEVELS[0]
    assign, best = level_opt(lv)
    perfect = {lv["people"][i]: lv["posts"][assign[i]] for i in range(len(lv["people"]))}
    check("最优判 25", judge(lv, perfect)[0] == 25)
    got, msg = judge(lv, perfect)
    check("满分评语含最优", "最优" in msg, msg)
    check("未排完返回 None", judge(lv, {"丁浩睿": "收银"})[0] is None)
    # 造一个次优解：把前两列互换
    swap = dict(perfect)
    p0, p1 = lv["people"][0], lv["people"][1]
    swap[p0], swap[p1] = perfect[p1], perfect[p0]
    got_swap, _ = judge(lv, swap)
    check("次优解得分在 5~12", got_swap in (5, 12), got_swap)

    # 成本计算与表格渲染
    check("成本累计正确", total_cost(lv, perfect) == best)
    table = render_table(lv, perfect)
    check("表格含姓名与岗位", "丁浩睿" in table and "拉花" in table)
    check("表格标出已排", "✓" in table)
    check("空安排不标勾", "✓" not in render_table(lv, {}))

    # 完整对局：三关全最优 → 75 分
    script = []
    for lv in LEVELS:
        assign, _ = level_opt(lv)
        for i, name in enumerate(lv["people"]):
            script.append("pair %s %s" % (name, lv["posts"][assign[i]]))
        script += ["check", "next"]
    script.append("q")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("\n".join(script) + "\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    out = buf.getvalue()
    check("全优满分 75", "总分 75 / 75" in out, out[-300:])

    # 完整对局：全 solve → 0 分
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("solve\nnext\nsolve\nnext\nsolve\nnext\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    check("全看答案 0 分", "总分 0 / 75" in buf.getvalue())

    # 非法输入不收钱也不崩
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("pair 不存在 收银\npair 丁浩睿 不存在岗\npair 丁浩睿\nq\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    out = buf.getvalue()
    check("未知姓名被拒", "没有这个人" in out)
    check("未知岗位被拒", "没有这个岗" in out)

    # 同一岗位不能被两个人占
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("pair 丁浩睿 收银\npair 赵敏 收银\nq\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    check("岗位冲突被拦", "已经占着" in buf.getvalue())

    print("%d 项 OK，%d 项 FAIL" % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(self_test())
    try:
        play()
    except KeyboardInterrupt:
        print("\n已中断。")
