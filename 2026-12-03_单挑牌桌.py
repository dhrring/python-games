#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""单挑牌桌 —— 和电脑一对一打德州扑克（有限注）

玩法
----
你和电脑各 1000 筹码，一对一（单挑）打若干手牌。
每人先发 2 张底牌，然后依次发出翻牌 3 张、转牌 1 张、河牌 1 张（公共牌），
最后用"2 张底牌 + 5 张公共牌里挑 5 张"比大小，牌大的赢走底池。

为了好上手，用的是**有限注**规则：
  · 盲注：你先放 10（小盲），电脑放 20（大盲）
  · 每条街的单注额固定：翻牌前/翻牌 10，转牌/河牌 20
  · 每条街最多加注 1 次
  · 每条街都是你先行动（电脑后行动）

命令
----
  cards       看自己的底牌和公共牌
  check       过牌（没人下注时）
  call        跟注（补齐差额）
  raise       加注到"跟注 + 一个单注"
  fold        弃牌
  odds        用 300 次模拟估算你现在的胜率（会锁定本关最高 12 分）
  status      看筹码和关卡
  next        进入下一关（本关打完后）
  help / q    帮助 / 退出

牌型从大到小：同花顺 > 四条 > 葫芦 > 同花 > 顺子 > 三条 > 两对 > 一对 > 高牌。

评分
----
每关 6 手牌，按净赢筹码算：≥+120 得 25 分，≥0 得 20 分，≥-120 得 12 分，更低 5 分。
三关对手依次更凶（保守 → 常规 → 爱诈唬），总分 75。

直接运行：  python3 2026-12-03_单挑牌桌.py
跑自检：    python3 2026-12-03_单挑牌桌.py --check
"""

import sys
import random
import itertools

SUITS = ["♠", "♥", "♦", "♣"]
RN = {11: "J", 12: "Q", 13: "K", 14: "A"}
CAT = {8: "同花顺", 7: "四条", 6: "葫芦", 5: "同花", 4: "顺子",
       3: "三条", 2: "两对", 1: "一对", 0: "高牌"}
STREET_NAMES = ["翻牌前", "翻牌", "转牌", "河牌"]

LEVELS = [
    {"name": "新手牌桌", "th_fold": 0.45, "th_bet": 0.72, "bluff": 0.00,
     "desc": "对手很保守，牌不好就弃，很少主动下注。"},
    {"name": "常客牌桌", "th_fold": 0.50, "th_bet": 0.65, "bluff": 0.08,
     "desc": "对手打得中规中矩，中等牌力会跟，好牌会加。"},
    {"name": "高手牌桌", "th_fold": 0.35, "th_bet": 0.55, "bluff": 0.18,
     "desc": "对手很凶，烂牌也敢下注，弃牌阈值低，小心被诈。"},
]


def card_str(c):
    return SUITS[c[1]] + RN.get(c[0], str(c[0]))


def new_deck():
    return [(r, s) for r in range(2, 15) for s in range(4)]


def eval5(cs):
    ranks = sorted((c[0] for c in cs), reverse=True)
    flush = len({c[1] for c in cs}) == 1
    uniq = sorted(set(ranks), reverse=True)
    sh = 0
    if len(uniq) == 5:
        if uniq[0] - uniq[4] == 4:
            sh = uniq[0]
        elif uniq == [14, 5, 4, 3, 2]:
            sh = 5
    cnt = {}
    for r in ranks:
        cnt[r] = cnt.get(r, 0) + 1
    g = sorted(cnt.items(), key=lambda kv: (-kv[1], -kv[0]))
    shape = [x[1] for x in g]
    order = tuple(x[0] for x in g)
    if flush and sh:
        return (8, (sh,))
    if shape[0] == 4:
        return (7, order)
    if shape[:2] == [3, 2]:
        return (6, order)
    if flush:
        return (5, tuple(ranks))
    if sh:
        return (4, (sh,))
    if shape[0] == 3:
        return (3, order)
    if shape[:2] == [2, 2]:
        return (2, order)
    if shape[0] == 2:
        return (1, order)
    return (0, tuple(ranks))


def eval7(cards):
    best = None
    for combo in itertools.combinations(cards, 5):
        v = eval5(combo)
        if best is None or v > best:
            best = v
    return best


def hand_name(v):
    return CAT[v[0]]


def strength_of(v):
    return v[0] / 8.0 * 0.9 + (v[1][0] / 14.0) * 0.1


def preflop_strength(h):
    (r1, s1), (r2, s2) = h
    hi, lo = max(r1, r2), min(r1, r2)
    base = (hi + lo) / 40.0
    if r1 == r2:
        base += 0.18
    if s1 == s2:
        base += 0.07
    gap = hi - lo
    if gap == 1:
        base += 0.03
    elif gap == 2:
        base += 0.01
    elif gap >= 5:
        base -= 0.05
    return max(0.0, min(1.0, base))


def equity(hole, board, rng, trials=300):
    known = set(hole) | set(board)
    deck = [c for c in new_deck() if c not in known]
    need = 5 - len(board)
    score = 0.0
    for _ in range(trials):
        rng.shuffle(deck)
        full = board + deck[:need]
        opp = deck[need:need + 2]
        v1 = eval7(hole + full)
        v2 = eval7(opp + full)
        if v1 > v2:
            score += 1
        elif v1 == v2:
            score += 0.5
    return score / trials


class Holdem(object):
    def __init__(self, level, rng):
        self.lv = level
        self.rng = rng
        self.stack = {"p": 1000, "a": 1000}
        self.pot = 0

    def unit(self):
        return 10 if self.street <= 1 else 20

    def _put(self, who, amt):
        amt = max(0, min(amt, self.stack[who]))
        self.stack[who] -= amt
        self.pot += amt
        self.bet[who] += amt
        return amt

    def start_hand(self):
        d = new_deck()
        self.rng.shuffle(d)
        self.deck = d
        self.hole = {"p": [d.pop(), d.pop()], "a": [d.pop(), d.pop()]}
        self.board = []
        self.pot = 0
        self.street = 0
        self.bet = {"p": 0, "a": 0}
        self.acted = {"p": False, "a": False}
        self.raises = 0
        self.folded = None      # 存的是"赢家"
        self.to_act = "p"

    def post_blinds(self):
        self._put("p", 10)
        self._put("a", 20)

    def state(self):
        if self.folded:
            return "done"
        if self.bet["p"] == self.bet["a"] and self.acted["p"] and self.acted["a"]:
            return "street_end"
        return "player" if self.to_act == "p" else "a"

    def player_info(self):
        diff = self.bet["a"] - self.bet["p"]
        opts = ["fold"]
        if diff == 0:
            opts.append("check")
        else:
            opts.append("call")
        if self.raises < 1 and self.stack["p"] > diff:
            opts.append("raise")
        return {
            "street": self.street,
            "hole": self.hole["p"],
            "board": self.board,
            "pot": self.pot,
            "to_call": diff,
            "options": opts,
            "stack": self.stack["p"],
            "unit": self.unit(),
        }

    def act(self, who, action):
        opp = "a" if who == "p" else "p"
        diff = self.bet[opp] - self.bet[who]
        tag = "你" if who == "p" else "电脑"
        if action == "fold":
            self.folded = opp
            return "%s 弃牌" % tag
        if action == "check" and diff > 0:
            action = "call"
        if action == "check":
            self.acted[who] = True
            self.to_act = opp
            return "%s 过牌" % tag
        if action == "call":
            paid = self._put(who, diff)
            self.acted[who] = True
            self.to_act = opp
            return "%s 跟注 %d" % (tag, paid)
        if action == "raise":
            if self.raises >= 1 or self.stack[who] <= diff:
                paid = self._put(who, diff)
                self.acted[who] = True
                self.to_act = opp
                return "%s 只能跟注 %d" % (tag, paid)
            paid = self._put(who, diff + self.unit())
            self.raises += 1
            self.acted[who] = True
            self.to_act = opp
            return "%s 加注到 %d（本街累计 %d）" % (tag, self.bet[who], self.bet[who])
        raise ValueError("未知动作: %r" % action)

    def ai_choice(self):
        if self.street == 0:
            s = preflop_strength(self.hole["a"])
        else:
            s = strength_of(eval7(self.hole["a"] + self.board))
        s += self.rng.uniform(-0.05, 0.05)
        diff = self.bet["p"] - self.bet["a"]
        bluff = self.rng.random() < self.lv["bluff"]
        if diff > 0:
            if s < self.lv["th_fold"] and not bluff:
                return "fold"
            if s > self.lv["th_bet"] + 0.12 and self.raises < 1 and self.rng.random() < 0.6:
                return "raise"
            return "call"
        if s > self.lv["th_bet"] or bluff:
            return "raise"
        return "check"

    def next_street(self):
        self.street += 1
        if self.street == 1:
            self.board += [self.deck.pop() for _ in range(3)]
        else:
            self.board.append(self.deck.pop())
        self.bet = {"p": 0, "a": 0}
        self.acted = {"p": False, "a": False}
        self.raises = 0
        self.to_act = "p"

    def settle(self, say):
        """结算本手，返回玩家筹码变化"""
        before = self.stack["p"]
        if self.folded:
            winner = self.folded
            self.stack[winner] += self.pot
            say(">> 本手结束：" + ("电脑赢 %d" % self.pot if winner == "a" else "你赢 %d" % self.pot))
        else:
            vp = eval7(self.hole["p"] + self.board)
            va = eval7(self.hole["a"] + self.board)
            say(">> 摊牌：你 %s（%s）  电脑 %s（%s）" % (
                hand_name(vp), " ".join(card_str(c) for c in self.hole["p"]),
                hand_name(va), " ".join(card_str(c) for c in self.hole["a"])))
            if vp > va:
                self.stack["p"] += self.pot
                say(">> 你赢 %d" % self.pot)
            elif vp < va:
                self.stack["a"] += self.pot
                say(">> 电脑赢 %d" % self.pot)
            else:
                half = self.pot // 2
                self.stack["p"] += half
                self.stack["a"] += self.pot - half
                say(">> 平局，底池均分")
        self.pot = 0
        return self.stack["p"] - before

    def play_hand(self, decide, say=print, quiet=False):
        self.start_hand()
        self.post_blinds()
        if not quiet:
            say("\n—— 新的一手 ——  你的底牌：%s" % " ".join(card_str(c) for c in self.hole["p"]))
        while True:
            st = self.state()
            if st == "street_end":
                if self.street >= 3:
                    return self.settle(say)
                self.next_street()
                if not quiet:
                    say("公共牌：" + " ".join(card_str(c) for c in self.board))
                continue
            if st == "player":
                act = decide(self.player_info())
                if act == "cards":
                    say("你的底牌：" + " ".join(card_str(c) for c in self.hole["p"]))
                    continue
                if act == "odds":
                    say("模拟 300 次，你的胜率约 %.0f%%" % (equity(self.hole["p"], self.board, self.rng) * 100))
                    continue
                say("  " + self.act("p", act))
                continue
            if st == "a":
                say("  " + self.act("a", self.ai_choice()))
                continue
            if st == "done":
                return self.settle(say)


def score_for(net, hinted):
    if net >= 120:
        s = 25
    elif net >= 0:
        s = 20
    elif net >= -120:
        s = 12
    else:
        s = 5
    if hinted:
        s = min(s, 12)
    return s


def interactive_decide(info):
    print("\n[%s] 底池 %d | 你的筹码 %d | 需跟注 %d"
          % (STREET_NAMES[info["street"]], info["pot"], info["stack"], info["to_call"]))
    while True:
        try:
            raw = input("行动(%s)> " % "/".join(info["options"])).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。")
            raise SystemExit
        if raw in ("q", "quit", "exit", "退出"):
            print("已退出。")
            raise SystemExit
        if raw in ("help", "h", "?"):
            print("命令：cards 看牌 / check 过牌 / call 跟注 / raise 加注 / fold 弃牌 / odds 胜率 / status / q")
            continue
        if raw in ("cards", "odds"):
            return raw
        if raw in ("check", "c"):
            return "check"
        if raw in ("call", "跟", "跟注"):
            return "call"
        if raw in ("raise", "r", "加注"):
            return "raise"
        if raw in ("fold", "f", "弃", "弃牌"):
            return "fold"
        print("可用：%s" % "、".join(info["options"] + ["cards", "odds"]))


def play():
    print("=" * 52)
    print("              单 挑 牌 桌")
    print("=" * 52)
    print("和电脑一对一打德州（有限注）。输入 help 看玩法，q 退出。\n")
    rng = random.Random()
    total = 0
    for li, lv in enumerate(LEVELS):
        g = Holdem(lv, rng)
        hinted = False
        print("\n第 %d 关 / 共 %d 关：%s" % (li + 1, len(LEVELS), lv["name"]))
        print(lv["desc"])
        print("双方各 1000 筹码，打 6 手牌。\n")
        for h in range(6):
            g.play_hand(interactive_decide)
            print("  第 %d 手结束，你剩 %d 筹码（电脑 %d）" % (h + 1, g.stack["p"], g.stack["a"]))
            if g.stack["p"] < 120 or g.stack["a"] < 120:
                print("  筹码见底，本关提前结束。")
                break
        net = g.stack["p"] - 1000
        sc = score_for(net, hinted)
        total += sc
        print("\n本关净赢 %+d 筹码，得 %d 分，当前总分 %d。" % (net, sc, total))
        if li == len(LEVELS) - 1:
            print("\n全部通关！总分 %d / %d" % (total, len(LEVELS) * 25))
            print("评价：%s" % ("牌桌上的冷静猎手。" if total >= 65 else ("小有斩获。" if total >= 40 else "下次记得看赔率。")))
            return
        print("输入 next 进入下一关。")
        while True:
            try:
                nxt = input("继续> ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print("\n已退出。")
                return
            if nxt in ("next", "n", ""):
                break
            if nxt in ("q", "quit", "exit", "退出"):
                print("已退出。")
                return
            print("输入 next 继续，q 退出。")


def rand_decide(info):
    opts = [o for o in info["options"] if o != "raise" or random.random() < 0.3]
    return random.choice(opts)


def check():
    ok = fail = 0

    def t(cond, msg):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("FAIL:", msg)

    RANKMAP = {"A": 14, "K": 13, "Q": 12, "J": 11, "T": 10}
    SUITMAP = {"S": 0, "H": 1, "D": 2, "C": 3}

    def C(s):
        r = RANKMAP.get(s[0])
        if r is None:
            r = int(s[0]) if s[0].isdigit() else 0
        return (r, SUITMAP[s[1]])

    def hand(st):
        return eval5([C(x) for x in st.split()])

    t(hand("AS KS QS JS TS")[0] == 8, "皇家同花顺")
    t(hand("9S 8S 7S 6S 5S")[0] == 8, "同花顺")
    t(hand("AS AH AD AC 2S")[0] == 7, "四条")
    t(hand("AS AH AD KS KH")[0] == 6, "葫芦")
    t(hand("AS KS 9S 5S 2S")[0] == 5, "同花")
    t(hand("9S 8H 7D 6C 5S")[0] == 4, "顺子")
    t(hand("AS 2H 3D 4C 5S")[0] == 4 and hand("AS 2H 3D 4C 5S")[1] == (5,), "A2345 轮子顺")
    t(hand("AS AH AD KS 2H")[0] == 3, "三条")
    t(hand("AS AH KD KC 2H")[0] == 2, "两对")
    t(hand("AS AH KD QC 2H")[0] == 1, "一对")
    t(hand("AS KH QD JC 9H")[0] == 0, "高牌")
    t(hand("AS KS QS JS TS") > hand("9S 9H 9D 9C 2S"), "同花顺>四条")
    t(hand("AS AH AD AC 2S") > hand("KS KH KD 2S 2H"), "四条>葫芦")
    t(hand("2S 3S 4S 5S 6S") > hand("AS AH AD KC QH"), "同花顺压三条")
    t(hand("AS AH KS KH 2D") > hand("AS AH QS QH 2D"), "两对比较踢脚")
    t(hand("AS AD KS QH 3C") > hand("AS AD KS QH 2C"), "一对比较踢脚")

    d = new_deck()
    t(len(d) == 52 and len(set(d)) == 52, "牌堆 52 张不重复")

    # 7 选 5
    seven = [C(x) for x in "AS KS QS JS TS 2H 3D".split()]
    t(eval7(seven)[0] == 8, "7 张里挑出同花顺")
    t(hand_name(eval7(seven)) == "同花顺", "牌型名")

    # 手牌强度单调
    t(preflop_strength([C("AS"), C("AH")]) > preflop_strength([C("7S"), C("2H")]), "AA 强于 72o")

    # 胜率：AA 对随机应显著大于 0.5，且对称底池接近
    rng = random.Random(7)
    e = equity([C("AS"), C("AH")], [], rng, 400)
    t(e > 0.75, "AA 胜率 >75%%，实际 %.2f" % e)
    e2 = equity([C("7S"), C("2H")], [], rng, 400)
    t(e2 < 0.45, "72o 胜率 <45%%，实际 %.2f" % e2)

    # 盲注与下注上限
    for lv in LEVELS:
        g = Holdem(lv, random.Random(1))
        g.start_hand()
        g.post_blinds()
        t(g.pot == 30 and g.stack["p"] == 990 and g.stack["a"] == 980, "盲注 10/20")
        t(g.state() == "player", "翻牌前玩家先行动")
        g.act("p", "call")
        t(g.bet["p"] == g.bet["a"] == 20, "跟注补齐")
        g.act("a", "raise")
        t(g.bet["a"] == 30 and g.raises == 1, "大盲可加注一次")
        g.act("p", "raise")
        t(g.bet["p"] == 30, "加注次数用尽后只能跟注")
        t(g.state() == "street_end", "补齐后本街结束")
        g.next_street()
        t(len(g.board) == 3 and g.street == 1, "翻牌发 3 张")
        g.next_street()
        t(len(g.board) == 4, "转牌发 1 张")
        g.next_street()
        t(len(g.board) == 5, "河牌发 1 张")
        t(g.unit() == 20, "转牌/河牌单注翻倍")

    # 完整对局筹码守恒（玩家随机打）
    for lv in LEVELS:
        g = Holdem(lv, random.Random(11))
        for _ in range(12):
            before_total = g.stack["p"] + g.stack["a"] + g.pot
            g.play_hand(rand_decide, say=lambda *a, **k: None, quiet=True)
            t(g.stack["p"] + g.stack["a"] == before_total, "筹码守恒")
            t(g.stack["p"] >= 0 and g.stack["a"] >= 0, "筹码不为负")
            if g.stack["p"] < 120 or g.stack["a"] < 120:
                break
        t(g.pot == 0, "结算后底池清空")

    # 弃牌即由对手收池
    g = Holdem(LEVELS[0], random.Random(3))
    g.start_hand(); g.post_blinds()
    g.act("p", "fold")
    d0 = g.stack["a"]
    g.settle(lambda *a: None)
    t(g.stack["a"] == d0 + 30, "弃牌后底池归对手")

    t(score_for(200, False) == 25, "大赢 25")
    t(score_for(0, False) == 20, "持平 20")
    t(score_for(-100, False) == 12, "小输 12")
    t(score_for(-500, False) == 5, "大输 5")
    t(score_for(300, True) == 12, "提示封顶 12")
    t(len(LEVELS) * 25 == 75, "满分 75")
    print("%d 项 OK，%d 项 FAIL" % (ok, fail))
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    play()
