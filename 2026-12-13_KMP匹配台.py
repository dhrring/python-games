# -*- coding: utf-8 -*-
"""KMP 匹配台 · 前缀函数手工填

朴素的字符串匹配一失配就把模式整体右移一格，白比了很多遍。
KMP 的法宝是一张前缀表：模式自己跟自己对齐，记住「我已经匹配了这么长，
这段的尾巴恰好又是我的开头」。失配时不用挪一格，直接挪到表里说的地方。

本站让你亲手填这张表，再用它去跑真实匹配。

三关：
  第一关  模式 ababaca   填 7 格
  第二关  模式 aabaabaaa 填 9 格（有回退，别一路加下去）
  第三关  模式 abcabcd 去匹配 abcabcabcd，看跳一次就能命中

玩法：python3 2026-12-13_KMP匹配台.py
命令：
  表              看模式、当前表格和填法说明
  填 <i> <值>      从 1 数第 i 格填值，如 填 3 1
  验              逐格校验，整表全对才给分
  配 <文本>        用当前（正确）前缀表在文本里查找，打印过程与位置
  答 <内容>       第三关的两问用：位置填数字，跳转填「旧 新」
  提示 / 状态 / 下一关 / 帮助 / 退出

说明：表格按 0 基编号显示（第 1 格就是下标 0），值是该位置上「最长相等前后缀」的长度。
"""

import sys

LEVEL_POINTS = 25
TOTAL = LEVEL_POINTS * 3


def prefix_function(pat):
    """标准前缀函数：pi[i] = pat[0:i+1] 的最长真前缀长度（该前缀同时是后缀）。"""
    n = len(pat)
    pi = [0] * n
    k = 0
    for i in range(1, n):
        while k and pat[i] != pat[k]:
            k = pi[k - 1]
        if pat[i] == pat[k]:
            k += 1
        pi[i] = k
    return pi


def kmp_search(text, pat):
    """返回 (所有匹配起始下标, 比较次数, 跳转记录[(文本下标, 旧j, 新j)])。"""
    if not pat:
        return [], 0, []
    pi = prefix_function(pat)
    hits = []
    jumps = []
    cmps = 0
    j = 0
    for i in range(len(text)):
        while j and text[i] != pat[j]:
            jumps.append((i, j, pi[j - 1]))
            j = pi[j - 1]
        cmps += 1
        if text[i] == pat[j]:
            j += 1
        if j == len(pat):
            hits.append(i - len(pat) + 1)
            j = pi[j - 1]
    return hits, cmps, jumps


LEVELS = [
    {
        "title": "第一关 · 无回退的直上",
        "pat": "ababaca",
        "answer": [0, 0, 1, 2, 3, 0, 1],
        "kind": "table",
        "hint": "一格一格看：位置 i 的字符能否接上前面已经攒下的长度。abab 攒到 3，"
                "到 c 断了就回退，c 前面没有以 c 开头的后缀，归 0；最后一个 a 又接上 1。",
    },
    {
        "title": "第二关 · 回退才是重点",
        "pat": "aabaabaaa",
        "answer": [0, 1, 0, 1, 2, 3, 4, 5, 2],
        "kind": "table",
        "hint": "前七格一路加到 5。最后一格是 a：此刻 k=5，pat[5] 是 b，比不上，"
                "先退到 pi[4]=2；pat[2] 还是 b，再退到 pi[1]=1；pat[1] 正是 a，接上得 2。",
    },
    {
        "title": "第三关 · 跳一次就命中",
        "pat": "abcabcd",
        "text": "abcabcabcd",
        "kind": "quiz",
        "answers": ["4", "3"],
        "hint": "前 7 个字符 abcabca 全部命中，第 8 个是 d 而模式要 d 的位置是第 7 个……"
                "失配时 j=6，回退到 pi[5]=3；再比一比，然后一路推到 7 格全中，起始位置 = 文本长 10 − 模式长 7 + 1 = 4。",
    },
]


class Game:
    def __init__(self):
        self.level = 0
        self.score = 0.0
        self.filled = {}  # level -> list
        for i, lv in enumerate(LEVELS):
            self.filled[i] = [None] * len(lv["pat"])
        self.solved = [False] * len(LEVELS)
        self.quiz_slots = [[False, False], [False, False], [False, False]]

    def current(self):
        return LEVELS[self.level]

    def banner(self):
        lv = self.current()
        print()
        print("=" * 62)
        print("【%s】  当前分数：%.1f / %d" % (lv["title"], self.score, TOTAL))
        print("-" * 62)
        print("模式：" + lv["pat"])
        if lv["kind"] == "quiz":
            print("文本：" + lv["text"])
            print("两问：① 首次匹配的起始位置（第几个字符，从 1 数）  ② 第一次跳转的 j 退回几")
        else:
            print("任务：把 %d 格前缀表填满，用「填 <格号> <值>」" % len(lv["pat"]))
        print("=" * 62)
        print()

    def show_table(self):
        lv = self.current()
        pat = lv["pat"]
        cells = self.filled[self.level]
        print("格号：" + " ".join("%2d" % (i + 1) for i in range(len(pat))))
        print("字符：" + " ".join("%2s" % c for c in pat))
        print("取值：" + " ".join("%2s" % ("?" if v is None else str(v)) for v in cells))
        if lv["kind"] == "table":
            done = sum(1 for v in cells if v is not None)
            print("已填 %d / %d 格。" % (done, len(cells)))
        print("填法：第 i 格的值 = 以该字符结尾的子串，其「真前缀」与「后缀」相等的最大长度。第 1 格永远是 0。")

    def do_fill(self, arg):
        lv = self.current()
        if lv["kind"] != "table":
            print("本关是问答关，用「答 <内容>」，不用填表。")
            return
        parts = arg.split()
        if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
            print("用法：填 3 1（第 3 格填 1）")
            return
        idx = int(parts[0]) - 1
        val = int(parts[1])
        if idx < 0 or idx >= len(lv["pat"]):
            print("格号要在 1 到 %d 之间。" % len(lv["pat"]))
            return
        if idx == 0 and val != 0:
            print("第 1 格一定是 0：单个字符的真前缀是空串。")
            return
        if val > idx:
            print("第 %d 格不可能大于 %d：前后缀长度受前面字符数限制。" % (idx + 1, idx))
            return
        self.filled[self.level][idx] = val
        print("第 %d 格记下 %d。" % (idx + 1, val))

    def do_verify(self):
        lv = self.current()
        if lv["kind"] != "table":
            print("本关请用「答」。")
            return
        cells = self.filled[self.level]
        want = lv["answer"]
        bad = []
        for i, (c, w) in enumerate(zip(cells, want)):
            if c is None:
                bad.append(i + 1)
            elif c != w:
                bad.append(i + 1)
        if not bad:
            print("整表全对：" + " ".join(str(v) for v in want))
            if not self.solved[self.level]:
                self.solved[self.level] = True
                self.score += LEVEL_POINTS
                print("+%d 分，当前 %.1f 分。" % (LEVEL_POINTS, self.score))
                if self.level + 1 < len(LEVELS):
                    print("输入「下一关」进入下一题。")
                else:
                    print("三关全通，总分 %.1f。" % self.score)
            else:
                print("本关分数已拿过。")
            return
        print("还没全对。第一处可疑在第 %d 格（你填 %s）。" % (
            bad[0], "空" if cells[bad[0] - 1] is None else cells[bad[0] - 1]))
        print("共 %d 格不对，别急着交，按「表」对一遍。" % len(bad))

    def do_match(self, arg):
        lv = self.current()
        text = arg.strip()
        if not text:
            print("用法：配 abcabcabcd")
            return
        hits, cmps, jumps = kmp_search(text, lv["pat"])
        print("模式 %s 去匹配 %s（%d 个字符）：" % (lv["pat"], text, len(text)))
        for (i, old, new) in jumps:
            print("  文本第 %d 个字符处失配：j 从 %d 退回 %d" % (i + 1, old, new))
        if not jumps:
            print("  全程没有跳转，模式从头顺跑。")
        print("  共比较 %d 次，命中 %d 处：" % (cmps, len(hits)))
        if hits:
            print("  起始位置（0 基）：" + ", ".join(str(h) for h in hits))
            print("  起始位置（1 基）：" + ", ".join(str(h + 1) for h in hits))
        else:
            print("  没找到。")
        naive = len(text) * len(lv["pat"])
        print("  朴素匹配最坏要比 %d 次，KMP 实际 %d 次。" % (naive, cmps))

    def do_answer(self, arg):
        lv = self.current()
        got = arg.strip()
        if not got:
            print("用法：答 4  或  答 6 3")
            return
        if lv["kind"] == "table":
            print("本关是填表关，用「填」和「验」。")
            return
        idx = self.quiz_slots[self.level]
        if all(idx):
            print("本关两问都过了，输入「下一关」。")
            return
        parts = got.replace("→", " ").replace(",", " ").split()
        pos = idx.index(False)
        want = lv["answers"][pos]
        # 第二问接受「3」也接受「6 3」：取最后一个 token 比
        norm = parts[-1] if parts else ""
        if norm != want:
            print("第 %d 问不对。提示：%s" % (pos + 1, lv["hint"]))
            return
        idx[pos] = True
        pts = LEVEL_POINTS / 2
        self.score += pts
        print("第 %d 问对了：%s。+%.1f 分，当前 %.1f 分。" % (pos + 1, want, pts, self.score))
        if all(idx):
            print("本关两问都过，输入「下一关」。")
        else:
            print("还剩 1 问。")

    def do_hint(self):
        print("提示：" + self.current()["hint"])

    def show_status(self):
        lv = self.current()
        print("当前关卡：%d / %d（%s）" % (self.level + 1, len(LEVELS), lv["title"].split(" · ")[1]))
        print("得分：%.1f / %d" % (self.score, TOTAL))
        if lv["kind"] == "table":
            cells = self.filled[self.level]
            print("填表进度：%d / %d 格" % (sum(1 for v in cells if v is not None), len(cells)))
            print("状态：" + ("已通过" if self.solved[self.level] else "未通过"))
        else:
            print("问答进度：%d / 2 问" % sum(self.quiz_slots[self.level]))

    def next_level(self):
        lv = self.current()
        ok = self.solved[self.level] if lv["kind"] == "table" else all(self.quiz_slots[self.level])
        if not ok:
            print("本关还没通过，不能过关。")
            return
        if self.level + 1 >= len(LEVELS):
            print("已经是最后一关，三关全通，总分 %.1f / %d。" % (self.score, TOTAL))
            return
        self.level += 1
        self.banner()

    def help(self):
        print(
            "命令表：\n"
            "  表               模式和当前表格\n"
            "  填 <i> <值>      第 i 格填值（i 从 1 数）\n"
            "  验              逐格校验，全对才加分\n"
            "  配 <文本>        用前缀表跑 KMP，打印跳转与命中位置\n"
            "  答 <内容>        问答关用，如 答 4 / 答 6 3\n"
            "  提示 / 状态 / 下一关 / 帮助 / 退出\n"
            "\n"
            "前缀函数定义：pi[i] 是 pat[0..i] 里，既是真前缀又是后缀的最长长度。"
        )

    def loop(self):
        print("KMP 匹配台 · 前缀函数手工填")
        print("模式先跟自己对齐，失配时才知道该退到哪一格。")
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
            if cmd == "表":
                self.show_table()
            elif cmd == "填":
                self.do_fill(arg)
            elif cmd == "验":
                self.do_verify()
            elif cmd == "配":
                self.do_match(arg)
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


def check():
    ok = 0
    fail = 0

    def t(name, fn):
        nonlocal ok, fail
        try:
            fn()
            ok += 1
        except Exception as e:
            fail += 1
            print("FAIL %s：%s" % (name, e))

    t("pi ababaca", lambda: prefix_function("ababaca") == [0, 0, 1, 2, 3, 0, 1])
    t("pi aabaabaaa", lambda: prefix_function("aabaabaaa") == [0, 1, 0, 1, 2, 3, 4, 5, 2])
    t("pi abcabcd", lambda: prefix_function("abcabcd") == [0, 0, 0, 1, 2, 3, 0])
    t("pi 单字符", lambda: prefix_function("a") == [0])
    t("pi 空模式", lambda: prefix_function("") == [])
    t("pi 全同 aaaaa", lambda: prefix_function("aaaaa") == [0, 1, 2, 3, 4])
    t("pi 首位恒 0", lambda: all(prefix_function(p)[0] == 0 for p in ["ababaca", "aabaabaaa", "abcabcd"]))
    t("匹配 abcabcabcd 位置", lambda: kmp_search("abcabcabcd", "abcabcd")[0] == [3])
    t("匹配有且只有一次跳转", lambda: len(kmp_search("abcabcabcd", "abcabcd")[2]) == 1)
    t("跳转是 6→3", lambda: kmp_search("abcabcabcd", "abcabcd")[2] == [(6, 6, 3)])
    t("比较次数少于朴素", lambda: kmp_search("abcabcabcd", "abcabcd")[1] < 10 * 7)
    t("无跳转的直线匹配", lambda: kmp_search("ababaca", "ababaca")[2] == [])
    t("命中一次", lambda: kmp_search("ababaca", "ababaca")[0] == [0])
    t("重复命中", lambda: kmp_search("aaaa", "aa")[0] == [0, 1, 2])
    t("未命中", lambda: kmp_search("abcdef", "xy")[0] == [])
    t("空文本", lambda: kmp_search("", "ab")[0] == [])
    t("空模式返回空", lambda: kmp_search("abc", "")[0] == [])
    t("模式长于文本不崩", lambda: kmp_search("ab", "abcdef")[0] == [])
    t("结果与暴力搜一致 1", lambda: kmp_search("ababababa", "aba")[0] ==
      [i for i in range(len("ababababa")) if "ababababa"[i:i + 3] == "aba"])
    t("结果与暴力搜一致 2", lambda: kmp_search("aabaaabaaab", "aab")[0] ==
      [i for i in range(len("aabaaabaaab")) if "aabaaabaaab"[i:i + 3] == "aab"])
    t("结果与暴力搜一致 3", lambda: kmp_search("abcabcabcxabcabc", "abcabc")[0] ==
      [i for i in range(len("abcabcabcxabcabc")) if "abcabcabcxabcabc"[i:i + 6] == "abcabc"])
    t("跳转目标合法", lambda: all(0 <= new < old for _, old, new in
                                kmp_search("aabaabaabaaab", "aabaaab")[2]))
    t("三关答案与自己算的一致", lambda: all(
        lv["answer"] == prefix_function(lv["pat"]) for lv in LEVELS if lv["kind"] == "table"))
    t("L1 有 7 格", lambda: len(LEVELS[0]["answer"]) == 7)
    t("L2 有 9 格", lambda: len(LEVELS[1]["answer"]) == 9)
    t("L2 最后一格是 2 不是 5", lambda: LEVELS[1]["answer"][-1] == 2)
    t("L3 首问 4", lambda: LEVELS[2]["answers"][0] == "4")
    t("L3 次问 3", lambda: LEVELS[2]["answers"][1] == "3")
    t("L3 文本确实在位置 4 命中", lambda: kmp_search(LEVELS[2]["text"], LEVELS[2]["pat"])[0] == [3])
    t("三关满分 75", lambda: TOTAL == 75)
    t("两问各 12.5", lambda: LEVEL_POINTS / 2 == 12.5)

    print("自检完成：%d 项 OK，%d 项 FAIL" % (ok, fail))
    return 0 if fail == 0 else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        sys.exit(check())
    Game().loop()


if __name__ == "__main__":
    main()
