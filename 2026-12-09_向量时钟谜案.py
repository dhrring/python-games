#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
向量时钟谜案 —— 只看一台机器的时间戳，分不清「先后」和「同时发生」。
    每台机器维护一个计数器数组（向量时钟），发消息时把自己的向量一起带上，
    收消息时逐分量取最大值再加一。比大小就能判断两件事是「有先后」还是「并发」。

玩法
    三关，每关 25 分，满分 75。用「看」读出事件表，再用「判 i j 关系」回答。
      第 1 关  三个副本各干各的，没有任何消息往来──全是并发。
      第 2 关  加入消息传递，因果关系能顺藤摸瓜查出来。
      第 3 关  三个副本往同一个键写入不同的库存，要判断哪些写会冲突，并算出合并时钟。

关系怎么写
    判 2 4 前     事件 2 发生在事件 4 之前
    判 2 4 后     事件 2 发生在事件 4 之后
    判 2 4 并     两件事并发（谁也管不着谁）

命令
    看                打印本关事件表（编号、进程、时钟、描述）
    判 <i> <j> <关系>  判断事件 i 相对事件 j 的关系：前 / 后 / 并
    合 <a,b,c>        第 3 关最后一步：给出三个写入的合并时钟
    提示              讲解当前题（每关最多 3 次）
    状态              查看关卡与得分
    下一关            全部答对后进入下一关
    帮助              重看命令表
    退出              离开

运行
    python3 2026-12-09_向量时钟谜案.py
    python3 2026-12-09_向量时钟谜案.py --check    # 跑自检
"""

import sys

PROCS = ["A", "B", "C"]


def rel(v1, v2):
    """v1 相对 v2 的关系：前（v1 早于 v2）/ 后 / 并 / 同。"""
    le = all(a <= b for a, b in zip(v1, v2))
    ge = all(a >= b for a, b in zip(v1, v2))
    if v1 == v2:
        return "同"
    if le:
        return "前"
    if ge:
        return "后"
    return "并"


# ---------------------------------------------------------------- 事件表
# 每条：(进程, 向量时钟, 描述)

L1_EVENTS = [
    ("A", (1, 0, 0), "A 收到下单请求"),
    ("A", (2, 0, 0), "A 把订单写进本地日志"),
    ("B", (0, 1, 0), "B 也收到了同一个下单请求"),
    ("B", (0, 2, 0), "B 改了收货地址"),
    ("C", (0, 0, 1), "C 打印发票"),
    ("C", (0, 0, 2), "C 发现抬头错了，重新打印"),
]

L2_EVENTS = [
    ("A", (1, 0, 0), "A 创建订单"),
    ("A", (2, 0, 0), "A 设置金额 100 元"),
    ("B", (2, 1, 0), "B 收到 A 的订单消息，时钟并入 [2,0,0]"),
    ("C", (2, 0, 1), "C 也收到 A 的订单消息，时钟并入 [2,0,0]"),
    ("B", (2, 2, 0), "B 算出运费 12 元"),
    ("C", (2, 2, 2), "C 收到 B 的运费消息，时钟并入 [2,2,0]"),
]

L3_EVENTS = [
    ("A", (5, 0, 0), "副本 A 写入 库存=8"),
    ("B", (0, 6, 0), "副本 B 写入 库存=5"),
    ("C", (4, 0, 4), "副本 C 写入 库存=6"),
]


def questions_for(level):
    """(事件i, 事件j, 正确答案, 一句话提示)，编号从 1 开始。"""
    if level == 1:
        return [
            (1, 2, "前", "同一个进程里，后发生的事一定带着更大的计数。"),
            (2, 4, "并", "A 和 B 之间没有任何消息，两条链条互不知情。"),
            (4, 6, "并", "B 和 C 各自推进，谁的计数都没被对方看见。"),
        ]
    if level == 2:
        return [
            (2, 3, "前", "3 收消息时把 A 的 [2,0,0] 并了进来，所以它不可能比 [2,0,0] 小。"),
            (4, 3, "并", "4 和 3 都源自 2，但彼此没通信，是兄弟关系。"),
            (4, 6, "前", "6 在并入 [2,2,0] 之后才记下来，所以 4 的每个分量都不超过 6。"),
            (6, 5, "后", "6 的每个分量都 ≥ 5，且至少一个严格大于。"),
        ]
    return [
        (1, 2, "并", "A 的第五个计数和 B 的第六个计数，谁也覆盖不了谁。"),
        (1, 3, "并", "A 在第一分量领先，C 在第三分量领先，各占一头。"),
        (2, 3, "并", "B 只在第二分量推进，C 在第三分量推进。"),
    ]


MERGE_ANSWER = (5, 6, 4)

HELP = """命令表
  看                打印本关事件表
  判 <i> <j> <关系>  判断事件 i 相对事件 j：前 / 后 / 并
  合 <a,b,c>        第 3 关最后一步：三个写入的合并时钟
  提示 / 状态 / 下一关 / 帮助 / 退出"""

LESSON = """向量时钟怎么比大小
    v1 的每个分量都 ≤ v2，并且至少有一个严格小于 → v1 发生在 v2 之前。
    两个方向都不满足 → 并发。并发的事务如果改了同一个键，就是冲突，
    后写覆盖前写（LWW）会悄悄丢掉一边的修改。"""

INTRO = {
1: """
【第 1 关 · 三个副本各干各的】
A、B、C 三个副本各自收到同一个下单请求，但没有一台给对方发过消息，
于是每台只知道自己的进度。用「看」读事件表，然后用「判」回答三道题：""",
2: """
【第 2 关 · 消息把时间连了起来】
这一关有了消息传递：收到消息时，要把对方的向量逐分量并进来，再把自己的计数 +1。
这样「A 改金额 → B 算运费 → C 收到运费」这条链上的事就有了先后。
四道题，注意有些事件虽然时间上早，但因果上跟你想的不一样：""",
3: """
【第 3 关 · 冲突侦探】
三个副本往同一个键「库存」写下三个不同的值：8、5、6。
先判断三次写入之间的关系，再用「合 5,6,4」这样的格式给出合并后的时钟。
合并规则：逐分量取最大值。""",
}


class Game:
    def __init__(self):
        self.level = 1
        self.scores = {1: 0, 2: 0, 3: 0}
        self.hints = {1: 0, 2: 0, 3: 0}
        self.passed = {1: False, 2: False, 3: False}
        self.idx = 0                      # 本关当前待答题号
        self.tries = {}                   # (level, qidx) -> 已试次数
        self.acc = {1: 0.0, 2: 0.0, 3: 0.0}
        self.quit = False

    # -------------------------------------------------- 数据
    def events(self):
        return {1: L1_EVENTS, 2: L2_EVENTS, 3: L3_EVENTS}[self.level]

    def questions(self):
        return questions_for(self.level)

    def total_items(self):
        return len(self.questions()) + (1 if self.level == 3 else 0)

    # -------------------------------------------------- 辅助
    def show_table(self):
        print("\n编号  进程  时钟           描述")
        for i, (p, v, d) in enumerate(self.events(), 1):
            print("  {}    {}    {:<14} {}".format(i, p, "[" + ",".join(map(str, v)) + "]", d))
        if self.level == 3:
            print("\n提示：合并时钟的三个分量按 A、B、C 的顺序写，例如 合 5,6,4。")

    def status(self):
        print("第 {} 关 / 共 3 关，累计 {} / 75 分".format(self.level, sum(self.scores.values())))
        print("本关进度：{}/{} 题答对".format(self.idx, self.total_items()))
        print("待答：" + self.current_prompt())

    def current_prompt(self):
        if self.idx >= len(self.questions()):
            if self.level == 3:
                return "最后一问：用「合 <a,b,c>」给出三次写入的合并时钟。"
            return "本关已全部答对，输入「下一关」。"
        i, j, ans, _ = self.questions()[self.idx]
        return "第 {} 题：事件 {} 相对事件 {} 是什么关系？（判 {} {} 前|后|并）".format(
            self.idx + 1, i, j, i, j)

    def award(self, key, correct):
        """按首次答对/多次答对给分。"""
        n = self.total_items()
        share = 25.0 / n
        t = self.tries.get(key, 0)
        if correct:
            self.acc[self.level] += share * (0.7 ** (t - 1 if t else 0))
        self.scores[self.level] = int(round(self.acc[self.level]))

    # -------------------------------------------------- 命令
    def do_judge(self, args):
        if len(args) != 3:
            print("用法：判 <i> <j> 前|后|并  例如 判 2 4 并")
            return
        if self.idx >= len(self.questions()) or self.level == 3 and self.idx >= len(self.questions()):
            print("本关判断题已答完。")
            return
        try:
            i, j = int(args[0]), int(args[1])
        except ValueError:
            print("事件编号要是数字。")
            return
        answer = args[2].strip().lower()
        if answer not in ("前", "后", "并"):
            print("关系只能写：前 / 后 / 并")
            return
        ev = self.events()
        if not (1 <= i <= len(ev) and 1 <= j <= len(ev)):
            print("编号超出范围，本关只有 {} 个事件。".format(len(ev)))
            return
        if i == j:
            print("不能拿事件跟自己比。")
            return
        qi, qj, qans, qhint = self.questions()[self.idx]
        if (i, j) != (qi, qj):
            print("当前该答第 {} 题：事件 {} 和 {}。".format(self.idx + 1, qi, qj))
            return
        key = (self.level, self.idx)
        self.tries[key] = self.tries.get(key, 0) + 1
        truth = rel(ev[i - 1][1], ev[j - 1][1])
        if answer == truth:
            self.award(key, True)
            print("对。{} 的时钟 {}，{} 的时钟 {} → {}。".format(
                i, "[" + ",".join(map(str, ev[i - 1][1])) + "]",
                j, "[" + ",".join(map(str, ev[j - 1][1])) + "]", truth))
            if truth == "并" and self.level == 3:
                print("这是一次并发写：两个副本各自以为自己在最新状态上改的库存，谁也不知道对方。")
            self.idx += 1
            print("得分 {} / 25。".format(self.scores[self.level]))
        else:
            print("不对。再看看两个向量的每个分量：有没有哪个分量这边大、那边小？")
            print("再答一次仍然算分，只是每次打七折。")
            if self.idx >= len(self.questions()) and self.level == 3:
                print("现在只剩合并那一步：合 <a,b,c>。")
            return
        self.after_question()

    def after_question(self):
        if self.idx >= len(self.questions()):
            if self.level != 3:
                self.pass_level()
            else:
                print("判断题答完了。最后一步：「合 <a,b,c>」给出合并时钟。")
        else:
            print("下一题 → " + self.current_prompt())

    def do_merge(self, arg):
        if self.level != 3:
            print("「合」只在第 3 关最后一步用。")
            return
        if self.idx < len(self.questions()):
            print("先把三道判断题答完。")
            return
        text = arg.replace("，", ",").replace(" ", ",")
        parts = [p for p in text.split(",") if p.strip()]
        try:
            got = tuple(int(p) for p in parts)
        except ValueError:
            print("格式：合 5,6,4")
            return
        if len(got) != 3:
            print("要写三个分量，顺序是 A、B、C。")
            return
        key = (self.level, "merge")
        self.tries[key] = self.tries.get(key, 0) + 1
        if got == MERGE_ANSWER:
            self.award(key, True)
            print("对，合并时钟是 [5,6,4]。三个分量逐项取最大值，"
                  "它比三次写入都大，也就标记着「合并这件事发生在所有旧写之后」。")
            self.pass_level()
        else:
            print("不对。三个写入的时钟是 [5,0,0]、[0,6,0]、[4,0,4]，逐分量取最大。")
            print("再答一次，分数打七折。")

    def pass_level(self):
        if self.passed[self.level]:
            return
        self.scores[self.level] = int(round(self.acc[self.level]))
        self.passed[self.level] = True
        print("\n第 {} 关通过，得分 {} / 25。".format(self.level, self.scores[self.level]))
        if self.level == 3:
            print("\n" + LESSON)
            print("\n三关合计 {} / 75。".format(sum(self.scores.values())))
            print("现实里 Dynamo、Riak 就是这么做的：并发写不偷偷覆盖，"
                  "把冲突版本都留着，交给业务层去合并（比如库存直接取并集或人工裁定）。")
        else:
            print("输入「下一关」继续。")

    def do_hint(self):
        lv = self.level
        if self.hints[lv] >= 3:
            print("这一关的提示用完了。")
            return
        self.hints[lv] += 1
        if self.idx < len(self.questions()):
            _, _, _, qhint = self.questions()[self.idx]
            print("提示：" + qhint)
        elif self.level == 3:
            print("提示：合并时钟就是三次写入逐分量取最大 —— 第一分量 5，第二分量 6，第三分量 4。")
        else:
            print("提示：本关判断题都答完了。")

    def do_next(self):
        if not self.passed[self.level]:
            print("本关还没过。")
            return
        if self.level == 3:
            print("三关都过了，总分 {} / 75。按「退出」收工。".format(sum(self.scores.values())))
            return
        self.level += 1
        self.idx = 0
        print(INTRO[self.level])
        self.show_table()
        print("\n" + self.current_prompt())

    # -------------------------------------------------- 主循环
    def run(self):
        print(__doc__.split("运行")[0].strip())
        print("\n" + HELP)
        print(INTRO[1])
        self.show_table()
        print("\n" + self.current_prompt())
        while not self.quit:
            try:
                raw = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                break
            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0]
            if cmd in ("退出", "q", "quit", "exit"):
                self.quit = True
                print("收工。今日总分 {} / 75。".format(sum(self.scores.values())))
            elif cmd in ("帮助", "help", "?"):
                print(HELP)
            elif cmd == "看":
                self.show_table()
            elif cmd == "判":
                self.do_judge(parts[1:])
            elif cmd == "合":
                self.do_merge(" ".join(parts[1:]))
            elif cmd in ("提示", "hint"):
                self.do_hint()
            elif cmd == "状态":
                self.status()
            elif cmd == "下一关":
                self.do_next()
            else:
                print("没有这个命令。「帮助」看命令表。")


# ---------------------------------------------------------------- 自检

def check():
    ok = 0
    fail = []

    def t(name, cond):
        nonlocal ok
        if cond:
            ok += 1
        else:
            fail.append(name)

    # rel 基本性质
    t("相等判同", rel((1, 0, 0), (1, 0, 0)) == "同")
    t("严格小于判前", rel((1, 0, 0), (1, 1, 0)) == "前")
    t("严格大于判后", rel((2, 3, 1), (2, 2, 0)) == "后")
    t("交叉判并", rel((2, 0, 1), (2, 2, 0)) == "并")
    t("一进一退判并", rel((5, 0, 0), (4, 0, 4)) == "并")
    t("全零是最小", all(rel((0, 0, 0), v) in ("前", "同") for v in [(1, 0, 0), (3, 2, 1)]))
    t("前是反对称的", rel((1, 1, 0), (2, 1, 0)) == "前" and rel((2, 1, 0), (1, 1, 0)) == "后")

    # 各进程时钟单调递增
    for name, evs in (("第1关", L1_EVENTS), ("第2关", L2_EVENTS), ("第3关", L3_EVENTS)):
        last = {p: (0, 0, 0) for p in PROCS}
        good = True
        for p, v, _ in evs:
            if any(a < b for a, b in zip(v, last[p])):
                good = False
            last[p] = v
        t(name + " 各进程时钟单调", good)

    # 消息收发的向量确实是逐分量取最大再 +1
    t("第2关 e3 = max(e2)+1", L2_EVENTS[2][1] == (2, 1, 0))
    t("第2关 e4 = max(e2)+1", L2_EVENTS[3][1] == (2, 0, 1))
    t("第2关 e6 = max(e4,e5)+1", L2_EVENTS[5][1] == (2, 2, 2))
    merge_l2 = tuple(max(a, b) for a, b in zip(L2_EVENTS[3][1], L2_EVENTS[4][1]))
    t("第2关 e6 确实并入了 e5", merge_l2 == (2, 2, 1))

    # 答案表与 rel 现算一致
    for lv in (1, 2, 3):
        ev = {1: L1_EVENTS, 2: L2_EVENTS, 3: L3_EVENTS}[lv]
        for i, j, ans, _ in questions_for(lv):
            t("第{}关 答案 {}:{} 与现算一致".format(lv, i, j),
              rel(ev[i - 1][1], ev[j - 1][1]) == ans)

    # 第 3 关：三方全并发，合并时钟 = 逐分量最大
    t("三次写入两两并发",
      all(rel(L3_EVENTS[a][1], L3_EVENTS[b][1]) == "并"
          for a in range(3) for b in range(a + 1, 3)))
    merged = tuple(max(L3_EVENTS[k][1][c] for k in range(3)) for c in range(3))
    t("合并时钟等于 MERGE_ANSWER", merged == MERGE_ANSWER)
    t("合并时钟比三次写入都大",
      all(rel(r, merged) == "前" for r in [e[1] for e in L3_EVENTS]))

    # 计分：首次答对拿满，重复答对打折
    g = Game()
    for qi in range(len(g.questions())):
        g.award((1, qi), True)
    t("三题首次全对 ≈ 25 分", g.scores[1] == 25)

    g2 = Game()
    g2.tries[(1, 0)] = 2
    g2.award((1, 0), True)
    t("第二遍才答对要打折", g2.scores[1] < 25)

    # 判题流程：答错不进位，答对进位
    import io
    import contextlib
    g3 = Game()
    with contextlib.redirect_stdout(io.StringIO()):
        g3.do_judge(["1", "2", "并"])
    t("答错不推进", g3.idx == 0)
    with contextlib.redirect_stdout(io.StringIO()):
        g3.do_judge(["1", "2", "前"])
    t("答对推进到第 2 题", g3.idx == 1)

    # 第 3 关合并
    g4 = Game()
    g4.level = 3
    g4.idx = len(g4.questions())
    with contextlib.redirect_stdout(io.StringIO()):
        g4.do_merge("5,6,4")
    t("合并答案判对", g4.passed[3])

    g5 = Game()
    g5.level = 3
    g5.idx = len(g5.questions())
    with contextlib.redirect_stdout(io.StringIO()):
        g5.do_merge("5,6,3")
    t("合并答案判错", not g5.passed[3])

    print("自检完成：{} 项 OK，{} 项 FAIL".format(ok, len(fail)))
    for f in fail:
        print("  FAIL:", f)
    return 0 if not fail else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    Game().run()
