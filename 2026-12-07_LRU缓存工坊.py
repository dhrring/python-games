#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LRU 缓存工坊 —— 缓存塞满时，你决定牺牲哪一页（纯标准库，终端交互）

【这是什么】
缓存只有几个格子，页面按访问顺序一个接一个到来：
  · 要的页已经在格子里 → 命中（hit），白拿
  · 不在格子里、但还有空格 → 直接放进去，算未命中（miss）
  · 不在格子里、格子也满了 → 必须踢掉一页再放新页，这一步由你决定

踢谁，决定了后面的命中率。三种经典策略：
  LRU（最近最少使用）  踢掉最久没被访问的那页
  FIFO（先进先出）      踢掉最早进来的那页，不管它多常用
  OPT（最优，Belady）   踢掉将来最晚才会用到的那页——现实中做不到，只能当“满分标准”

【怎么玩】
三关，每关给一条访问序列和一个缓存容量。格子满了会问你要淘汰谁，输入页名即可。
每关 25 分：以 OPT 的未命中数为满分线，你每多一次未命中扣 3 分，最低 5 分。
过关后我会把你的成绩和 LRU / FIFO / OPT 摆在一起，并告诉你这一关专门考的是什么。

  第 1 关  容量 3，混合访问，先熟悉手感
  第 2 关  容量 3，循环扫描，LRU 的经典软肋
  第 3 关  容量 2，同一批页反复用，考验“留住谁”

【命令表】
  用 B        格子满了之后，淘汰页 B
  看          重看当前状态（格子、下一批访问）
  统计        看自己的命中/未命中
  复盘        过完本关后，看三种策略各自怎么走
  hint        看提示（扣 5 分，每关一次）
  status      关卡与得分
  next        进入下一关
  help        命令表
  q           退出

【运行】
  python3 2026-12-07_LRU缓存工坊.py
  python3 2026-12-07_LRU缓存工坊.py --check
"""

import sys

MAX_SCORE = 25
PENALTY_PER_EXTRA_MISS = 3

LEVELS = [
    {
        "cap": 3,
        "seq": "A B C A A D A B",
        "lesson": "第一关只有一次淘汰机会：格子里的 A 刚连着用了两次，接下来还会来。该牺牲谁？",
    },
    {
        "cap": 3,
        "seq": "A B C D A B C D A B C D",
        "lesson": "循环扫描是 LRU 的软肋：它每次踢掉的正好是下一轮马上要用的那页，于是次次都 miss。",
    },
    {
        "cap": 2,
        "seq": "A B A C A B C A B C A B",
        "lesson": "容量只有 2 时，A 出现得很密，留 A 往往比重留一个刚用过的页更划算。",
    },
]


# ----------------------------------------------------------------------------
# 三种策略的模拟
# ----------------------------------------------------------------------------
def simulate(seq, cap, policy):
    """policy: lru / fifo / opt。返回 (hits, misses, 每步说明列表)。"""
    cache = []            # 保持顺序：LRU 用“最近访问在末尾”，FIFO 用“最早在开头”
    hits = misses = 0
    log = []
    for i, page in enumerate(seq):
        if page in cache:
            hits += 1
            if policy == "lru":
                cache.remove(page)
                cache.append(page)
            log.append((page, "hit", "-", list(cache)))
            continue
        misses += 1
        if len(cache) < cap:
            cache.append(page)
            log.append((page, "miss", "有空位，直接放入", list(cache)))
            continue
        if policy == "opt":
            future = seq[i + 1:]
            victim, far = None, -1
            for p in cache:
                nxt = future.index(p) if p in future else 10 ** 6
                if nxt > far:
                    victim, far = p, nxt
            cache.remove(victim)
        else:
            victim = cache[0]     # LRU 与 FIFO 都取“顺序上的第一个”
            cache.remove(victim)
        cache.append(page)
        log.append((page, "miss", "淘汰 " + victim, list(cache)))
    return hits, misses, log


def counts(seq, cap):
    out = {}
    for pol in ("lru", "fifo", "opt"):
        out[pol] = simulate(seq, cap, pol)[1]
    return out


# ----------------------------------------------------------------------------
# 状态展示
# ----------------------------------------------------------------------------
def show_state(lv, cache, idx, seq, cap):
    print("\n  容量 %d ｜ 进度 %d / %d" % (cap, idx, len(seq)))
    slots = ["[ ]"] * cap
    for i, p in enumerate(cache[:cap]):
        slots[i] = "[%s]" % p
    print("  格子：" + " ".join(slots))
    if idx < len(seq):
        print("  接下来：" + " ".join(seq[idx:idx + 8]) + (" ..." if idx + 8 < len(seq) else ""))
        print("  下一位要访问：" + seq[idx])
    print("  " + lv["lesson"] if idx == 0 else "")


def explain_table(seq, cap, my_misses):
    base = counts(seq, cap)
    rows = [
        ("你", "自由淘汰", my_misses),
        ("LRU", "踢最久没用", base["lru"]),
        ("FIFO", "踢最早进来", base["fifo"]),
        ("OPT", "踢将来最晚用", base["opt"]),
    ]
    print("\n  %-6s %-14s %-8s %s" % ("策略", "规则", "未命中", "命中率"))
    for name, rule, m in rows:
        rate = (len(seq) - m) / len(seq) * 100
        print("  %-6s %-14s %-8d %.0f%%" % (name, rule, m, rate))
    if my_misses == base["opt"]:
        print("  你和理论最优打平——这一关你已经看穿了未来的访问顺序。")
    elif my_misses <= base["lru"]:
        print("  你比 LRU 更好，但要追平 OPT 还得再想一步。")
    else:
        print("  这次不如 LRU。回去看看复盘，哪几步踢错了。")


# ----------------------------------------------------------------------------
# 交互
# ----------------------------------------------------------------------------
def play():
    print("""
==========================================================
                 L R U  缓 存 工 坊
      格子满了，踢谁？你的选择决定命中率
==========================================================
  输入 help 看命令，输入 用 B 淘汰页 B。
""")
    level_i = 0
    scores = [0] * len(LEVELS)
    done = [False] * len(LEVELS)
    state = None

    def reset(i):
        lv = LEVELS[i]
        seq = lv["seq"].split()
        return {"cache": [], "idx": 0, "hits": 0, "misses": 0, "await": None, "seq": seq, "hint_used": False}

    state = reset(0)

    while True:
        lv = LEVELS[level_i]
        cap = lv["cap"]
        seq = state["seq"]

        # 自动推进到需要人做决定的地方
        while state["idx"] < len(seq) and state["await"] is None:
            page = seq[state["idx"]]
            if page in state["cache"]:
                state["hits"] += 1
                state["cache"].remove(page)
                state["cache"].append(page)
                print("  %2d. %-2s 命中  → %s" % (state["idx"] + 1, page, " ".join(state["cache"])))
                state["idx"] += 1
            elif len(state["cache"]) < cap:
                state["cache"].append(page)
                state["misses"] += 1
                print("  %2d. %-2s 未命中（有空位，放入）→ %s" % (state["idx"] + 1, page, " ".join(state["cache"])))
                state["idx"] += 1
            else:
                state["await"] = page
                print("\n  %2d. 要访问 %s，格子满了：%s" % (state["idx"] + 1, page, " ".join(state["cache"])))
                print("      淘汰谁？（用 A / 用 B / 用 C ...）")

        if state["idx"] >= len(seq) and state["await"] is None:
            if not done[level_i]:
                done[level_i] = True
                base = counts(seq, cap)
                got = max(5, MAX_SCORE - PENALTY_PER_EXTRA_MISS * (state["misses"] - base["opt"]))
                scores[level_i] = got
                print("\n  本关结束：命中 %d，未命中 %d，得 %d / 25" % (state["hits"], state["misses"], got))
                explain_table(seq, cap, state["misses"])
                if level_i == len(LEVELS) - 1:
                    print("\n  三关全清，累计 %d / 75。" % sum(scores))
                else:
                    print("\n  输入 next 进入下一关，或 复盘 回看。")
            try:
                raw = input("\n[第%d关·已结束] > " % (level_i + 1)).strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                return
            if raw in ("next", "n"):
                if level_i == len(LEVELS) - 1:
                    print("  已经是最后一关。")
                else:
                    level_i += 1
                    state = reset(level_i)
                    print("\n  第 %d 关：容量 %d，序列 %d 次访问。" % (level_i + 1, LEVELS[level_i]["cap"], len(state["seq"])))
                    show_state(LEVELS[level_i], state["cache"], 0, state["seq"], LEVELS[level_i]["cap"])
            elif raw in ("复盘", "replay"):
                _, _, log = simulate(seq, cap, "opt")
                print("\n  OPT 的走法（每步：页 结果 → 格子）")
                for i, (p, kind, note, cc) in enumerate(log, 1):
                    print("  %2d. %-2s %-4s %-12s → %s" % (i, p, kind, note, " ".join(cc)))
            elif raw in ("q", "quit", "exit"):
                print("  本日累计 %d / 75 分。" % sum(scores))
                return
            else:
                print("  这里只能用 next / 复盘 / q。")
            continue

        try:
            raw = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            return
        if not raw:
            continue

        if raw in ("q", "quit", "exit"):
            print("  本日累计 %d / 75 分。" % sum(scores))
            return
        if raw == "help":
            print("  用 X 淘汰页 X ｜ 看 ｜ 统计 ｜ 复盘 ｜ hint ｜ status ｜ next ｜ q")
        elif raw in ("看", "look"):
            show_state(lv, state["cache"], state["idx"], seq, cap)
            if state["await"]:
                print("  待淘汰：" + state["await"])
        elif raw in ("统计", "stat"):
            print("  命中 %d ｜ 未命中 %d ｜ 已走 %d / %d" % (state["hits"], state["misses"], state["idx"], len(seq)))
        elif raw.startswith("用"):
            name = raw[1:].strip().upper()
            if not state["await"]:
                print("  现在不需要淘汰（还没满）。")
            elif name not in state["cache"]:
                print("  [%s] 不在格子里。可选：%s" % (name, " ".join(state["cache"])))
            else:
                page = state["await"]
                state["cache"].remove(name)
                state["cache"].append(page)
                state["misses"] += 1
                print("  淘汰 %s，放入 %s → %s" % (name, page, " ".join(state["cache"])))
                state["await"] = None
                state["idx"] += 1
        elif raw == "hint":
            if state["hint_used"]:
                print("  本关提示只能用一次。")
            elif not state["await"]:
                print("  目前不需要淘汰，留着提示吧。")
            else:
                state["hint_used"] = True
                _, _, log = simulate(seq, cap, "lru")
                nxt = log[state["idx"]][2]
                print("  （-5 分）按 LRU 这一手会：%s" % nxt)
                print("  （-5 分）不过 LRU 未必对，想想接下来几步要看谁。")
        elif raw == "status":
            print("\n  第 %d 关：容量 %d，共 %d 次访问" % (level_i + 1, cap, len(seq)))
            print("  命中 %d，未命中 %d" % (state["hits"], state["misses"]))
            print("  各关得分：" + "  ".join("第%d关 %d/25" % (i + 1, s) for i, s in enumerate(scores)))
        elif raw == "next":
            print("  本关还没打完。")
        else:
            print("  没这个命令，输入 help。")


# ----------------------------------------------------------------------------
# 自检
# ----------------------------------------------------------------------------
def self_check():
    ok = fail = 0

    def chk(cond, what):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("  FAIL: " + what)

    # 基础不变量
    for lv in LEVELS:
        seq = lv["seq"].split()
        base = counts(seq, lv["cap"])
        for pol, m in base.items():
            chk(0 < m <= len(seq), "%s %s 未命中数合法" % (lv["seq"][:6], pol))
        chk(base["opt"] <= base["lru"], "OPT 不劣于 LRU")
        chk(base["opt"] <= base["fifo"], "OPT 不劣于 FIFO")
        chk(base["opt"] >= len(set(seq)), "OPT 至少等于不同页数")

    # 第 1 关：手算校验 OPT = 6
    lv = LEVELS[0]
    seq = lv["seq"].split()
    h, m, _ = simulate(seq, 3, "opt")
    chk(m == 4 and h == 4, "第1关 OPT 为 4 次未命中（实际 %d）" % m)
    chk(counts(seq, 3)["lru"] == 5, "第1关 LRU 为 5")
    chk(counts(seq, 3)["fifo"] == 6, "第1关 FIFO 为 6（淘汰了正在复用的 A）")

    # 第 2 关：循环扫描，LRU 一泄到底
    lv = LEVELS[1]
    seq = lv["seq"].split()
    c2 = counts(seq, 3)
    chk(c2["lru"] == 12, "第2关 LRU 全 miss（实际 %d）" % c2["lru"])
    chk(c2["opt"] == 6, "第2关 OPT 只要 6 次（实际 %d）" % c2["opt"])
    chk(c2["fifo"] == 12, "第2关 FIFO 也全 miss")

    # 第 3 关：容量 2
    lv = LEVELS[2]
    seq = lv["seq"].split()
    c3 = counts(seq, 2)
    chk(c3["opt"] == 7, "第3关 OPT 为 7（实际 %d）" % c3["opt"])
    chk(c3["lru"] == 10 and c3["fifo"] == 11, "第3关 LRU 10、FIFO 11")

    # 模拟器自身：所有落在序列里的访问都被记录
    _, _, log = simulate("A A B".split(), 1, "lru")
    chk(len(log) == 3, "日志长度等于访问次数")
    chk(log[0][1] == "miss" and log[1][1] == "hit", "首次放入后同页命中")
    chk(log[2][2].startswith("淘汰"), "容量 1 时换页必须淘汰")
    chk(log[2][3] == ["B"], "淘汰后格子只剩新页")

    # 计分公式
    def score_of(misses, opt):
        return max(5, MAX_SCORE - PENALTY_PER_EXTRA_MISS * (misses - opt))

    chk(score_of(6, 6) == 25, "与 OPT 同分拿满分")
    chk(score_of(8, 6) == 19, "多 2 次 miss 扣 6 分")
    chk(score_of(20, 6) == 5, "扣到底保底 5 分")

    print("自检完成：%d 项 OK，%d 项 FAIL" % (ok, fail))
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if self_check() else 1)
    play()
