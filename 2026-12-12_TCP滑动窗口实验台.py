#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TCP 滑动窗口实验台
===================

当你在终端敲下一条命令、浏览器加载一个网页，数据并不是发一份等一份：
发送方手里握着一个「窗口」，窗口里能装若干个还没被确认的序号，一口气
把它们推出去，然后用累积确认把窗口往前挪。窗口放不下的时候，只能等；
ACK 迟迟不来的时候，就得重传最早那个还没被认领的字节。

这个实验台给你一台只有「已发序号」和「累积确认」两种概念的发送方，
没有拥塞控制、没有选项字段、没有延迟 ACK —— 只留最核心的那一点机制，
让你亲手把窗口推一推，看看它为什么必须卡在某个位置。

运行：python3 2026-12-12_TCP滑动窗口实验台.py
自检：python3 2026-12-12_TCP滑动窗口实验台.py --check

命令表
  窗 <n>        把窗口大小设成 n（0 表示接收方通告零窗口）
  发 <n>        发送序号 n（必须落在窗口内、且不小于下一个待发序号）
  收 <n>        收到累积确认 ACK n（表示 n 之前的字节全部到达）
  等            模拟超时，重传最早那个未被确认的序号
  看            打印发送方当前状态
  答 <答案>     提交当前关卡答案
  状态 / 下一关 / 提示 / 帮助 / 退出

三关各 25 分，满分 75。
"""

import sys

LEVEL_POINTS = 25


class Sender:
    """最简发送方：窗口 [una, una + w - 1]，序号从 start 开始。"""

    def __init__(self, w=4, start=1):
        self.w = w
        self.start = start
        self.una = start      # 最早未被确认的序号
        self.nxt = start      # 下一个可以发的序号
        self.retx = 0
        self.sent = []        # 发过的序号（按发送顺序，可能有洞）
        self.sent_set = set() # 同上，用于判断某个序号到底发没发

    # ------------------------------------------------ 基本量
    def win_left(self):
        return self.una

    def win_right(self):
        return self.una + self.w - 1 if self.w > 0 else None

    def in_window(self, seq):
        if self.w <= 0:
            return False
        return self.una <= seq <= self.una + self.w - 1

    def outstanding(self):
        """已发出去、还没被确认的序号（跳号留下的洞不在此列）。"""
        return [s for s in range(self.una, self.nxt) if s in self.sent_set]

    def free_slots(self):
        if self.w <= 0:
            return 0
        return max(0, self.una + self.w - self.nxt)

    # ------------------------------------------------ 命令
    def set_window(self, n):
        if n < 0:
            return "窗口大小不能为负。"
        self.w = n
        if n == 0:
            return "窗口收成 0：接收方缓冲区满了，发送方必须停下。"
        return "窗口设为 %d，覆盖序号 %d ~ %d。" % (n, self.win_left(), self.win_right())

    def send(self, seq):
        if self.w <= 0:
            return "零窗口，一个字节也发不出去。"
        if seq < self.una:
            return "序号 %d 已经被确认过了，重发没有意义。" % seq
        if seq > self.una + self.w - 1:
            return ("序号 %d 落在窗口右边界 %d 之外，发不了。"
                    % (seq, self.una + self.w - 1))
        if seq < self.nxt:
            return "序号 %d 已经发过了，正在等它的 ACK。" % seq
        if seq > self.nxt:
            gap_from, gap_to = self.nxt, seq - 1
            self.nxt = seq + 1
            self.sent.append(seq)
            self.sent_set.add(seq)
            gap_txt = ("%d" % gap_from) if gap_from == gap_to else ("%d~%d" % (gap_from, gap_to))
            return ("跳过 %s 直接发 %d —— 中间留了洞，接收方会一直等 %d。"
                    % (gap_txt, seq, gap_from))
        self.nxt = seq + 1
        self.sent.append(seq)
        self.sent_set.add(seq)
        left = self.free_slots()
        tail = "，窗口还能再塞 %d 个" % left if left else "，窗口已满"
        return "发出 %d%s。" % (seq, tail)

    def ack(self, n):
        if n <= self.una:
            return "ACK %d 是重复确认（%d 及以前早就确认过了）。" % (n, n - 1)
        if n > self.nxt:
            return "ACK %d 超前：发送方根本没发到 %d，不认这种确认。" % (n, n)
        moved = n - self.una
        self.una = n
        if self.nxt < self.una:
            self.nxt = self.una
        return ("累积确认到 %d：%d 个序号被一起认领，窗口前移到 %d ~ %s。"
                % (n, moved, self.una, self.win_right() if self.w else "（零窗口）"))

    def timeout(self):
        if not self.outstanding():
            return "没有未确认的数据，超时无事可做。"
        self.retx += 1
        return ("超时！从 %d 起重传（第 %d 次重传）。"
                % (self.una, self.retx))

    def report(self):
        lines = []
        right = self.win_right()
        if self.w <= 0:
            lines.append("窗口：0（零窗口，发送方停等）")
        else:
            lines.append("窗口：[%d, %d]，大小 %d" % (self.una, right, self.w))
        lines.append("最早未确认 una = %d，下一个待发 nxt = %d" % (self.una, self.nxt))
        out = self.outstanding()
        lines.append("已发未确认：%s" % (out if out else "无"))
        lines.append("窗口剩余空位：%d" % self.free_slots())
        lines.append("累计重传次数：%d" % self.retx)
        if right is not None:
            cells = []
            for seq in range(self.una, right + 1):
                if seq in self.sent_set:
                    cells.append("[%d✓待认] " % seq)
                else:
                    cells.append("[%d 空] " % seq)
            lines.append("窗口内容：" + "".join(cells))
            lines.append("             ↑una=%d          ↑右边界=%d" % (self.una, right))
        return "\n".join(lines)


LEVELS = [
    {
        "title": "第一关：窗口往前挪一格，能腾出几个位置",
        "task": [
            "窗口设成 4，序号从 1 开始。",
            "依次「发 1」「发 2」「发 3」「发 4」，把窗口塞满。",
            "然后「收 2」—— 累积确认 2 表示 1 已经到了。",
            "现在窗口覆盖哪几个序号？答成「2-5」这种形式（用半角减号）。",
        ],
        "setup": {"w": 4, "start": 1},
        "answer": "2-5",
        "hint": "ACK 2 把左边界推到 2，窗口长 4，右边界就是 2 + 4 - 1 = 5。",
    },
    {
        "title": "第二关：窗口满了，6 号进不来",
        "task": [
            "接着上一关的状态（窗口 2~5，2 到 5 都已发出、都还没被确认）。",
            "此时想「发 6」，会发生什么？能发就答能，不能就答不能。",
            "「收 4」之后再看一眼「看」，观察右边界怎么跟着走。",
        ],
        "setup": {"w": 4, "start": 1, "sent": [1, 2, 3, 4], "ack": 2, "sent_after": [5]},
        "answer": "不能",
        "hint": "右边界是 5，6 在窗口外一格。ACK 4 之后右边界才变成 4+4-1=7。",
    },
    {
        "title": "第三关：零窗口与窗口探测",
        "task": [
            "接收方缓冲区满了，通告窗口 0（「窗 0」），此时「发 1」会失败。",
            "零窗口期间，发送方靠什么发现接收方又腾出空间了？",
            "第一问：「发 1」能成功吗？答能或不能。",
            "第二问：这种定时发出的小包叫什么？答「窗口探测」。",
            "顺序：先答第一问，再答第二问。",
        ],
        "setup": {"w": 0, "start": 1},
        "answer": ["不能", "窗口探测"],
        "hint": "窗口为 0 时只能等；发送方会定时发一个 1 字节的窗口探测包，逼接收方回一个带新窗口值的 ACK。",
    },
]


class Game:
    def __init__(self, level=0, score=0, answered=None, fail=0):
        self.level = level
        self.score = score
        self.answered = list(answered or [])
        self.fail = fail
        self.sender = Sender()
        self.apply_setup(LEVELS[0]["setup"])

    def apply_setup(self, setup):
        s = Sender(w=setup.get("w", 4), start=setup.get("start", 1))
        for seq in setup.get("sent", []):
            s.send(seq)
        if "ack" in setup:
            s.ack(setup["ack"])
        for seq in setup.get("sent_after", []):
            s.send(seq)
        self.sender = s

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
        if isinstance(lv["answer"], list):
            print("题型：两问，已答 %d / %d 问" % (len(self.answered), len(lv["answer"])))
        else:
            print("题型：一问（%s）" % ("已答对" if self.answered else "未作答"))
        if self.fail:
            print("累计答错：%d 次" % self.fail)

    def cmd_da(self, arg):
        lv = LEVELS[self.level]
        given = arg.strip()
        if not given:
            print("用法：答 <答案>")
            return
        norm = given.replace(" ", "")
        if isinstance(lv["answer"], list):
            idx = len(self.answered)
            if idx >= len(lv["answer"]):
                print("本关两问都答完了。")
                return
            if norm == lv["answer"][idx]:
                self.answered.append(lv["answer"][idx])
                got = LEVEL_POINTS / len(lv["answer"])
                self.score += got
                print("第 %d 问答对，+%.1f 分。" % (idx + 1, got))
                if len(self.answered) == len(lv["answer"]):
                    print("本关完成！总分 %d。" % self.score)
                return
            self.fail += 1
            print("不对。第 %d 问再想想，可「提示」。" % (idx + 1))
            return
        if self.answered:
            print("本关已经答对了。")
            return
        if norm == lv["answer"]:
            self.answered.append(lv["answer"])
            self.score += LEVEL_POINTS
            print("答对！+%d 分，总分 %d。" % (LEVEL_POINTS, self.score))
        else:
            self.fail += 1
            print("不对。先「看」一眼窗口边界再答。")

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
        self.apply_setup(LEVELS[self.level]["setup"])
        self.prompt()

    def cmd_bangzhu(self):
        print("""
命令表
  窗 <n>        把窗口大小设成 n（0 = 零窗口）
  发 <n>        发送序号 n
  收 <n>        收到累积确认 ACK n
  等            模拟超时，重传 una
  看            打印发送方当前状态
  答 <答案>     提交当前关卡答案
  状态 / 下一关 / 提示 / 帮助 / 退出

两个概念别混：
  · 窗口 = 允许多少个「已发但未确认」的序号同时存在；
  · 累积确认 ACK n = n 及其之前的字节全部安全到达，不是「只收到 n」。
""")

    def run(self):
        print("""
╔══════════════════════════════════════════════════════════════╗
║           TCP 滑动窗口实验台 —— 窗口是怎么被推着走的         ║
╚══════════════════════════════════════════════════════════════╝

发送方手里有两个指针：
  una —— 最早一个还没被确认的序号；
  nxt —— 下一个准备发出去的序号。
窗口长 w，能覆盖的序号就是 [una, una + w - 1]。
nxt 碰到右边界就发不动了，只能等 ACK 把 una 往前推。

「1 2 3 4」四个字节发出，收到 ACK 2，等于认领了 1，
窗口整体右移一格：变成 2 3 4 5，多出一个位置给 5。
""")
        self.prompt()
        while True:
            try:
                line = input("\n📡 > ").strip()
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
            elif cmd in ("窗", "窗口", "win"):
                try:
                    n = int(arg)
                except ValueError:
                    print("用法：窗 <整数>")
                    continue
                print(self.sender.set_window(n))
            elif cmd in ("发", "发送", "send"):
                try:
                    n = int(arg)
                except ValueError:
                    print("用法：发 <序号>")
                    continue
                print(self.sender.send(n))
            elif cmd in ("收", "ack", "确认"):
                try:
                    n = int(arg)
                except ValueError:
                    print("用法：收 <ACK 序号>")
                    continue
                print(self.sender.ack(n))
            elif cmd in ("等", "超时", "timeout"):
                print(self.sender.timeout())
            elif cmd in ("看", "show"):
                print(self.sender.report())
            elif cmd in ("状态", "status"):
                self.show_status()
            elif cmd in ("答", "提交", "answer"):
                self.cmd_da(arg)
            elif cmd == "提示":
                print("提示：" + LEVELS[self.level]["hint"])
            elif cmd in ("帮助", "help", "?"):
                self.cmd_bangzhu()
            elif cmd in ("下一关", "下关", "next"):
                self.cmd_next()
            else:
                print("不认识的命令「%s」，输入「帮助」看命令表。" % cmd)


def check():
    results = []

    def ok(name, cond):
        results.append((name, bool(cond)))

    s = Sender(w=4, start=1)
    ok("初始窗口 1~4", (s.win_left(), s.win_right()) == (1, 4))
    for seq in (1, 2, 3, 4):
        s.send(seq)
    ok("发满 4 个后 nxt=5", s.nxt == 5)
    ok("窗口无空位", s.free_slots() == 0)
    ok("未确认列表 1..4", s.outstanding() == [1, 2, 3, 4])
    r = s.ack(2)
    ok("ACK 2 后 una=2", s.una == 2)
    ok("ACK 2 后窗口 2~5", (s.win_left(), s.win_right()) == (2, 5))
    ok("ACK 2 后空位 1", s.free_slots() == 1)
    ok("ACK 2 提到累计确认", "累积" in r)
    r = s.ack(1)
    ok("重复 ACK 1 被识别", "重复" in r and s.una == 2)
    r = s.ack(9)
    ok("超前 ACK 被拒", "超前" in r and s.una == 2)
    r = s.send(6)
    ok("窗口右边界外发不出", "之外" in r and s.nxt == 5)
    r = s.send(5)
    ok("5 号能发", s.nxt == 6)
    ok("发 5 后窗口满", s.free_slots() == 0)
    r = s.timeout()
    ok("超时重传 una", "从 2 起" in r and s.retx == 1)
    s.ack(4)
    ok("ACK 4 后窗口 4~7", (s.win_left(), s.win_right()) == (4, 7))
    ok("ACK 4 后空位 2", s.free_slots() == 2)
    s.ack(6)
    ok("ACK 6 后窗口 6~9", (s.win_left(), s.win_right()) == (6, 9))
    ok("全部确认后无未确认", s.outstanding() == [])

    z = Sender(w=0, start=1)
    r = z.send(1)
    ok("零窗口发不出", "零窗口" in r and z.nxt == 1)
    ok("零窗口右边界为 None", z.win_right() is None)
    r = z.set_window(3)
    ok("重开窗后能发", z.send(1).startswith("发出 1"))

    g = Sender(w=4, start=1)
    g.send(1)
    g.send(2)
    g.send(4)
    ok("跳号留洞提示", g.nxt == 5)
    ok("跳号后未确认只有真发出的 1、2、4", g.outstanding() == [1, 2, 4])
    ok("发送记录为 1、2、4（3 是洞）", g.sent == [1, 2, 4])

    game = Game()
    ok("第一关初始窗口 1~4", game.sender.win_left() == 1)
    game.apply_setup(LEVELS[1]["setup"])
    ok("第二关初始 una=2", game.sender.una == 2)
    ok("第二关 5 已发", game.sender.nxt == 6)
    game.apply_setup(LEVELS[2]["setup"])
    ok("第三关零窗口", game.sender.w == 0)
    ok("第一关答案 2-5", LEVELS[0]["answer"] == "2-5")
    ok("第二关答案 不能", LEVELS[1]["answer"] == "不能")
    ok("第三关两问", LEVELS[2]["answer"] == ["不能", "窗口探测"])

    g1 = Game()
    g1.cmd_da("2-5")
    ok("第一关答对得 25", g1.score == 25)
    g3 = Game(level=2)
    g3.cmd_da("不能")
    g3.cmd_da("窗口探测")
    ok("第三关两问共 25", g3.score == 25)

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
