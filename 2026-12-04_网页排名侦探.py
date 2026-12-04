#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网页排名侦探 —— 看链接结构，猜谁的 PageRank 最高（纯标准库，python3 直接运行）

【这是什么】
  PageRank 是搜索引擎最早用来给网页打分的方法，核心想法很朴素：
    「一个网页的票，就是它自己有多重要；它把票平均分给它链出去的每一个页面。」
  于是被重要页面链到的页面分数高；链接别人的页面会把自己的分数分薄。
  程序真的会迭代计算，你要做的是先靠结构推理出排名，再提交。

【算法说明】
  阻尼系数 d = 0.85：每一步，页面把 85% 的分数平均分给它的出链，
  剩下 15% 平均分给所有人（模拟「随手输入网址跳转」）。
  没有任何出链的页面（悬挂页）会把自己的分数平均散给全部页面。
  迭代到所有页面分数变化之和小于 1e-12 为止，通常几十步就收敛。

【怎么玩】
  运行：python3 2026-12-04_网页排名侦探.py
  四关。每关给一组网页和链接，命令 view 看结构，rank 按从高到低提交排名。
  提交后程序会把真实分数与名次亮出来，判断依据也就清楚了。

【命令表】
  view                查看网页与链接结构
  rank 丙 甲 乙 丁     按从高到低提交排名（必须写全、不能重复）
  hint                提示第一名是谁（本关得分封顶 12）
  status              查看进度、尝试次数与总分
  next                答对后进入下一关
  help                再看一遍命令
  q                   退出

【计分】
  第一次就答对 25 分；第二次 18 分；第三次 12 分；之后每次 8 分。
  用了提示，本关最高只能拿 12 分。四关满分 100 分。
"""

import sys

D = 0.85
TOL = 1e-12
MAX_ITER = 500

LEVELS = [
    {
        "name": "四个小站",
        "pages": ["甲", "乙", "丙", "丁"],
        "edges": [(0, 1), (0, 2), (1, 0), (2, 0), (3, 2)],
        "tip": "两条互链的站容易互相抬分，被两个站同时链到的那个会更高。",
    },
    {
        "name": "首页与孤岛",
        "pages": ["甲", "乙", "丙", "丁", "戊"],
        "edges": [(0, 1), (0, 2), (0, 3), (1, 0), (2, 0), (3, 2), (4, 3)],
        "tip": "有站没有任何出链时，它会把分数平摊给所有人，别忽略这一份。",
    },
    {
        "name": "推荐链条",
        "pages": ["甲", "乙", "丙", "丁", "戊", "己"],
        "edges": [(0, 1), (0, 2), (1, 2), (2, 0), (3, 0), (4, 3), (5, 4)],
        "tip": "一长串单链会把票一层层往上送，起点越远的站越吃亏。",
    },
    {
        "name": "枢纽的错觉",
        "pages": ["甲", "乙", "丙", "丁", "戊", "己"],
        "edges": [(0, 1), (0, 2), (1, 2), (2, 0), (3, 1), (4, 3), (5, 4), (3, 5)],
        "tip": "出链多不等于分高：分票会稀释自己，而被两个强站同时指向才是真赚。",
    },
]


# ---------------------------------------------------------------- 算法
def pagerank(n, edges, d=D, tol=TOL, max_iter=MAX_ITER):
    """返回 (分数列表, 实际迭代次数)。悬挂页的分数平均散给全部页面。"""
    out = [[] for _ in range(n)]
    for a, b in edges:
        out[a].append(b)
    pr = [1.0 / n] * n
    used = 0
    for it in range(1, max_iter + 1):
        base = (1 - d) / n
        new = [base] * n
        dangling = sum(pr[i] for i in range(n) if not out[i])
        for i in range(n):
            if out[i]:
                share = d * pr[i] / len(out[i])
                for j in out[i]:
                    new[j] += share
        add = d * dangling / n
        for j in range(n):
            new[j] += add
        diff = sum(abs(new[j] - pr[j]) for j in range(n))
        pr = new
        used = it
        if diff < tol:
            break
    return pr, used


def ranking(scores):
    """按分数从高到低返回下标；分数相同按原顺序，保证确定性。"""
    return sorted(range(len(scores)), key=lambda i: (-scores[i], i))


def score_for(attempts, used_hint):
    """attempts 从 1 开始：第 1 次 25，第 2 次 18，第 3 次 12，之后 8；用提示封顶 12。"""
    table = {1: 25, 2: 18, 3: 12}
    base = table.get(attempts, 8)
    if used_hint:
        base = min(base, 12)
    return base


# ---------------------------------------------------------------- 游戏
class RankGame:
    def __init__(self):
        self.idx = 0
        self.total = 0
        self.attempts = 0
        self.used_hint = False
        self.solved = False
        self.done = False

    @property
    def level(self):
        return LEVELS[self.idx]

    def intro(self):
        lv = self.level
        n = len(lv["pages"])
        print()
        print("=" * 50)
        print("第 %d 关 / 共 %d 关 —— %s（%d 个网页）"
              % (self.idx + 1, len(LEVELS), lv["name"], n))
        print("=" * 50)
        print("网页：%s" % "、".join(lv["pages"]))
        print("任务：按 PageRank 从高到低排出这 %d 个网页的名次。" % n)
        print("命令：view 看链接 | rank 顺序 | hint | status")

    def view(self):
        lv = self.level
        pages = lv["pages"]
        n = len(pages)
        out = {i: [] for i in range(n)}
        indeg = {i: 0 for i in range(n)}
        for a, b in lv["edges"]:
            out[a].append(b)
            indeg[b] += 1
        print("链接结构（→ 表示链出去）：")
        for i, p in enumerate(pages):
            targets = "、".join(pages[j] for j in out[i]) if out[i] else "无（悬挂页）"
            print("  %s → %-14s 出链 %d 条，被 %d 个页面链到"
                  % (p, targets, len(out[i]), indeg[i]))
        print("提示：分数由「谁链你」决定，不是由「你链了几个」决定。")

    def do_rank(self, args):
        lv = self.level
        pages = lv["pages"]
        if self.solved:
            print("本关已答对，输入 next 进入下一关。")
            return
        if len(args) != len(pages):
            print("要写全 %d 个网页，例如：rank %s" % (len(pages), " ".join(pages)))
            return
        if sorted(args) != sorted(pages):
            print("网页名要正好是：%s（不能重复、不能多写）" % "、".join(pages))
            return
        self.attempts += 1
        scores, _ = pagerank(len(pages), lv["edges"])
        truth = [pages[i] for i in ranking(scores)]
        if args == truth:
            got = score_for(self.attempts, self.used_hint)
            self.total += got
            self.solved = True
            print("答对了！本关 %d 分（第 %d 次提交）。" % (got, self.attempts))
        else:
            print("不对。第 %d 次提交，再想想（下次得分会降低）。" % self.attempts)
            if self.attempts == 1:
                print("试着先找「谁被链得最多、链它的站又强不强」。")
        print("真实排名与分数：")
        for rank_i, i in enumerate(ranking(scores), start=1):
            print("  第 %d 名  %s  %.4f" % (rank_i, pages[i], scores[i]))
        if self.solved:
            print("累计得分：%d / %d" % (self.total, 25 * len(LEVELS)))

    def do_hint(self):
        if self.solved:
            print("本关已答对，直接 next 吧。")
            return
        lv = self.level
        scores, _ = pagerank(len(lv["pages"]), lv["edges"])
        top = ranking(scores)[0]
        self.used_hint = True
        print("提示：第一名是「%s」。（本关得分封顶 12 分）" % lv["pages"][top])
        print("解说：" + lv["tip"])

    def do_status(self):
        print("关卡：%d/%d  %s" % (self.idx + 1, len(LEVELS), self.level["name"]))
        print("提交次数：%d    用过提示：%s    累计得分：%d / %d"
              % (self.attempts, "是" if self.used_hint else "否",
                 self.total, 25 * len(LEVELS)))

    def do_next(self):
        if not self.solved:
            print("本关还没答对，先 rank 提交一个排名。")
            return
        if self.idx + 1 >= len(LEVELS):
            self.done = True
            full = 25 * len(LEVELS)
            print()
            print("=" * 50)
            print("四关结束！总分 %d / %d。" % (self.total, full))
            if self.total >= 90:
                print("评价：人形爬虫，一眼看穿链接权重。")
            elif self.total >= 70:
                print("评价：SEO 老手，判断基本靠结构。")
            else:
                print("评价：已经摸到门道，重打一遍会快很多。")
            print("=" * 50)
            return
        self.idx += 1
        self.attempts = 0
        self.used_hint = False
        self.solved = False
        self.intro()

    def handle(self, line):
        parts = line.strip().split()
        if not parts:
            return True
        cmd = parts[0].lower()
        if cmd in ("q", "quit", "exit", "退出"):
            print("下次再爬。")
            return False
        if cmd in ("help", "h", "帮助", "?"):
            print(HELP)
            return True
        if cmd in ("view", "v", "看", "结构"):
            self.view()
            return True
        if cmd in ("rank", "r", "排名", "提交"):
            self.do_rank(parts[1:])
            return True
        if cmd in ("hint", "提示"):
            self.do_hint()
            return True
        if cmd in ("status", "s", "状态"):
            self.do_status()
            return True
        if cmd in ("next", "n", "下一关"):
            self.do_next()
            return True
        print("没听懂「%s」，输入 help 看命令表。" % parts[0])
        return True


HELP = """命令表：
  view              查看网页与链接结构
  rank 丙 甲 乙 丁   从高到低提交排名（写全、不重复）
  hint              提示第一名（得分封顶 12）
  status            查看进度与得分
  next              答对后进入下一关
  q                 退出"""


def play():
    print("网页排名侦探 —— 四关，按 PageRank 排网页名次")
    print("规则：网页把自己的分数平均分给它链出去的页面，阻尼系数 0.85。")
    print("输入 help 看命令，输入 q 退出。")
    g = RankGame()
    g.intro()
    while True:
        try:
            line = input("\n> ")
        except (EOFError, KeyboardInterrupt):
            print()
            print("已退出。")
            break
        if not g.handle(line):
            break
        if g.done:
            break


# ---------------------------------------------------------------- 自检
def self_test():
    rep = []

    def t(cond, name):
        rep.append((bool(cond), name))

    # 基础性质
    pr, used = pagerank(2, [(0, 1), (1, 0)])
    t(abs(pr[0] - 0.5) < 1e-9 and abs(pr[1] - 0.5) < 1e-9, "两站互链各得 0.5")
    t(abs(sum(pr) - 1) < 1e-9, "两站分数之和为 1")

    pr, _ = pagerank(3, [(0, 1), (1, 2), (2, 0)])
    t(all(abs(v - 1 / 3) < 1e-9 for v in pr), "三站成环时分数均等")

    pr, _ = pagerank(4, [])
    t(all(abs(v - 0.25) < 1e-9 for v in pr), "全网无链接时平均分配")

    pr, _ = pagerank(4, [(0, 1), (0, 2), (0, 3)], d=0.0)
    t(all(abs(v - 0.25) < 1e-9 for v in pr), "阻尼系数为 0 时退化为平均分配")

    # 星形：中心被所有人链、又链给所有人
    pr, _ = pagerank(4, [(1, 0), (2, 0), (3, 0), (0, 1), (0, 2), (0, 3)])
    t(pr[0] > max(pr[1], pr[2], pr[3]), "星形结构中心页分数最高")
    t(abs(pr[1] - pr[2]) < 1e-9 and abs(pr[2] - pr[3]) < 1e-9, "星形结构外围页分数相同")

    # 悬挂页不会让分数流失
    pr, _ = pagerank(3, [(0, 1), (1, 0)])
    t(abs(sum(pr) - 1) < 1e-9, "存在悬挂页时总分仍为 1")
    t(pr[2] > 0, "悬挂页也分到分数")

    # 收敛
    pr, used = pagerank(6, LEVELS[3]["edges"])
    t(used < MAX_ITER, "六级图在迭代上限内收敛（实际 %d 步）" % used)
    t(abs(sum(pr) - 1) < 1e-9, "六级图分数之和为 1")
    pr2, used2 = pagerank(6, LEVELS[3]["edges"])
    t(pr == pr2 and used == used2, "相同输入结果完全一致")

    # 出链多会稀释自己：同一个页面从 1 条出链变成 2 条，自己的分数下降
    pr_one, _ = pagerank(3, [(0, 1), (1, 0)])
    pr_two, _ = pagerank(3, [(0, 1), (0, 2), (1, 0)])
    t(pr_two[0] < pr_one[0], "出链变多后自身分数下降")
    t(pr_two[1] < pr_one[1], "出链变多后单个受链页分到的份额变小")

    # 各关数据合法
    for lv in LEVELS:
        n = len(lv["pages"])
        t(len(set(lv["pages"])) == n, "「%s」网页名不重复" % lv["name"])
        t(all(0 <= a < n and 0 <= b < n and a != b for a, b in lv["edges"]),
          "「%s」链接端点都在范围内且无自环" % lv["name"])
        scores, _ = pagerank(n, lv["edges"])
        t(abs(sum(scores) - 1) < 1e-9, "「%s」分数之和为 1" % lv["name"])
        gap = min(b - a for a, b in zip(sorted(scores), sorted(scores)[1:]))
        t(gap > 0.005, "「%s」名次之间有可辨差距（最小 %.4f）" % (lv["name"], gap))
        order = ranking(scores)
        t(scores[order[0]] == max(scores), "「%s」排名首位的分数确实是最大值" % lv["name"])
        t(len(set(round(v, 6) for v in scores)) == n, "「%s」无并列名次" % lv["name"])

    # 前两关结构教学点
    sc, _ = pagerank(4, LEVELS[0]["edges"])
    t(ranking(sc)[0] == 0, "第一关甲排第一")
    t(ranking(sc)[-1] == 3, "第一关丁垫底")
    sc, _ = pagerank(5, LEVELS[1]["edges"])
    t(ranking(sc)[0] == 0, "第二关首页甲排第一")
    t(ranking(sc)[-1] == 4, "第二关孤岛戊垫底")

    # 计分
    t(score_for(1, False) == 25, "一次答对 25 分")
    t(score_for(2, False) == 18, "第二次答对 18 分")
    t(score_for(3, False) == 12, "第三次答对 12 分")
    t(score_for(5, False) == 8, "多次之后 8 分")
    t(score_for(1, True) == 12, "用提示封顶 12 分")
    t(score_for(5, True) == 8, "用提示且多次仍是 8 分")
    t(25 * len(LEVELS) == 100, "四关满分 100")

    # 交互流程
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        g = RankGame()
        t(g.level["name"] == "四个小站", "开局是第一关")
        g.handle("view")
        g.handle("rank 甲 乙")
        t(g.attempts == 0, "少写网页不记尝试")
        g.handle("rank 甲 乙 丙 丙")
        t(g.attempts == 0, "重复网页被拒绝")
        g.handle("rank 甲 乙 丙 丁")
        t(g.attempts == 1 and not g.solved, "错误排名记一次尝试且不过关")
        g.handle("hint")
        t(g.used_hint, "hint 生效")
        g.handle("rank 甲 丙 乙 丁")
        t(g.solved and g.total == 12, "答对后按提示封顶得 12 分")
        g.handle("next")
        t(g.idx == 1 and g.attempts == 0 and not g.used_hint, "next 进入下一关并重置")
        g.handle("next")
        t(g.idx == 1, "未答对不能 next")
        t(g.handle("q") is False, "q 触发退出")
        for bad in ["", "乱敲", "rank", "status extra"]:
            t(g.handle(bad) is True, "异常输入不崩溃：%r" % bad)

    ok = sum(1 for c, _ in rep if c)
    for c, name in rep:
        if not c:
            print("FAIL:", name)
    print("%d 项 OK，%d 项 FAIL" % (ok, len(rep) - ok))
    return 0 if ok == len(rep) else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("--check", "--test"):
        sys.exit(self_test())
    play()
