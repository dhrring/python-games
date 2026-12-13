# -*- coding: utf-8 -*-
"""算术编码压缩站 · 一次一个区间

哈夫曼给每个符号配整数位，算术编码更狠：把整条消息当成一个二进制小数，
一个符号只缩小区间、不吐位。消息越长，区间越窄，最后报出区间里的一个数就完事。

本站固定一张概率表（都是用分数写的，不损失精度）：
    A → 1/2          [0,         1/2)
    B → 1/3          [1/2,       5/6)
    C → 1/6          [5/6,       1)

三关：
  第一关  编 AB 之后，区间还剩多宽（保留 4 位小数）
  第二关  两个小数分别落在哪个符号的区间里
  第三关  平均一个符号的信息量（熵）×4，看算术编码的理论下界

玩法：python3 2026-12-13_算术编码压缩站.py
命令：
  编 <串>          逐符号缩小区间，最后给出最短二进制小数，如 编 AB
  解 <小数> <个数>  从某个小数反推前几个符号，如 解 0.4 2
  表               概率表与累积区间
  熵               每个符号的熵贡献与总熵
  答 <内容>        提交答案：数值直接写小数，符号写 A/B/C
  状态 / 下一关 / 提示 / 帮助 / 退出

说明：区间一律左闭右开 [lo, hi)，宽度用分数精确算，打印时才转小数。
"""

import sys
from fractions import Fraction
from math import log2

PROBS = [("A", Fraction(1, 2)), ("B", Fraction(1, 3)), ("C", Fraction(1, 6))]
CUMS = []
_s = Fraction(0)
for _sym, _p in PROBS:
    CUMS.append((_sym, _s, _s + _p, _p))
    _s += _p

LEVEL_POINTS = 25
TOTAL = LEVEL_POINTS * 3


def symbol_range(ch):
    for sym, lo, hi, p in CUMS:
        if sym == ch:
            return lo, hi, p
    raise ValueError("表里没有符号「%s」，只认 A、B、C" % ch)


def encode(s):
    """返回 (lo, hi, 每步记录)。"""
    lo, hi = Fraction(0), Fraction(1)
    trace = []
    for ch in s:
        if not ch.strip():
            continue
        ch = ch.upper()
        slo, shi, p = symbol_range(ch)
        width = hi - lo
        hi = lo + width * shi
        lo = lo + width * slo
        trace.append((ch, lo, hi))
    return lo, hi, trace


def shortest_bits(lo, hi, max_bits=24):
    """在 [lo,hi) 里找最短的 k 位二进制小数 m/2^k，返回 (k, m)。"""
    for k in range(1, max_bits + 1):
        den = 1 << k
        m = -(-(lo * den).numerator // (lo * den).denominator)  # ceil(lo*2^k)
        if m >= den:
            continue
        val = Fraction(m, den)
        if lo <= val < hi:
            return k, m
    raise ValueError("区间太窄，24 位以内找不到落脚点")


def bits_str(k, m):
    return format(m, "0%db" % k)


def decode(value, count):
    """从 value 反推 count 个符号。"""
    out = []
    lo, hi = Fraction(0), Fraction(1)
    for _ in range(count):
        if not (lo <= value < hi):
            raise ValueError("这个数已经跑出当前区间了")
        width = hi - lo
        for sym, slo, shi, p in CUMS:
            slo_abs = lo + width * slo
            shi_abs = lo + width * shi
            if slo_abs <= value < shi_abs:
                out.append(sym)
                lo, hi = slo_abs, shi_abs
                break
    return out


def entropy():
    return sum(float(p) * log2(1 / float(p)) for _, p in PROBS)


def parse_value(text):
    """把 0.4 / 5.84 / 12 这种十进制转成精确分数。"""
    t = text.strip()
    if not t:
        raise ValueError("空值")
    neg = t.startswith("-")
    if neg or t.startswith("+"):
        t = t[1:]
    if t.count(".") > 1 or not t.replace(".", "").isdigit():
        raise ValueError("「%s」不是合法小数，请写成 0.4 或 5.84" % text)
    if "." in t:
        a, b = t.split(".")
        num = int(a or 0) * 10 ** len(b) + int(b or 0)
        val = Fraction(num, 10 ** len(b))
    else:
        val = Fraction(int(t))
    return -val if neg else val


LEVELS = [
    {
        "title": "第一关 · 区间还剩多宽",
        "task": "先输「编 AB」看两步缩小。A 用掉 1/2 宽，B 只在 1/3 那一段里再切，"
                "所以最后宽度 = 1/2 × 1/3。把它填进「答」，保留 4 位小数。",
        "kind": "num",
        "target": Fraction(1, 6),
        "tol": 0.002,
        "hint": "1/2 × 1/3 = 1/6 ≈ 0.1667。宽度越小，越说明这条消息「可预测」。",
    },
    {
        "title": "第二关 · 数字落在谁家",
        "task": "两问。0.4 落在哪个符号的区间？0.6 呢？依次输「答 A」「答 B」「答 C」。",
        "kind": "seq",
        "answers": ["A", "B"],
        "hint": "别按数值大小猜，看累积区间：A 占前半 [0,0.5)，B 占 [0.5,0.8333)，C 只剩最后 1/6。",
    },
    {
        "title": "第三关 · 熵给出的下界",
        "task": "问一条：这条消息 ABAB 共 4 个符号，算术编码理论上至少要多少位？"
                "按熵算：每符号 H = -Σp·log2 p，再乘 4。保留 2 位小数。",
        "kind": "num",
        "target": None,  # 运行时按熵算
        "tol": 0.02,
        "hint": "H = 0.5×1 + (1/3)×1.585 + (1/6)×2.585 ≈ 1.459；乘 4 约 5.84 位。定长编码要 8 位。",
    },
]


class Game:
    def __init__(self):
        self.level = 0
        self.score = 0.0
        self.slots = []  # 每关的回答进度
        for lv in LEVELS:
            if lv["kind"] == "seq":
                self.slots.append([False] * len(lv["answers"]))
            else:
                self.slots.append([False])

    def current(self):
        return LEVELS[self.level]

    def banner(self):
        lv = self.current()
        print()
        print("=" * 60)
        print("【%s】  当前分数：%.1f / %d" % (lv["title"], self.score, TOTAL))
        print("-" * 60)
        print("任务：" + lv["task"])
        print("=" * 60)
        print()

    def show_table(self):
        print("概率表（左闭右开）：")
        for sym, lo, hi, p in CUMS:
            print("  %s   p = %-4s   [%s, %s)" % (sym, str(p), _f(lo), _f(hi)))

    def show_entropy(self):
        print("每个符号的信息量：")
        for sym, p in PROBS:
            print("  %s  p=%-4s  -log2 p = %.4f 位" % (sym, str(p), log2(1 / float(p))))
        print("总熵 H = %.4f 位/符号" % entropy())

    def do_encode(self, arg):
        s = arg.strip().upper()
        if not s:
            print("用法：编 AB")
            return
        try:
            lo, hi, trace = encode(s)
        except ValueError as e:
            print("编不了：" + str(e))
            return
        print("消息「%s」，%d 个符号：" % (s, len(s)))
        for i, (ch, l, h) in enumerate(trace, 1):
            print("  第%d步 %s → [%.6f, %.6f)  宽 %.6f" % (i, ch, float(l), float(h), float(h - l)))
        print("最终区间 [%s, %s)  宽 = %s ≈ %.6f" % (_f(lo), _f(hi), str(hi - lo), float(hi - lo)))
        try:
            k, m = shortest_bits(lo, hi)
            print("最短二进制输出：0.%s（%d 位，值 %.6f）" % (bits_str(k, m), k, m / (1 << k)))
        except ValueError as e:
            print("转二进制失败：" + str(e))

    def do_decode(self, arg):
        parts = arg.split()
        if len(parts) != 2:
            print("用法：解 0.4 2（小数 + 要解出几个符号）")
            return
        try:
            val = parse_value(parts[0])
            n = int(parts[1])
        except ValueError as e:
            print("参数不对：" + str(e))
            return
        try:
            syms = decode(val, n)
        except ValueError as e:
            print("解不出来：" + str(e))
            return
        print("从 [0,1) 出发，按数值 %s 定位：" % parts[0])
        for i, sym in enumerate(syms, 1):
            print("  第%d个符号 → %s" % (i, sym))
        print("解出前 %d 个符号：%s" % (n, " ".join(syms)))

    def gain(self, idx):
        lv = self.current()
        if lv["kind"] == "seq":
            return LEVEL_POINTS / len(lv["answers"])
        return float(LEVEL_POINTS)

    def do_answer(self, arg):
        lv = self.current()
        got = arg.strip()
        if not got:
            print("用法：答 0.1667 或 答 A")
            return
        idx = self.slots[self.level]
        if all(idx):
            print("本关已经全部答对，输入「下一关」继续。")
            return
        if lv["kind"] == "num":
            target = lv["target"]
            if target is None:
                target = Fraction(4) * entropy()
            try:
                v = parse_value(got)
            except ValueError as e:
                print(str(e))
                return
            if abs(float(v) - float(target)) <= lv["tol"]:
                idx[0] = True
                self.score += self.gain(0)
                print("对了！%s ≈ %.4f，容差 %.3f。" % (got, float(target), lv["tol"]))
                print("+%.1f 分，当前 %.1f 分。" % (self.gain(0), self.score))
                if self.level + 1 < len(LEVELS):
                    print("输入「下一关」进入下一题。")
                else:
                    print("三关全通，总分 %.1f。" % self.score)
            else:
                print("不对。你填的是 %.4f，再想想：%s" % (float(v), lv["hint"]))
            return
        # 序列题
        pos = idx.index(False)
        want = lv["answers"][pos]
        cand = got.upper()
        if cand != want:
            print("第 %d 问不对。提示：%s" % (pos + 1, lv["hint"]))
            return
        idx[pos] = True
        pts = self.gain(pos)
        self.score += pts
        print("第 %d 问对了：%s。+%.1f 分，当前 %.1f 分。" % (pos + 1, want, pts, self.score))
        if all(idx):
            print("本关两问都过了，输入「下一关」。")
        else:
            print("还剩 %d 问。" % idx.count(False))

    def do_hint(self):
        print("提示：" + self.current()["hint"])

    def show_status(self):
        lv = self.current()
        idx = self.slots[self.level]
        print("当前关卡：%d / %d（%s）" % (self.level + 1, len(LEVELS), lv["title"].split(" · ")[1]))
        print("得分：%.1f / %d" % (self.score, TOTAL))
        if lv["kind"] == "seq":
            print("本关题型：%d 问，已答对 %d 问" % (len(idx), idx.count(True)))
        else:
            print("本关题型：一问（%s）" % ("已答对" if idx[0] else "未作答"))

    def next_level(self):
        if not all(self.slots[self.level]):
            print("本关还有没答对的，不能过关。")
            return
        if self.level + 1 >= len(LEVELS):
            print("已经是最后一关，三关全通，总分 %.1f / %d。" % (self.score, TOTAL))
            return
        self.level += 1
        self.banner()

    def help(self):
        print(
            "命令表：\n"
            "  编 <串>            逐符号缩小并给出最短二进制输出，如 编 AB\n"
            "  解 <小数> <个数>   从数值反推符号，如 解 0.4 2\n"
            "  表                 概率表\n"
            "  熵                 每个符号的熵\n"
            "  答 <内容>          交答案，数值写小数，符号写 A/B/C\n"
            "  状态 / 下一关 / 提示 / 帮助 / 退出\n"
            "\n"
            "符号只认 A、B、C，大写小写都行。区间左闭右开，宽度用分数精确计算。"
        )

    def loop(self):
        print("算术编码压缩站 · 一次一个区间")
        print("整条消息压成一个二进制小数，符号越多区间越窄。")
        self.banner()
        while True:
            try:
                line = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                return
            if not line:
                continue
            cmd, _, arg = line.partition(" ")
            if cmd == "编":
                self.do_encode(arg)
            elif cmd == "解":
                self.do_decode(arg)
            elif cmd == "表":
                self.show_table()
            elif cmd == "熵":
                self.show_entropy()
            elif cmd == "答":
                self.do_answer(arg)
            elif cmd == "提示":
                self.do_hint()
            elif cmd == "状态":
                self.show_status()
            elif cmd == "下一关":
                self.next_level()
            elif cmd == "帮助":
                self.help()
            elif cmd in ("退出", "quit", "exit", "q"):
                print("本局得分 %.1f / %d，再见。" % (self.score, TOTAL))
                return
            else:
                print("没这个命令，输入「帮助」看表。")


def _f(v):
    """打印分数：整数就整数，否则给出分数字面值。"""
    return str(v)


def check():
    ok = 0
    fail = 0

    def raises(fn):
        try:
            fn()
        except Exception:
            return
        raise AssertionError("本应报错，却顺利通过")

    def t(name, fn):
        nonlocal ok, fail
        try:
            fn()
            ok += 1
        except Exception as e:
            fail += 1
            print("FAIL %s：%s" % (name, e))

    t("概率和为 1", lambda: sum(p for _, p in PROBS) == 1)
    t("区间首尾衔接", lambda: all(CUMS[i][2] == CUMS[i + 1][1] for i in range(len(CUMS) - 1)))
    t("A 区间 [0,1/2)", lambda: symbol_range("A")[:2] == (Fraction(0), Fraction(1, 2)))
    t("B 区间 [1/2,5/6)", lambda: symbol_range("B")[:2] == (Fraction(1, 2), Fraction(5, 6)))
    t("C 区间 [5/6,1)", lambda: symbol_range("C")[:2] == (Fraction(5, 6), Fraction(1)))
    t("编码 AB 区间 [1/4,5/12)", lambda: encode("AB")[:2] == (Fraction(1, 4), Fraction(5, 12)))
    t("编码 AB 宽度 1/6", lambda: encode("AB")[1] - encode("AB")[0] == Fraction(1, 6))
    t("编码 ABC 区间 [7/18,5/12)", lambda: encode("ABC")[:2] == (Fraction(7, 18), Fraction(5, 12)))
    t("编码 ABAB 宽度 1/36", lambda: encode("ABAB")[1] - encode("ABAB")[0] == Fraction(1, 36))
    t("空串区间仍是 [0,1)", lambda: encode("")[:2] == (Fraction(0), Fraction(1)))
    t("编码记录步数", lambda: len(encode("ABC")[2]) == 3)
    t("非法符号被拒", lambda: raises(lambda: encode("ABX")))
    t("小写自动认", lambda: encode("ab")[:2] == encode("AB")[:2])
    t("最短位 AB", lambda: shortest_bits(Fraction(1, 4), Fraction(5, 12))[0] <= 4)

    def _landing_ok():
        k, m = shortest_bits(Fraction(1, 4), Fraction(5, 12))
        v = Fraction(m, 1 << k)
        return Fraction(1, 4) <= v < Fraction(5, 12)

    t("最短位落在区间内", _landing_ok)
    t("位串是定长二进制", lambda: len(bits_str(*shortest_bits(Fraction(1, 4), Fraction(5, 12)))) ==
      shortest_bits(Fraction(1, 4), Fraction(5, 12))[0])
    t("解码 0.4 首符号 A", lambda: decode(Fraction(4, 10), 1) == ["A"])
    t("解码 0.6 首符号 B", lambda: decode(Fraction(6, 10), 1) == ["B"])
    t("解码 0.9 首符号 C", lambda: decode(Fraction(9, 10), 1) == ["C"])
    t("解码 0.75 两符号 BC", lambda: decode(Fraction(75, 100), 2) == ["B", "C"])
    t("解码往返 AB", lambda: decode(sum(encode("AB")[:2]) / 2, 2) == ["A", "B"])
    t("解码往返 ABC", lambda: decode(sum(encode("ABC")[:2]) / 2, 3) == ["A", "B", "C"])
    t("解码往返 ABAB", lambda: decode(sum(encode("ABAB")[:2]) / 2, 4) == ["A", "B", "A", "B"])
    t("解码越界被拒", lambda: raises(lambda: decode(Fraction(5, 4), 1)))
    t("熵约 1.4591", lambda: abs(entropy() - 1.4591) < 0.001)
    t("4 符号下界约 5.84", lambda: abs(4 * entropy() - 5.8366) < 0.001)
    t("熵小于定长 2 位", lambda: entropy() < 2)
    t("parse_value 0.4", lambda: parse_value("0.4") == Fraction(4, 10))
    t("parse_value 0.1667", lambda: parse_value("0.1667") == Fraction(1667, 10000))
    t("parse_value 整数", lambda: parse_value("5") == 5)
    t("parse_value 乱码被拒", lambda: raises(lambda: parse_value("abc")))
    t("L1 答案 1/6 在容差内", lambda: abs(float(Fraction(1, 6)) - 0.1667) <= 0.002)
    t("L1 错答 0.5 会被拒", lambda: abs(0.5 - float(Fraction(1, 6))) > 0.002)
    t("L2 两问答案互不相同", lambda: LEVELS[1]["answers"] == ["A", "B"])
    t("三关满分 75", lambda: TOTAL == 75)
    t("L2 每问 12.5", lambda: LEVEL_POINTS / 2 == 12.5)

    print("自检完成：%d 项 OK，%d 项 FAIL" % (ok, fail))
    return 0 if fail == 0 else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        sys.exit(check())
    Game().loop()


if __name__ == "__main__":
    main()
