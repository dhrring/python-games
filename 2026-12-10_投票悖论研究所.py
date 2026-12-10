#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
投票悖论研究所 —— 三层关卡的选举制度实验台

背景
    同一批选民的偏好，换个计票规则就可能换个赢家。这不是谁作弊，
    而是规则本身的性质：相对多数会分票，波达计分会奖励"人人都能接受"的人，
    两轮决选会把中间派提前淘汰，孔多塞比较则可能撞上"石头剪刀布"的循环。
    今天用 3 到 5 张选票的小样本，把这几件事一次看全。

玩法
    每位选民的票写成一条偏好链，比如「甲>乙>丙>丁」表示第一志愿甲、最后丁。
    用命令打出各种算法的结果，再按题序回答，答对得分。

关卡
    第 1 关 分票效应：相对多数 vs 波达计分，赢家不一样。
    第 2 关 决选陷阱：两轮决选把波达赢家提前淘汰了。
    第 3 关 孔多塞循环：甲胜乙、乙胜丙、丙胜甲，没人能全胜。

命令表
    看              打印选民偏好表
    相对            相对多数（只数第一志愿）
    波达            波达计分（3/2/1/0）
    决选            两轮决选
    对 甲 乙        两两比较（a 与 b 谁赢，票数多少）
    答 <答案>       按题序回答（候选名，或「是」「否」）
    提示 / 状态 / 下一关 / 帮助 / 退出

运行
    python3 2026-12-10_投票悖论研究所.py
    python3 2026-12-10_投票悖论研究所.py --check   # 自检，非交互
"""

import sys

HELP_TEXT = """命令表：
  看              打印偏好表
  相对            相对多数
  波达            波达计分
  决选            两轮决选
  对 甲 乙        两两比较
  答 <答案>       按题序作答
  提示 / 状态 / 下一关 / 帮助 / 退出"""

CANDS = ["甲", "乙", "丙", "丁"]

PROFILE1 = [
    ("甲", "乙", "丙", "丁"),
    ("甲", "乙", "丙", "丁"),
    ("甲", "乙", "丙", "丁"),
    ("乙", "丙", "丁", "甲"),
    ("丙", "乙", "丁", "甲"),
]

PROFILE3 = [
    ("甲", "乙", "丙"),
    ("乙", "丙", "甲"),
    ("丙", "甲", "乙"),
]


def plurality(profile):
    counts = {}
    for ballot in profile:
        counts[ballot[0]] = counts.get(ballot[0], 0) + 1
    return counts


def borda(profile):
    n = len(profile[0])
    pts = {}
    for ballot in profile:
        for i, c in enumerate(ballot):
            pts[c] = pts.get(c, 0) + (n - 1 - i)
    return pts


def pairwise(profile, a, b):
    wa = 0
    wb = 0
    for ballot in profile:
        if ballot.index(a) < ballot.index(b):
            wa += 1
        else:
            wb += 1
    return wa, wb


def copeland(profile, cands):
    score = {c: 0 for c in cands}
    for i, a in enumerate(cands):
        for b in cands[i + 1:]:
            wa, wb = pairwise(profile, a, b)
            if wa > wb:
                score[a] += 1
            elif wb > wa:
                score[b] += 1
    return score


def condorcet_winner(profile, cands):
    for c in cands:
        if all(pairwise(profile, c, d)[0] > pairwise(profile, c, d)[1]
               for d in cands if d != c):
            return c
    return None


def runoff(profile):
    first = plurality(profile)
    ordered = sorted(first.items(), key=lambda kv: (-kv[1], kv[0]))
    if len(ordered) < 2:
        return ordered[0][0], ordered[:2], None
    top2 = [ordered[0][0], ordered[1][0]]
    wa, wb = pairwise(profile, top2[0], top2[1])
    winner = top2[0] if wa >= wb else top2[1]
    return winner, ordered, (wa, wb)


def rank_list(scores, reverse=True):
    return sorted(scores.items(), key=lambda kv: (kv[1] if reverse else -kv[1]), reverse=reverse)


class Game(object):
    def __init__(self):
        self.level = 1
        self.score = 0.0
        self.passed = {1: False, 2: False, 3: False}
        self.hints = {1: 3, 2: 3, 3: 3}
        self.profile = list(PROFILE1)
        self.cands = CANDS
        self.idx = 0
        self.items = []
        self.setup_level()

    def l1_items(self):
        return [
            ("相对多数只看第一志愿，谁排第一？", {"甲"}),
            ("波达计分（4 人 3/2/1/0）谁排第一？", {"乙"}),
            ("两种方法给出同一个赢家吗？（是/否）", {"否"}),
        ]

    def l2_items(self):
        return [
            ("两轮决选的第一轮，得票最高的是谁？", {"甲"}),
            ("淘汰到只剩前两名后，谁最终胜出？", {"甲"}),
            ("波达赢家最终赢下决选了吗？（是/否）", {"否"}),
        ]

    def l3_items(self):
        return [
            ("甲 与 乙 单挑，谁赢？", {"甲"}),
            ("乙 与 丙 单挑，谁赢？", {"乙"}),
            ("丙 与 甲 单挑，谁赢？", {"丙"}),
            ("存在能单挑赢下所有人的孔多塞赢家吗？（是/否）", {"否"}),
        ]

    def setup_level(self):
        self.idx = 0
        if self.level == 1:
            self.profile = list(PROFILE1)
            self.cands = CANDS
            self.items = self.l1_items()
        elif self.level == 2:
            self.profile = list(PROFILE1)
            self.cands = CANDS
            self.items = self.l2_items()
        else:
            self.profile = list(PROFILE3)
            self.cands = ["甲", "乙", "丙"]
            self.items = self.l3_items()

    def award(self):
        self.score = min(75.0, self.score + 25.0 / len(self.items))

    def cmd_look(self):
        print("共 {} 位选民（每行一张票，左为第一志愿）：".format(len(self.profile)))
        for i, ballot in enumerate(self.profile):
            print("  v{} {}".format(i + 1, " > ".join(ballot)))

    def cmd_plurality(self):
        counts = plurality(self.profile)
        print("相对多数：")
        for c in self.cands:
            print("  {} {:>2} 票 {}".format(c, counts.get(c, 0), "★" * counts.get(c, 0)))
        best = max(counts.values())
        winners = [c for c in self.cands if counts.get(c, 0) == best]
        print("  第一：{}（{} 票）；只数第一志愿，第二志愿全浪费了。".format("、".join(winners), best))

    def cmd_borda(self):
        pts = borda(self.profile)
        n = len(self.cands)
        print("波达计分（第 1 名 {} 分…第 {} 名 0 分）：".format(n - 1, n))
        for c in self.cands:
            print("  {} {:>2} 分".format(c, pts.get(c, 0)))
        best = max(pts.values())
        winners = [c for c in self.cands if pts.get(c, 0) == best]
        print("  第一：{}（{} 分）；奖励的是「大多数人都能接受」，不一定是「最多人最爱」。".format("、".join(winners), best))

    def cmd_runoff(self):
        winner, ordered, duel = runoff(self.profile)
        print("两轮决选第一轮：")
        for c, v in ordered:
            print("  {} {:>2} 票".format(c, v))
        if duel:
            print("  前两名 {} vs {}：{} : {}".format(ordered[0][0], ordered[1][0], duel[0], duel[1]))
        print("  最终赢家：{}；注意被淘汰的人里可能有波达第一。".format(winner))

    def cmd_pair(self, arg):
        parts = arg.split()
        if len(parts) != 2:
            print("格式：对 甲 乙")
            return
        a, b = parts[0], parts[1]
        if a not in self.cands or b not in self.cands:
            print("候选人只有：{}".format("、".join(self.cands)))
            return
        wa, wb = pairwise(self.profile, a, b)
        win = a if wa > wb else (b if wb > wa else "平局")
        print("{} vs {}：{} : {}，{}".format(a, b, wa, wb, win if win == "平局" else win + " 赢"))

    def cmd_answer(self, arg):
        if self.idx >= len(self.items):
            print("这一关的题都答完了。")
            return
        q, accept = self.items[self.idx]
        val = arg.strip().strip("。.")
        print("第 {} 题：{}".format(self.idx + 1, q))
        if val in accept:
            self.award()
            print("正确。得分 {:.1f} / 75。".format(self.score))
            self.idx += 1
        else:
            print("不对。可以先「相对」「波达」「决选」「对 甲 乙」把数算出来。")
        self.check_pass()

    def check_pass(self):
        if self.passed[self.level]:
            return
        if self.idx >= len(self.items):
            self.passed[self.level] = True
            print("\n第 {} 关完成！总得分 {:.1f} / 75。".format(self.level, self.score))

    def hint(self):
        if self.hints[self.level] <= 0:
            print("这一关的提示用完了。")
            return
        self.hints[self.level] -= 1
        tips = {
            1: "「相对」只会数第一列；「波达」把第 2、3、4 志愿也折算成分。两边第一往往不是同一个人。",
            2: "「决选」第一轮只留票数前两名。想想那个「人人都排第二」的人，他哪一步出局的。",
            3: "三张票互相克制：用「对 甲 乙」一条一条比，比完会发现三条边首尾相接成环。",
        }
        print("提示（还剩 {} 次）：{}".format(self.hints[self.level], tips[self.level]))

    def status(self):
        print("第 {} 关 | 得分 {:.1f} / 75 | 已答 {}/{} 题".format(
            self.level, self.score, min(self.idx, len(self.items)), len(self.items)))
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
            print("第 1 关 分票效应：5 位选民，4 个候选人。")
            print("甲乙丙丁各拿多少第一志愿？波达又是谁高？先「看」再算。")
        elif self.level == 2:
            print("第 2 关 决选陷阱：还是同一批票，换成两轮决选。")
            print("第一轮谁最多？淘汰之后谁赢？和波达的答案对比。")
        elif self.level == 3:
            print("第 3 关 孔多塞循环：3 位选民，3 个候选人，偏好正好转着圈。")
            print("把三组两两比较都做一遍，看有没有人能全胜。")

    def run(self):
        print("投票悖论研究所 —— 同一批票，不同的赢家\n")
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
            elif cmd == "看":
                self.cmd_look()
            elif cmd == "相对":
                self.cmd_plurality()
            elif cmd == "波达":
                self.cmd_borda()
            elif cmd == "决选":
                self.cmd_runoff()
            elif cmd == "对":
                self.cmd_pair(arg)
            elif cmd == "答":
                self.cmd_answer(arg)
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

    p1 = PROFILE1
    pl = plurality(p1)
    chk(pl == {"甲": 3, "乙": 1, "丙": 1}, "相对多数票数 甲3 乙1 丙1")
    bo = borda(p1)
    chk(bo == {"甲": 9, "乙": 11, "丙": 8, "丁": 2}, "波达分 甲9 乙11 丙8 丁2")
    chk(max(bo, key=bo.get) == "乙", "波达第一是乙")
    chk(max(pl, key=pl.get) == "甲", "相对多数第一是甲")

    w, ordered, duel = runoff(p1)
    chk(w == "甲", "两轮决选赢家是甲")
    chk(ordered[:2][0][0] == "甲" and ordered[1][0] in ("乙", "丙"), "决选前两名含甲")
    chk(pairwise(p1, "甲", "乙") == (3, 2), "甲 vs 乙 3:2")

    p3 = PROFILE3
    chk(pairwise(p3, "甲", "乙") == (2, 1), "循环 甲>乙")
    chk(pairwise(p3, "乙", "丙") == (2, 1), "循环 乙>丙")
    chk(pairwise(p3, "丙", "甲") == (2, 1), "循环 丙>甲")
    chk(condorcet_winner(p3, ["甲", "乙", "丙"]) is None, "循环剖面没有孔多塞赢家")
    cp = copeland(p3, ["甲", "乙", "丙"])
    chk(all(v == 1 for v in cp.values()), "科佩兰得分人人 1 胜 1 负")
    chk(condorcet_winner(p1, CANDS) == "甲", "L1 剖面孔多塞赢家是甲")

    g = Game()
    chk(g.level == 1 and g.score == 0, "初始状态")
    for q, acc in g.l1_items():
        g.cmd_answer(sorted(acc)[0])
    chk(g.passed[1], "第 1 关过关")
    chk(abs(g.score - 25) < 1e-9, "第 1 关 25 分")
    g.level = 2
    g.setup_level()
    for q, acc in g.l2_items():
        g.cmd_answer(sorted(acc)[0])
    chk(g.passed[2], "第 2 关过关")
    g.level = 3
    g.setup_level()
    for q, acc in g.l3_items():
        g.cmd_answer(sorted(acc)[0])
    chk(g.passed[3], "第 3 关过关")
    chk(abs(g.score - 75) < 1e-9, "三关满分 75")
    print("\n自检完成：{} 项 OK，{} 项 FAIL".format(ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        sys.exit(run_checks())
    try:
        Game().run()
    except KeyboardInterrupt:
        print("\n再见。")
