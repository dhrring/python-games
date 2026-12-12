#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Base64 作坊 —— 三字节换四字符
=================================

每张图片、每封邮件的附件、每个网页里塞的图标，背后都有一层 Base64。
它做的事其实很朴素：把 8 位一字节的数据重新切成 6 位一段，再照着
一张 64 个字符的字母表翻译成可见字符。因为 8 和 6 除不尽，3 个字节
刚好凑 4 个字符；凑不满就在末尾补「=」。

这个作坊不讲 API，讲手算：
  1. 先看清 3 字节 24 位怎么切成 4 组 6 位；
  2. 再算一遍中文 —— 一个汉字在 UTF-8 里占 3 字节，正好一组；
  3. 最后处理 padding，弄清「TQ」为什么解不出东西而「TQ==」可以。

运行：python3 2026-12-12_Base64作坊.py
自检：python3 2026-12-12_Base64作坊.py --check

命令表
  编 <文本>      编码一段文本（中文按 UTF-8）
  解 <base64>    解码，非法字符或 padding 不对会当场报错
  拆 <base64>    逐组拆开看：4 个字符 → 索引 → 24 位 → 原字节
  表 <字符>      查某个字符在 Base64 字母表里的索引
  答 <答案>      提交当前关卡答案
  状态 / 下一关 / 提示 / 帮助 / 退出

三关各 25 分，满分 75。
"""

import sys

B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
B64_IDX = {c: i for i, c in enumerate(B64)}

LEVEL_POINTS = 25


# ---------------------------------------------------------------- 编解码内核
def encode_bytes(data):
    """把字节串编成 Base64，手写实现，不借用 base64 模块。"""
    out = []
    for i in range(0, len(data), 3):
        chunk = data[i:i + 3]
        n = len(chunk)
        b0 = chunk[0]
        b1 = chunk[1] if n > 1 else 0
        b2 = chunk[2] if n > 2 else 0
        val = (b0 << 16) | (b1 << 8) | b2
        chars = [B64[(val >> 18) & 63], B64[(val >> 12) & 63],
                 B64[(val >> 6) & 63], B64[val & 63]]
        if n == 1:
            chars = chars[:2] + ["=", "="]
        elif n == 2:
            chars = chars[:3] + ["="]
        out.append("".join(chars))
    return "".join(out)


def encode_text(s):
    return encode_bytes(s.encode("utf-8"))


def decode_text(s):
    s = "".join(s.split())
    if not s:
        return b""
    if len(s) % 4 != 0:
        raise ValueError("长度 %d 不是 4 的倍数，末尾缺 padding" % len(s))
    out = bytearray()
    for i in range(0, len(s), 4):
        q = s[i:i + 4]
        pad = q.count("=")
        if pad > 2:
            raise ValueError("第 %d 组「%s」padding 过多" % (i // 4 + 1, q))
        body = q[:4 - pad]
        if "=" in body:
            raise ValueError("第 %d 组「%s」的「=」没在末尾" % (i // 4 + 1, q))
        vals = []
        for c in body:
            if c not in B64_IDX:
                raise ValueError("第 %d 组出现非法字符「%s」" % (i // 4 + 1, c))
            vals.append(B64_IDX[c])
        while len(vals) < 4:
            vals.append(0)
        val = (vals[0] << 18) | (vals[1] << 12) | (vals[2] << 6) | vals[3]
        raw = [(val >> 16) & 255, (val >> 8) & 255, val & 255]
        out.extend(raw[:3 - pad])
    return bytes(out)


def decode_to_text(s):
    try:
        return decode_text(s).decode("utf-8")
    except UnicodeDecodeError:
        return None


def bits24(b0, b1, b2):
    s = format((b0 << 16) | (b1 << 8) | b2, "024b")
    return " ".join([s[0:6], s[6:12], s[12:18], s[18:24]])


def breakdown(s):
    """逐组拆解，返回可直接打印的文本行。"""
    s = "".join(s.split())
    if len(s) % 4 != 0:
        return ["长度 %d 不是 4 的倍数，没法按组拆" % len(s)]
    lines = []
    for i in range(0, len(s), 4):
        q = s[i:i + 4]
        pad = q.count("=")
        idxs = []
        for c in q[:4 - pad]:
            idxs.append(B64_IDX.get(c, -1))
        padded = idxs + [-1] * pad
        shown = " ".join("待定" if v < 0 else "%2d(%s)" % (v, q[j])
                         for j, v in enumerate(padded))
        val = 0
        for v in idxs:
            val = (val << 6) | (v if v >= 0 else 0)
        while len(idxs) < 4:
            val <<= 6
            idxs.append(0)
        b0, b1, b2 = (val >> 16) & 255, (val >> 8) & 255, val & 255
        raw = [b0, b1, b2][:3 - pad]
        hexs = " ".join("%02X" % b for b in raw)
        txt = ""
        try:
            txt = " →「%s」" % bytes(raw).decode("utf-8")
        except UnicodeDecodeError:
            txt = ""
        lines.append("第 %d 组 %s：索引 %s" % (i // 4 + 1, q, shown))
        lines.append("        24 位 %s" % bits24(b0, b1, b2))
        lines.append("        字节 %s%s" % (hexs, txt))
    return lines


# ---------------------------------------------------------------- 关卡
LEVELS = [
    {
        "title": "第一关：两个字节怎么变三个字符",
        "task": [
            "「May」是三个字节，「Ma」只有两个。",
            "请手算出「Ma」的 Base64（大写 M 的字节是 77，a 是 97）。",
            "可以先在纸上算，再用「编 Ma」核对，最后「答 <结果>」提交。",
        ],
        "answer": "TWE=",
        "hint": "两个字节只有 16 位，补两个零凑 24 位，第 3、4 个字符就没有数据了，只能写「=」。",
    },
    {
        "title": "第二关：一个汉字正好三个字节",
        "task": [
            "「你好」的 Base64 是「5L2g5aW9」，正好 8 个字符。",
            "请把它解出来 —— 这 8 个字符还原成几个字节？写的是哪两个字？",
            "「解 5L2g5aW9」可以直接看答案，但请先自己拆「拆 5L2g」。",
        ],
        "answer": "你好",
        "hint": "「你」在 UTF-8 里是 E4 BD A0 三个字节，正好占满一组 4 个字符。",
    },
    {
        "title": "第三关：padding 的两副面孔",
        "task": [
            "第一问：「TQ」能解出东西吗？能就答能，不能就答不能。",
            "（解码器要求长度是 4 的倍数，缺 padding 会被拒。）",
            "第二问：「TQ==」解出来是什么？答那个字符即可。",
            "顺序：先答第一问，再答第二问。",
        ],
        "answer": ["不能", "M"],
        "hint": "「TQ==」里两个「=」表示只有 1 个有效字节，也就是字符 M。",
    },
]


class Game:
    def __init__(self, level=0, score=0, answered=None, fail=0):
        self.level = level
        self.score = score
        self.answered = list(answered or [])
        self.fail = fail

    # -------------------------------------------------- 辅助
    def prompt(self):
        lv = LEVELS[self.level]
        print("\n" + "=" * 62)
        print(lv["title"] + "  （本关 %d 分，当前总分 %d）" % (LEVEL_POINTS, self.score))
        print("=" * 62)
        for line in lv["task"]:
            print("  " + line)

    def show_status(self):
        lv = LEVELS[self.level]
        print("\n关卡：第 %d / %d 关" % (self.level + 1, len(LEVELS)))
        print("得分：%d / %d" % (self.score, LEVEL_POINTS * len(LEVELS)))
        if self.answered:
            print("已答对：%s" % "、".join(self.answered))
        if isinstance(lv["answer"], list):
            print("题型：两问，已答 %d / %d 问" % (len(self.answered), len(lv["answer"])))
        else:
            print("题型：一问（%s）" % ("已答对" if self.answered else "未作答"))
        if self.fail:
            print("累计答错：%d 次" % self.fail)

    # -------------------------------------------------- 命令
    def cmd_bian(self, arg):
        if not arg:
            print("用法：编 <文本>")
            return
        code = encode_text(arg)
        print("原文「%s」共 %d 字节" % (arg, len(arg.encode("utf-8"))))
        print("Base64：%s" % code)
        print("长度：%d 字符（%d 字节 × 4/3 向上取整）" % (len(code), len(arg.encode("utf-8"))))

    def cmd_jie(self, arg):
        if not arg:
            print("用法：解 <base64>")
            return
        try:
            raw = decode_text(arg)
        except ValueError as e:
            print("解码失败：%s" % e)
            return
        print("还原 %d 字节：%s" % (len(raw), " ".join("%02X" % b for b in raw)))
        txt = decode_to_text(arg)
        if txt is None:
            print("这些字节不是合法的 UTF-8，只能当二进制数据。")
        else:
            print("按 UTF-8 读作：「%s」" % txt)

    def cmd_chai(self, arg):
        if not arg:
            print("用法：拆 <base64>")
            return
        for line in breakdown(arg):
            print(line)

    def cmd_biao(self, arg):
        if not arg:
            print("用法：表 <字符>")
            return
        c = arg[0]
        if c not in B64_IDX:
            print("「%s」不在字母表里。" % c)
            return
        print("「%s」在 Base64 字母表里的索引是 %d，二进制 %s"
              % (c, B64_IDX[c], format(B64_IDX[c], "06b")))

    def cmd_da(self, arg):
        lv = LEVELS[self.level]
        ans = lv["answer"]
        given = arg.strip()
        if not given:
            print("用法：答 <答案>")
            return
        norm = given.replace(" ", "")
        if isinstance(ans, list):
            idx = len(self.answered)
            if idx >= len(ans):
                print("本关两问都答完了。")
                return
            expect = ans[idx]
            if norm == expect:
                self.answered.append(expect)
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
        if norm == ans:
            self.answered.append(ans)
            self.score += LEVEL_POINTS
            print("答对！+%d 分，总分 %d。" % (LEVEL_POINTS, self.score))
        else:
            self.fail += 1
            print("不对。注意大小写和末尾的「=」。")

    def cmd_tishi(self):
        print("提示：" + LEVELS[self.level]["hint"])

    def cmd_bangzhu(self):
        print("""
命令表
  编 <文本>      编码一段文本（中文按 UTF-8）
  解 <base64>    解码，非法字符或 padding 不对会当场报错
  拆 <base64>    逐组拆开看：4 个字符 → 索引 → 24 位 → 原字节
  表 <字符>      查某个字符在 Base64 字母表里的索引
  答 <答案>      提交当前关卡答案
  状态           看关卡、得分、答对数
  下一关         本关答对后进入下一关
  提示 / 帮助 / 退出

字母表共 64 个字符：A-Z、a-z、0-9、+、/。
""")

    def cmd_next(self):
        lv = LEVELS[self.level]
        need = len(lv["answer"]) if isinstance(lv["answer"], list) else 1
        if len(self.answered) < need:
            print("本关还没答完，先「答」。")
            return
        if self.level + 1 >= len(LEVELS):
            print("已经是最后一关，全部答完，总分 %d。输入「退出」结束。"
                  % self.score)
            return
        self.level += 1
        self.answered = []
        self.prompt()

    def run(self):
        print("""
╔══════════════════════════════════════════════════════════════╗
║              Base64 作坊 —— 三字节换四字符                   ║
╚══════════════════════════════════════════════════════════════╝

Base64 的做法：
  1. 每 3 个字节并成 24 位；
  2. 24 位切成 4 段，每段 6 位（0~63）；
  3. 每段拿去查字母表，换成 1 个可见字符；
  4. 凑不满 3 字节时，末尾用「=」填位。

所以「Man」→ 4D 61 6E → 010011 010110 000101 101110
        → 索引 19 22 5 46 → T W F u。
中文更整齐：一个汉字在 UTF-8 里就是 3 字节，正好一组 4 字符。
""")
        self.prompt()
        while True:
            try:
                line = input("\n🧩 > ").strip()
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
            elif cmd in ("编", "编码", "encode"):
                self.cmd_bian(arg)
            elif cmd in ("解", "解码", "decode"):
                self.cmd_jie(arg)
            elif cmd in ("拆", "拆解", "break"):
                self.cmd_chai(arg)
            elif cmd in ("表", "查表", "table"):
                self.cmd_biao(arg)
            elif cmd in ("答", "提交", "answer"):
                self.cmd_da(arg)
            elif cmd == "提示":
                self.cmd_tishi()
            elif cmd in ("帮助", "help", "?"):
                self.cmd_bangzhu()
            elif cmd == "状态":
                self.show_status()
            elif cmd in ("下一关", "下关", "next"):
                self.cmd_next()
            else:
                print("不认识的命令「%s」，输入「帮助」看命令表。" % cmd)


# ---------------------------------------------------------------- 自检
def check():
    import base64 as std_b64
    import random
    results = []

    def ok(name, cond):
        results.append((name, bool(cond)))

    ok("Man 编码得到 TWFu", encode_text("Man") == "TWFu")
    ok("Ma 编码得到 TWE=", encode_text("Ma") == "TWE=")
    ok("M 编码得到 TQ==", encode_text("M") == "TQ==")
    ok("May 编码得到 TWF5", encode_text("May") == "TWF5")
    ok("空串编码为空", encode_text("") == "")
    ok("你 编码得到 5L2g", encode_text("你") == "5L2g")
    ok("你好 编码得到 5L2g5aW9", encode_text("你好") == "5L2g5aW9")
    ok("TWFu 解出 Man", decode_text("TWFu") == b"Man")
    ok("TWE= 解出 Ma", decode_text("TWE=") == b"Ma")
    ok("TQ== 解出 M", decode_text("TQ==") == b"M")
    ok("5L2g5aW9 解出 你好", decode_text("5L2g5aW9").decode("utf-8") == "你好")
    ok("TWF5 解出 May", decode_text("TWF5") == b"May")

    def raises(s):
        try:
            decode_text(s)
            return False
        except ValueError:
            return True

    ok("TQ 缺 padding 被拒", raises("TQ"))
    ok("TW!u 非法字符被拒", raises("TW!u"))
    ok("T=== padding 过多被拒", raises("T==="))
    ok("TQ==A 长度不是 4 倍数被拒", raises("TQ==A"))
    ok("=WFu padding 不在末尾被拒", raises("=WFu"))

    lv = LEVELS[0]
    ok("第一关答案为 TWE=", lv["answer"] == "TWE=")
    ok("第二关答案为 你好", LEVELS[1]["answer"] == "你好")
    ok("第三关两问答案", LEVELS[2]["answer"] == ["不能", "M"])

    same = True
    for s in ["a", "ab", "abc", "abcd", "", "hello world!!", "中文混排 test"]:
        if encode_text(s) != std_b64.b64encode(s.encode("utf-8")).decode():
            same = False
    ok("与标准库 encode 一致（7 个串）", same)

    rt = True
    for n in range(0, 31):
        data = bytes((i * 37 + n) & 255 for i in range(n))
        if decode_text(encode_bytes(data)) != data:
            rt = False
            break
    ok("0~30 字节随机数据往返一致", rt)

    srtt = True
    for s in ["你好，世界", "𐍈", "🌙 晚安", "a" * 40]:
        if decode_to_text(encode_text(s)) != s:
            srtt = False
    ok("中文与 emoji 往返一致", srtt)

    lines = breakdown("TWFu")
    ok("拆解 TWFu 输出 3 行", len(lines) == 3)
    ok("拆解 TWFu 字节为 4D 61 6E", "4D 61 6E" in lines[2])
    ok("拆解首组索引 19 22 5 46", "19(T)" in lines[0] and "46(u)" in lines[0])
    ok("表 M 索引 12", B64_IDX["M"] == 12)
    ok("表 u 索引 46", B64_IDX["u"] == 46)
    ok("字母表长度 64", len(B64) == 64)

    g = Game()
    g.cmd_da("TWE=")
    ok("答对第一关得 25 分", g.score == 25)
    g2 = Game(level=2)
    g2.cmd_da("不能")
    g2.cmd_da("M")
    ok("第三关两问共 25 分", g2.score == 25)
    g3 = Game()
    g3.cmd_da("twe=")
    ok("小写答案不算对（保持严格）", g3.score == 0)

    total = len(results)
    bad = [n for n, v in results if not v]
    for n, v in results:
        print(("  OK  " if v else "  FAIL") + "  " + n)
    print("\n自检完成：%d 项 OK，%d 项 FAIL" % (total - len(bad), len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    game = Game()
    game.run()
