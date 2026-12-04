#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
草原生态 —— 调一调草的生长速度，让羊群和狼群都活下来（纯标准库，python3 直接运行）

【这是什么】
  一个确定性的生态系统小模型。草场有上限，草每个回合都会往上限长，
  长得快慢由你设定的「草再生率」决定；羊吃草、按吃饱程度繁殖或饿死；
  狼吃羊，吃到羊就繁殖，抓不到就饿死。三个变量互相牵制。
  你的任务不是操作，而是「调参」：判断草该长多快，才能养住这一群羊和狼。

【模型规则】（都写死在程序里，可复现）
  每回合依次发生：
    1. 草：G += 草率 × (2000 − G) − 0.8 × 羊数，草量限制在 0..2000
    2. 羊：吃饱程度 g = 草量 / 2000
           羊变化 = 羊 × (0.18 × g − 0.08) − 0.00004 × 羊²
    3. 狼：每只狼每回合最多吃 0.6 只羊，但一回合最多吃掉羊群的 10%
           狼吃到羊的比例记作 fed，狼变化 = 狼 × (0.30 × fed − 0.28)
  同一个参数跑出来结果完全一样，所以可以放心试，也可以手算推演。

【怎么玩】
  运行：python3 2026-12-04_草原生态.py
  三关，每关给出初始羊数、狼数和回合数，你只能调「草率」（也可改初始数量）。
  先用 status 看局面，set 草 0.2 设定草率，run 跑完全程看结果。

【命令表】
  status            查看关卡目标、当前参数与种群
  set 草 0.25       设定草再生率（0.05 ~ 1.00）
  set 羊 120        设定初始羊数（只在第 0 回合可改）
  set 狼 6          设定初始狼数（只在第 0 回合可改）
  step              往前推 10 个回合，观察变化
  run               一路跑到本关结束并结算
  reset             回到开局参数
  next              过关后进入下一关
  help              再看一遍命令
  q                 退出

【计分】
  每关 25 分。达标得 25；两个指标都偏离目标但在 40% 以内得 12；其余得 5。
  三关满分 75。
"""

import sys

K = 2000.0          # 草场上限
EAT = 0.8           # 每只羊每回合吃掉的草量
SHEEP_BIRTH = 0.18  # 羊的繁殖系数
SHEEP_DEATH = 0.08  # 羊的基础死亡率
SHEEP_DENSITY = 0.00004
WOLF_KILL = 0.6     # 每只狼每回合最多捕食羊数
WOLF_CAP = 0.10     # 一回合最多吃掉羊群的 10%
WOLF_BIRTH = 0.30
WOLF_DEATH = 0.28

LEVELS = [
    {
        "name": "退化草场",
        "ticks": 60,
        "sheep": 40,
        "wolves": 0,
        "goal_sheep": (150, 300),
        "goal_wolves": (0, 0),
        "story": "一片没有狼的草场，只有 40 只羊。草太慢，羊吃不饱；草太快，羊群会在几代内翻几倍。",
    },
    {
        "name": "狼来了",
        "ticks": 80,
        "sheep": 120,
        "wolves": 6,
        "goal_sheep": (40, 85),
        "goal_wolves": (5, 13),
        "story": "放进 6 只狼。草多则羊多、羊多则狼多、狼多则羊少——你要找的是那个能转起来的中间值。",
    },
    {
        "name": "大草原",
        "ticks": 100,
        "sheep": 300,
        "wolves": 12,
        "goal_sheep": (70, 115),
        "goal_wolves": (11, 22),
        "story": "300 只羊、12 只狼、100 回合。开局羊太多，草会被吃空；草率必须给得足够高。",
    },
]


# ---------------------------------------------------------------- 模型
class Pasture:
    def __init__(self, r=0.20, sheep=40, wolves=0, ticks=60):
        self.r = r
        self.ticks = ticks
        self.start_sheep = sheep
        self.start_wolves = wolves
        self.reset()

    def reset(self):
        self.tick = 0
        self.grass = K * 0.7
        self.sheep = float(self.start_sheep)
        self.wolves = float(self.start_wolves)
        self.min_sheep = self.sheep
        self.history = [(0, round(self.grass), self.sheep, self.wolves)]

    def step_once(self):
        """推进一步，返回 (tick, 草, 羊, 狼)。"""
        self.grass = min(K, max(0.0, self.grass + self.r * (K - self.grass) - EAT * self.sheep))
        g = self.grass / K
        self.sheep = max(0.0, self.sheep + self.sheep * (SHEEP_BIRTH * g - SHEEP_DEATH)
                         - SHEEP_DENSITY * self.sheep * self.sheep)
        if self.wolves > 0:
            need = WOLF_KILL * self.wolves
            kill = min(WOLF_CAP * self.sheep, need, self.sheep)
            self.sheep -= kill
            fed = kill / need if need > 0 else 0.0
            self.wolves = max(0.0, self.wolves + self.wolves * (WOLF_BIRTH * fed - WOLF_DEATH))
        self.tick += 1
        if self.sheep < self.min_sheep:
            self.min_sheep = self.sheep
        rec = (self.tick, round(self.grass), self.sheep, self.wolves)
        self.history.append(rec)
        return rec

    def advance(self, n):
        out = []
        for _ in range(n):
            if self.tick >= self.ticks:
                break
            out.append(self.step_once())
        return out

    def summary(self):
        return round(self.sheep), round(self.wolves), round(self.grass)


def judge(sheep, wolves, goal_sheep, goal_wolves):
    """返回 (是否达标, 是否接近)。"""
    def inside(v, lo, hi):
        return lo <= v <= hi

    def near(v, lo, hi):
        if lo == 0 and hi == 0:
            return v <= 1
        width = max(hi - lo, 1)
        return (lo - 0.4 * width) <= v <= (hi + 0.4 * width)

    ok = inside(sheep, *goal_sheep) and inside(wolves, *goal_wolves)
    close = near(sheep, *goal_sheep) and near(wolves, *goal_wolves)
    return ok, close


def score_for(ok, close):
    if ok:
        return 25
    if close:
        return 12
    return 5


# ---------------------------------------------------------------- 游戏
class EcoGame:
    def __init__(self):
        self.idx = 0
        self.total = 0
        self.solved = False
        self.done = False
        lv = self.level
        self.sim = Pasture(r=0.20, sheep=lv["sheep"], wolves=lv["wolves"], ticks=lv["ticks"])

    @property
    def level(self):
        return LEVELS[self.idx]

    def intro(self):
        lv = self.level
        print()
        print("=" * 50)
        print("第 %d 关 / 共 %d 关 —— %s（%d 回合）"
              % (self.idx + 1, len(LEVELS), lv["name"], lv["ticks"]))
        print("=" * 50)
        print(lv["story"])
        print("初始：羊 %d 只，狼 %d 只，草 %d / %d"
              % (lv["sheep"], lv["wolves"], round(self.sim.grass), int(K)))
        print("目标：%d 回合后 羊 %d~%d 只，狼 %d~%d 只"
              % (lv["ticks"], lv["goal_sheep"][0], lv["goal_sheep"][1],
                 lv["goal_wolves"][0], lv["goal_wolves"][1]))
        print("默认草率 0.20，可用 set 草 0.25 修改。")

    def status(self):
        lv = self.level
        s, w, g = self.sim.summary()
        print("关卡：%d/%d %s    回合：%d/%d" % (self.idx + 1, len(LEVELS), lv["name"], self.sim.tick, lv["ticks"]))
        print("草率：%.2f    草：%d/%d    羊：%d    狼：%d"
              % (self.sim.r, g, int(K), s, w))
        print("全程最低羊数：%d" % round(self.sim.min_sheep))
        print("目标：羊 %d~%d、狼 %d~%d（第 %d 回合时）"
              % (lv["goal_sheep"][0], lv["goal_sheep"][1],
                 lv["goal_wolves"][0], lv["goal_wolves"][1], lv["ticks"]))
        print("累计得分：%d / %d" % (self.total, 25 * len(LEVELS)))

    def set_param(self, key, value):
        if key in ("草", "r", "草率"):
            if not (0.05 <= value <= 1.0):
                print("草率应在 0.05 ~ 1.00 之间。")
                return
            if self.sim.tick > 0:
                print("已经开跑了，改草率要先 reset。")
                return
            self.sim.r = value
            print("草再生率设为 %.2f。" % value)
            return
        if key in ("羊", "sheep"):
            if self.sim.tick > 0:
                print("已经开跑了，改初始羊数要先 reset。")
                return
            if not (1 <= value <= 2000):
                print("初始羊数应在 1 ~ 2000 之间。")
                return
            self.sim.start_sheep = int(value)
            self.sim.reset()
            print("初始羊数设为 %d（已回到第 0 回合）。" % int(value))
            return
        if key in ("狼", "wolf", "wolves"):
            if self.sim.tick > 0:
                print("已经开跑了，改初始狼数要先 reset。")
                return
            if not (0 <= value <= 500):
                print("初始狼数应在 0 ~ 500 之间。")
                return
            self.sim.start_wolves = int(value)
            self.sim.reset()
            print("初始狼数设为 %d（已回到第 0 回合）。" % int(value))
            return
        print("只能 set 草 / 羊 / 狼。")

    def show_rows(self, rows):
        for t, g, s, w in rows:
            print("  第 %3d 回合  草 %4d  羊 %5d  狼 %4d" % (t, g, round(s), round(w)))

    def do_run(self):
        if self.solved:
            print("本关已达标，输入 next 进入下一关。")
            return
        if self.sim.tick >= self.sim.ticks:
            print("已经跑完了，reset 可以重来。")
            return
        print("开跑：草率 %.2f，剩 %d 回合。" % (self.sim.r, self.sim.ticks - self.sim.tick))
        while self.sim.tick < self.sim.ticks:
            n = min(10, self.sim.ticks - self.sim.tick)
            rows = self.sim.advance(n)
            self.show_rows(rows[-1:])
        self.settle()

    def do_step(self):
        if self.solved:
            print("本关已达标，输入 next 进入下一关。")
            return
        if self.sim.tick >= self.sim.ticks:
            print("已经跑完本关全部回合。")
            return
        rows = self.sim.advance(10)
        self.show_rows(rows)
        if self.sim.tick >= self.sim.ticks:
            self.settle()

    def settle(self):
        lv = self.level
        s, w, g = self.sim.summary()
        ok, close = judge(s, w, lv["goal_sheep"], lv["goal_wolves"])
        got = score_for(ok, close)
        self.total += got
        print("-" * 50)
        print("第 %d 回合结算：羊 %d 只，狼 %d 只，草 %d。" % (lv["ticks"], s, w, g))
        print("目标：羊 %d~%d、狼 %d~%d" % (lv["goal_sheep"] + lv["goal_wolves"]))
        if ok:
            print("达标！本关 %d 分。" % got)
            self.solved = True
        else:
            why = []
            if not (lv["goal_sheep"][0] <= s <= lv["goal_sheep"][1]):
                why.append("羊" + ("太少" if s < lv["goal_sheep"][0] else "太多"))
            if not (lv["goal_wolves"][0] <= w <= lv["goal_wolves"][1]):
                why.append("狼" + ("太少" if w < lv["goal_wolves"][0] else "太多"))
            print("没达标：%s。本关 %d 分。" % ("、".join(why), got))
            if close:
                print("差得不多，微调草率再试一次（reset 回到开局）。")
            else:
                print("差得比较远：草率太高会养出过量的羊再被狼吃崩，太低则羊先饿死。")
        print("累计得分：%d / %d" % (self.total, 25 * len(LEVELS)))
        if ok:
            print("输入 next 进入下一关。")

    def do_next(self):
        if not self.solved:
            print("本关还没达标，先调参跑一跑。")
            return
        if self.idx + 1 >= len(LEVELS):
            self.done = True
            full = 25 * len(LEVELS)
            print()
            print("=" * 50)
            print("三关全部完成！总分 %d / %d。" % (self.total, full))
            if self.total >= 70:
                print("评价：生态学家，一调就准。")
            elif self.total >= 55:
                print("评价：牧场主，草情摸得很清楚。")
            else:
                print("评价：草场活下来了，下次可以少走点弯路。")
            print("=" * 50)
            return
        self.idx += 1
        self.solved = False
        lv = self.level
        self.sim = Pasture(r=0.20, sheep=lv["sheep"], wolves=lv["wolves"], ticks=lv["ticks"])
        self.intro()

    def handle(self, line):
        parts = line.strip().split()
        if not parts:
            return True
        cmd = parts[0].lower()
        if cmd in ("q", "quit", "exit", "退出"):
            print("牧场下次再见。")
            return False
        if cmd in ("help", "h", "帮助", "?"):
            print(HELP)
            return True
        if cmd in ("status", "s", "状态"):
            self.status()
            return True
        if cmd in ("run", "跑", "开始"):
            self.do_run()
            return True
        if cmd in ("step", "步"):
            self.do_step()
            return True
        if cmd in ("reset", "重来"):
            self.sim.reset()
            print("已回到第 0 回合（草率 %.2f 保留）。" % self.sim.r)
            return True
        if cmd in ("next", "n", "下一关"):
            self.do_next()
            return True
        if cmd in ("set", "设"):
            if len(parts) != 3:
                print("用法：set 草 0.25 / set 羊 120 / set 狼 6")
                return True
            try:
                val = float(parts[2])
            except ValueError:
                print("数值要是数字，例如 set 草 0.25")
                return True
            self.set_param(parts[1], val)
            return True
        print("没听懂「%s」，输入 help 看命令表。" % parts[0])
        return True


HELP = """命令表：
  status          查看关卡目标与当前种群
  set 草 0.25     设定草再生率（0.05~1.00）
  set 羊 120      设定初始羊数（仅第 0 回合）
  set 狼 6        设定初始狼数（仅第 0 回合）
  step            推进 10 回合
  run             跑到本关结束并结算
  reset           回到开局
  next            过关后进入下一关
  q               退出"""


def play():
    print("草原生态 —— 三关调参，让羊和狼都活下来")
    print("输入 help 看命令，输入 q 退出。")
    g = EcoGame()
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

    # 模型约束
    p = Pasture(r=0.5, sheep=40, wolves=0, ticks=60)
    for _ in range(60):
        _, g, s, w = p.step_once()
        if not (0 <= g <= K):
            t(False, "草量越界")
            break
        if s < 0 or w < 0:
            t(False, "种群出现负数")
            break
    else:
        t(True, "60 回合草量与种群始终非负且不超上限")

    p = Pasture(r=0.2, sheep=40, wolves=0, ticks=60)
    p.advance(60)
    s1, w1, g1 = p.summary()
    q = Pasture(r=0.2, sheep=40, wolves=0, ticks=60)
    q.advance(60)
    t((s1, w1, g1) == q.summary(), "同参数结果完全可复现")
    t(w1 == 0, "没有狼就不会凭空出现狼")
    t(s1 > 40, "草率 0.2 时无狼羊群增长")
    t(p.tick == 60, "advance 到回合上限即停")
    t(len(p.history) == 61, "历史含第 0 回合共 61 条")

    p = Pasture(r=0.05, sheep=1000, wolves=0, ticks=40)
    p.advance(40)
    t(p.summary()[0] < 1000, "草率过低时羊群下降")

    p = Pasture(r=0.9, sheep=10, wolves=0, ticks=40)
    p.advance(40)
    t(p.summary()[0] > 10, "草率充足时小群恢复")

    # 无穷大草率也不会让草爆表
    p = Pasture(r=1.0, sheep=0, wolves=0, ticks=5)
    p.advance(5)
    t(p.summary()[2] <= K, "草量封顶 2000")

    # 三关可行性：每关至少存在 3 个可行草率
    for lv in LEVELS:
        feas = []
        for i in range(5, 101):
            r = i / 100.0
            p = Pasture(r=r, sheep=lv["sheep"], wolves=lv["wolves"], ticks=lv["ticks"])
            p.advance(lv["ticks"])
            s, w, _ = p.summary()
            if judge(s, w, lv["goal_sheep"], lv["goal_wolves"])[0]:
                feas.append(r)
        t(len(feas) >= 3, "「%s」存在至少 3 个可行草率（实得 %d）" % (lv["name"], len(feas)))
        t(lv["goal_sheep"][0] < lv["goal_sheep"][1], "「%s」羊的目标区间合法" % lv["name"])
        t(lv["ticks"] >= 40, "「%s」回合数够观察" % lv["name"])

    # 判定与计分
    t(judge(200, 0, (150, 300), (0, 0)) == (True, True), "落在区间判达标")
    t(judge(100, 0, (150, 300), (0, 0))[0] is False, "偏离区间判不达标")
    t(judge(140, 0, (150, 300), (0, 0))[1] is True, "轻微偏离算接近")
    t(judge(10, 0, (150, 300), (0, 0))[1] is False, "大幅偏离不算接近")
    t(score_for(True, True) == 25, "达标 25 分")
    t(score_for(False, True) == 12, "接近 12 分")
    t(score_for(False, False) == 5, "偏离 5 分")
    t(25 * len(LEVELS) == 75, "三关满分 75")
    t([lv["name"] for lv in LEVELS] == ["退化草场", "狼来了", "大草原"], "关卡顺序固定")

    # 交互流程
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        g = EcoGame()
        g.handle("set 草 0.2")
        t(abs(g.sim.r - 0.2) < 1e-9, "set 草 生效")
        g.handle("set 草 2")
        t(abs(g.sim.r - 0.2) < 1e-9, "草率越界被拒绝")
        g.handle("set 羊 50")
        t(g.sim.start_sheep == 50 and g.sim.tick == 0, "set 羊 生效并复位")
        g.handle("set 狼 0")
        t(g.sim.start_wolves == 0, "set 狼 生效")
        g.handle("step")
        t(g.sim.tick == 10, "step 推进 10 回合")
        g.handle("set 草 0.5")
        t(abs(g.sim.r - 0.2) < 1e-9, "开跑后禁止改草率")
        g.handle("reset")
        t(g.sim.tick == 0, "reset 回到第 0 回合")
        g.handle("set 草 0.05")
        g.handle("run")
        t(g.sim.tick == g.sim.ticks, "run 跑满全部回合")
        t(g.total in (5, 12, 25), "run 后给出分数")
        t(g.solved is False and g.total == 5, "草率过低时本关不达标、只得 5 分")
        g.handle("next")
        if not g.solved:
            t(g.idx == 0, "未达标不能进下一关")
        t(g.handle("q") is False, "q 触发退出")
        for bad in ["", "乱敲", "set", "set 草 abc", "set 天气 3"]:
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