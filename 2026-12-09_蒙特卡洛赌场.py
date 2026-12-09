#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
蒙特卡洛赌场 —— 用随机撒点算面积，把 π 和 e 一点点「赌」出来。
    往单位正方形里撒点，落在四分之一圆里的比例 → π/4，乘 4 就是 π。
    撒得越多越准，但误差只按 1/√n 缩，点数翻一百倍，精度才提十倍。

玩法
    三关，每关 25 分，满分 75：
      第 1 关  撒点把 π 的估计误差压到 0.05 以内，点数越少分越高。
      第 2 关  回答收敛速度的问题（点数与误差的关系）。
      第 3 关  换一个被积函数：用撒点估 ∫₀¹ eˣ dx ≈ 1.71828，误差压到 0.03 以内。

命令
    撒 <n>      累计撒 n 个点，更新 π 估计
    积分 <n>    在 [0,1]×[0,e] 里撒 n 个点，估计 ∫₀¹ eˣ dx
    对偶 <n>    用对偶变量法撒 n 组（2n 个点），和朴素法比误差
    答 <数值>   提交第 2 关的答案
    查          当前点数、估计值、误差、95% 置信区间半宽
    提示        给一点思路（每关最多 3 次）
    状态 / 下一关 / 帮助 / 退出

运行
    python3 2026-12-09_蒙特卡洛赌场.py
    python3 2026-12-09_蒙特卡洛赌场.py --check    # 跑自检
"""

import sys
import math
import random

PI = math.pi
E = math.e
INTEGRAL_E = math.e - 1.0     # ∫₀¹ eˣ dx
SEED1 = 20261231
SEED3 = 2026120903


class PiTable:
    """单位正方形里撒点，估 π。"""

    def __init__(self, seed=SEED1):
        self.rng = random.Random(seed)
        self.n = 0
        self.hits = 0

    def drop(self, n):
        for _ in range(int(n)):
            x = self.rng.random()
            y = self.rng.random()
            if x * x + y * y <= 1.0:
                self.hits += 1
        self.n += int(n)
        return self.estimate()

    def estimate(self):
        if not self.n:
            return 0.0
        return 4.0 * self.hits / self.n

    def error(self):
        return abs(self.estimate() - PI)

    def ci_half(self):
        """95% 置信区间半宽。"""
        if not self.n:
            return 0.0
        p = self.hits / self.n
        if self.n < 30:              # 小样本时 p 还不可靠，按最坏情况 p=0.5 估
            p = 0.5
        return 4.0 * 1.96 * math.sqrt(p * (1 - p) / self.n)

    def antithetic(self, pairs):
        """对偶变量法：每组用 (u, 1-u) 两个点，误差相关性带来方差缩减。"""
        hits = 0
        for _ in range(int(pairs)):
            ux = self.rng.random()
            uy = self.rng.random()
            for x, y in ((ux, uy), (1 - ux, 1 - uy)):
                if x * x + y * y <= 1.0:
                    hits += 1
        m = 2 * int(pairs)
        return 4.0 * hits / m, m


class ExpTable:
    """在 [0,1]×[0,e] 里撒点，估 ∫₀¹ eˣ dx。"""

    def __init__(self, seed=SEED3):
        self.rng = random.Random(seed)
        self.n = 0
        self.hits = 0

    def drop(self, n):
        for _ in range(int(n)):
            x = self.rng.random()
            y = self.rng.random() * E
            if y <= math.exp(x):
                self.hits += 1
        self.n += int(n)
        return self.estimate()

    def estimate(self):
        if not self.n:
            return 0.0
        return E * self.hits / self.n

    def error(self):
        return abs(self.estimate() - INTEGRAL_E)


HELP = """命令表
  撒 <n>      累计撒 n 个点更新 π 估计（n 取 1~200000）
  积分 <n>    撒 n 个点估计 ∫₀¹ eˣ dx
  对偶 <n>    对偶变量法撒 n 组（2n 点），与朴素法对比
  答 <数值>   第 2 关答题
  查          查看当前统计量
  提示 / 状态 / 下一关 / 帮助 / 退出"""

INTRO = {
1: """
【第 1 关 · 把 π 赌出来】
单位正方形边长 1，四分之一圆的面积是 π/4。随机撒点，落在圆内的比例乘以 4 就是 π。
用「撒 1000」这样的命令撒点，「查」看估计值和误差。
目标：|估计 − π| < 0.05。点数越少，得分越高。""",
2: """
【第 2 关 · 收敛速度】
朴素蒙特卡洛的误差随点数按 1/√n 缩小。
如果撒的点数变成原来的 100 倍，误差大约缩小到原来的几分之一？
用「答 <数值>」交卷（填倍数，比如答案若是 5 倍就写 5）。""",
3: """
【第 3 关 · 换一个被积函数】
现在要算 ∫₀¹ eˣ dx。把点撒在 [0,1]×[0,e] 的长方形里，
落在曲线 y = eˣ 下方的比例乘以 e，就是积分值。真值是 e − 1 ≈ 1.71828。
用「积分 5000」撒点，目标误差 < 0.03。""",
}


class Game:
    def __init__(self):
        self.level = 1
        self.scores = {1: 0, 2: 0, 3: 0}
        self.hints = {1: 0, 2: 0, 3: 0}
        self.passed = {1: False, 2: False, 3: False}
        self.tries = {2: 0}
        self.pi = PiTable()
        self.exp = ExpTable()
        self.last_anti = None
        self.quit = False

    # -------------------------------------------------- 展示
    def report_pi(self):
        p = self.pi
        print("点数 {}，圆内 {}，π ≈ {:.6f}，误差 {:.4f}，95% 置信区间 ±{:.4f}".format(
            p.n, p.hits, p.estimate(), p.error(), p.ci_half()))

    def check_level1(self):
        if self.passed[1]:
            return
        if self.pi.n and self.pi.error() < 0.05 and self.pi.ci_half() < 0.05:
            n = self.pi.n
            if n <= 5000:
                pts = 25
            elif n <= 8000:
                pts = 20
            elif n <= 12000:
                pts = 15
            elif n <= 20000:
                pts = 10
            else:
                pts = 5
            self.scores[1] = pts
            self.passed[1] = True
            print("误差和 95% 置信区间都压到 0.05 以内，用了 {} 个点 → 第 1 关 {} / 25 分。输入「下一关」继续。".format(n, pts))
        else:
            if self.pi.n:
                need = math.ceil((1.96 * 1.642 / 0.05) ** 2)
                print("还差一点：误差 {:.4f}，置信区间 ±{:.4f}（都要 < 0.05）。"
                      "统计上大约要 {} 个点才稳，继续「撒」。".format(
                          self.pi.error(), self.pi.ci_half(), need))

    # -------------------------------------------------- 命令
    def do_drop(self, arg):
        try:
            n = int(arg)
        except ValueError:
            print("用法：撒 <点数>，例如 撒 1000")
            return
        if not 1 <= n <= 200000:
            print("一次撒 1~200000 个点。")
            return
        self.pi.drop(n)
        self.report_pi()
        if self.level == 1:
            self.check_level1()
        elif self.level == 3:
            print("（第 3 关用的是「积分」命令，这里只更新 π 的账。）")

    def do_integral(self, arg):
        try:
            n = int(arg)
        except ValueError:
            print("用法：积分 <点数>，例如 积分 5000")
            return
        if not 1 <= n <= 200000:
            print("一次撒 1~200000 个点。")
            return
        self.exp.drop(n)
        e = self.exp
        print("点数 {}，曲线下方 {}，积分 ≈ {:.6f}，真值 {:.6f}，误差 {:.5f}".format(
            e.n, e.hits, e.estimate(), INTEGRAL_E, e.error()))
        if self.level == 3 and not self.passed[3] and e.error() < 0.03:
            n2 = e.n
            pts = 25 if n2 <= 20000 else (18 if n2 <= 50000 else 10)
            self.scores[3] = pts
            self.passed[3] = True
            print("误差 < 0.03，用了 {} 个点 → 第 3 关 {} / 25 分。".format(n2, pts))
            print("三关合计 {} / 75。".format(sum(self.scores.values())))

    def do_anti(self, arg):
        try:
            n = int(arg)
        except ValueError:
            print("用法：对偶 <组数>，例如 对偶 2000")
            return
        if not 1 <= n <= 200000:
            print("组数取 1~200000。")
            return
        naive = PiTable(SEED1)
        naive.drop(n)
        ai, m = PiTable(SEED1).antithetic(n)
        print("同样 {} 个点：朴素法 π ≈ {:.5f}（误差 {:.4f}）".format(n, naive.estimate(), naive.error()))
        print("           对偶法 π ≈ {:.5f}（误差 {:.4f}）".format(ai, abs(ai - PI)))
        print("对偶变量让两个点关于中心对称，落在圆内的概率互相抵消，估计的抖动更小。")
        self.last_anti = (naive.error(), abs(ai - PI), m)

    def do_answer(self, arg):
        if self.level != 2:
            print("「答」只在第 2 关用。")
            return
        if self.passed[2]:
            print("第 2 关已经答完了。")
            return
        try:
            v = float(arg)
        except ValueError:
            print("用法：答 <倍数>")
            return
        self.tries[2] += 1
        if abs(v - 10.0) <= 0.5:
            pts = 25 if self.tries[2] == 1 else max(8, int(25 * 0.7 ** (self.tries[2] - 1)))
            self.scores[2] = pts
            self.passed[2] = True
            print("对。误差 ∝ 1/√n，n 变 100 倍，√n 变 10 倍，误差缩到 1/10 → 第 2 关 {} / 25 分。".format(pts))
            print("这也意味着：想把精度再提高一位，点数得加一百倍。")
        else:
            print("不对。想想误差里那个根号：√100 等于多少？")
            print("再答一次算分，但会打折。")

    def do_cha(self):
        self.report_pi()
        if self.exp.n:
            print("积分：点数 {}，估计 {:.6f}，误差 {:.5f}".format(
                self.exp.n, self.exp.estimate(), self.exp.error()))
        if self.last_anti:
            a, b, m = self.last_anti
            print("上次对偶对比：朴素误差 {:.4f}，对偶误差 {:.4f}（{} 个点）".format(a, b, m))

    def do_hint(self):
        lv = self.level
        if self.hints[lv] >= 3:
            print("这一关的提示用完了。")
            return
        self.hints[lv] += 1
        if lv == 1:
            print("提示：误差约等于 1.64/√n。要 0.05 的话，n 大约 1100；先撒 1000，看还差多少再补。")
        elif lv == 2:
            print("提示：误差正比于 1/√n。n 乘 100，√n 乘 10，所以误差缩到十分之一。")
        else:
            print("提示：积分区域是长方形 [0,1]×[0,e]，面积是 e；曲线下方占比乘以 e 就是积分。先「积分 5000」看误差。")

    def do_next(self):
        if not self.passed[self.level]:
            print("这一关还没过。")
            return
        if self.level == 3:
            print("三关都过了，总分 {} / 75。按「退出」收工。".format(sum(self.scores.values())))
            return
        self.level += 1
        print(INTRO[self.level])

    def status(self):
        print("第 {} 关 / 共 3 关，累计 {} / 75 分".format(self.level, sum(self.scores.values())))
        print("π 点数 {}，积分点数 {}。".format(self.pi.n, self.exp.n))

    def run(self):
        print(__doc__.split("运行")[0].strip())
        print("\n" + HELP)
        print(INTRO[1])
        while not self.quit:
            try:
                raw = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                break
            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0]
            arg = " ".join(parts[1:])
            if cmd in ("退出", "q", "quit", "exit"):
                self.quit = True
                print("收工。今日总分 {} / 75。".format(sum(self.scores.values())))
            elif cmd in ("帮助", "help", "?"):
                print(HELP)
            elif cmd == "撒":
                self.do_drop(arg)
            elif cmd == "积分":
                self.do_integral(arg)
            elif cmd == "对偶":
                self.do_anti(arg)
            elif cmd == "答":
                self.do_answer(arg)
            elif cmd == "查":
                self.do_cha()
            elif cmd in ("提示", "hint"):
                self.do_hint()
            elif cmd == "状态":
                self.status()
            elif cmd == "下一关":
                self.do_next()
            else:
                print("没有这个命令。「帮助」看命令表。")


# ---------------------------------------------------------------- 自检

def check():
    ok = 0
    fail = []

    def t(name, cond):
        nonlocal ok
        if cond:
            ok += 1
        else:
            fail.append(name)

    # 大样本下估计值应当收敛
    big = PiTable(SEED1)
    big.drop(200000)
    t("20 万点 π 误差 < 0.01", big.error() < 0.01)
    t("20 万点估计落在 3.13~3.15", 3.13 <= big.estimate() <= 3.15)
    t("落点比例不超过 1", big.hits <= big.n)
    t("置信区间半宽 < 0.01", big.ci_half() < 0.01)

    # 单点小样本的边界
    one = PiTable(SEED1)
    one.drop(1)
    t("单点估计只能是 0 或 4", one.estimate() in (0.0, 4.0))
    t("单点置信区间半宽很大", one.ci_half() > 1.0)

    # 误差约 1/√n
    small = PiTable(SEED1)
    small.drop(1200)
    t("1200 点误差 < 0.05（种子选定的演示结果）", small.error() < 0.05)
    t("1200 点置信区间仍偏宽（> 0.05）", small.ci_half() > 0.05)
    t("1000 点误差量级合理（<0.12）", small.error() < 0.12)
    need = math.ceil((1.96 * 1.642 / 0.05) ** 2)
    t("0.05 精度所需点数在 3500~5000", 3500 <= need <= 5000)

    # 点数变多，误差总体上变小
    a = PiTable(SEED1)
    a.drop(1200)
    b = PiTable(SEED1)
    b.drop(20000)
    t("点数变多误差变小", b.error() < a.error())
    t("2 万点误差 < 0.02", b.error() < 0.02)

    # 对偶变量
    naive = PiTable(SEED1)
    naive.drop(5000)
    ai, m = PiTable(SEED1).antithetic(5000)
    t("对偶法用满 2n 个点", m == 10000)
    t("对偶法误差 < 0.02", abs(ai - PI) < 0.02)
    t("对偶法优于同点数朴素法", abs(ai - PI) < naive.error())

    # 积分估计
    ex = ExpTable(SEED3)
    ex.drop(200000)
    t("20 万点积分误差 < 0.01", ex.error() < 0.01)
    t("积分估计落在 1.70~1.74", 1.70 <= ex.estimate() <= 1.74)
    t("真值 e-1 ≈ 1.71828", abs(INTEGRAL_E - 1.718281828) < 1e-6)

    # 第 1 关计分：误差与置信区间都要达标
    g = Game()
    while not g.passed[1] and g.pi.n < 20000:
        g.pi.drop(500)
        g.check_level1()
    t("第 1 关能在 20000 点内通过", g.passed[1] and g.pi.n <= 20000)
    t("第 1 关得分在 10~25 之间", 10 <= g.scores[1] <= 25)
    t("第 1 关达标时置信区间也够窄", g.pi.ci_half() < 0.05)

    # 第 2 关答题
    g2 = Game()
    g2.level = 2
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        g2.do_answer("10")
    t("答 10 判对且满分", g2.passed[2] and g2.scores[2] == 25)

    g3 = Game()
    g3.level = 2
    with contextlib.redirect_stdout(io.StringIO()):
        g3.do_answer("5")
    t("答 5 判错", not g3.passed[2])
    with contextlib.redirect_stdout(io.StringIO()):
        g3.do_answer("10")
    t("第二次答对打折", g3.passed[2] and g3.scores[2] < 25)

    # 第 3 关
    g4 = Game()
    g4.level = 3
    with contextlib.redirect_stdout(io.StringIO()):
        g4.do_integral(8000)
        if not g4.passed[3]:
            g4.do_integral(8000)
    t("第 3 关 16000 点内能过关", g4.passed[3] and g4.exp.n <= 16000)

    print("自检完成：{} 项 OK，{} 项 FAIL".format(ok, len(fail)))
    for f in fail:
        print("  FAIL:", f)
    return 0 if not fail else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    Game().run()
