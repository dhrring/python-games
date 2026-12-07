#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
浮点数解剖室 —— 拆开 32 位，看看 0.1 到底存成了什么（纯标准库，终端交互）

【这是什么】
计算机用 IEEE-754 单精度（float32）存小数：32 个二进制位分成三段。

    第 1 位        符号位 s        0 正 1 负
    第 2~9 位      指数 e（8 位）   实际指数是 e - 127
    第 10~32 位    尾数 f（23 位）  隐藏一个前导 1，真值是 1.f

    数值 = (-1)^s × (1 + f / 2^23) × 2^(e-127)

因为只有 23 位尾数，绝大多数十进制小数根本存不进去，只能存“最近的那个”。
0.1 就是典型：存进去的其实是一个略大于 0.1 的数。程序里所有的浮点怪事都从这儿来。

【怎么玩】
三关，每关一道题，答对 25 分。答之前可以先用命令自己动手查：
  · 每用一次辅助命令扣 3 分（每关最多 3 次），最低保 5 分
  · 想不出来可以输入 提示，看一句方向（不扣分，但也不给答案）

【命令表】
  拆 0.1          拆开一个数的 32 位，给出精确十进制值与误差
  位 0.1          只画 32 位分段图（符号 | 指数 | 尾数）
  加 0.1 0.2      用单精度算加法，并和数学上的和对比
  比 0.1 0.2      对比两个数在 float32 里的差值
  答 大            回答当前题目（数字题直接写 答 24）
  提示            给一句思路
  status          进度与得分
  next            进入下一题
  help            命令表
  q               退出

【运行】
  python3 2026-12-07_浮点数解剖室.py
  python3 2026-12-07_浮点数解剖室.py --check
"""

import struct
import sys
from decimal import Decimal, getcontext
from fractions import Fraction

getcontext().prec = 40

AUX_COST = 3
AUX_LIMIT = 3
MAX_SCORE = 25


# ----------------------------------------------------------------------------
# 位运算工具
# ----------------------------------------------------------------------------
def bits_of(x):
    """把 Python float 舍入到 float32，返回 32 位整数字符串。"""
    raw = struct.pack(">f", x)
    return "".join("{:08b}".format(b) for b in raw)


def f32(x):
    """把一个数舍入为 float32 的值（仍以 Python float 返回）。"""
    return struct.unpack(">f", struct.pack(">f", x))[0]


def parts(x):
    """返回 dict：符号、指数位、指数真值、尾数位串、尾数值、精确值、误差。"""
    v = f32(x)
    raw = struct.unpack(">I", struct.pack(">f", v))[0]
    sign = raw >> 31
    exp_bits = (raw >> 23) & 0xFF
    frac = raw & 0x7FFFFF
    exp = (exp_bits - 127) if exp_bits else -126
    mant = 1 + frac / 2 ** 23 if exp_bits else frac / 2 ** 23
    exact = Fraction(*v.as_integer_ratio())
    truth = Fraction(Decimal(str(x))) if not isinstance(x, Fraction) else x
    err = exact - truth
    return {
        "value": v,
        "sign": sign,
        "exp_bits": exp_bits,
        "exp": exp,
        "frac": frac,
        "frac_bits": "{:023b}".format(frac),
        "bits": bits_of(x),
        "exact": exact,
        "err": err,
    }


def dec(fr, digits=24):
    """把 Fraction 打印成十进制字符串。"""
    d = Decimal(fr.numerator) / Decimal(fr.denominator)
    s = format(d, "." + str(digits) + "g")
    return s


def show_parts(x, label="拆解"):
    p = parts(x)
    b = p["bits"]
    print("\n  %s %s" % (label, x))
    print("    位图   %s | %s | %s" % (b[0], b[1:9], b[9:]))
    print("    符号位 %d（%s）" % (p["sign"], "负" if p["sign"] else "正"))
    print("    指数位 %d → 真指数 %d（即 2^%d）" % (p["exp_bits"], p["exp"], p["exp"]))
    print("    尾数   1.%s（23 位）" % p["frac_bits"])
    print("    存的值 %.17g" % p["value"])
    print("    精确值 " + dec(p["exact"], 22))
    e = p["err"]
    if e == 0:
        print("    误差   0（这个数刚好存得下）")
    else:
        print("    误差   %s（存进去的比真值%s）" % (dec(abs(e), 6), "大" if e > 0 else "小"))
    return p


def show_bits_only(x):
    p = parts(x)
    b = p["bits"]
    print("\n  %s" % x)
    print("    " + b[0] + " " + " ".join(b[1:9]) + "  " + " ".join(b[9:]))
    print("    符号 1 位 ｜ 指数 8 位（%d）｜ 尾数 23 位" % p["exp_bits"])


def add_f32(a, b):
    va, vb = f32(a), f32(b)
    s_double = va + vb                      # 两个 float32 的和在 double 里是精确的
    s = f32(s_double)
    print("\n  单精度加法 %s + %s" % (a, b))
    print("    %-8s 存成      %.17g" % ("左操作数", va))
    print("    %-8s 存成      %.17g" % ("右操作数", vb))
    print("    真实的和          %.17g" % s_double)
    print("    舍入到 float32    %.17g" % s)
    gap = Fraction(*s.as_integer_ratio()) - Fraction(Decimal(str(a))) - Fraction(Decimal(str(b)))
    print("    与十进制算式的差  %s" % dec(gap, 6))
    return s


def compare(a, b):
    va, vb = f32(a), f32(b)
    print("\n  %s 与 %s 在 float32 中" % (a, b))
    print("    %s → %.17g" % (a, va))
    print("    %s → %.17g" % (b, vb))
    print("    相等？%s" % ("是" if va == vb else "否"))
    print("    真实差 %.17g" % (va - vb))


# ----------------------------------------------------------------------------
# 关卡
# ----------------------------------------------------------------------------
LEVELS = [
    {
        "q": "把 0.1 存成 float32 之后，它比真正的 0.1 大还是小？",
        "kind": "choice",
        "answer": "大",
        "hint": "拆 0.1 看一眼误差那一行的正负号。",
        "explain": "0.1 在二进制里是无限循环小数 0.000110011…，只能截断。"
                   "截断后存下的值略大于 0.1，多出约 1.49e-9。",
    },
    {
        "q": "在 float32 里，1.0 + x 仍然等于 1.0。那么能取到的最大的 x，等于 2 的负几次方？请回答那个 n。",
        "kind": "int",
        "answer": 24,
        "hint": "1.0 附近的相邻可表示值相差 2^-23，比半个间隔还小的增量会被直接舍掉。",
        "explain": "1.0 处的间隔是 2^-23，加到 2^-24 正好是半个间隔，按“舍入到偶数”退回 1.0；"
                   "再大一点（2^-23 起）就会进位。所以 n = 24。",
    },
    {
        "q": "float32 能连续表示所有整数的范围到 2^24 = 16777216 为止。那么 16777217 存进 float32 会变成多少？",
        "kind": "int",
        "answer": 16777216,
        "hint": "在这个量级上，相邻两个 float32 之间已经隔了 2。16777217 正好落在两个可表示值的正中间。",
        "explain": "超过 2^24 后间隔变成 2，17 落在 16 与 18 的中间，按舍入到偶数归到 16777216。"
                   "这就是“浮点数不精确”的经典现场。",
    },
]


def judge(level, text):
    text = text.strip().replace(",", "").replace("，", "")
    if level["kind"] == "choice":
        return text in ("大", "偏大", "+", "bigger")
    try:
        val = float(text)
    except Exception:
        return None
    return abs(val - level["answer"]) < 1e-6


def eval_number(text):
    """允许输入 2^-24 这样的写法。"""
    if "^" in text:
        a, b = text.split("^")
        return float(a) ** float(b)
    return text


def play():
    print("""
==========================================================
                 浮 点 数 解 剖 室
    32 个位，1 个符号、8 个指数、23 个尾数
    —— 0.1 + 0.2 为什么不等于 0.3
==========================================================
  三关，每关一题，答对 25 分。先用 拆 / 位 / 加 / 比 自己查，
  每用一次扣 3 分。输入 help 看命令。
""")
    i = 0
    scores = [0] * len(LEVELS)
    aux = [0] * len(LEVELS)
    solved = [False] * len(LEVELS)

    while True:
        lv = LEVELS[i]
        print("\n—— 第 %d 关 ——" % (i + 1))
        print("  " + lv["q"])
        print("  （已用辅助 %d 次，本题得分 %d）" % (aux[i], scores[i]))

        while True:
            try:
                raw = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                return
            if not raw:
                continue
            cmd, _, arg = raw.partition(" ")
            if cmd in ("q", "quit", "exit"):
                print("  本日累计 %d / 75 分。" % sum(scores))
                return
            if cmd == "help":
                print("  拆 x ｜ 位 x ｜ 加 a b ｜ 比 a b ｜ 答 ... ｜ 提示 ｜ status ｜ next ｜ q")
                continue
            if cmd in ("拆", "位", "加", "比") and solved[i]:
                print("  这题已经答过了。")
                continue
            if cmd in ("拆", "位", "加", "比"):
                if aux[i] >= AUX_LIMIT:
                    print("  本题辅助次数用完（3 次）。")
                    continue
                try:
                    if cmd == "拆":
                        show_parts(float(eval_number(arg.split()[0])))
                    elif cmd == "位":
                        show_bits_only(float(eval_number(arg.split()[0])))
                    elif cmd == "加":
                        a, b = arg.split()
                        add_f32(float(eval_number(a)), float(eval_number(b)))
                    else:
                        a, b = arg.split()
                        compare(float(eval_number(a)), float(eval_number(b)))
                except Exception:
                    print("  参数不对，例如：拆 0.1 ／ 加 0.1 0.2")
                    continue
                aux[i] += 1
                continue
            if cmd == "提示":
                print("  思路：" + lv["hint"])
                continue
            if cmd == "答":
                if not arg:
                    print("  用法：答 大 ／ 答 24")
                    continue
                r = judge(lv, arg)
                if r is None:
                    print("  看不懂这个答案，数字题直接写数字。")
                    continue
                if r:
                    solved[i] = True
                    got = max(5, MAX_SCORE - AUX_COST * aux[i])
                    scores[i] = max(scores[i], got)
                    print("\n  对。这题得 %d / 25。" % scores[i])
                    print("  " + lv["explain"])
                    if i == len(LEVELS) - 1:
                        print("\n  三关全清，累计 %d / 75。" % sum(scores))
                        print("  下次再看到 0.30000001，你会知道它是从哪一位长出来的。")
                    else:
                        print("\n  输入 next 进入下一关。")
                else:
                    print("  不对。可以继续查，或者 提示。")
                continue
            if cmd == "status":
                print("\n  进度：第 %d / %d 关" % (i + 1, len(LEVELS)))
                for k, s in enumerate(scores):
                    print("    第 %d 关 %d / 25%s" % (k + 1, s, "（已过）" if solved[k] else ""))
                print("  " + "  ".join("辅助 %d 次" % a for a in aux))
                continue
            if cmd == "next":
                if not solved[i]:
                    print("  这题还没答对。")
                elif i == len(LEVELS) - 1:
                    print("  已经是最后一关。")
                else:
                    i += 1
                    break
                continue
            print("  没这个命令，输入 help。")


# ----------------------------------------------------------------------------
# 自检
# ----------------------------------------------------------------------------
def self_check():
    ok = fail = 0

    def chk(cond, what):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("  FAIL: " + what)

    # 0.1 的位模式：符号 0、指数位 01111011、尾数 10011001100110011001101
    p = parts(0.1)
    chk(p["bits"] == "00111101110011001100110011001101", "0.1 的 float32 位模式")
    chk(p["sign"] == 0 and p["exp_bits"] == 123, "0.1 指数位为 123（真指数 -4）")
    chk(p["err"] > 0, "0.1 存下来偏大")
    chk(str(dec(p["exact"], 10)).startswith("0.100000001"), "0.1 精确展开 0.100000001…")

    # 1.0 与 0.5 是精确的
    chk(parts(1.0)["err"] == 0 and parts(0.5)["err"] == 0, "1.0 与 0.5 可精确表示")
    chk(parts(1.0)["bits"] == "00111111100000000000000000000000", "1.0 位模式")
    chk(parts(-1.0)["bits"][0] == "1", "负数符号位为 1")

    # 0.1 + 0.2 在 float32 下（静音打印）
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        s = add_f32(0.1, 0.2)
    chk(abs(s - 0.3) > 1e-9, "单精度 0.1+0.2 不等于 0.3")
    chk(abs(s - 0.30000001192092896) < 1e-17, "单精度 0.1+0.2 = 0.30000001192092896")

    # 舍入阈值 2^-24
    chk(f32(1.0 + 2 ** -24) == 1.0, "1 + 2^-24 仍为 1")
    chk(f32(1.0 + 2 ** -23) != 1.0, "1 + 2^-23 就已进位")
    chk(f32(1.0 + 2 ** -25) == 1.0, "更小的增量当然被吃掉")

    # 2^24 边界
    chk(f32(16777216) == 16777216, "2^24 可精确表示")
    chk(f32(16777217) == 16777216, "16777217 被舍到 16777216")
    chk(f32(16777219) == 16777220, "16777219 舍到偶数 16777220")
    chk(f32(16777218) == 16777218, "16777218 可表示")
    chk(parts(16777217)["err"] == -1, "16777217 的误差是 -1")

    # 答案判定
    chk(judge(LEVELS[0], "大") is True, "第1关判'大'为对")
    chk(judge(LEVELS[0], "小") is False, "第1关判'小'为错")
    chk(judge(LEVELS[1], "24") is True, "第2关判 24 为对")
    chk(judge(LEVELS[1], "2^-24") is None, "第2关要求填指数 n 本身")
    chk(judge(LEVELS[1], "-24") is False, "第2关不接受 -24")
    chk(judge(LEVELS[2], "16777216") is True, "第3关判 16777216 为对")
    chk(judge(LEVELS[2], "16,777,216") is True, "第3关接受千分位逗号")

    # 计分
    def score_of(used):
        return max(5, MAX_SCORE - AUX_COST * used)

    chk(score_of(0) == 25 and score_of(2) == 19 and score_of(3) == 16, "扣分公式")
    chk(score_of(9) == 5, "扣到底保 5 分")

    print("自检完成：%d 项 OK，%d 项 FAIL" % (ok, fail))
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if self_check() else 1)
    play()
