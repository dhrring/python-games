#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RSA 密电收发室 —— 三层关卡的公开密钥实验台

背景
    RSA 靠一件事：两个大素数乘起来容易，把乘积拆回去很难。
    取素数 p、q，n = p*q，φ(n) = (p-1)(q-1)，选一个与 φ 互素的 e，
    再求 d 使 e*d ≡ 1 (mod φ)。公钥 (n, e) 用来加密，私钥 d 用来解密：
        c = m^e mod n      m = c^d mod n
    今天用 61 和 53 这种小素数，好算、好拆，正好用来看清流程；
    真实系统里的 n 是 2048 位，拆不动，安全性就在这儿。

玩法
    第 1 关 配钥匙：算 n、φ、d。
    第 2 关 发密电：用公钥把 "PY" 加密，再把密文解回原文。
    第 3 关 破译拦截：拿到 n=3233 和一段截获密文，拆 n、重算 d、读出明文。

命令表
    算 n | 算 phi | 算 d   打印计算过程（不会自动算你过关）
    答 <值>               按当前题序提交答案
    密 <明文>              用公钥加密，输出以「-」分隔的密文
    解 <密文>              用私钥解密（输 密文 或 用「-」连起来）
    分解 <n>               试除分解，找出 p 和 q
    表                     查看当前密钥参数
    提示 / 状态 / 下一关 / 帮助 / 退出

运行
    python3 2026-12-10_RSA密电收发.py
    python3 2026-12-10_RSA密电收发.py --check   # 自检，非交互
"""

import sys

HELP_TEXT = """命令表：
  算 n / 算 phi / 算 d   打印计算过程
  答 <值>                按题序提交答案
  密 <明文>              公钥加密（逐字符，输出用「-」分隔）
  解 <密文>              私钥解密（可写 12-34 或 12,34）
  分解 <n>               试除分解
  表                     查看密钥参数
  提示 / 状态 / 下一关 / 帮助 / 退出"""


def egcd(a, b):
    if b == 0:
        return (a, 1, 0)
    g, x, y = egcd(b, a % b)
    return (g, y, x - (a // b) * y)


def modinv(a, m):
    g, x, _ = egcd(a % m, m)
    if g != 1:
        raise ValueError("没有逆元")
    return x % m


def trial_factor(n):
    steps = []
    if n < 2:
        return None, steps
    i = 2
    while i * i <= n:
        steps.append(i)
        if n % i == 0:
            return (i, n // i), steps
        i += 1
    return None, steps


class RSA(object):
    def __init__(self, p, q, e):
        self.p = p
        self.q = q
        self.e = e
        self.n = p * q
        self.phi = (p - 1) * (q - 1)
        self.d = modinv(e, self.phi)

    def encrypt_text(self, text):
        out = []
        for ch in text:
            m = ord(ch)
            if m >= self.n:
                raise ValueError("字符「{}」编码 {} 超过 n={}，放不进这个模数".format(ch, m, self.n))
            out.append(pow(m, self.e, self.n))
        return out

    def decrypt_nums(self, nums):
        out = []
        for c in nums:
            if c >= self.n:
                raise ValueError("密文 {} 超过 n={}".format(c, self.n))
            out.append(chr(pow(c, self.d, self.n)))
        return "".join(out)


def parse_nums(text):
    text = text.replace(",", "-").replace(" ", "-")
    parts = [p for p in text.split("-") if p.strip()]
    return [int(p) for p in parts]


class Game(object):
    def __init__(self):
        self.level = 1
        self.score = 0
        self.passed = {1: False, 2: False, 3: False}
        self.hints = {1: 3, 2: 3, 3: 3}
        self.key = RSA(61, 53, 17)
        self.answers = {}
        self.sent = None
        self.decoded = False
        self.items = []
        self.idx = 0
        self.setup_level()

    # ---------- 关卡题目 ----------
    def l1_items(self):
        k = self.key
        return [
            ("n 是多少？", str(k.n)),
            ("φ(n) 是多少？", str(k.phi)),
            ("d 是多少？（e=17）", str(k.d)),
        ]

    def l2_items(self):
        return [
            ("把“PY”加密后再解回来，看能否还原", None),
        ]

    def l3_items(self):
        c = self.key.encrypt_text("HI")
        self.intercept = c
        return [
            ("n=3233，拆出较小的素因子 p", "53"),
            ("另一个素因子 q", "61"),
            ("用 p、q、e=17 解出这段密文：{}".format("-".join(str(x) for x in c)),
             None),
        ]

    def setup_level(self):
        self.idx = 0
        self.answers = {}
        if self.level == 1:
            self.items = self.l1_items()
        elif self.level == 2:
            self.items = self.l2_items()
            self.sent = None
        elif self.level == 3:
            self.items = self.l3_items()

    def award(self, ratio):
        share = 25.0 / len(self.items)
        self.score = min(75.0, self.score + share * ratio)

    def check_pass(self):
        if self.passed[self.level]:
            return
        done = all(i in self.answers for i in range(len(self.items)))
        if done:
            self.passed[self.level] = True
            print("\n第 {} 关完成！总得分 {:.1f} / 75。".format(self.level, self.score))

    # ---------- 命令 ----------
    def cmd_calc(self, arg):
        k = self.key
        arg = arg.strip()
        if arg == "n":
            print("n = p×q = {}×{} = {}".format(k.p, k.q, k.n))
        elif arg == "phi":
            print("φ(n) = (p-1)(q-1) = {}×{} = {}".format(k.p - 1, k.q - 1, k.phi))
        elif arg == "d":
            print("解 17×d ≡ 1 (mod {})，即 e×d = 1 + k×φ，用扩展欧几里得：".format(k.phi))
            print("  d = {}，验证 17×{} mod {} = {}".format(k.d, k.d, k.phi, (k.e * k.d) % k.phi))
        else:
            print("格式：算 n / 算 phi / 算 d")

    def cmd_answer(self, arg):
        if self.idx >= len(self.items):
            print("这一关的题都答完了。")
            return
        q, expected = self.items[self.idx]
        val = arg.strip().strip("。.")
        print("第 {} 题：{}".format(self.idx + 1, q))
        if expected is None:
            print("这题不靠「答」，按题目要求做动作就行。")
            return
        if val == expected:
            self.answers[self.idx] = True
            self.award(1.0)
            print("正确。得分 {:.1f} / 75。".format(self.score))
            self.idx += 1
        else:
            print("不对，再想想。")
        self.check_pass()

    def cmd_encrypt(self, text):
        if self.level == 1:
            print("先把钥匙配齐，第 2 关才发密电。")
            return
        text = text.strip()
        if not text:
            print("给点明文，比如「密 PY」。")
            return
        try:
            nums = self.key.encrypt_text(text)
        except ValueError as e:
            print("加密失败：{}".format(e))
            return
        self.sent = (text, nums)
        print("明文「{}」→ 密文 {}".format(text, "-".join(str(x) for x in nums)))
        print("（每个字符单独做 m^e mod n，所以密文是一串数）")

    def cmd_decrypt(self, arg):
        if not arg.strip():
            print("格式：解 1234-5678")
            return
        try:
            nums = parse_nums(arg)
        except ValueError:
            print("密文要写成整数，用「-」或逗号分隔。")
            return
        try:
            plain = self.key.decrypt_nums(nums)
        except ValueError as e:
            print("解密失败：{}".format(e))
            return
        print("解出：{}".format(plain))
        if self.level == 2 and not self.passed[2]:
            if self.sent and plain == self.sent[0]:
                print("原文对上了——公钥加密、私钥解密，闭环成立。")
                self.answers[0] = True
                self.idx = 1
                self.award(1.0)
                self.check_pass()
            else:
                print("解出来的内容和你刚才发的明文不一致，先「密 PY」再解这串。")
        if self.level == 3 and 2 not in self.answers:
            if plain == "HI":
                print("截获的密文还原成「HI」。")
                self.answers[2] = True
                self.idx = 3
                self.award(1.0)
                self.check_pass()

    def cmd_factor(self, arg):
        try:
            n = int(arg)
        except ValueError:
            print("格式：分解 3233")
            return
        res, steps = trial_factor(n)
        print("试除 2 到 {}：".format(int(n ** 0.5) + 1))
        shown = steps[-12:] if len(steps) > 12 else steps
        print("  " + " ".join(str(x) for x in shown) + (" …" if len(steps) > 12 else ""))
        if res:
            print("分解成功：{} = {}×{}".format(n, res[0], res[1]))
            print("φ = {}×{} = {}".format(res[0] - 1, res[1] - 1, (res[0] - 1) * (res[1] - 1)))
        else:
            print("{} 是素数（或者需要更大的试除范围）。".format(n))

    def cmd_table(self):
        k = self.key
        print("p={} q={} n={} φ={} e={} d={}".format(k.p, k.q, k.n, k.phi, k.e, k.d))
        print("公钥 (n, e) = ({}, {})；私钥 d = {}".format(k.n, k.e, k.d))
        print("校验：e×d mod φ = {}".format((k.e * k.d) % k.phi))

    def hint(self):
        if self.hints[self.level] <= 0:
            print("这一关的提示用完了。")
            return
        self.hints[self.level] -= 1
        tips = {
            1: "「算 n」「算 phi」「算 d」会把步骤打出来，你照着写答案——但先自己算一遍，别只是抄。",
            2: "先「密 PY」，拿到那两个数，再「解」它们。注意别混进中文，n 太小装不下。",
            3: "「分解 3233」会试除到 56，找到 53。p、q 找到后 e、d 其实就固定了，直接「解」截获的那串。",
        }
        print("提示（还剩 {} 次）：{}".format(self.hints[self.level], tips[self.level]))

    def status(self):
        cur = min(self.idx, len(self.items))
        print("第 {} 关 | 得分 {:.1f} / 75 | 已答 {}/{} 题".format(self.level, self.score, cur, len(self.items)))
        print("过关：" + "、".join("第{}关{}".format(k, "✔" if v else "✘") for k, v in self.passed.items()))

    def next_level(self):
        if not self.passed[self.level]:
            print("这一关还没过。")
            return
        if self.level >= 3:
            print("三关都过了，总分 {:.1f} / 75。".format(self.score))
            return
        self.level += 1
        self.setup_level()
        print("\n进入第 {} 关。".format(self.level))
        self.level_intro()

    def level_intro(self):
        if self.level == 1:
            print("第 1 关 配钥匙：p=61，q=53，e=17。")
            print("依次回答 n、φ(n)、d，用「答 3233」这样提交。")
        elif self.level == 2:
            print("第 2 关 发密电：用公钥 ({} , {}) 加密“PY”，再把结果解回原文。".format(self.key.n, self.key.e))
            print("顺序：密 PY → 解 <那串密文>。")
        elif self.level == 3:
            print("第 3 关 破译拦截：只知道 n=3233、e=17，和一段密文。")
            print("拆 n 得到 p、q，再解出明文。")

    def run(self):
        print("RSA 密电收发室 —— 用两个素数收发秘密\n")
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
                print("本次得分 {:.1f} / 75。".format(self.score))
                return
            elif cmd == "帮助":
                print(HELP_TEXT)
            elif cmd == "算":
                self.cmd_calc(arg)
            elif cmd == "答":
                self.cmd_answer(arg)
            elif cmd == "密":
                self.cmd_encrypt(arg)
            elif cmd == "解":
                self.cmd_decrypt(arg)
            elif cmd == "分解":
                self.cmd_factor(arg)
            elif cmd == "表":
                self.cmd_table()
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

    k = RSA(61, 53, 17)
    chk(k.n == 3233, "n = 61×53 = 3233")
    chk(k.phi == 3120, "φ = 60×52 = 3120")
    chk(k.d == 2753, "d = 2753")
    chk((k.e * k.d) % k.phi == 1, "e×d ≡ 1 (mod φ)")
    chk(egcd(17, 3120)[0] == 1, "e 与 φ 互素")

    for text in ("PY", "HI", "A", "RSA!"):
        nums = k.encrypt_text(text)
        chk(k.decrypt_nums(nums) == text, "加解密往返「{}」".format(text))
    chk(all(pow(ord(c), k.e, k.n) == k.encrypt_text(c)[0] for c in "HI"), "密文等于 c^e mod n")
    try:
        k.encrypt_text("中")
        chk(False, "中文超模应报错")
    except ValueError:
        chk(True, "中文编码超过 n 被拒绝")

    res, steps = trial_factor(3233)
    chk(res == (53, 61), "3233 = 53×61")
    chk(all(s * s <= 3233 for s in steps), "试除只到 sqrt 以内")
    chk(trial_factor(3120)[0] == (2, 1560), "合数试除正确")
    chk(trial_factor(53)[0] is None, "素数试除返回空")

    g = Game()
    chk(g.level == 1, "初始第 1 关")
    for q, ans in g.l1_items():
        g.cmd_answer(ans)
    chk(g.passed[1], "第 1 关三题答对过关")
    chk(abs(g.score - 25) < 1e-9, "第 1 关满分 25")

    g.level = 2
    g.setup_level()
    g.cmd_encrypt("PY")
    nums = g.sent[1]
    g.cmd_decrypt("-".join(str(x) for x in nums))
    chk(g.passed[2], "第 2 关往返过自动过关")

    g.level = 3
    g.setup_level()
    g.cmd_answer("53")
    g.cmd_answer("61")
    g.cmd_decrypt("-".join(str(x) for x in g.intercept))
    chk(g.passed[3], "第 3 关破译过关")
    print("\n自检完成：{} 项 OK，{} 项 FAIL".format(ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        sys.exit(run_checks())
    try:
        Game().run()
    except KeyboardInterrupt:
        print("\n再见。")
