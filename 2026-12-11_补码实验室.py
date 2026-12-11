#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
补码实验室 —— 一台只有 8 位的寄存器

背景
    8 位寄存器能存 256 种位模式。约定最高位是符号位：
    0xxxxxxx 当正数看，1xxxxxxx 当负数看，负数的值 = 位模式 - 256。
    于是可表示范围是 -128 ~ 127，而且加减法可以完全不做符号判断，
    直接当二进制加法走，多出来的第 9 位（进位）扔掉就行。
    副作用是 −(−128) 算不出来：127 + 1 又绕回 −128，溢出没有位置记录。

玩法（3 关，每关 25 分，满分 75）
    第 1 关  制造溢出：让寄存器从 100 加 50，看它变成什么
    第 2 关  用加法做减法：100 减 120，不许用「减」以外的花招也行
    第 3 关  算术右移 vs 逻辑右移：让 −8 右移一位，两种移法结果不同

命令表
    设 <数>      直接写入一个十进制数（-128~127），超出会报错
    加 <数>      加上一个数，显示进位与溢出标志
    减 <数>      减去一个数
    取反         按位取反（等价于 -x-1）
    负           取相反数（取反再加一）
    左移 [位数]  逻辑左移，移出的最高位进 C 标志
    右移 [位数]  算术右移，符号位复制进来
    逻移 [位数]  逻辑右移，左边补 0
    环移 [位数]  循环左移，移出的位从右边进来
    看           重新打印寄存器和标志位
    答 <答案>    提交关卡问题，可以是数字或 是/否
    提示 / 状态 / 下一关 / 帮助 / 退出

运行
    python3 2026-12-11_补码实验室.py
    python3 2026-12-11_补码实验室.py --check
"""

import sys

TOTAL_LEVELS = 3
LEVEL_POINTS = 25.0
MASK = 0xFF


def signed(bits):
    bits &= MASK
    return bits - 256 if bits & 0x80 else bits


def bits_of(v):
    v &= MASK
    return format(v, "08b")


def pretty_bits(v):
    b = bits_of(v)
    return b[:4] + " " + b[4:]


LEVELS = [
    {
        "title": "第 1 关 · 让加法翻车",
        "task": "先「设 100」，再「加 50」。然后「答」出寄存器现在表示多少（十进制）。",
        "hint": "100+50=150，但 8 位最大只到 127。150 的位模式是 10010110，当成补码念就是 150-256。",
    },
    {
        "title": "第 2 关 · 减法其实是加法",
        "task": "先「设 100」，再「减 120」。「答」出结果（十进制），注意它没有溢出。",
        "hint": "100-120=-20，在 -128~127 之内。位模式 11101100，等于 236-256。",
    },
    {
        "title": "第 3 关 · 右移的两种脾气",
        "task": "两小问：①「设 -8」再「右移 1」，答结果；②「设 -8」再「逻移 1」，答结果。",
        "hint": "算术右移把符号位复制下来，负数右移还是负数（除以 2 向下取整）；逻辑右移一律补 0，位模式变成 01111100。",
    },
]


class Game:
    def __init__(self):
        self.reg = 0
        self.carry = 0
        self.overflow = 0
        self.zero = 1
        self.level = 0
        self.score = 0.0
        self.hints = 3
        self.acts = set()
        self.answers = {}      # (level, key) -> True
        self.running = True

    # ---------- 状态 ----------
    def refresh_flags(self):
        self.zero = 1 if (self.reg & MASK) == 0 else 0

    def award(self, share, tag):
        key = (self.level, tag)
        if key in self.answers:
            return False
        self.answers[key] = True
        self.score += LEVEL_POINTS * share
        return True

    def show(self):
        v = signed(self.reg)
        print("  位模式  %s" % pretty_bits(self.reg))
        print("  十六进制 0x%02X    无符号 %d    有符号 %d" % (self.reg & MASK, self.reg & MASK, v))
        print("  标志    C=%d  V=%d  Z=%d   （C 进位  V 溢出  Z 为零）"
              % (self.carry, self.overflow, self.zero))

    def status(self):
        print("-" * 58)
        print("关卡 %d/%d  |  得分 %.1f / 75.0" % (self.level + 1, TOTAL_LEVELS, self.score))
        print("当前任务：" + LEVELS[self.level]["task"])
        self.show()
        print("-" * 58)

    # ---------- 运算 ----------
    def do_add(self, n, sign=1):
        n = sign * n
        old = signed(self.reg)
        total = old + n
        raw = (self.reg & MASK) + (n & MASK) if sign < 0 else (self.reg & MASK) + n
        self.carry = 1 if raw > MASK else 0
        self.reg = raw & MASK
        self.overflow = 1 if (total < -128 or total > 127) else 0
        self.refresh_flags()
        print("  %d %s %d = %d（数学值），实际落进寄存器：%d"
              % (old, "+" if sign > 0 else "-", abs(n), total, signed(self.reg)))
        self.show()

    def do_neg(self):
        self.reg = ((~self.reg) + 1) & MASK
        self.refresh_flags()
        print("  取反加一完成（补码里 -x 就是 ~x+1）：")
        self.show()

    def do_not(self):
        self.reg = (~self.reg) & MASK
        self.refresh_flags()
        print("  按位取反完成（等于 -x-1）：")
        self.show()

    def do_shl(self, k):
        k = max(1, min(k, 8))
        for _ in range(k):
            self.carry = 1 if self.reg & 0x80 else 0
            self.reg = (self.reg << 1) & MASK
        self.refresh_flags()
        print("  逻辑左移 %d 位，最高位进 C：" % k)
        self.show()

    def do_shr(self, k):
        k = max(1, min(k, 8))
        sign = self.reg & 0x80
        for _ in range(k):
            self.carry = self.reg & 1
            self.reg = (self.reg >> 1) | sign
            sign = self.reg & 0x80
        self.refresh_flags()
        print("  算术右移 %d 位，符号位复制（相当于除以 2 向下取整）：" % k)
        self.show()

    def do_lshr(self, k):
        k = max(1, min(k, 8))
        for _ in range(k):
            self.carry = self.reg & 1
            self.reg = self.reg >> 1
        self.refresh_flags()
        print("  逻辑右移 %d 位，左边一律补 0：" % k)
        self.show()

    def do_rol(self, k):
        k = max(1, min(k, 8))
        for _ in range(k):
            top = 1 if self.reg & 0x80 else 0
            self.reg = ((self.reg << 1) & MASK) | top
            self.carry = top
        self.refresh_flags()
        print("  循环左移 %d 位，削下来的位从右边接回：" % k)
        self.show()

    # ---------- 关卡判定 ----------
    def note_act(self, tag):
        self.acts.add(tag)

    def cmd_answer(self, val):
        text = val.strip()
        try:
            num = int(text)
        except ValueError:
            print("答案要写数字，比如「答 -106」。")
            return
        if self.level == 0:
            if num == -106:
                if self.award(1.0, "L1"):
                    print("＋ 正确。150 装不下 8 位，位模式绕成了 -106，溢出标志 V=1。得分 %.1f" % self.score)
                else:
                    print("这题已经答过了。")
            else:
                print("不对。先看看寄存器的有符号值：它已经不是 150 了。")
        elif self.level == 1:
            if num == -20:
                if self.award(1.0, "L2"):
                    print("＋ 正确，−20 在范围内，V=0。得分 %.1f" % self.score)
                else:
                    print("这题已经答过了。")
            else:
                print("不对。100-120 落在 -128~127 之内，没有被截断。")
        else:
            if num == -4 and "L3a" not in self.answers:
                self.answers[("L3a")] = True
                self.score += 12.5
                print("＋ 算术右移正确（-8 除以 2）。得分 %.1f" % self.score)
            elif num == 124 and "L3a" in self.answers and "L3b" not in self.answers:
                self.answers[("L3b")] = True
                self.score += 12.5
                print("＋ 逻辑右移正确（-8 的位模式 11111000 右移补零成 01111100 = 124）。得分 %.1f" % self.score)
            elif num == -4:
                print("这个答案算术右移已经记录过了，换一题答逻辑右移的结果。")
            elif num == 124:
                print("逻辑右移的答案已经记录过了，算术右移那题还没答。")
            else:
                print("不对。想想 11111000 右移会变成什么。")

    def level_progress(self):
        if self.level == 0:
            return 1.0 if ("L1" in [k[1] for k in self.answers if isinstance(k, tuple) and k[1] == "L1"]) else 0.0
        if self.level == 1:
            return 1.0 if any(k[1] == "L2" for k in self.answers if isinstance(k, tuple)) else 0.0
        return len([k for k in self.answers if k in ("L3a", "L3b")]) / 2.0

    def next_level(self):
        if self.level_progress() < 1.0 - 1e-9:
            print("本关还没完成，先按任务要求操作并「答」一题。")
            return
        if self.level == TOTAL_LEVELS - 1:
            print("三关全通，总分 %.1f / 75.0" % self.score)
            self.running = False
            return
        self.level += 1
        self.hints = 3
        print("\n" + LEVELS[self.level]["title"])
        print("任务：" + LEVELS[self.level]["task"])

    # ---------- 命令分发 ----------
    def handle(self, line):
        parts = line.strip().split()
        if not parts:
            return
        cmd = parts[0]
        arg = parts[1] if len(parts) > 1 else None

        def num_of(default=1):
            if arg is None:
                return default
            try:
                return int(arg)
            except ValueError:
                print("位数要写整数。")
                return None

        if cmd in ("退出", "q", "exit", "quit"):
            print("收工，得分 %.1f / 75.0" % self.score)
            self.running = False
        elif cmd in ("帮助", "help", "?"):
            self.cmd_help()
        elif cmd == "状态":
            self.status()
        elif cmd == "下一关":
            self.next_level()
        elif cmd == "提示":
            if self.hints <= 0:
                print("本关提示用完了。")
            else:
                self.hints -= 1
                print("提示：" + LEVELS[self.level]["hint"])
        elif cmd == "看":
            self.show()
        elif cmd == "设":
            if arg is None:
                print("用法：设 100")
                return
            try:
                v = int(arg)
            except ValueError:
                print("要写十进制整数，比如「设 -8」。")
                return
            if not -128 <= v <= 127:
                print("超出 8 位补码范围（-128~127）。这就是为什么真实程序用 32 位或 64 位。")
                return
            self.reg = v & MASK
            self.refresh_flags()
            self.carry = 0
            self.overflow = 0
            print("  已写入 %d：" % v)
            self.show()
        elif cmd == "加":
            if arg is None:
                print("用法：加 50")
                return
            try:
                self.do_add(int(arg), 1)
            except ValueError:
                print("要写整数。")
        elif cmd == "减":
            if arg is None:
                print("用法：减 120")
                return
            try:
                self.do_add(int(arg), -1)
            except ValueError:
                print("要写整数。")
        elif cmd == "取反":
            self.do_not()
        elif cmd == "负":
            self.do_neg()
        elif cmd == "左移":
            k = num_of()
            if k is not None:
                self.do_shl(k)
        elif cmd == "右移":
            k = num_of()
            if k is not None:
                self.do_shr(k)
        elif cmd == "逻移":
            k = num_of()
            if k is not None:
                self.do_lshr(k)
        elif cmd == "环移":
            k = num_of()
            if k is not None:
                self.do_rol(k)
        elif cmd == "答":
            if arg is None:
                print("用法：答 -106")
                return
            self.cmd_answer(arg)
        else:
            print("不认识的命令「%s」，输入「帮助」。" % cmd)

    def cmd_help(self):
        print("""命令表
  设 <数>       写入十进制数（-128~127）
  加 / 减 <数>  加减法，自动算 C（进位）和 V（溢出）
  取反          按位取反，等于 -x-1
  负            取相反数，等于 (取反 + 1)
  左移 [位数]   逻辑左移
  右移 [位数]   算术右移（符号位复制）
  逻移 [位数]   逻辑右移（补 0）
  环移 [位数]   循环左移
  看            重打印寄存器与标志
  答 <数字>     提交关卡答案
  状态 / 下一关 / 提示 / 帮助 / 退出""")

    def run(self):
        print("=" * 58)
        print("  补码实验室 —— 一台只有 8 位的寄存器")
        print("=" * 58)
        print("3 关，每关 25 分。寄存器初值 0，输入「帮助」看命令。")
        print("\n" + LEVELS[0]["title"])
        print("任务：" + LEVELS[0]["task"])
        while self.running:
            try:
                line = input("\n寄存器> ")
            except (EOFError, KeyboardInterrupt):
                print("\n再见，得分 %.1f / 75.0" % self.score)
                break
            self.handle(line)


# ---------------- 自检 --------------

def self_check():
    ok = 0
    fail = 0

    def check(name, cond, detail=""):
        nonlocal ok, fail
        if cond:
            ok += 1
            print("  [OK] " + name)
        else:
            fail += 1
            print("  [FAIL] " + name + ("  " + detail if detail else ""))

    print("自检开始")

    check("signed(0b10010110) = -106", signed(0b10010110) == -106, str(signed(0b10010110)))
    check("signed(0b00000000) = 0", signed(0) == 0)
    check("signed(0b10000000) = -128", signed(0x80) == -128)
    check("signed(0b01111111) = 127", signed(0x7F) == 127)
    check("bits_of(150) = 10010110", bits_of(150) == "10010110", bits_of(150))
    check("pretty_bits 分组", pretty_bits(150) == "1001 0110", pretty_bits(150))

    g = Game()
    g.reg = 100 & MASK
    g.do_add(50, 1)
    check("100+50 落入 -106", signed(g.reg) == -106, str(signed(g.reg)))
    check("100+50 溢出 V=1", g.overflow == 1, str(g.overflow))
    check("100+50 无进位 C=0", g.carry == 0, str(g.carry))

    g2 = Game()
    g2.reg = 127 & MASK
    g2.do_add(1, 1)
    check("127+1 绕回 -128", signed(g2.reg) == -128, str(signed(g2.reg)))
    check("127+1 溢出", g2.overflow == 1)

    g3 = Game()
    g3.reg = 100 & MASK
    g3.do_add(120, -1)
    check("100-120 = -20", signed(g3.reg) == -20, str(signed(g3.reg)))
    check("100-120 不溢出", g3.overflow == 0)
    check("100-120 位模式 11101100", bits_of(g3.reg) == "11101100", bits_of(g3.reg))

    g4 = Game()
    g4.reg = (-8) & MASK
    g4.do_shr(1)
    check("-8 算术右移 = -4", signed(g4.reg) == -4, str(signed(g4.reg)))

    g5 = Game()
    g5.reg = (-8) & MASK
    g5.do_lshr(1)
    check("-8 逻辑右移 = 124", signed(g5.reg) == 124, str(signed(g5.reg)))
    check("-8 位模式 11111000", bits_of((-8) & MASK) == "11111000", bits_of((-8) & MASK))

    g6 = Game()
    g6.reg = 1
    g6.do_shl(7)
    check("1 左移 7 位 = -128", signed(g6.reg) == -128, str(signed(g6.reg)))
    check("左移后 C=0", g6.carry == 0, str(g6.carry))

    g7 = Game()
    g7.reg = 0x81
    g7.do_rol(1)
    check("0x81 环移一位 = 0x03", g7.reg == 0x03, hex(g7.reg))

    g8 = Game()
    g8.reg = (-128) & MASK
    g8.do_neg()
    check("-128 取负仍是 -128（溢出无位可放）", signed(g8.reg) == -128, str(signed(g8.reg)))

    g9 = Game()
    g9.reg = 5
    g9.do_not()
    check("5 取反 = -6", signed(g9.reg) == -6, str(signed(g9.reg)))

    g10 = Game()
    g10.reg = 0
    g10.refresh_flags()
    check("0 的 Z 标志为 1", g10.zero == 1)

    # 关卡计分
    a = Game()
    a.handle("设 100")
    a.handle("加 50")
    a.handle("答 -106")
    check("第1关答对得 25", abs(a.score - 25.0) < 1e-9, "%.4f" % a.score)
    a.handle("答 -106")
    check("第1关重复答不重复加分", abs(a.score - 25.0) < 1e-9)

    b = Game()
    b.level = 1
    b.handle("答 -20")
    check("第2关答对得 25", abs(b.score - 25.0) < 1e-9, "%.4f" % b.score)

    c = Game()
    c.level = 2
    c.handle("答 -4")
    c.handle("答 124")
    check("第3关两问答对得 25", abs(c.score - 25.0) < 1e-9, "%.4f" % c.score)

    d = Game()
    d.handle("设 200")
    check("超出范围被拒绝，寄存器不变 0", d.reg == 0)
    d.handle("答 abc")
    check("非数字答案不崩溃", True)

    print("自检完成：%d 项 OK，%d 项 FAIL" % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(self_check())
    Game().run()
