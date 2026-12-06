#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""感知机训练营 —— 手动调权重，教一台 1958 年的“单层感知机”认逻辑门

玩法
----
一台单层感知机只有一个公式：

    y = 1  当  w1·x1 + w2·x2 + b ≥ 0
    y = 0  否则

四个样本点就是真值表的四行：(0,0) (0,1) (1,0) (1,1)。
你要给出 w1、w2、b，让这台机器把点分对。

三关：
  第一关 与门 AND —— 只有两个都为 1 才输出 1
  第二关 或门 OR  —— 有一个 1 就输出 1
  第三关 异或 XOR —— 两个不同才输出 1（注意：这关可能让你卡住）

命令
----
  w 1 1 -1.5     设置权重 w1=1，w2=1，b=-1.5
  eval           按当前权重视察四个点的判断与准确率
  grid           画出 5×5 的判定区域（# 为 1，. 为 0）
  hint           花 3 分买一条提示
  give           放弃本关，得 5 分
  status         查看本关状态与总分
  next           过关后进入下一关
  help           重看玩法
  q              退出

每关达到目标准确率得 25 分，提示每次 -3 分，最低 5 分。

运行：python3 2026-12-06_感知机训练营.py
自检：python3 2026-12-06_感知机训练营.py --check
"""

import sys

POINTS = [(0, 0), (0, 1), (1, 0), (1, 1)]

GATES = {
    "AND": [0, 0, 0, 1],
    "OR": [0, 1, 1, 1],
    "XOR": [0, 1, 1, 0],
}


def predict(w1, w2, b, x1, x2):
    return 1 if w1 * x1 + w2 * x2 + b >= 0 else 0


def accuracy(w1, w2, b, labels):
    hit = 0
    for (x1, x2), y in zip(POINTS, labels):
        if predict(w1, w2, b, x1, x2) == y:
            hit += 1
    return hit / len(labels)


def grid_text(w1, w2, b, n=5):
    """在 [-0.25, 1.25] 上画 n×n 判定区域。"""
    lines = []
    for i in range(n):
        x2 = 1.25 - (1.5 * i) / (n - 1)
        row = ""
        for j in range(n):
            x1 = -0.25 + (1.5 * j) / (n - 1)
            row += "#" if predict(w1, w2, b, x1, x2) == 1 else "."
        lines.append(row)
    return lines


LEVELS = [
    {
        "gate": "AND",
        "title": "第一关 · 与门 AND",
        "target": 1.0,
        "hint": "AND 只有一个点在右上角该输出 1。可以让两个权重都为正，"
                "把偏置压到负得刚好排除 (1,1) 以外的一切，试试 w1=1 w2=1 b=-1.5。",
    },
    {
        "gate": "OR",
        "title": "第二关 · 或门 OR",
        "target": 1.0,
        "hint": "OR 只有左下角该输出 0。权重仍取正，但偏置只要越过 -1 一点就行，"
                "试试 w1=1 w2=1 b=-0.5。",
    },
    {
        "gate": "XOR",
        "title": "第三关 · 异或 XOR（小心陷阱）",
        "target": 0.75,
        "hint": "一条直线永远切不出“对角相同、相邻不同”的两组点。"
                "本关只要 75% 就算过关——这不是你不行，是单层感知机的极限。",
    },
]


def score_of(hints, passed):
    """过关 25 分，未过关 5 分，每次提示 -3，下限 0。"""
    base = 25 if passed else 5
    return max(0, base - 3 * hints)


def show_help():
    print("""
【玩法】y = 1 当 w1·x1 + w2·x2 + b ≥ 0，否则 0。
四个点就是真值表：(0,0) (0,1) (1,0) (1,1)。
输入 `w 1 1 -1.5` 设权重，`eval` 看准确率，`grid` 看判定区域。
达到目标准确率得 25 分；每次 hint -3 分；give 放弃得 5 分。
""")


def eval_text(w1, w2, b, labels):
    lines = []
    hit = 0
    for (x1, x2), y in zip(POINTS, labels):
        p = predict(w1, w2, b, x1, x2)
        ok = p == y
        hit += 1 if ok else 0
        lines.append("  (%d,%d)  真值 %d  预测 %d  %s"
                     % (x1, x2, y, p, "✔" if ok else "✘"))
    return "\n".join(lines), hit / len(labels)


def play_level(idx, lv, state):
    labels = GATES[lv["gate"]]
    w1, w2, b = 0.0, 0.0, 0.0
    hints = 0
    print("\n" + "=" * 60)
    print(lv["title"])
    print("目标准确率：%d%%　（当前权重 w1=0 w2=0 b=0，全部判 1）"
          % round(lv["target"] * 100))
    print("真值表：" + "  ".join("(%d,%d)->%d" % (p[0], p[1], y)
                               for p, y in zip(POINTS, labels)))
    print("=" * 60)

    while True:
        try:
            raw = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。")
            return None
        if raw in ("q", "quit", "exit"):
            print("已退出。")
            return None
        if raw == "help":
            show_help()
            continue
        if raw == "status":
            print("第 %d 关，权重 w1=%g w2=%g b=%g，已用提示 %d 次，当前总分 %d"
                  % (idx + 1, w1, w2, b, hints, state["total"]))
            continue
        if raw.startswith("w"):
            parts = raw.split()
            if len(parts) != 4:
                print("用法：w 1 1 -1.5（依次给 w1、w2、b）")
                continue
            try:
                nw1, nw2, nb = (float(x) for x in parts[1:])
            except ValueError:
                print("三个数必须是数字，例如：w 1 1 -1.5")
                continue
            w1, w2, b = nw1, nw2, nb
            print("已设置 w1=%g w2=%g b=%g。输入 eval 看看效果。" % (w1, w2, b))
            continue
        if raw == "eval":
            body, acc = eval_text(w1, w2, b, labels)
            print("权重 w1=%g w2=%g b=%g" % (w1, w2, b))
            print(body)
            print("准确率：%d%%　（目标 %d%%）"
                  % (round(acc * 100), round(lv["target"] * 100)))
            if acc >= lv["target"]:
                sc = score_of(hints, True)
                print("★ 达标！本关得 %d 分。输入 next 继续。" % sc)
                lv["done"] = sc
                return sc
            continue
        if raw == "grid":
            for row in grid_text(w1, w2, b):
                print("   " + row)
            print("   （# 判 1，. 判 0；左上角是 x2 大、x1 小）")
            continue
        if raw == "hint":
            hints += 1
            print("提示（-3 分）：" + lv["hint"])
            continue
        if raw == "give":
            print("本关放弃，记 5 分……但第三关值得再想想。")
            sc = score_of(hints, False)
            lv["done"] = sc
            return sc
        if raw == "next":
            if "done" in lv:
                return lv["done"]
            print("还没达标，先 eval 看看准确率。")
            continue
        print("未识别的命令。可输入 w 1 1 -1.5 / eval / grid / hint / give / status / help / q")


def play():
    print("""
============================================================
  感 知 机 训 练 营
  只有三个旋钮，你能教会它逻辑门吗？
============================================================""")
    show_help()
    state = {"total": 0}
    for idx, lv in enumerate(LEVELS):
        sc = play_level(idx, lv, state)
        if sc is None:
            return
        state["total"] += sc
        if idx == 2 and lv["gate"] == "XOR" and state["total"] > 0:
            print("\n【补充】XOR 无论怎么调这三个旋钮，最高只有 75%——"
                  "因为一条直线切不开对角的两组点。")
            print("这正是 1969 年《感知机》一书指出的局限：单层不行，"
                  "加一层隐藏节点（多层感知机）才解得开。")
        if idx < len(LEVELS) - 1:
            input("按回车继续下一关……")
    print("\n" + "=" * 60)
    print("总分：%d / 75" % state["total"])
    print("=" * 60)


# ---------------------------- 自检 ----------------------------

def self_test():
    ok = 0
    fails = []

    def check(cond, msg):
        nonlocal ok
        if cond:
            ok += 1
        else:
            fails.append(msg)

    # 真值表
    check(GATES["AND"] == [0, 0, 0, 1], "AND 真值表")
    check(GATES["OR"] == [0, 1, 1, 1], "OR 真值表")
    check(GATES["XOR"] == [0, 1, 1, 0], "XOR 真值表")
    check(len(POINTS) == 4 and len(set(POINTS)) == 4, "四个互不相同的样本点")

    # 单点预测
    check(predict(1, 1, -1.5, 1, 1) == 1, "AND 权重下 (1,1) 判 1")
    check(predict(1, 1, -1.5, 1, 0) == 0, "AND 权重下 (1,0) 判 0")
    check(predict(1, 1, -1.5, 0, 0) == 0, "AND 权重下 (0,0) 判 0")
    check(predict(0, 0, 0, 0, 0) == 1, "零权重偏置 0 判 1（边界算正类）")

    # 已知解
    check(accuracy(1, 1, -1.5, GATES["AND"]) == 1.0, "w=(1,1,-1.5) 完美 AND")
    check(accuracy(1, 1, -0.5, GATES["OR"]) == 1.0, "w=(1,1,-0.5) 完美 OR")
    check(accuracy(1, 1, -0.5, GATES["AND"]) < 1.0, "OR 权重解不了 AND")
    check(accuracy(1, 1, -1.5, GATES["OR"]) < 1.0, "AND 权重解不了 OR")

    # XOR 上限：整数权重穷举，最高 75%
    best = 0.0
    for a in range(-4, 5):
        for c in range(-4, 5):
            for d in range(-4, 5):
                best = max(best, accuracy(a, c, d, GATES["XOR"]))
    check(best == 0.75, "整数权重下 XOR 上限为 75%%，实得 %.2f" % best)
    check(accuracy(1, 1, -0.5, GATES["XOR"]) == 0.75, "w=(1,1,-0.5) 在 XOR 上恰好 75%")
    check(accuracy(0, 0, 1, GATES["XOR"]) == 0.5, "全判 1 在 XOR 上 50%")

    # grid
    lines = grid_text(1, 1, -1.5)
    check(len(lines) == 5, "grid 为 5 行")
    check(all(len(r) == 5 for r in lines), "grid 每行 5 列")
    check(set("".join(lines)) <= {"#", "."}, "grid 只含 # 和 .")
    check(lines[0][-1] == "#", "右上角（两点都大）判 1")
    check(lines[0][0] == ".", "左上角（x1 小）判 0")
    check(lines[-1][0] == ".", "左下角（两点都小）判 0")
    check(lines[-1][-1] == ".", "右下角（x2 小）判 0")

    # eval 文本
    body, acc = eval_text(1, 1, -1.5, GATES["AND"])
    check(body.count("✔") == 4, "完美 AND 四个对勾")
    check(acc == 1.0, "准确率回传 1.0")
    body2, acc2 = eval_text(1, 1, -0.5, GATES["XOR"])
    check(body2.count("✘") == 1, "XOR 用 w=(1,1,-0.5) 错一个点")
    check(abs(acc2 - 0.75) < 1e-9, "XOR 准确率 0.75")
    body3, acc3 = eval_text(1, 1, -1.5, GATES["XOR"])
    check(body3.count("✘") == 3, "AND 权重在 XOR 上错三个点")
    check(abs(acc3 - 0.25) < 1e-9, "AND 权重在 XOR 上 25%")

    # 关卡配置
    check([l["gate"] for l in LEVELS] == ["AND", "OR", "XOR"], "三关依次是 AND/OR/XOR")
    check(LEVELS[0]["target"] == 1.0 and LEVELS[1]["target"] == 1.0, "前两关要求 100%")
    check(LEVELS[2]["target"] == 0.75, "第三关目标 75%")
    check(all(len(l["hint"]) > 8 for l in LEVELS), "每关都有提示文案")

    # 计分
    check(score_of(0, True) == 25, "过关无提示 25")
    check(score_of(1, True) == 22, "过关用一次提示 22")
    check(score_of(0, False) == 5, "放弃 5")
    check(score_of(3, False) == 0, "多次提示后不为负")
    check(score_of(10, True) == 0, "提示过多也不为负")

    # 关卡文案可达性：用提示里的解确实能过关
    for lv in LEVELS:
        if lv["gate"] == "AND":
            check(accuracy(1, 1, -1.5, GATES["AND"]) >= lv["target"], "AND 提示解可过关")
        elif lv["gate"] == "OR":
            check(accuracy(1, 1, -0.5, GATES["OR"]) >= lv["target"], "OR 提示解可过关")
        else:
            check(best >= lv["target"], "XOR 目标在单层能力范围内")

    print("\n自检完成：%d 项 OK，%d 项 FAIL" % (ok, len(fails)))
    for f in fails:
        print("  FAIL:", f)
    return 0 if not fails else 1


def main():
    if "--check" in sys.argv:
        sys.exit(self_test())
    play()


if __name__ == "__main__":
    main()
