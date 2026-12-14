#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验位工厂

书背后的 ISBN、身份证最后那一位、银行卡上那串数字 —— 它们最后都挂着
一个「校验位」，专门用来发现抄错、漏一位、两位互换。今天你要手工造出来。

运行：  python3 2026-12-14_校验位工厂.py
自检：  python3 2026-12-14_校验位工厂.py --check

三种算法：
  ISBN-13 / EAN-13  前 12 位从右往左、从 3 开始交替乘 3 和 1（等价于从左往右 1、3 交替）。
                    加权和 mod 10，校验位 = (10 - 余数) % 10。
  身份证            前 17 位依次乘权重 7 9 10 5 8 4 2 1 6 3 7 9 10 5 8 4 2，
                    和 mod 11，再按 10X98765432 取出校验码 —— 所以会出现字母 X。
  Luhn（银行卡）     从最右一位开始编号，偶数位（倒数第 2、4、6…位）乘 2，
                    乘积超过 9 就减 9，全部相加，总和能被 10 整除才算有效。
"""

import sys

WEIGHTS_ID = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
MAP_ID = "10X98765432"


def clean(text):
    out = []
    for ch in text:
        if ch in "- ":
            continue
        out.append(ch.upper())
    return "".join(out)


def isbn13_sum(d12):
    if len(d12) != 12:
        raise ValueError("ISBN-13 的前 12 位要正好 12 个数字，你给了 {} 个".format(len(d12)))
    total = 0
    for i, ch in enumerate(d12):
        if not ch.isdigit():
            raise ValueError("第 {} 位「{}」不是数字".format(i + 1, ch))
        total += int(ch) * (3 if i % 2 else 1)
    return total


def isbn13_check(d12):
    total = isbn13_sum(d12)
    return (10 - total % 10) % 10


def id_sum(d17):
    if len(d17) != 17:
        raise ValueError("身份证前 17 位要正好 17 位，你给了 {} 位".format(len(d17)))
    total = 0
    for i, ch in enumerate(d17):
        if not ch.isdigit():
            raise ValueError("第 {} 位「{}」不是数字".format(i + 1, ch))
        total += int(ch) * WEIGHTS_ID[i]
    return total


def id_check(d17):
    total = id_sum(d17)
    return MAP_ID[total % 11]


def luhn_sum(num):
    if not num:
        raise ValueError("号码不能为空")
    total = 0
    for i, ch in enumerate(reversed(num)):
        if not ch.isdigit():
            raise ValueError("「{}」不是数字".format(ch))
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total


def luhn_ok(num):
    return luhn_sum(num) % 10 == 0


LEVELS = [
    {
        "kind": "isbn",
        "title": "第一关：给书号补一位",
        "task": "这本练习书的前 12 位是 978-7-111-45701，出版社等着你补第 13 位。",
        "questions": [
            "ISBN-13 的校验位应该是几？",
        ],
        "answers": ["5"],
        "hint": "从左往右权重是 1、3、1、3…，把 12 位乘完相加。想偷懒就先「算 978711145701」看加权和，再自己 mod 10。",
    },
    {
        "kind": "id",
        "title": "第二关：身份证最后一位",
        "task": "有个练习用的身份证前 17 位是 41020220090101110，最后一位还没写。",
        "questions": [
            "这一位的校验码是什么？（数字或字母，可能是 X）",
        ],
        "answers": ["X"],
        "hint": "17 位乘权重求和，再把和 mod 11，结果当索引去 10X98765432 里取字符。索引 0 对 1、1 对 0、2 对 X，所以余数 2 就是 X。",
    },
    {
        "kind": "luhn",
        "title": "第三关：这张卡被改过一位",
        "task": "收银台扫到 4539 1488 7034 3647，柜员怀疑有人改动过其中一位。",
        "questions": [
            "按 Luhn 算法，这个卡号能通过校验吗？（答 能 / 不能）",
            "它的加权总和离「能被 10 整除」还差多少？（答 0 到 9）",
        ],
        "answers": ["不能", "1"],
        "hint": "从最右开始：倒数第 1、3、5…位原样加，倒数第 2、4、6…位乘 2 再减 9。算完看总和个位数，79 的话差 1。",
    },
]


class Game:
    def __init__(self):
        self.level = 0
        self.score = 0.0
        self.answered = []
        self.load(0)

    def load(self, i):
        self.level = i
        self.answered = [False] * len(LEVELS[i]["answers"])

    @property
    def cfg(self):
        return LEVELS[self.level]

    def banner(self):
        print()
        print("=" * 64)
        print("  {}".format(self.cfg["title"]))
        print("  {}".format(self.cfg["task"]))
        print("  总分 {:.1f} / 75".format(self.score))
        print("=" * 64)
        for q in self.cfg["questions"]:
            print("  · " + q)
        print("  用「答 ...」按顺序填写，多个空用空格隔开。")

    def target_number(self):
        if self.cfg["kind"] == "isbn":
            return "978711145701"
        if self.cfg["kind"] == "id":
            return "41020220090101110"
        return "4539148703436467"

    def do_calc(self, parts):
        num = clean("".join(parts))
        if not num:
            print("用法：算 <号码>")
            return
        kind = self.cfg["kind"]
        try:
            if kind == "isbn":
                if len(num) < 12:
                    print("✗ 至少要 12 位。")
                    return
                d12 = num[:12]
                total = isbn13_sum(d12)
                print("逐位加权（权重 1,3 交替）：")
                row = []
                for i, ch in enumerate(d12):
                    w = 3 if i % 2 else 1
                    row.append("{}×{}={}".format(ch, w, int(ch) * w))
                print("  " + "  ".join(row))
                print("加权和 = {}，它 mod 10 = {}。".format(total, total % 10))
                print("校验位就交给你算了。")
            elif kind == "id":
                if len(num) < 17:
                    print("✗ 至少要 17 位。")
                    return
                d17 = num[:17]
                total = id_sum(d17)
                row = []
                for i, ch in enumerate(d17):
                    row.append("{}×{}={}".format(ch, WEIGHTS_ID[i], int(ch) * WEIGHTS_ID[i]))
                print("逐位加权：")
                print("  " + "  ".join(row))
                print("加权和 = {}，它 mod 11 = {}。".format(total, total % 11))
                print("拿这个余数去 10X98765432 里数位取字。")
            else:
                if len(num) < 12:
                    print("✗ 卡号太短了，Luhn 至少要十几位。")
                    return
                total = luhn_sum(num)
                detail = []
                for i, ch in enumerate(reversed(num)):
                    d = int(ch)
                    if i % 2 == 1:
                        detail.append("{}→{}".format(d, d * 2 if d * 2 <= 9 else d * 2 - 9))
                    else:
                        detail.append(str(d))
                print("从右往左处理：")
                print("  " + "  ".join(detail))
                print("加权总和 = {}，个位是 {}。".format(total, total % 10))
                print("能不能整除 10，你判断。")
        except ValueError as e:
            print("✗ " + str(e))

    def do_verify(self, parts):
        num = clean("".join(parts))
        if not num:
            print("用法：验 <完整号码>")
            return
        kind = self.cfg["kind"]
        print("用「{}」算法核对 {} …".format(
            {"isbn": "ISBN-13", "id": "身份证", "luhn": "Luhn"}[kind], num))
        try:
            if kind == "isbn":
                if len(num) != 13:
                    print("✗ ISBN-13 要 13 位，你给了 {} 位。".format(len(num)))
                    return
                want = isbn13_check(num[:12])
                got = num[12]
                if str(want) == got:
                    print("✓ 通过：最后一位 {} 与算出来的一致。".format(got))
                else:
                    print("✗ 不通过：算出来应该是 {}，写的是 {}。".format(want, got))
            elif kind == "id":
                if len(num) != 18:
                    print("✗ 身份证要 18 位，你给了 {} 位。".format(len(num)))
                    return
                want = id_check(num[:17])
                got = num[17]
                if want == got:
                    print("✓ 通过：最后一位 {} 对得上。".format(got))
                else:
                    print("✗ 不通过：前 17 位算出来是 {}，写的是 {}。".format(want, got))
            else:
                if luhn_ok(num):
                    print("✓ 通过：总和 {} 能被 10 整除。".format(luhn_sum(num)))
                else:
                    print("✗ 不通过：总和 {}，个位是 {}。".format(luhn_sum(num), luhn_sum(num) % 10))
        except ValueError as e:
            print("✗ " + str(e))

    def do_table(self):
        kind = self.cfg["kind"]
        if kind == "isbn":
            print("ISBN-13：12 位数字，权重从左往右 1 3 1 3…，校验位 = (10 - 和 % 10) % 10")
            print("注意末位校验位不参与加权，它自己就是被算出来的那个。")
        elif kind == "id":
            print("身份证权重：" + " ".join(str(w) for w in WEIGHTS_ID))
            print("校验码映射：10X98765432（余数 0→1，1→0，2→X，3→9 … 10→2）")
        else:
            print("Luhn：从最右一位编号为 1，偶数号位 ×2，超过 9 减 9，全部相加，总和 % 10 == 0 即有效")
            print("它的本事是抓单一位写错和相邻两位互换，抓不住 09 与 90 这类互换。")

    def do_answer(self, parts):
        target = [str(t).upper() for t in self.cfg["answers"]]
        if len(parts) != len(target):
            print("这关要答 {} 个空，你给了 {} 个。顺序是：".format(len(target), len(parts)))
            for i, q in enumerate(self.cfg["questions"]):
                print("  {}. {}".format(i + 1, q))
            return
        gained = 0.0
        per = 25.0 / len(target)
        for i, raw in enumerate(parts):
            if self.answered[i]:
                print("第 {} 空早就答对了，跳过。".format(i + 1))
                continue
            guess = clean(raw)
            if guess == target[i]:
                self.answered[i] = True
                gained += per
                print("✓ 第 {} 空对了：{}。+{:.1f} 分。".format(i + 1, target[i], per))
            else:
                print("✗ 第 {} 空「{}」不对。".format(i + 1, raw))
        if gained:
            self.score += gained
            print("当前总分 {:.1f} / 75".format(self.score))
        if all(self.answered):
            self.next_level()

    def do_status(self):
        marks = []
        for i, done in enumerate(self.answered):
            marks.append("{}:{}".format(i + 1, "✓" if done else "?"))
        print("关卡 {}/3，总分 {:.1f} / 75，答题进度 {}".format(
            self.level + 1, self.score, "  ".join(marks)))
        print("本关底稿号码：" + self.target_number())

    def next_level(self):
        if self.level + 1 >= len(LEVELS):
            print()
            print("★ 三关全通，总分 {:.1f} / 75。".format(self.score))
            print("★ 校验位的共同套路：选一组权重把数字搅匀，求和取模，再把余数映射回一位字符。")
            print("  模 10 只能发现错误、不能纠正；身份证用模 11 是为了让 11 种余数各对应一个校验码。")
            return "done"
        print()
        print("✓ 本关结束，进入下一关。")
        self.load(self.level + 1)
        self.banner()
        return "next"

    def do_hint(self):
        print("提示：" + self.cfg["hint"])

    def do_help(self):
        print()
        print("命令表")
        print("  算 <号码>     按本关算法把加权明细和总和打出来（结论留给你）")
        print("  验 <号码>     用本关算法核对一个完整号码，报通过或不通过")
        print("  表            本关算法的权重与映射")
        print("  答 ...        按顺序填空，多个空用空格隔开")
        print("  状态          当前关卡与得分")
        print("  下一关        跳过本关")
        print("  提示          本关思路")
        print("  帮助          这份命令表")
        print("  退出          结束游戏")
        print()


def play():
    game = Game()
    print()
    print("校验位工厂 —— 书号、身份证、银行卡，最后那位都是算出来的")
    print("输入「帮助」看命令，输入「退出」离开。")
    game.banner()
    while True:
        try:
            line = input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            print("本局得分 {:.1f} / 75，再见。".format(game.score))
            return
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        cmd = parts[0].lower()
        args = parts[1:]
        if cmd in ("退出", "exit", "quit"):
            print("本局得分 {:.1f} / 75，再见。".format(game.score))
            return
        elif cmd in ("帮助", "help", "?"):
            game.do_help()
        elif cmd in ("算", "calc"):
            game.do_calc(args)
        elif cmd in ("验", "check"):
            game.do_verify(args)
        elif cmd in ("表", "table"):
            game.do_table()
        elif cmd in ("答", "a"):
            game.do_answer(args)
        elif cmd in ("状态", "status"):
            game.do_status()
        elif cmd == "下一关":
            if game.next_level() == "done":
                return
        elif cmd in ("提示", "hint"):
            game.do_hint()
        else:
            print("不认识这个命令，输入「帮助」看看。")


def check():
    items = []
    items.append(("ISBN 练习号加权和 105", isbn13_sum("978711145701") == 105))
    items.append(("ISBN 校验位 5", isbn13_check("978711145701") == 5))
    items.append(("完整 ISBN 能验过", str(isbn13_check("978711145701")) == "5"))
    items.append(("ISBN 权重按位 1/3 交替", isbn13_sum("000000000001") == 3))

    items.append(("身份证加权和 112", id_sum("41020220090101110") == 112))
    items.append(("身份证余数 2", id_sum("41020220090101110") % 11 == 2))
    items.append(("身份证校验码 X", id_check("41020220090101110") == "X"))
    items.append(("映射表 11 个字符", len(MAP_ID) == 11))
    items.append(("映射表余数 0 给 1", MAP_ID[0] == "1"))
    items.append(("映射表余数 10 给 2", MAP_ID[10] == "2"))

    items.append(("Luhn 标准卡号通过", luhn_ok("4539148803436467")))
    items.append(("Luhn 篡改卡号不通过", luhn_ok("4539148703436467") is False))
    items.append(("Luhn 篡改总和 79", luhn_sum("4539148703436467") == 79))
    items.append(("Luhn 差 1 才能凑整", (10 - luhn_sum("4539148703436467") % 10) % 10 == 1))
    items.append(("Luhn 单位数号码 0 有效", luhn_ok("0")))
    items.append(("Luhn 空号报错", _raises_blank()))

    items.append(("clean 去横线与空格", clean("978-7 111-45701") == "978711145701"))

    items.append(("L1 答案 5", LEVELS[0]["answers"] == ["5"]))
    items.append(("L2 答案 X", LEVELS[1]["answers"] == ["X"]))
    items.append(("L3 答案 不能/1", LEVELS[2]["answers"] == ["不能", "1"]))

    items.append(("L1 底稿 12 位", len(LEVELS[0].get("task", "")) > 0 and LEVELS[0]["kind"] == "isbn"))
    items.append(("L2 底稿是身份证", LEVELS[1]["kind"] == "id"))
    items.append(("L3 底稿是 Luhn", LEVELS[2]["kind"] == "luhn"))

    items.append(("ISBN 缺位报错", _raises_short()))
    items.append(("ISBN 非数字报错", _raises_alpha()))

    g = Game()
    items.append(("开局在第 1 关", g.level == 0 and g.score == 0.0))
    items.append(("三关合计 75", sum(25 for _ in LEVELS) == 75))

    good = 0
    for name, passed in items:
        if passed:
            good += 1
        else:
            print("FAIL: " + name)
    print("自检完成：{} 项 OK，{} 项 FAIL".format(good, len(items) - good))
    return len(items) - good


def _raises_blank():
    try:
        luhn_sum("")
    except ValueError:
        return True
    return False


def _raises_short():
    try:
        isbn13_sum("123")
    except ValueError:
        return True
    return False


def _raises_alpha():
    try:
        isbn13_sum("97871114570A")
    except ValueError:
        return True
    return False


def main():
    if "--check" in sys.argv:
        return 1 if check() else 0
    play()
    return 0


if __name__ == "__main__":
    sys.exit(main())