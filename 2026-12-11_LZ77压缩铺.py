#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LZ77 压缩铺 —— 自己动手做字典压缩

背景
    LZ77 不看字符频率，只看「刚才是不是出现过这一段」。
    压缩时手边有一个滑动窗口（本例 8 个字符），每到一位就往后看：
    能从窗口里找到多长的重复串？记成三元组 (距离, 长度, 下一字符)：
        距离  从当前位置往回退几个字符
        长度  能照抄几个字符
        下一字符  照抄之后再补一个字符（匹配到头时必须给）
    长度可以为 0，这时只输出一个新字符。解码时按距离往回抄、再补字符，
    所以压缩时能「抄」的绝不能超出已解码的部分。

玩法（3 关，每关 25 分，满分 75）
    每关给一段文本，你逐个位置手工编出三元组，程序当场校验。
    第 1 关  初学：ababcbababcabca
    第 2 关  连续重复：aaaaaabaaaaaa
    第 3 关  更杂乱：abcabcabcxabcabc

命令表
    看                 显示文本、当前位置（用 ↑ 标出）、窗口里有什么
    推 <距离> <长度> <字符>   提交一个三元组
    推 0 0 <字符>      只输出一个新字符（没有可抄的）
    余                 查看剩下还没编的文本
    表                 列出已编好的三元组
    解压               从三元组还原，校验是否与原文一致
    提示               每关 3 次
    状态 / 下一关 / 帮助 / 退出

运行
    python3 2026-12-11_LZ77压缩铺.py
    python3 2026-12-11_LZ77压缩铺.py --check
"""

import sys

TOTAL_LEVELS = 3
LEVEL_POINTS = 25.0
WINDOW = 8

LEVELS = [
    {
        "text": "ababcbababcabca",
        "title": "第 1 关 · 一遍就懂的重复",
        "task": "把 ababcbababcabca 编完，好的编法 6 个三元组就够。",
        "hint": "开头两个字符窗口是空的，只能推 0 0 a、0 0 b；到第 3 位时窗口里有 ab，可以推 2 2 c。",
    },
    {
        "text": "aaaaaabaaaaaa",
        "title": "第 2 关 · 全是同一个字母",
        "task": "把 aaaaaabaaaaaa 编完。注意别抄到还没解出来的部分。",
        "hint": "第 2 位开始就能抄自己：推 1 1 a 之类的短抄更稳，一次抄太长容易越过解码边界。",
    },
    {
        "text": "abcabcabcxabcabc",
        "title": "第 3 关 · 周期串里插了一颗钉子",
        "task": "把 abcabcabcxabcabc 编完，中间那个 x 会逼你重开一次。",
        "hint": "前面 abcabc 能抄 6 个，但长度受窗口 8 限制；x 之后要重新从窗口里找 abc。",
    },
]


def find_best(text, pos, window=WINDOW):
    """在当前位 pos 找最长匹配，返回 (dist, length) 或 None。
    匹配只允许引用已经输出的部分（pos 之前），且长度不超过窗口。"""
    if pos == 0:
        return None
    low = max(0, pos - window)
    best = None
    for start in range(low, pos):
        dist = pos - start
        ln = 0
        while pos + ln < len(text) and text[start + ln] == text[pos + ln] and ln < dist:
            ln += 1
        if ln > 0:
            if best is None or ln > best[1]:
                best = (dist, ln)
    return best


def encode_all(text, window=WINDOW):
    """自动编码，用于提示答案与自检。返回列表 [(dist, len, ch)]"""
    out = []
    pos = 0
    while pos < len(text):
        b = find_best(text, pos, window)
        if b is None:
            out.append((0, 0, text[pos]))
            pos += 1
        else:
            d, ln = b
            if pos + ln < len(text):
                out.append((d, ln, text[pos + ln]))
                pos += ln + 1
            else:
                out.append((d, ln - 1, text[pos + ln - 1]))
                pos += ln
    return out


def decode_all(triples):
    buf = []
    for d, ln, ch in triples:
        if ln > 0:
            if d <= 0 or d > len(buf):
                raise ValueError("距离超出已解出的内容")
            for i in range(ln):
                buf.append(buf[len(buf) - d])
        buf.append(ch)
    return "".join(buf)


class Game:
    def __init__(self):
        self.level = 0
        self.pos = 0
        self.triples = []
        self.score = 0.0
        self.hints = 3
        self.running = True
        self.auto = encode_all(LEVELS[0]["text"])
        self.auto_len = len(self.auto)

    def text(self):
        return LEVELS[self.level]["text"]

    def remaining(self):
        return self.text()[self.pos:]

    # ---------- 显示 ----------
    def show(self):
        t = self.text()
        w_start = max(0, self.pos - WINDOW)
        print("-" * 58)
        print("文本   " + t)
        print("       " + " " * self.pos + "↑ 位置 %d / %d" % (self.pos, len(t)))
        print("窗口   %s  ←（往回 %d 个字符）" % (
            t[w_start:self.pos] if self.pos > 0 else "（空）", self.pos - w_start))
        print("剩余   " + (self.remaining() if self.pos < len(t) else "（已编完）"))
        if self.pos < len(t):
            print("下一位   %r" % t[self.pos])
        print("已编 %d 个三元组，得分 %.1f / 75.0" % (len(self.triples), self.score))
        print("-" * 58)

    def status(self):
        self.show()
        print("当前任务：" + LEVELS[self.level]["task"])

    def show_table(self):
        if not self.triples:
            print("还没有编出任何三元组。")
            return
        print("  #   距离  长度  字符")
        for i, (d, ln, ch) in enumerate(self.triples, 1):
            print("  %-3d %-5d %-5d %r" % (i, d, ln, ch))

    # ---------- 判定 ----------
    def push(self, d, ln, ch):
        t = self.text()
        if self.pos >= len(t):
            print("这一段已经编完了，输入「解压」看看结果，或者「下一关」。")
            return
        # 字符必须只有一个
        if ch is None or len(ch) != 1:
            print("最后一个参数必须是一个字符，比如 推 2 2 c。")
            return
        if d < 0 or ln < 0:
            print("距离和长度不能是负数。")
            return
        if d > self.pos:
            print("距离 %d 超出已经输出的 %d 个字符——解码时没东西可抄。" % (d, self.pos))
            return
        if d > WINDOW:
            print("窗口只有 %d 个字符，距离 %d 太远了。" % (WINDOW, d))
            return
        if ln > WINDOW:
            print("一次最多抄 %d 个字符。" % WINDOW)
            return
        # 校验匹配是否真的成立
        if ln > 0:
            if d == 0:
                print("长度大于 0 时距离不能是 0。")
                return
            if self.pos + ln > len(t):
                print("从这里往后只剩 %d 个字符，抄不了 %d 个。" % (len(t) - self.pos, ln))
                return
            src = self.pos - d
            seg = t[src:src + ln]
            got = t[self.pos:self.pos + ln]
            if seg != got:
                print("这段对不上：窗口里是 %r，原文这里是 %r。" % (seg, got))
                return
            if ln == d:
                # 长度等于距离意味着自我复制，允许，但要注意不要越界
                pass
        self.triples.append((d, ln, ch))
        if ln == 0:
            self.pos += 1
        else:
            self.pos += ln + 1
        print("＋ 记录 (%d, %d, %r)" % (d, ln, ch))
        if self.pos >= len(t):
            print("全文编完了！现在「解压」验证，或直接「下一关」。")
        else:
            self.show()

    # ---------- 关卡 ----------
    def level_progress(self):
        t = self.text()
        if self.pos >= len(t):
            return 1.0
        return self.pos / float(len(t))

    def check_decode(self):
        try:
            got = decode_all(self.triples)
        except ValueError as e:
            print("解压失败：" + str(e))
            return False
        t = self.text()
        print("解压结果  " + got)
        print("原文本    " + t)
        if got == t:
            print("一致，压缩有效。")
            return True
        if t.startswith(got):
            print("前缀一致，但你还没编完（已还原 %d / %d 个字符）。" % (len(got), len(t)))
        else:
            i = 0
            while i < min(len(got), len(t)) and got[i] == t[i]:
                i += 1
            print("第 %d 个字符开始不对：你的是 %r，原文是 %r。" % (
                i + 1, got[i:i + 1], t[i:i + 1]))
        return False

    def next_level(self):
        if self.level_progress() < 1.0 - 1e-9:
            print("本关还有 %d 个字符没编，先编完再走。" % (len(self.text()) - self.pos))
            return
        try:
            got = decode_all(self.triples)
        except ValueError as e:
            print("解压失败：" + str(e) + "，先输入「解压」看细节。")
            return
        if got != self.text():
            print("解压和原文不一致，先输入「解压」看看哪一位错了。")
            return
        self.score += LEVEL_POINTS
        if self.level == TOTAL_LEVELS - 1:
            solved = encode_all(self.text())
            print("＋ 本关通过，三关全通，总分 %.1f / 75.0" % self.score)
            print("你的三元组 %d 个，程序最优解 %d 个（当然写法可能不同，能解压就是对的）。"
                  % (len(self.triples), len(solved)))
            self.running = False
            return
        self.level += 1
        self.pos = 0
        self.triples = []
        self.hints = 3
        self.auto = encode_all(self.text())
        self.auto_len = len(self.auto)
        print("\n＋ 本关通过，得分 %.1f / 75.0" % self.score)
        print("\n" + LEVELS[self.level]["title"])
        print("任务：" + LEVELS[self.level]["task"])
        print("文本：%s" % self.text())

    def hint(self):
        if self.hints <= 0:
            print("本关提示用完了。")
            return
        self.hints -= 1
        b = find_best(self.text(), self.pos)
        if self.pos >= len(self.text()):
            print("提示：这一段已经编完了。")
            return
        if b is None:
            print("提示：位置 %d 的窗口里找不到可抄的，推 0 0 %s。" % (self.pos, self.text()[self.pos]))
        else:
            d, ln = b
            if self.pos + ln < len(self.text()):
                print("提示：位置 %d 最长可抄 %d 个（距离 %d），抄完后补 %r——这一个三元组吃掉 %d 个字符。"
                      % (self.pos, ln, d, self.text()[self.pos + ln], ln + 1))
            else:
                print("提示：位置 %d 正好抄到结尾，把长度减一留一个字符补：推 %d %d %r。"
                      % (self.pos, d, ln - 1, self.text()[self.pos + ln - 1]))

    # ---------- 分发 ----------
    def handle(self, line):
        parts = line.strip().split()
        if not parts:
            return
        cmd = parts[0]
        if cmd in ("退出", "q", "quit", "exit"):
            print("收工，得分 %.1f / 75.0" % self.score)
            self.running = False
        elif cmd in ("帮助", "help", "?"):
            self.cmd_help()
        elif cmd == "看":
            self.show()
        elif cmd == "状态":
            self.status()
        elif cmd == "表":
            self.show_table()
        elif cmd == "余":
            print("剩余：" + (self.remaining() if self.pos < len(self.text()) else "（已编完）"))
        elif cmd == "解压":
            self.check_decode()
        elif cmd == "提示":
            self.hint()
        elif cmd == "下一关":
            self.next_level()
        elif cmd == "推":
            if len(parts) < 4:
                print("用法：推 <距离> <长度> <字符>，例如 推 2 2 c")
                return
            try:
                d = int(parts[1])
                ln = int(parts[2])
            except ValueError:
                print("距离和长度要写整数。")
                return
            self.push(d, ln, parts[3])
        else:
            print("不认识的命令「%s」，输入「帮助」。" % cmd)

    def cmd_help(self):
        print("""命令表
  看                       显示文本、当前位置、窗口内容
  推 <距离> <长度> <字符>  提交一个三元组，如 推 2 2 c
  余                       剩下没编的文本
  表                       已编的三元组列表
  解压                     从三元组还原并与原文对比
  提示 / 状态 / 下一关 / 帮助 / 退出

规则要点
  距离从 1 到 8（窗口大小），往回退几个字符
  长度最多 8，且不能超出「已经输出过的字符数」
  匹配正好到文本结尾时，长度要减一，留一个字符补在第三位
  长度 0 表示只输出新字符：推 0 0 a""")

    def run(self):
        print("=" * 58)
        print("  LZ77 压缩铺 —— 自己动手做字典压缩")
        print("=" * 58)
        print("3 关，每关 25 分。窗口 %d 个字符，抄完要补一个字符。" % WINDOW)
        print("\n" + LEVELS[0]["title"])
        print("任务：" + LEVELS[0]["task"])
        print("文本：%s" % self.text())
        while self.running:
            try:
                line = input("\n压缩> ")
            except (EOFError, KeyboardInterrupt):
                print("\n再见，得分 %.1f / 75.0" % self.score)
                break
            self.handle(line)


# ---------------- 自检 ----------------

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

    t1 = LEVELS[0]["text"]
    e1 = encode_all(t1)
    check("第1关自动编码可解压回原文", decode_all(e1) == t1, decode_all(e1))
    check("第1关首个三元组是 0 0 a", e1[0] == (0, 0, "a"), str(e1[0]))
    check("第1关三元组数量合理（5~9）", 5 <= len(e1) <= 9, str(len(e1)))

    t2 = LEVELS[1]["text"]
    e2 = encode_all(t2)
    check("第2关自动编码可解压", decode_all(e2) == t2, decode_all(e2))
    check("第2关压缩率有提升（三元组少于字符数一半）", len(e2) < len(t2) / 2, "%d vs %d" % (len(e2), len(t2)))

    t3 = LEVELS[2]["text"]
    e3 = encode_all(t3)
    check("第3关自动编码可解压", decode_all(e3) == t3, decode_all(e3))

    check("find_best 在位置0 返回 None", find_best("abcabc", 0) is None)
    check("find_best('abcabc',3) = (3,3)", find_best("abcabc", 3) == (3, 3), str(find_best("abcabc", 3)))
    check("find_best 不跨窗口", find_best("a" + "b" * 10, 10)[0] <= WINDOW if find_best("a" + "b" * 10, 10) else True)

    check("decode_all 空列表返回空串", decode_all([]) == "")
    check("decode_all 单个字符", decode_all([(0, 0, "z")]) == "z")
    check("decode_all 自我复制 (1,2,a) 产出 3 个 a",
          decode_all([(0, 0, "a"), (1, 2, "a")]) == "aaaa", decode_all([(0, 0, "a"), (1, 2, "a")]))
    try:
        decode_all([(2, 1, "x")])
        bad = False
    except ValueError:
        bad = True
    check("距离超过已解出内容时报错", bad)

    g = Game()
    g.push(0, 0, "a")
    check("推 0 0 a 后位置变 1", g.pos == 1, str(g.pos))
    g.push(0, 0, "b")
    check("推第二个新字符后位置 2", g.pos == 2)
    g.push(2, 2, "c")
    check("推 2 2 c 后位置 5", g.pos == 5, str(g.pos))
    check("前三步三组", len(g.triples) == 3)

    g2 = Game()
    g2.push(5, 1, "a")
    check("距离超过已输出被拒绝", len(g2.triples) == 0 and g2.pos == 0)
    g2.push(0, 0, "ab")
    check("多字符被拒绝", g2.pos == 0)
    g2.push(0, 0, "a")
    g2.push(1, 1, "x")
    check("匹配不成立被拒绝（窗口里是 a 但原文是 b）", len(g2.triples) == 1, str(g2.triples))

    # 完整通关路径
    g3 = Game()
    for (d, ln, ch) in e1:
        g3.push(d, ln, ch)
    check("按自动解编完第1关", g3.pos == len(t1), str(g3.pos))
    g3.level = 0
    g3.score = 0
    g3.check_decode()
    g3.next_level()
    check("进入第2关后得分 25", abs(g3.score - 25.0) < 1e-9, "%.4f" % g3.score)

    print("自检完成：%d 项 OK，%d 项 FAIL" % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(self_check())
    Game().run()
