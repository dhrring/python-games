#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一致性哈希工地 —— 把 1000 个缓存 key 分到几台机器上，然后下线机器、加虚拟节点，看谁要搬家。

背景
    取模哈希（hash(key) % 机器数）扩容或下线一台机器时，几乎所有 key 都要重算归属，
    缓存集体失效。一致性哈希把机器摆到一个 0~999999 的圆环上，key 顺时针找最近的机器，
    于是下线一台机器，只影响它原本负责的那一段弧。

玩法
    三关，每关 25 分，满分 75：
      第 1 关  4 台机器、每台 20 个虚拟节点。先预测「下线 D 有多少 key 搬家」，再实际删一次。
      第 2 关  用「布 <V>」调虚拟节点数量，把 4 台机器的负载极差压到 10% 以内。
      第 3 关  5 台机器、每台 10 个虚拟节点。预测连删 C、E 之后的累计迁移率（百分比）。

命令
    布 <V>      重建圆环，每台机器放 V 个虚拟节点（仅第 2 关可调）
    删 <节点>   下线一台机器，打印搬家的 key 数量
    查          查看各节点负载、极差
    预 <数值>   提交预测（第 1 关填条数，第 3 关填百分比）
    比          打印同一场景下取模哈希的迁移情况
    提示        给一点思路（每关最多 3 次）
    状态        查看关卡与得分
    下一关      过关后进入下一关
    帮助        重看命令表
    退出        离开

运行
    python3 2026-12-09_一致性哈希工地.py
    python3 2026-12-09_一致性哈希工地.py --check    # 跑自检
"""

import sys
import bisect
import hashlib

RING = 1_000_000
KEY_COUNT = 1000


def h(text):
    """把任意字符串压到圆环坐标上（md5 前 12 位十六进制）。"""
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:12], 16) % RING


def make_keys(n=KEY_COUNT):
    return ["user:{}".format(i).rjust(9, "0") for i in range(n)]


class Ring:
    """一致性哈希圆环。"""

    def __init__(self, nodes, vnodes):
        self.nodes = list(nodes)
        self.vnodes = int(vnodes)
        taken = {}
        for n in self.nodes:
            for i in range(self.vnodes):
                p = h("{}#{}".format(n, i))
                while p in taken:          # 哈希撞点时顺延一格
                    p = (p + 1) % RING
                taken[p] = n
        self.pairs = sorted(taken.items())
        self.positions = [p for p, _ in self.pairs]

    def owner(self, key):
        p = h(key)
        i = bisect.bisect_left(self.positions, p)
        if i == len(self.positions):
            i = 0
        return self.pairs[i][1]


def assign(ring, keys):
    return {k: ring.owner(k) for k in keys}


def load(mapping, nodes):
    cnt = {n: 0 for n in nodes}
    for n in mapping.values():
        cnt[n] += 1
    return cnt


def spread(cnt, total):
    """负载极差占总量的比例。"""
    vals = sorted(cnt.values())
    return (vals[-1] - vals[0]) / float(total)


def modhash_assign(keys, nodes):
    """对照组：取模哈希，机器数一变就全盘重排。"""
    m = len(nodes)
    return {k: nodes[h(k) % m] for k in keys}


def migrate(old_map, new_map):
    """仍在职的 key 里，归属发生变化的条数。"""
    return sum(1 for k, v in old_map.items() if new_map.get(k) != v)


def migrate_rate(old_map, new_map):
    return migrate(old_map, new_map) / float(len(old_map))


# ---------------------------------------------------------------- 关卡数据

L1_VNODES = 20
L2_NODES = ["北", "上", "广", "深"]
L2_TARGET = 0.10
L3_VNODES = 10


def level1_data():
    nodes = ["A", "B", "C", "D"]
    keys = make_keys()
    before = assign(Ring(nodes, L1_VNODES), keys)
    after = assign(Ring(["A", "B", "C"], L1_VNODES), keys)
    return nodes, keys, before, after


def level3_data():
    nodes = ["A", "B", "C", "D", "E"]
    keys = make_keys()
    base = assign(Ring(nodes, L3_VNODES), keys)
    mid = assign(Ring(["A", "B", "D", "E"], L3_VNODES), keys)
    end = assign(Ring(["A", "B", "D"], L3_VNODES), keys)
    return nodes, keys, base, mid, end


def best_vnodes(nodes, keys, target=L2_TARGET, limit=200):
    """参考解：从小到大找第一个达标的虚拟节点数。"""
    for v in (1, 2, 4, 8, 16, 32, 64, 128, 200):
        if v > limit:
            break
        sp = spread(load(assign(Ring(nodes, v), keys), nodes), len(keys))
        if sp <= target:
            return v, sp
    return None, None


# ---------------------------------------------------------------- 游戏主体

HELP = """命令表
  布 <V>      重建圆环，每台机器 V 个虚拟节点（第 2 关可调，V 取 1~200）
  删 <节点>   下线一台机器，打印搬家的 key 数量
  查          查看各节点负载与极差
  预 <数值>   提交预测（第 1 关：搬家条数；第 3 关：迁移百分比）
  比          打印取模哈希在同一场景下的迁移情况
  提示        给一点思路（每关最多 3 次）
  状态 / 下一关 / 帮助 / 退出"""

WHY = """为什么下线一台机器，取模哈希就全军覆没？
    取模哈希的归属是 hash(key) % 4。机器数从 4 变 3，分母一变，
    几乎每条 key 的余数都变，理论上要搬 3/4。
    一致性哈希只在圆环上摘掉这台机器的虚拟节点，
    原本落在它那几段弧上的 key 顺时针交给下一台机器，其余 key 不动。
    4 台均分圆环，所以搬家量大致是 1/4。"""

INTRO1 = """
【第 1 关 · 摘一台机器】
圆环上有 A、B、C、D 四台机器，每台 20 个虚拟节点，1000 条 key 已分配完毕。
现在要下线 D。先别动手，想一想：四台均分圆环，摘掉一台，
大约有多少条 key 需要搬到别的机器？用「预 <条数>」交卷，再「删 D」验证。"""

INTRO2 = """
【第 2 关 · 虚拟节点】
只有 1 个虚拟节点时，四段弧长短不一，某台机器会明显吃亏。
给每台机器多摆几个虚拟节点，它的弧会被打散到圆环各处，负载就均匀了。
用「布 <V>」试 V，用「查」看极差，压到 10% 以内算过。"""

INTRO3 = """
【第 3 关 · 连续下线】
五台机器、每台 10 个虚拟节点。先下线 C，再下线 E。
两次都要从当前圆环上摘，不是从最初状态摘。
累计迁移率 = 与最初相比换了主人的 key 占比。用「预 <百分比>」交卷。"""


class Game:
    def __init__(self):
        self.level = 1
        self.scores = {1: 0, 2: 0, 3: 0}
        self.hints = {1: 0, 2: 0, 3: 0}
        self.finished = {1: False, 2: False, 3: False}
        self.l1_pred = None
        self.l1_done = False
        self.l2_attempts = 0
        self.l3_pred = None
        self.l3_deleted = []
        self.quit = False
        # 第 1 关现场
        self.l1_nodes, self.l1_keys, self.l1_before, self.l1_after = level1_data()
        # 第 2 关现场
        self.l2_nodes = list(L2_NODES)
        self.l2_keys = make_keys()
        self.l2_v = 1
        self.l2_ring = Ring(self.l2_nodes, 1)
        # 第 3 关现场
        self.l3_nodes, self.l3_keys, self.l3_base, self.l3_mid, self.l3_end = level3_data()

    # -------------------------------------------------- 内部
    def truth1(self):
        return migrate(self.l1_before, self.l1_after)

    def truth3(self):
        return migrate_rate(self.l3_base, self.l3_end) * 100

    def l2_spread(self):
        return spread(load(assign(self.l2_ring, self.l2_keys), self.l2_nodes), len(self.l2_keys))

    def status_text(self):
        lines = ["第 {} 关 / 共 3 关，累计 {} / 75 分".format(self.level, sum(self.scores.values()))]
        if self.level == 1:
            lines.append("四台机器 A B C D，各 20 个虚拟节点，1000 条 key。目标：预测下线 D 的搬家条数（±35 条算对）。")
        elif self.level == 2:
            lines.append("四台机器 {}，1000 条 key。目标：用「布 <V>」把负载极差压到 10% 以内。当前 V={}，极差 {:.1f}%。"
                         .format(" ".join(self.l2_nodes), self.l2_v, 100 * self.l2_spread()))
        else:
            lines.append("五台机器 A~E，各 10 个虚拟节点。目标：预测连删 C、E 后的累计迁移率（±6 个百分点算对）。已删：{}"
                         .format("、".join(self.l3_deleted) if self.l3_deleted else "无"))
        return "\n".join(lines)

    def level_intro(self):
        print([INTRO1, INTRO2, INTRO3][self.level - 1])

    # -------------------------------------------------- 命令
    def do_bu(self, arg):
        if self.level != 2:
            print("「布」只在第 2 关有用。")
            return
        try:
            v = int(arg)
        except ValueError:
            print("用法：布 <虚拟节点数>，例如 布 16")
            return
        if not 1 <= v <= 200:
            print("虚拟节点数请取 1~200。")
            return
        self.l2_v = v
        self.l2_ring = Ring(self.l2_nodes, v)
        self.l2_attempts += 1
        cnt = load(assign(self.l2_ring, self.l2_keys), self.l2_nodes)
        print("已布 {} 个虚拟节点。负载：{}".format(
            v, "，".join("{}={}".format(n, cnt[n]) for n in self.l2_nodes)))
        sp = spread(cnt, len(self.l2_keys))
        print("极差 {:.1f}%{}".format(100 * sp, "，达标！" if sp <= L2_TARGET else "，还差一点。"))
        if sp <= L2_TARGET and not self.finished[2]:
            self.scores[2] = max(5, 25 - 4 * (self.l2_attempts - 1))
            self.finished[2] = True
            print("第 2 关通过，得分 {} / 25（共试了 {} 次）。输入「下一关」继续。".format(
                self.scores[2], self.l2_attempts))

    def do_del(self, arg):
        node = arg.strip()
        if self.level == 1:
            if node.upper() != "D":
                print("第 1 关只需要下线 D。")
                return
            if self.l1_done:
                print("D 已经下线了。")
                return
            self.l1_done = True
            n = self.truth1()
            print("下线 D：{} 条 key 换了主人（约 {:.1f}%）。".format(n, 100.0 * n / len(self.l1_before)))
            if self.l1_pred is None:
                print("还没交预测。用「预 <条数>」补一个。")
            else:
                self.grade1()
        elif self.level == 2:
            print("第 2 关不下线，只调虚拟节点数。")
        else:
            node = node.upper()
            if node not in ("C", "E"):
                print("第 3 关按顺序下线 C、E。")
                return
            if node in self.l3_deleted:
                print("{} 已经下线了。".format(node))
                return
            if node == "E" and "C" not in self.l3_deleted:
                print("先下线 C，再下线 E。")
                return
            self.l3_deleted.append(node)
            cur = self.l3_mid if node == "C" else self.l3_end
            print("下线 {} 完成，当前累计迁移率 {:.1f}%（相对最初）。".format(
                node, migrate_rate(self.l3_base, cur) * 100))
            if len(self.l3_deleted) == 2:
                if self.l3_pred is None:
                    print("还没交预测。用「预 <百分比>」补一个。")
                else:
                    self.grade3()

    def do_pred(self, arg):
        try:
            val = float(arg)
        except ValueError:
            print("用法：预 <数值>")
            return
        if self.level == 1:
            self.l1_pred = val
            print("已记下预测：{} 条。现在可以「删 D」验证。".format(int(val)))
            if self.l1_done:
                self.grade1()
        elif self.level == 2:
            print("第 2 关不用预测，用「布」和「查」就行。")
        else:
            self.l3_pred = val
            print("已记下预测：{:.1f}%。".format(val))
            if len(self.l3_deleted) == 2:
                self.grade3()

    def grade1(self):
        if self.finished[1]:
            return
        truth = self.truth1()
        err = abs(self.l1_pred - truth)
        tol = 35.0
        pts = 25 if err <= tol else max(5, 25 - 5 * int(err // tol))
        self.scores[1] = pts
        self.finished[1] = True
        print("答案：{} 条（{:.1f}%，理论上是 1/4，实际略高）。你的预测 {} 条，偏差 {:.0f} 条 → 第 1 关 {} / 25 分。"
              .format(truth, 100.0 * truth / len(self.l1_before), int(self.l1_pred), err, pts))
        print("「比」能看到取模哈希在同一场景下有多惨。输入「下一关」继续。")

    def grade3(self):
        if self.finished[3]:
            return
        truth = self.truth3()
        err = abs(self.l3_pred - truth)
        tol = 6.0
        pts = 25 if err <= tol else max(5, 25 - 5 * int(err // tol))
        self.scores[3] = pts
        self.finished[3] = True
        print("答案：累计迁移率 {:.1f}%。你的预测 {:.1f}%，偏差 {:.1f} 个百分点 → 第 3 关 {} / 25 分。"
              .format(truth, self.l3_pred, err, pts))
        print("两刀各自摘走约 1/5，累计自然比单次大，但不是简单相加——第一次删完，圆环已经被重新切过了。")

    def do_cha(self):
        if self.level == 2:
            cnt = load(assign(self.l2_ring, self.l2_keys), self.l2_nodes)
            for n in self.l2_nodes:
                print("  {}  {:>4} 条  {:>5.1f}%".format(n, cnt[n], 100.0 * cnt[n] / len(self.l2_keys)))
            print("极差 {:.1f}%（目标 ≤ 10%）".format(100 * self.l2_spread()))
        elif self.level == 1:
            cnt = load(self.l1_before, self.l1_nodes)
            for n in self.l1_nodes:
                print("  {}  {:>4} 条  {:>5.1f}%".format(n, cnt[n], 100.0 * cnt[n] / len(self.l1_keys)))
            print("极差 {:.1f}%（20 个虚拟节点时已经比较均匀）".format(100 * spread(cnt, len(self.l1_keys))))
        else:
            cur = self.l3_end if len(self.l3_deleted) == 2 else (self.l3_mid if self.l3_deleted else self.l3_base)
            live = [n for n in self.l3_nodes if n not in self.l3_deleted]
            cnt = {n: 0 for n in live}
            for v in cur.values():
                cnt[v] += 1
            for n in live:
                print("  {}  {:>4} 条  {:>5.1f}%".format(n, cnt[n], 100.0 * cnt[n] / len(self.l3_keys)))

    def do_bi(self):
        if self.level == 1:
            old = modhash_assign(self.l1_keys, self.l1_nodes)
            new = modhash_assign(self.l1_keys, ["A", "B", "C"])
            print("取模哈希：4 → 3 台，{} 条 key 重算（{:.1f}%）。".format(
                migrate(old, new), 100.0 * migrate_rate(old, new)))
            print("一致性哈希：{} 条（{:.1f}%）。差距就是「缓存集体失效」和「只失效一小段」的区别。".format(
                self.truth1(), 100.0 * self.truth1() / len(self.l1_before)))
        elif self.level == 3:
            old = modhash_assign(self.l3_keys, self.l3_nodes)
            new = modhash_assign(self.l3_keys, ["A", "B", "D"])
            print("取模哈希：5 → 3 台，{} 条 key 重算（{:.1f}%）。".format(
                migrate(old, new), 100.0 * migrate_rate(old, new)))
            print("一致性哈希：{:.1f}%。".format(self.truth3()))
        else:
            print("这一关的对比看「查」更直观：极差就是均匀性。")

    def do_hint(self):
        lv = self.level
        if self.hints[lv] >= 3:
            print("这一关的提示用完了。")
            return
        self.hints[lv] += 1
        if lv == 1:
            print("提示：四台均分圆环，摘 1 台 → 它那段弧上的 key 搬走，1000 条里大约四分之一，250 上下。")
        elif lv == 2:
            v, sp = best_vnodes(self.l2_nodes, self.l2_keys)
            print("提示：从 1 开始翻倍往上试。V={} 左右极差就降到 {:.1f}%。".format(v, 100 * sp))
        else:
            print("提示：先删 C 大约搬走 20%，再从四台的圆环里摘 E，又搬走剩余里约四分之一。")

    def do_next(self):
        if not self.finished[self.level]:
            print("这一关还没过。")
            return
        if self.level == 3:
            print("三关都过了，总分 {} / 75。按「退出」收工。".format(sum(self.scores.values())))
            return
        self.level += 1
        self.level_intro()

    # -------------------------------------------------- 主循环
    def run(self):
        print(__doc__.split("运行")[0].strip())
        print("\n" + HELP)
        self.level_intro()
        while not self.quit:
            try:
                raw = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                break
            if not raw:
                continue
            parts = raw.split()
            cmd, arg = parts[0], " ".join(parts[1:])
            if cmd in ("退出", "q", "quit", "exit"):
                self.quit = True
                print("收工。今日总分 {} / 75。".format(sum(self.scores.values())))
            elif cmd in ("帮助", "help", "?"):
                print(HELP)
            elif cmd == "状态":
                print(self.status_text())
            elif cmd == "布":
                self.do_bu(arg)
            elif cmd == "删":
                self.do_del(arg)
            elif cmd == "查":
                self.do_cha()
            elif cmd == "预":
                self.do_pred(arg)
            elif cmd == "比":
                self.do_bi()
            elif cmd in ("提示", "hint"):
                self.do_hint()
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

    keys = make_keys()
    nodes = ["A", "B", "C", "D"]
    r = Ring(nodes, 1)
    t("圆环点数 = 4 × 1", len(r.pairs) == 4)
    t("坐标全部落在 0~999999", all(0 <= p < RING for p, _ in r.pairs))
    t("同一 key 归属稳定", r.owner(keys[1]) == Ring(nodes, 1).owner(keys[1]))
    t("归属一定是现有节点", all(r.owner(k) in nodes for k in keys))

    cnt = load(assign(r, keys), nodes)
    t("1000 条 key 全部有主", sum(cnt.values()) == 1000)

    # 虚拟节点越多越均匀
    t("V=1 极差 > 20%", spread(cnt, len(keys)) > 0.20)
    t("V=16 极差 ≤ 20%", spread(load(assign(Ring(nodes, 16), keys), nodes), len(keys)) <= 0.20)
    t("V=64 极差 ≤ 10%", spread(load(assign(Ring(nodes, 64), keys), nodes), len(keys)) <= 0.10)
    v_best, sp_best = best_vnodes(L2_NODES, keys)
    t("第 2 关参考解存在且达标", v_best is not None and sp_best <= L2_TARGET)
    t("第 2 关参考解 V 不是 1（有挑战）", v_best is not None and v_best > 4)

    # 下线一台只搬约四分之一
    l1n, l1k, before, after = level1_data()
    n1 = migrate(before, after)
    t("删 D 后只剩 3 台", set(after.values()) == {"A", "B", "C"})
    t("删 D 搬家数在 200~350 之间", 200 <= n1 <= 350)
    t("删 D 迁移率 20%~35%", 0.20 <= migrate_rate(before, after) <= 0.35)

    # 取模哈希同样场景几乎全搬
    t("取模哈希迁移率 > 60%",
      migrate_rate(modhash_assign(keys, l1n), modhash_assign(keys, ["A", "B", "C"])) > 0.60)

    # 加一台机器：一致性哈希只搬约 1/5
    t("加 E 后迁移率 < 35%",
      migrate_rate(assign(Ring(nodes, L1_VNODES), keys), assign(Ring(["A", "B", "C", "D", "E"], L1_VNODES), keys)) < 0.35)

    # 第 3 关
    l3n, l3k, base, mid, end = level3_data()
    r1 = migrate_rate(base, mid)
    r2 = migrate_rate(base, end)
    t("删 C 迁移率 10%~40%", 0.10 <= r1 <= 0.40)
    t("再删 E 累计迁移率 30%~70%", 0.30 <= r2 <= 0.70)
    t("累计迁移率大于单次", r2 > r1)

    # 计分逻辑
    g = Game()
    g.l1_pred = float(g.truth1())
    g.l1_done = True
    g.grade1()
    t("预测命中拿满分", g.scores[1] == 25)

    g2 = Game()
    g2.l1_pred = float(g2.truth1()) + 90
    g2.l1_done = True
    g2.grade1()
    t("预测大偏不满分但保底 5", g2.scores[1] < 25 and g2.scores[1] >= 5)

    import io
    import contextlib

    g3 = Game()
    g3.level = 3
    g3.l3_deleted = ["C", "E"]
    g3.l3_pred = g3.truth3()
    with contextlib.redirect_stdout(io.StringIO()):
        g3.grade3()
    t("第 3 关预测命中满分", g3.scores[3] == 25)

    g4 = Game()
    g4.level = 3
    g4.l3_deleted = ["C", "E"]
    g4.l3_pred = g4.truth3() + 20
    with contextlib.redirect_stdout(io.StringIO()):
        g4.grade3()
    t("第 3 关偏太多不满分", g4.scores[3] < 25)

    print("自检完成：{} 项 OK，{} 项 FAIL".format(ok, len(fail)))
    for f in fail:
        print("  FAIL:", f)
    return 0 if not fail else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    Game().run()
