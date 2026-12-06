#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""布隆图书馆 —— 用位数组判断“这本书在不在馆”

玩法
----
你是图书馆的值班员。馆里用一张「布隆过滤器」（一串 0/1 位）登记了在馆书目。
每关系统会连问你 10 个书名，你只能回答「在」或「不在」。

  · 布隆过滤器**不会漏报**：真在馆的书，对应位一定是 1，
    所以只要位图显示不可能，回答「不在」永远安全。
  · 但它**会误报**：不在馆的书也可能几位全为 1，看起来像在馆。
    位数组填得越满，「在」这个答案就越不可信。

每答对一题得 2 分（10 题共 20 分），整关一次都没查卡片额外加 5 分，
满分 25。查一次卡片扣 4 分，每关最多 2 次。

命令
----
  在 / 不在      回答当前这本书在不在馆
  bits           查看位数组与填充率（免费，但会占一次操作）
  查             翻真实卡片核对当前这本书（-4 分，每关 2 次）
  status         查看本关进度与得分
  next           一关结束后进入下一关
  help           重看玩法
  q              退出

运行：python3 2026-12-06_布隆图书馆.py
自检：python3 2026-12-06_布隆图书馆.py --check
"""

import hashlib
import sys

BOOK_POOL = [
    "红楼梦", "西游记", "水浒传", "三国演义", "儒林外史", "聊斋志异",
    "呐喊", "子夜", "家", "骆驼祥子", "边城", "围城", "茶馆", "雷雨",
    "平凡的世界", "白鹿原", "活着", "许三观卖血记", "三体", "球状闪电",
    "小王子", "百年孤独", "老人与海", "局外人", "雪国", "城堡",
]

LEVELS = [
    {
        "name": "第一关 · 宽敞书库",
        "m": 64, "k": 2, "in_books": 8,
        "in_list": ["红楼梦", "西游记", "水浒传", "三国演义", "呐喊", "边城", "三体", "围城"],
        "queries": [
            ("红楼梦", True), ("西游记", True), ("呐喊", True),
            ("三体", True), ("边城", True),
            ("雪国", False), ("城堡", False), ("局外人", False),
            ("老人与海", False), ("球状闪电", False),
        ],
        "note": "位数组 64 位、2 个哈希，只登记 8 本，填充率很低，“在”的答案基本可信。",
    },
    {
        "name": "第二关 · 拥挤书架",
        "m": 32, "k": 3, "in_books": 10,
        "in_list": ["水浒传", "三国演义", "子夜", "家", "骆驼祥子",
                    "雷雨", "茶馆", "白鹿原", "平凡的世界", "活着"],
        "queries": [
            ("水浒传", True), ("三国演义", True), ("子夜", True),
            ("家", True), ("骆驼祥子", True),
            ("儒林外史", False), ("聊斋志异", False), ("小王子", False),
            ("百年孤独", False), ("许三观卖血记", False),
        ],
        "note": "位数组缩到 32 位、3 个哈希、10 本书，位开始互相覆盖。",
    },
    {
        "name": "第三关 · 极限藏书",
        "m": 24, "k": 4, "in_books": 12,
        "in_list": ["围城", "茶馆", "白鹿原", "平凡的世界", "活着",
                    "许三观卖血记", "雷雨", "家", "三体", "边城", "呐喊", "子夜"],
        "queries": [
            ("围城", True), ("茶馆", True), ("白鹿原", True),
            ("平凡的世界", True), ("活着", True), ("许三观卖血记", True),
            ("儒林外史", False), ("聊斋志异", False), ("小王子", False),
            ("百年孤独", False),
        ],
        "note": "24 位塞 12 本书、4 个哈希，位图过半是 1，误报会明显变多。",
    },
]


def positions(name, m, k):
    """为一本书计算 k 个哈希位置（同一本书永远得到同一组位置）。"""
    out = []
    for i in range(k):
        digest = hashlib.sha256(("%d|%s" % (i, name)).encode("utf-8")).digest()
        out.append(int.from_bytes(digest[:8], "big") % m)
    return out


class Bloom:
    def __init__(self, m, k):
        self.m = m
        self.k = k
        self.bits = [0] * m

    def add(self, name):
        for p in positions(name, self.m, self.k):
            self.bits[p] = 1

    def maybe(self, name):
        return all(self.bits[p] == 1 for p in positions(name, self.m, self.k))

    def fill_rate(self):
        return sum(self.bits) / self.m

    def render(self):
        lines = []
        width = 32
        for start in range(0, self.m, width):
            chunk = self.bits[start:start + width]
            lines.append("  %2d  %s" % (start, "".join(str(b) for b in chunk)))
        return "\n".join(lines)


def build_level(level):
    bloom = Bloom(level["m"], level["k"])
    assert len(level["in_list"]) == level["in_books"]
    for name in level["in_list"]:
        bloom.add(name)
    return bloom


def score_of(correct, checks):
    """答对每题 2 分；整关没查卡 +5；每次查卡 -4；下限 0。"""
    s = correct * 2 + (5 if checks == 0 else 0) - checks * 4
    return max(0, s)


def show_help():
    print("""
【玩法】布隆过滤器只记录“这本书可能去过哪些位”，不存原文。
  · 它绝不漏报：位图说“不可能”，就一定不在馆。
  · 它会误报：位图说“可能”，书也可能不在——这就是「假阳性」。
每答对一题 +2（10 题 20 分），整关不查卡 +5，查一次卡 -4，满分 25。
输入：在 / 不在 / bits / 查 / status / next / help / q
""")


def play_level(idx, level, total):
    bloom = build_level(level)
    print("\n" + "=" * 60)
    print("%s —— 位数组 %d 位，%d 个哈希，登记 %d 本"
          % (level["name"], level["m"], level["k"], level["in_books"]))
    print("当前填充率：%.0f%%" % (bloom.fill_rate() * 100))
    if bloom.fill_rate() > 0.8:
        print("⚠ 位图已很满，“可能”很可能只是误报。拿不准可以用「查」翻卡片（-4 分，限 2 次）。")
    print("=" * 60)

    correct = 0
    checks = 0
    false_pos = 0
    qs = level["queries"]
    i = 0
    while i < len(qs):
        name, truth = qs[i]
        hint = "位图显示：可能" if bloom.maybe(name) else "位图显示：一定不在"
        print("\n[第 %d/%d 问] 《%s》 在馆吗？（%s）" % (i + 1, len(qs), name, hint))
        try:
            raw = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。")
            return None

        if raw in ("q", "quit", "exit"):
            print("已退出。")
            return None
        if raw == "help":
            show_help()
            continue
        if raw == "bits":
            print("位数组（每行 32 位）：")
            print(bloom.render())
            print("填充率 %.0f%%（%d/%d 位为 1）"
                  % (bloom.fill_rate() * 100, sum(bloom.bits), bloom.m))
            continue
        if raw == "status":
            print("本关第 %d/%d 问，已答对 %d 题，查卡 %d 次，当前可得分 %d"
                  % (i + 1, len(qs), correct, checks,
                     score_of(correct, checks)))
            continue
        if raw == "查":
            if checks >= 2:
                print("本关查卡次数已用完（每关最多 2 次）。")
                continue
            checks += 1
            print("卡片：《%s》 %s（扣 4 分）"
                  % (name, "确实在馆" if truth else "并不在馆"))
            continue
        if raw not in ("在", "不在"):
            print("只能回答：在 / 不在，或输入 bits、查、status、help、q")
            continue

        guess = (raw == "在")
        if guess == truth:
            correct += 1
            print("✔ 正确。")
        else:
            if guess and not truth:
                false_pos += 1
                print("✘ 错了。这本书其实不在馆——你被布隆过滤器的“假阳性”骗了。")
                print("  位图越满，“可能”越不可信；想减少误报，就得把位数组做大或减少登记量。")
            else:
                print("✘ 错了。这本书其实在馆——布隆过滤器从不漏报，回答“在”才是安全的。")
        i += 1

    score = score_of(correct, checks)
    print("\n%s 结束：答对 %d/%d，查卡 %d 次，遇到假阳性 %d 次，得分 %d/25"
          % (level["name"], correct, len(qs), checks, false_pos, score))
    print("提示：" + level["note"])
    total.append(score)
    return score


def play():
    print("""
============================================================
  布 隆 图 书 馆
  一串 0/1 位，如何回答“这本书在不在”？
============================================================""")
    show_help()
    total = []
    for idx, level in enumerate(LEVELS):
        if play_level(idx, level, total) is None:
            return
    print("\n" + "=" * 60)
    print("总分：%d / %d" % (sum(total), 25 * len(LEVELS)))
    print("三关填充率一路上升，你是否发现“在”越来越不可信？")
    print("现实中布隆过滤器用于缓存穿透防护、爬虫去重——它宁可误报，也绝不漏报。")
    print("=" * 60)


# ---------------------------- 自检 ----------------------------

def self_test():
    ok = 0
    fails = []

    def check(cond, msg):
        nonlocal ok
        if cond:
            ok += 1
        else:
            fails.append(msg)

    # 哈希位置
    for m, k in [(64, 2), (32, 3), (24, 4), (8, 1)]:
        pos = positions("红楼梦", m, k)
        check(len(pos) == k, "位置数量应为 k：%d/%d" % (m, k))
        check(all(0 <= p < m for p in pos), "位置必须落在 [0,m)：%d/%d" % (m, k))
        check(pos == positions("红楼梦", m, k), "同一书名位置应稳定：%d/%d" % (m, k))
        check(positions("三体", m, k) != positions("红楼梦", m, k), "不同书位置应不同")
        check(positions("红楼梦", m + 1, k) != pos or m + 1 == m, "位宽变化应影响位置")

    # 无漏报 + 位图结构
    import random
    rng = random.Random(20261206)
    for m, k in [(64, 2), (32, 3), (24, 4)]:
        b = Bloom(m, k)
        inserted = ["书%d" % i for i in range(6)]
        for name in inserted:
            b.add(name)
        check(all(b.maybe(n) for n in inserted), "已插入的书必须 maybe 为真（无漏报）")
        check(len(b.bits) == m, "位数组长度应等于 m")
        check(all(bit in (0, 1) for bit in b.bits), "位只能是 0 或 1")
        check(abs(b.fill_rate() - sum(b.bits) / m) < 1e-12, "填充率计算")
        txt = b.render()
        check(txt.count("\n") + 1 == (m + 31) // 32, "位图每行 32 位应换行")
        # 随机插入后仍不漏报
        b2 = Bloom(m, k)
        names = ["随机书名%d" % i for i in range(20)]
        for n in names:
            b2.add(n)
        check(all(b2.maybe(n) for n in names), "20 本随机插入后仍无漏报")

    # 各关数据一致性
    for lv in LEVELS:
        b = build_level(lv)
        ins = lv["in_list"]
        check(all(b.maybe(x) for x in ins), "关卡在馆书必须 maybe 为真")
        check(len(lv["queries"]) == 10, "每关 10 个问题")
        check(sum(1 for _, t in lv["queries"] if t) >= 5, "每关真在馆的题不少于 5")
        check(all(n in BOOK_POOL for n, _ in lv["queries"]), "问题书名均来自书目池")
        # 真值必须与“是否登记”一致
        for name, truth in lv["queries"]:
            check((name in ins) == truth, "题目真值与登记状态一致：" + name)
        check(0 < b.fill_rate() <= 1, "填充率在 (0,1]")
        check(len(b.render().splitlines()) >= 1, "位图可渲染")

    # 填充率应当递增
    rates = [build_level(lv).fill_rate() for lv in LEVELS]
    check(rates[0] < rates[1] < rates[2], "三关填充率应递增：%s" % rates)

    # 第三关应至少出现一次假阳性，证明有“被误导”风险
    lv3 = LEVELS[2]
    b3 = build_level(lv3)
    fp = [n for n, t in lv3["queries"] if not t and b3.maybe(n)]
    check(len(fp) >= 1, "第三关应存在至少一个假阳性样本")

    # 计分
    check(score_of(10, 0) == 25, "全对不查卡满分 25")
    check(score_of(10, 1) == 16, "全对查 1 次得 16")
    check(score_of(10, 2) == 12, "全对查 2 次得 12")
    check(score_of(0, 0) == 5, "全错不查卡得 5")
    check(score_of(0, 1) == 0, "全错且查 1 次不至于负数")
    check(score_of(1, 1) == 0, "答对 1 题查 1 次为 0")
    check(score_of(5, 0) == 15, "答对一半不查卡得 15")
    check(score_of(9, 0) == 23, "答对 9 题不查卡得 23")

    print("\n自检完成：%d 项 OK，%d 项 FAIL" % (ok, len(fails)))
    for f in fails:
        print("  FAIL:", f)
    return 0 if not fails else 1


def main():
    if "--check" in sys.argv:
        sys.exit(self_test())
    play()


if __name__ == "__main__":
    main()
