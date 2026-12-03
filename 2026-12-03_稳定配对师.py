#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""稳定配对师 —— 给相亲角配出"没人想私奔"的一组

玩法
----
每关有一群男生和同样多的女生，每个人心里都有一张**偏好顺序表**。
你要把男女一一配对（一人只能配一个）。配对必须满足"稳定"：

  不存在一对没有配在一起的男女，他俩互相都觉得"对方比我现在的对象更好"。
  —— 只要存在这样一对，他们就会私奔，你的配对就崩了。

命令
----
  prefs              查看所有人的偏好顺序
  pair 男 女          把某人配给某人（如 pair 阿哲 小雨）
  unpair 男          解除某人的配对
  list               查看当前配对情况
  check              提交方案（缺人、一人多配、有人想私奔都会被打回）
  hint               提示一对会私奔的男女（会锁定本关最高 12 分）
  status / next / help / q

评分
----
一次做对 25 分；第二次 20 分；第三、四次 12 分；再往后 5 分。共 4 关，满分 100。

提示：不要贪心。让每个人都拿到"第一志愿"往往做不到，稳的关键是让强势的人
先挑，再看被挑剩下的人能不能撬动别人。

直接运行：  python3 2026-12-03_稳定配对师.py
跑自检：    python3 2026-12-03_稳定配对师.py --check
"""

import sys

LEVELS = [
    {
        "name": "同学聚会",
        "men": ["阿哲", "小凯", "老周"],
        "women": ["小雨", "阿琳", "婷婷"],
        "man_pref": {
            "阿哲": ["小雨", "阿琳", "婷婷"],
            "小凯": ["小雨", "婷婷", "阿琳"],
            "老周": ["阿琳", "小雨", "婷婷"],
        },
        "woman_pref": {
            "小雨": ["小凯", "阿哲", "老周"],
            "阿琳": ["阿哲", "老周", "小凯"],
            "婷婷": ["阿哲", "小凯", "老周"],
        },
    },
    {
        "name": "公司团建",
        "men": ["陈工", "李工", "王工", "赵工"],
        "women": ["苏苏", "可可", "楠楠", "悠悠"],
        "man_pref": {
            "陈工": ["苏苏", "可可", "楠楠", "悠悠"],
            "李工": ["苏苏", "楠楠", "可可", "悠悠"],
            "王工": ["可可", "苏苏", "悠悠", "楠楠"],
            "赵工": ["楠楠", "可可", "苏苏", "悠悠"],
        },
        "woman_pref": {
            "苏苏": ["赵工", "李工", "陈工", "王工"],
            "可可": ["王工", "陈工", "赵工", "李工"],
            "楠楠": ["李工", "赵工", "陈工", "王工"],
            "悠悠": ["陈工", "王工", "李工", "赵工"],
        },
    },
    {
        "name": "社团招新",
        "men": ["阿汤", "阿杜", "阿罗", "阿蒙", "阿森"],
        "women": ["小满", "小寒", "小暑", "小禾", "小月"],
        "man_pref": {
            "阿汤": ["小寒", "小暑", "小满", "小禾", "小月"],
            "阿杜": ["小满", "小寒", "小禾", "小暑", "小月"],
            "阿罗": ["小禾", "小满", "小寒", "小月", "小暑"],
            "阿蒙": ["小暑", "小禾", "小月", "小满", "小寒"],
            "阿森": ["小满", "小暑", "小禾", "小月", "小寒"],
        },
        "woman_pref": {
            "小满": ["阿蒙", "阿森", "阿汤", "阿杜", "阿罗"],
            "小寒": ["阿罗", "阿杜", "阿森", "阿蒙", "阿汤"],
            "小暑": ["阿杜", "阿汤", "阿蒙", "阿罗", "阿森"],
            "小禾": ["阿汤", "阿罗", "阿森", "阿杜", "阿蒙"],
            "小月": ["阿森", "阿蒙", "阿罗", "阿汤", "阿杜"],
        },
    },
    {
        "name": "毕业舞会",
        "men": ["大鹏", "小舟", "阿岩", "老麦", "阿岑"],
        "women": ["芷若", "语嫣", "木婉", "钟灵", "阿朱"],
        "man_pref": {
            "大鹏": ["芷若", "语嫣", "阿朱", "木婉", "钟灵"],
            "小舟": ["语嫣", "芷若", "钟灵", "阿朱", "木婉"],
            "阿岩": ["芷若", "阿朱", "语嫣", "钟灵", "木婉"],
            "老麦": ["木婉", "阿朱", "芷若", "钟灵", "语嫣"],
            "阿岑": ["语嫣", "钟灵", "木婉", "芷若", "阿朱"],
        },
        "woman_pref": {
            "芷若": ["阿岩", "老麦", "大鹏", "阿岑", "小舟"],
            "语嫣": ["阿岑", "小舟", "阿岩", "大鹏", "老麦"],
            "木婉": ["大鹏", "阿岑", "小舟", "老麦", "阿岩"],
            "钟灵": ["老麦", "大鹏", "阿岑", "小舟", "阿岩"],
            "阿朱": ["小舟", "阿岩", "老麦", "阿岑", "大鹏"],
        },
    },
]


def gale_shapley(men, women, man_pref, woman_pref):
    """男方求婚的 GS 算法，返回 {男: 女}"""
    free = list(men)
    next_idx = {m: 0 for m in men}
    engaged = {}      # 女 -> 男
    while free:
        m = free.pop(0)
        prefs = man_pref[m]
        while next_idx[m] < len(prefs):
            w = prefs[next_idx[m]]
            next_idx[m] += 1
            if w not in engaged:
                engaged[w] = m
                break
            cur = engaged[w]
            if woman_pref[w].index(m) < woman_pref[w].index(cur):
                engaged[w] = m
                free.append(cur)
                break
        else:
            pass
    return {m: w for w, m in engaged.items()}


def blocking_pairs(matching, man_pref, woman_pref):
    """matching: {男: 女}，返回互相更想在一起的 (男, 女)"""
    wife_of = dict(matching)
    husb_of = {w: m for m, w in matching.items()}
    out = []
    for m, w0 in matching.items():
        rank_w0 = man_pref[m].index(w0)
        for w in man_pref[m][:rank_w0]:
            m2 = husb_of.get(w)
            if m2 is None:
                out.append((m, w))
                continue
            if woman_pref[w].index(m) < woman_pref[w].index(m2):
                out.append((m, w))
    return out


def score_for(tries, hinted):
    if tries <= 1:
        s = 25
    elif tries == 2:
        s = 20
    elif tries <= 4:
        s = 12
    else:
        s = 5
    if hinted:
        s = min(s, 12)
    return s


def show_prefs(level):
    print("\n【%s】男生偏好：" % level["name"])
    for m in level["men"]:
        print("  %-4s → %s" % (m, " > ".join(level["man_pref"][m])))
    print("  女生偏好：")
    for w in level["women"]:
        print("  %-5s → %s" % (w, " > ".join(level["woman_pref"][w])))


def show_list(level, match):
    print("\n当前配对：")
    for m in level["men"]:
        print("  %-4s ↔ %s" % (m, match.get(m, "（单身）")))
    single = [w for w in level["women"] if w not in match.values()]
    if single:
        print("  没人配的女生：%s" % "、".join(single))


def play():
    print("=" * 52)
    print("              稳 定 配 对 师")
    print("=" * 52)
    print("配出一组没人想私奔的男女搭配。输入 help 看玩法，prefs 看偏好表。\n")
    total = 0
    for li, level in enumerate(LEVELS):
        men, women = level["men"], level["women"]
        match = {}
        hinted = False
        tries = 0
        print("\n第 %d 关 / 共 %d 关：%s（%d 男 %d 女）"
              % (li + 1, len(LEVELS), level["name"], len(men), len(women)))
        print("男：%s   女：%s" % ("、".join(men), "、".join(women)))
        print("先看看 prefs，再 pair 男 女 配上，check 提交。\n")
        while True:
            try:
                raw = input("配对> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n已退出。")
                return
            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0].lower()
            if cmd in ("q", "quit", "exit", "退出"):
                print("已退出。")
                return
            if cmd in ("help", "h", "?"):
                print("命令：prefs 偏好 / pair 男 女 / unpair 男 / list / check / hint / status / q")
                continue
            if cmd == "prefs":
                show_prefs(level)
                continue
            if cmd == "list":
                show_list(level, match)
                continue
            if cmd == "status":
                print("第 %d 关，总分 %d / %d，已提交 %d 次" % (li + 1, total, len(LEVELS) * 25, tries))
                continue
            if cmd == "pair":
                if len(parts) < 3:
                    print("用法：pair 男 女   （如 pair 阿哲 小雨）")
                    continue
                m, w = parts[1], parts[2]
                if m not in men:
                    print("没有这个男生：%s" % m)
                    continue
                if w not in women:
                    print("没有这个女生：%s" % w)
                    continue
                if m in match:
                    print("%s 已经和 %s 配上了，先 unpair %s。" % (m, match[m], m))
                    continue
                holder = [x for x, y in match.items() if y == w]
                if holder:
                    print("%s 已经和 %s 配上了，先 unpair %s。" % (w, holder[0], holder[0]))
                    continue
                match[m] = w
                print("%s ↔ %s" % (m, w))
                continue
            if cmd == "unpair":
                if len(parts) < 2:
                    print("用法：unpair 男")
                    continue
                m = parts[1]
                if m in match:
                    w = match.pop(m)
                    print("解除了 %s ↔ %s" % (m, w))
                else:
                    print("%s 本来就没配上。" % m)
                continue
            if cmd == "hint":
                hinted = True
                if len(match) < len(men):
                    m = next(x for x in men if x not in match)
                    print("提示：%s 还没配上，他最喜欢的是 %s。"
                          % (m, level["man_pref"][m][0]))
                else:
                    bp = blocking_pairs(match, level["man_pref"], level["woman_pref"])
                    if bp:
                        m, w = bp[0]
                        print("提示：%s 和 %s 之间有火花——%s 现在配的人不如 %s，%s 也觉得 %s 更好。"
                              % (m, w, w, m, m, w))
                    else:
                        print("提示：目前没有明显的私奔对，可以 check 了。")
                continue
            if cmd == "check":
                tries += 1
                miss = [m for m in men if m not in match]
                if miss:
                    print("还有男生没配上：%s" % "、".join(miss))
                    continue
                bp = blocking_pairs(match, level["man_pref"], level["woman_pref"])
                if bp:
                    print("方案不稳定：有 %d 对会私奔。" % len(bp))
                    print("（用 hint 可以看其中一对是谁。）")
                    continue
                sc = score_for(tries, hinted)
                total += sc
                print("稳定！本关得 %d 分，当前总分 %d。" % (sc, total))
                if li == len(LEVELS) - 1:
                    print("\n全部通关！总分 %d / %d" % (total, len(LEVELS) * 25))
                    print("评价：%s" % ("金牌红娘，没人想跑。" if total >= 95 else ("稳得住场。" if total >= 70 else "下次少 trial 几次。")))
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
                break
            print("不认识的命令，输入 help 看看。")


def check():
    ok = fail = 0

    def t(cond, msg):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("FAIL:", msg)

    for lv in LEVELS:
        men, women = lv["men"], lv["women"]
        t(len(men) == len(women), "%s 男女数相等" % lv["name"])
        t(sorted(men) == sorted(set(men)), "%s 男不重名" % lv["name"])
        t(sorted(women) == sorted(set(women)), "%s 女不重名" % lv["name"])
        for m in men:
            t(sorted(lv["man_pref"][m]) == sorted(women), "%s-%s 男偏好覆盖全部女生" % (lv["name"], m))
        for w in women:
            t(sorted(lv["woman_pref"][w]) == sorted(men), "%s-%s 女偏好覆盖全部男生" % (lv["name"], w))
        gs = gale_shapley(men, women, lv["man_pref"], lv["woman_pref"])
        t(len(gs) == len(men), "%s GS 全员配对" % lv["name"])
        t(sorted(gs.values()) == sorted(women), "%s GS 无重复" % lv["name"])
        t(blocking_pairs(gs, lv["man_pref"], lv["woman_pref"]) == [], "%s GS 结果稳定" % lv["name"])

    # 每关的"人人拿第一志愿"都配不成，否则一填就赢，题目没意义

    for lv in LEVELS:
        firsts = [lv["man_pref"][m][0] for m in lv["men"]]
        t(len(set(firsts)) < len(firsts), "%s 第一志愿有冲突" % lv["name"])

    # 一个刻意不稳定的配对：全部取第一志愿互相配对会产生私奔对
    lv = LEVELS[0]
    bad = {m: lv["man_pref"][m][0] for m in lv["men"]}
    if len(set(bad.values())) == len(bad):
        bp = blocking_pairs(bad, lv["man_pref"], lv["woman_pref"])
        t(isinstance(bp, list) and all(x[0] in lv["men"] and x[1] in lv["women"] for x in bp), "私奔对格式正确")

    t(score_for(1, False) == 25, "一次 25")
    t(score_for(2, False) == 20, "两次 20")
    t(score_for(3, False) == 12, "三次 12")
    t(score_for(9, False) == 5, "多次 5")
    t(score_for(1, True) == 12, "提示封顶 12")
    t(len(LEVELS) * 25 == 100, "满分 100")

    # 稳定匹配一定存在：暴力枚举至少一个
    lv = LEVELS[1]
    import itertools
    cnt = 0
    for perm in itertools.permutations(lv["women"]):
        m2 = dict(zip(lv["men"], perm))
        if not blocking_pairs(m2, lv["man_pref"], lv["woman_pref"]):
            cnt += 1
    t(cnt >= 1, "存在稳定匹配")
    print("%d 项 OK，%d 项 FAIL" % (ok, fail))
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    play()
