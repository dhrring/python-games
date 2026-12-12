#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
谐波拆音台 —— 把方波拆成一串正弦
===================================

任何周期波形都能拆成一串不同频率的正弦相加，每根正弦的分量叫谐波。
方波像个开关，理论上需要无限多根正弦才能堆出那两个直角；只取前几根，
直角会变成波浪，平台两头还会冒出一小截过冲（吉布斯现象）。锯齿波
则是连续斜线，每一根谐波都要，包括偶次的。

这个实验台让你亲手把谐波一根根加上去，看 ASCII 波形怎么从「一条正弦」
慢慢长出方角，同时用 RMS 误差量一量「差得有多远」。

运行：python3 2026-12-12_谐波拆音台.py
自检：python3 2026-12-12_谐波拆音台.py --check

命令表
  绘 方 <n>      用前 n 项奇次谐波叠方波（n 会取到最近的奇数）
  绘 锯 <n>      用前 n 项谐波叠锯齿波
  幅 方 <n>      只列各项谐波的幅度，不画图
  答 <答案>      提交当前关卡答案（数值题可带小数）
  状态 / 下一关 / 提示 / 帮助 / 退出

三关各 25 分，满分 75。
"""

import math
import sys

N = 240          # 采样点数
COLS = 64        # 图上列数
ROWS = 15        # 图上行数
Y_LIMIT = 1.35   # 纵轴范围，留出吉布斯过冲的空间

LEVEL_POINTS = 25


# ---------------------------------------------------------------- 波形
def target(wave, x):
    if wave == "方":
        return 1.0 if math.sin(x) >= 0 else -1.0
    # 锯齿：x 从 0 到 2π 线性从 -1 升到 +1
    return x / math.pi - 1.0


def terms(wave, n):
    """返回 [(k, 幅度)]。方波只取奇次，幅度 4/(πk)；锯齿全取，幅度 2/(πk)。"""
    out = []
    if wave == "方":
        for k in range(1, n + 1, 2):
            out.append((k, 4.0 / (math.pi * k)))
    else:
        for k in range(1, n + 1):
            out.append((k, 2.0 / (math.pi * k)))
    return out


def approx(wave, n, x):
    s = 0.0
    if wave == "方":
        for k in range(1, n + 1, 2):
            s += math.sin(k * x) / k
        return 4.0 / math.pi * s
    for k in range(1, n + 1):
        s += math.sin(k * x) / k
    return -2.0 / math.pi * s


def series(wave, n):
    return [approx(wave, n, 2 * math.pi * i / N) for i in range(N)]


def ideal(wave):
    return [target(wave, 2 * math.pi * i / N) for i in range(N)]


def rms(wave, n):
    a = series(wave, n)
    t = ideal(wave)
    return math.sqrt(sum((p - q) ** 2 for p, q in zip(a, t)) / N)


def harmonic_amp(wave, k):
    """第 k 次谐波的幅度。方波里偶次为 0。"""
    if wave == "方":
        return 0.0 if k % 2 == 0 else 4.0 / (math.pi * k)
    return 2.0 / (math.pi * k)


# ---------------------------------------------------------------- 画图
def _row(y, rows=ROWS):
    r = int(round((Y_LIMIT - y) / (2 * Y_LIMIT) * (rows - 1)))
    return max(0, min(rows - 1, r))


def render(wave, n, cols=COLS, rows=ROWS):
    a = series(wave, n)
    t = ideal(wave)
    grid = [[" "] * cols for _ in range(rows)]
    step = N / cols
    for c in range(cols):
        i = min(N - 1, int(c * step))
        ra = _row(a[i], rows)
        rt = _row(t[i], rows)
        if ra == rt:
            grid[ra][c] = "◎"
        else:
            grid[ra][c] = "#"
            grid[rt][c] = "."
    lines = []
    for row in range(rows):
        y = Y_LIMIT - row * (2 * Y_LIMIT / (rows - 1))
        if abs(y) < 0.08:
            axis = "+"
        elif abs(y - 1.0) < 0.08 or abs(y + 1.0) < 0.08:
            axis = "-"
        else:
            axis = "|"
        lines.append("%s|%s" % (("%+.2f" % y).rjust(5), "".join(grid[row])))
    lines.append("     +" + "-" * cols)
    lines.append("     0" + " " * (cols - 6) + "2π")
    return "\n".join(lines)


def amp_table(wave, n):
    rows = []
    for k, amp in terms(wave, n):
        bar = "#" * max(1, int(round(amp * 40)))
        rows.append("  %2d 次  %+.4f  %s" % (k, amp, bar))
    return "\n".join(rows)


# ---------------------------------------------------------------- 关卡
LEVELS = [
    {
        "title": "第一关：方波的第三根谐波有多高",
        "task": [
            "方波的谐波幅度公式是 4/(π·k)，k 只取奇数。",
            "先「幅 方 5」看表，再算第 3 次谐波（k=3）的幅度。",
            "答一个数值，保留三位小数即可（容差 ±0.01）。",
        ],
        "answer": ("num", 4.0 / (3 * math.pi), 0.01),
        "hint": "4/(3π) = 4/9.4248 ≈ 0.4244。",
    },
    {
        "title": "第二关：误差要掉到 0.300 以下，需要几项",
        "task": [
            "用「绘 方 n」一项一项加，屏幕下方会显示 RMS 误差。",
            "问：最少加到第几项（奇数），方波的 RMS 误差才首次低于 0.300？",
            "答一个整数。",
        ],
        "answer": ("int", 5),
        "hint": "n=1 时 0.435，n=3 时 0.316，还差一点；再加一项就跨过去了。",
    },
    {
        "title": "第三关：同样五项，谁更像原波形",
        "task": [
            "分别「绘 方 5」和「绘 锯 5」，比较两边的 RMS 误差。",
            "第一问：五项时哪个误差更小？答「方波」或「锯齿」。",
            "第二问：锯齿波为什么能用更少的项追上来？答「偶次」或「奇次」——",
            "        它比方波多用了哪一类谐波？",
            "顺序：先答第一问，再答第二问。",
        ],
        "answer": ["锯齿", "偶次"],
        "hint": "五项时方波 0.259，锯齿 0.192。方波只有奇数根，锯齿连偶数根也一起用上了。",
    },
]


class Game:
    def __init__(self, level=0, score=0, answered=None, fail=0):
        self.level = level
        self.score = score
        self.answered = list(answered or [])
        self.fail = fail

    def prompt(self):
        lv = LEVELS[self.level]
        print("\n" + "=" * 70)
        print(lv["title"] + "  （本关 %d 分，当前总分 %d）" % (LEVEL_POINTS, self.score))
        print("=" * 70)
        for line in lv["task"]:
            print("  " + line)

    def cmd_hui(self, arg):
        parts = arg.split()
        if len(parts) != 2 or parts[0] not in ("方", "锯"):
            print("用法：绘 方 <n>  或  绘 锯 <n>")
            return
        wave = parts[0]
        try:
            n = int(parts[1])
        except ValueError:
            print("项数要是整数。")
            return
        if n < 1:
            print("至少一项。")
            return
        n = min(n, 61)
        real_n = n if wave == "锯" else (n if n % 2 == 1 else n + 1)
        print("\n%s 波，叠加 %d 项%s" % (wave, real_n,
                                    "" if real_n == n else "（%d 是偶数，取到 %d）" % (n, real_n)))
        print(render(wave, real_n))
        print("RMS 误差：%.3f" % rms(wave, real_n))
        print("峰峰值：%.3f" % (max(series(wave, real_n)) - min(series(wave, real_n))))

    def cmd_fu(self, arg):
        parts = arg.split()
        if len(parts) != 2 or parts[0] not in ("方", "锯"):
            print("用法：幅 方 <n>  或  幅 锯 <n>")
            return
        wave = parts[0]
        try:
            n = int(parts[1])
        except ValueError:
            print("项数要是整数。")
            return
        print("\n%s 波前 %d 项的谐波幅度（公式 %s）："
              % (wave, n, "4/(πk)，仅奇次" if wave == "方" else "2/(πk)，全次"))
        print(amp_table(wave, n))
        print("  提示：偶数次在方波里幅度为 0，因为它关于半周期反对称。")

    def _judge(self, given, spec):
        if isinstance(spec, tuple):
            kind = spec[0]
            if kind == "int":
                try:
                    return int(given) == spec[1]
                except ValueError:
                    return False
            try:
                v = float(given)
            except ValueError:
                return False
            return abs(v - spec[1]) <= spec[2]
        return given.replace(" ", "") == spec

    def _expect_text(self, spec):
        if isinstance(spec, tuple):
            return "一个数值" if spec[0] == "num" else "一个整数"
        return spec

    def cmd_da(self, arg):
        lv = LEVELS[self.level]
        given = arg.strip()
        if not given:
            print("用法：答 <答案>")
            return
        ans = lv["answer"]
        if isinstance(ans, list):
            idx = len(self.answered)
            if idx >= len(ans):
                print("本关两问都答完了。")
                return
            if self._judge(given, ans[idx]):
                self.answered.append(ans[idx])
                got = LEVEL_POINTS / len(ans)
                self.score += got
                print("第 %d 问答对，+%.1f 分。" % (idx + 1, got))
                if len(self.answered) == len(ans):
                    print("本关完成！总分 %d。" % self.score)
                return
            self.fail += 1
            print("不对。第 %d 问再想想，可「提示」。" % (idx + 1))
            return
        if self.answered:
            print("本关已经答对了。")
            return
        if self._judge(given, ans):
            self.answered.append("答对")
            self.score += LEVEL_POINTS
            print("答对！+%d 分，总分 %d。" % (LEVEL_POINTS, self.score))
        else:
            self.fail += 1
            print("不对。需要%s，先用「绘」或「幅」看一眼。" % self._expect_text(ans))

    def cmd_next(self):
        lv = LEVELS[self.level]
        need = len(lv["answer"]) if isinstance(lv["answer"], list) else 1
        if len(self.answered) < need:
            print("本关还没答完，先「答」。")
            return
        if self.level + 1 >= len(LEVELS):
            print("已经是最后一关，全部答完，总分 %d。输入「退出」结束。" % self.score)
            return
        self.level += 1
        self.answered = []
        self.prompt()

    def show_status(self):
        lv = LEVELS[self.level]
        print("\n关卡：第 %d / %d 关" % (self.level + 1, len(LEVELS)))
        print("得分：%d / %d" % (self.score, LEVEL_POINTS * len(LEVELS)))
        if isinstance(lv["answer"], list):
            print("题型：两问，已答 %d / %d 问" % (len(self.answered), len(lv["answer"])))
        else:
            print("题型：一问（%s）" % ("已答对" if self.answered else "未作答"))
        if self.fail:
            print("累计答错：%d 次" % self.fail)

    def cmd_bangzhu(self):
        print("""
命令表
  绘 方 <n>      用前 n 项奇次谐波叠方波
  绘 锯 <n>      用前 n 项谐波叠锯齿波
  幅 方 <n>      只列谐波幅度，不画图
  幅 锯 <n>      同上
  答 <答案>      提交当前关卡答案
  状态 / 下一关 / 提示 / 帮助 / 退出

图上符号：「◎」理想与近似同格，「#」近似，「.」理想位置。
每条竖线左边是纵轴刻度，-1 到 +1 是波形的正常幅度，
超出部分是吉布斯过冲 —— 加项数也压不平，只会变窄。
""")

    def run(self):
        print("""
╔══════════════════════════════════════════════════════════════╗
║            谐波拆音台 —— 把方波拆成一串正弦                  ║
╚══════════════════════════════════════════════════════════════╝

方波的谐波：  4/π · (sin x + sin3x/3 + sin5x/5 + …)   只取奇次
锯齿波的谐波：2/π · (sin x + sin2x/2 + sin3x/3 + …)    全取

每一项都是纯正弦，频率是基频的整数倍，幅度按 1/k 递减。
项数越多，波形越接近原形；但直角处永远会剩一截过冲。
""")
        self.prompt()
        while True:
            try:
                line = input("\n🎚 > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                return
            if not line:
                continue
            parts = line.split(None, 1)
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""
            if cmd in ("退出", "quit", "exit", "q"):
                print("再见。今日得分 %d / 75。" % self.score)
                return
            elif cmd in ("绘", "画", "plot"):
                self.cmd_hui(arg)
            elif cmd in ("幅", "频谱", "amp"):
                self.cmd_fu(arg)
            elif cmd in ("答", "提交", "answer"):
                self.cmd_da(arg)
            elif cmd == "提示":
                print("提示：" + LEVELS[self.level]["hint"])
            elif cmd in ("帮助", "help", "?"):
                self.cmd_bangzhu()
            elif cmd == "状态":
                self.show_status()
            elif cmd in ("下一关", "下关", "next"):
                self.cmd_next()
            else:
                print("不认识的命令「%s」，输入「帮助」看命令表。" % cmd)


def check():
    results = []

    def ok(name, cond):
        results.append((name, bool(cond)))

    ok("方波 1 项 RMS≈0.435", abs(rms("方", 1) - 0.435) < 0.003)
    ok("方波 3 项 RMS≈0.316", abs(rms("方", 3) - 0.316) < 0.003)
    ok("方波 5 项 RMS≈0.259", abs(rms("方", 5) - 0.259) < 0.003)
    ok("方波误差随项数下降", rms("方", 5) < rms("方", 3) < rms("方", 1))
    ok("方波 5 项首次低于 0.300", rms("方", 3) > 0.300 > rms("方", 5))
    ok("锯齿 1 项 RMS≈0.362", abs(rms("锯", 1) - 0.362) < 0.003)
    ok("锯齿 5 项 RMS≈0.192", abs(rms("锯", 5) - 0.192) < 0.003)
    ok("锯齿 5 项误差小于方波 5 项", rms("锯", 5) < rms("方", 5))
    ok("方波第 3 次谐波≈0.424", abs(harmonic_amp("方", 3) - 0.4244) < 0.001)
    ok("方波第 2 次谐波为 0", harmonic_amp("方", 2) == 0.0)
    ok("锯齿第 2 次谐波≈0.318", abs(harmonic_amp("锯", 2) - 1 / math.pi) < 1e-9)
    ok("方波项表只含奇数", all(k % 2 == 1 for k, _ in terms("方", 7)))
    ok("锯齿项表含 1..7", [k for k, _ in terms("锯", 7)] == [1, 2, 3, 4, 5, 6, 7])
    ok("方波 41 项 RMS<0.15", rms("方", 41) < 0.15)
    ok("锯齿 8 项 RMS<0.20", rms("锯", 8) < 0.20)
    ok("理想方波峰峰为 2", abs(max(ideal("方")) - min(ideal("方")) - 2.0) < 1e-9)
    ok("理想锯齿峰峰约 2", abs(max(ideal("锯")) - min(ideal("锯")) - 2.0) < 0.03)

    pic = render("方", 5)
    lines = pic.split("\n")
    ok("图共 17 行（15 网格+2 轴）", len(lines) == 17)
    ok("网格每行 64 列", all(len(x.split("|", 1)[1]) == COLS for x in lines[:ROWS]))
    ok("图上出现过冲的 # 标记", "#" in pic)
    ok("图上理想线有 . 标记", "." in pic)

    g = Game()
    g.cmd_da("0.424")
    ok("数值题 0.424 判对", g.score == 25)
    g2 = Game()
    g2.cmd_da("0.42")
    ok("0.42 在容差内也判对", g2.score == 25)
    g3 = Game()
    g3.cmd_da("0.5")
    ok("0.5 超出容差判错", g3.score == 0)
    g4 = Game(level=1)
    g4.cmd_da("5")
    ok("整数题答 5 得分", g4.score == 25)
    g4b = Game(level=1)
    g4b.cmd_da("7")
    ok("整数题答 7 不得分", g4b.score == 0)
    g5 = Game(level=2)
    g5.cmd_da("锯齿")
    g5.cmd_da("偶次")
    ok("第三关两问共 25", g5.score == 25)
    ok("第一关答案数 0.4244", abs(LEVELS[0]["answer"][1] - 0.4244) < 0.001)
    ok("第二关答案 5", LEVELS[1]["answer"] == ("int", 5))

    total = len(results)
    bad = [n for n, v in results if not v]
    for n, v in results:
        print(("  OK  " if v else "  FAIL") + "  " + n)
    print("\n自检完成：%d 项 OK，%d 项 FAIL" % (total - len(bad), len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    Game().run()
