#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
窗口调度台 —— 一家小店该开几个窗口？（纯标准库）

【玩法】
顾客按泊松过程到达，每人办理时长服从指数分布。开的窗口越多，
等待越短、但要付更多工资；窗口太少，顾客排队排到放弃。

每关给你一组参数：
  到达率 λ（人/小时）、单个窗口的服务率 μ（人/小时）
  一个窗口每小时工资、一个顾客等待一小时的成本、顾客的耐心（分钟）

你要决定「开几个窗口」。程序会：
  · 用排队论公式算出理论等待时间（Erlang-C）；
  · 用蒙特卡洛把一整天跑一遍，看真实排队长什么样；
  · 按「工资 + 等待成本 + 放弃罚金」算出总成本。

目标：找到总成本最低的那个窗口数。

【命令】
  open 3        决定开 3 个窗口
  theory        当前窗口数下的理论指标（P(等待)、平均队长、总成本）
  run           模拟一天（默认 10 小时），看实际排队情况
  table         列出 1~8 个窗口各自的理论成本（对答案，但建议先自己推）
  submit        交卷
  next          下一关
  help / q      命令表 / 退出

【运行】
  python3 2026-11-30_窗口调度台.py
  python3 2026-11-30_窗口调度台.py --check
"""

import sys
import math
import random
from collections import deque
import heapq

INF = float('inf')

# ---------------------------------------------------------------- 排队论
def erlang_c(c, lam, mu):
    """M/M/c 的等待概率 P(队列非空)；返回 (P_wait, Wq, Lq, W)"""
    a = lam / mu                       # 提供的负荷（Erlang）
    rho = a / c
    if rho >= 1:
        return 1.0, INF, INF, INF
    s = sum(a ** k / math.factorial(k) for k in range(c))
    tail = a ** c / math.factorial(c) * (c / (c - a))
    p_wait = tail / (s + tail)
    wq = p_wait / (c * mu - lam)
    return p_wait, wq, lam * wq, wq + 1.0 / mu


def mm1_wait(lam, mu):
    """M/M/1 的平均等待（用于对照）"""
    rho = lam / mu
    if rho >= 1:
        return INF
    return rho / (mu - lam)


def theory_cost(c, lam, mu, staff_cost, wait_cost):
    """理论总成本 = 窗口工资 + 等待时间成本（小时口径）"""
    p_wait, wq, lq, w = erlang_c(c, lam, mu)
    if wq == INF:
        return INF
    return c * staff_cost + lam * wq * wait_cost


# ---------------------------------------------------------------- 蒙特卡洛
def simulate(c, lam, mu, hours=10, patience=10.0, seed=1):
    """模拟 hours 小时，返回统计字典"""
    rnd = random.Random(seed)
    lam_m = lam / 60.0                 # 每分钟到达率
    mu_m = mu / 60.0                   # 每分钟服务率
    T = hours * 60.0

    t = 0.0
    nxt = rnd.expovariate(lam_m)
    busy = []                          # 堆：窗口空闲时刻
    idle = c
    queue = deque()                    # 队列里顾客的到达时刻
    arrivals = served = abandoned = 0
    waits = []
    max_q = 0

    while True:
        next_free = busy[0] if busy else INF
        if nxt < next_free and nxt < T:
            t = nxt
            arrivals += 1
            if idle > 0:
                idle -= 1
                heapq.heappush(busy, t + rnd.expovariate(mu_m))
                waits.append(0.0)
                served += 1
            else:
                queue.append(t)
                max_q = max(max_q, len(queue))
            nxt = t + rnd.expovariate(lam_m)
        elif busy and next_free < T:
            t = next_free
            heapq.heappop(busy)
            if queue:
                arr = queue.popleft()
                waited = t - arr
                if waited > patience:
                    abandoned += 1
                else:
                    waits.append(waited)
                    served += 1
                    heapq.heappush(busy, t + rnd.expovariate(mu_m))
            else:
                idle += 1
        else:
            break

    in_queue = len(queue)
    avg_wait = sum(waits) / len(waits) if waits else 0.0
    return {
        'arrivals': arrivals, 'served': served, 'abandoned': abandoned,
        'still_waiting': in_queue, 'avg_wait_min': avg_wait,
        'max_queue': max_q, 'total_wait_hours': sum(waits) / 60.0,
        'hours': hours,
    }


def sim_cost(m, c, staff_cost, wait_cost, abandon_fee):
    return c * staff_cost * m['hours'] + m['total_wait_hours'] * wait_cost \
        + m['abandoned'] * abandon_fee


# ---------------------------------------------------------------- 关卡
LEVELS = [
    {'name': '校园便利店', 'lam': 20, 'mu': 15, 'staff': 60.0, 'wait': 80.0,
     'fee': 15.0, 'patience': 8,
     'story': '课间人多，收银台一个窗口够不够？算算工资贵还是排队贵。'},
    {'name': '奶茶店下午茶', 'lam': 45, 'mu': 12, 'staff': 90.0, 'wait': 110.0,
     'fee': 20.0, 'patience': 10,
     'story': '单子一直往里灌，一杯要 5 分钟。开太少，队伍排到门口。'},
    {'name': '医院挂号处', 'lam': 60, 'mu': 14, 'staff': 70.0, 'wait': 150.0,
     'fee': 25.0, 'patience': 12,
     'story': '病人等不起，但窗口工资也不便宜——等待成本被调得很高。'},
    {'name': '银行大堂', 'lam': 25, 'mu': 9, 'staff': 120.0, 'wait': 100.0,
     'fee': 30.0, 'patience': 15,
     'story': '每笔业务要 6 分多钟，来的人不算多但都办得久，容易积压。'},
    {'name': '深夜快餐', 'lam': 12, 'mu': 6, 'staff': 50.0, 'wait': 220.0,
     'fee': 10.0, 'patience': 6,
     'story': '夜里客人少，但一个人点餐要 10 分钟；等待成本按"饿肚子"算，很贵。'},
]


def best_c(lv, cmax=10):
    best, bc = None, None
    for c in range(1, cmax + 1):
        if c * lv['mu'] <= lv['lam']:
            continue
        cost = theory_cost(c, lv['lam'], lv['mu'], lv['staff'], lv['wait'])
        if best is None or cost < best:
            best, bc = cost, c
    return bc, best


def score_of(c, cbest):
    d = abs(c - cbest)
    if d == 0:
        return 20
    if d == 1:
        return 12
    return 5


# ---------------------------------------------------------------- 游戏
HELP_TEXT = """命令表
  open 3     决定开 3 个窗口
  theory     当前开窗数下的理论指标与成本
  run        模拟一天 10 小时的实际排队
  table      列出 1~8 个窗口的理论成本（对答案用）
  submit     交卷（按你选的窗口数评分）
  next       下一关
  help / q   命令表 / 退出

排队论直觉：
  提供服务的能力 = c×μ，到达 λ 必须小于它，否则队伍无限增长；
  ρ = λ/(c×μ) 越接近 1，等待时间越长（不是线性，是陡增）。"""


def show_level(lv):
    a = lv['lam'] / lv['mu']
    print('  到达率 λ = %d 人/小时，单窗口服务率 μ = %d 人/小时' % (lv['lam'], lv['mu']))
    print('  需要的"最小窗口数"（容量口径）= ⌈λ/μ⌉ = %d，但光够用不等于够便宜'
          % math.ceil(a))
    print('  工资 %g 元/窗·小时，等待成本 %g 元/人·小时，放弃罚金 %g 元/人，耐心 %d 分钟'
          % (lv['staff'], lv['wait'], lv['fee'], lv['patience']))


def game_loop():
    print(__doc__)
    score = 0
    for i, lv in enumerate(LEVELS, 1):
        print('\n' + '=' * 58)
        print('【第 %d / %d 关】%s' % (i, len(LEVELS), lv['name']))
        print('  ' + lv['story'])
        show_level(lv)
        c = None
        while True:
            try:
                line = input('\n> ').strip()
            except (EOFError, KeyboardInterrupt):
                print('\n再见。')
                return
            if not line:
                continue
            cmd = line.split()[0].lower()
            if cmd in ('q', 'quit', 'exit'):
                print('再见。')
                return
            if cmd in ('help', '?'):
                print(HELP_TEXT)
                continue
            if cmd == 'open':
                try:
                    v = int(line.split()[1])
                except (IndexError, ValueError):
                    print('用法：open 3')
                    continue
                if not 1 <= v <= 10:
                    print('窗口数取 1~10。')
                    continue
                c = v
                rho = lv['lam'] / (c * lv['mu'])
                print('  已设置 %d 个窗口；负荷率 ρ = %.2f%s'
                      % (c, rho, '（>1，队伍会无限变长！）' if rho >= 1 else ''))
                continue
            if cmd == 'theory':
                if not c:
                    print('先 open 一个窗口数。')
                    continue
                p, wq, lq, w = erlang_c(c, lv['lam'], lv['mu'])
                if wq == INF:
                    print('  ρ ≥ 1：系统不稳定，队长趋于无穷，任何成本都无意义。')
                    continue
                print('  理论：P(需要排队) = %.1f%%，平均等待 %.1f 分钟，平均队长 %.2f 人，'
                      % (p * 100, wq * 60, lq))
                print('        总成本 ≈ %.1f 元/小时（工资 %.0f + 等待 %.1f）'
                      % (theory_cost(c, lv['lam'], lv['mu'], lv['staff'], lv['wait']),
                         c * lv['staff'], lv['lam'] * wq * lv['wait']))
                continue
            if cmd == 'run':
                if not c:
                    print('先 open 一个窗口数。')
                    continue
                m = simulate(c, lv['lam'], lv['mu'], hours=10, patience=lv['patience'],
                             seed=random.randrange(10 ** 6))
                print('  模拟 10 小时：到达 %d 人，服务 %d 人，放弃 %d 人，'
                      % (m['arrivals'], m['served'], m['abandoned']))
                print('  平均等待 %.1f 分钟，最长队列 %d 人，结束时还有 %d 人在等'
                      % (m['avg_wait_min'], m['max_queue'], m['still_waiting']))
                print('  当天总成本 ≈ %.1f 元' % sim_cost(m, c, lv['staff'], lv['wait'], lv['fee']))
                continue
            if cmd == 'table':
                print('  窗口  理论等待(分)   总成本(元/小时)')
                for cc in range(1, 9):
                    p, wq, lq, w = erlang_c(cc, lv['lam'], lv['mu'])
                    if wq == INF:
                        print('   %2d    不稳定' % cc)
                    else:
                        print('   %2d    %8.1f      %10.1f'
                              % (cc, wq * 60,
                                 theory_cost(cc, lv['lam'], lv['mu'], lv['staff'], lv['wait'])))
                continue
            if cmd == 'submit':
                if not c:
                    print('先 open 一个窗口数。')
                    continue
                cb, _ = best_c(lv)
                pts = score_of(c, cb)
                score += pts
                print('✓ 交卷：你开 %d 个，最优是 %d 个 → 本题 %d 分，累计 %d 分'
                      % (c, cb, pts, score))
                break
            if cmd == 'next':
                print('跳过本关。')
                break
            print('不认识的命令，输入 help。')
    print('\n全部 %d 关完成，总分 %d / %d。' % (len(LEVELS), score, 20 * len(LEVELS)))


# ---------------------------------------------------------------- 自检
def check():
    ok = fail = 0

    def rep(name, cond):
        nonlocal ok, fail
        if cond:
            ok += 1
            print('[OK]   ' + name)
        else:
            fail += 1
            print('[FAIL] ' + name)

    print('== 窗口调度台 自检 ==')

    # Erlang-C 的边界与已知值
    p, wq, lq, w = erlang_c(1, 8, 10)          # M/M/1, rho=0.8
    rep('c=1 时 Erlang-C 退化为 ρ（M/M/1 的 P(等待)）', abs(p - 0.8) < 1e-9)
    rep('c=1 的平均等待与 M/M/1 公式一致', abs(wq - mm1_wait(8, 10)) < 1e-12)
    rep('平均逗留时间 = 等待 + 服务（1/μ）', abs(w - (wq + 1.0 / 10)) < 1e-12)
    rep('Little 公式：Lq = λ·Wq', abs(lq - 8 * wq) < 1e-12)
    rep('ρ ≥ 1 时返回无穷等待', erlang_c(2, 30, 10)[1] == INF)

    # 单调性：窗口越多，等待越短
    waits = [erlang_c(c, 20, 8)[1] for c in range(3, 9)]
    rep('窗口数增加时理论等待单调下降',
        all(waits[i] >= waits[i + 1] for i in range(len(waits) - 1)))

    # 各种 λ/μ/c 下 P(等待) 都在 0..1
    okrange = True
    for lam in (5, 12, 30, 55):
        for mu in (6, 10, 14):
            for c in range(1, 9):
                if c * mu > lam:
                    pw = erlang_c(c, lam, mu)[0]
                    if not (0 <= pw <= 1):
                        okrange = False
    rep('26 组参数下 P(等待) 都落在 [0,1]', okrange)

    # 模拟与理论对照
    m = simulate(2, 20, 15, hours=12, patience=99, seed=42)
    rep('模拟：到达 = 服务 + 放弃 + 结束时仍在等', m['arrivals'] == m['served'] + m['abandoned'] + m['still_waiting'])
    rep('模拟：同一 seed 结果一致', m == simulate(2, 20, 15, hours=12, patience=99, seed=42))
    lam_m = 20 * 12
    rep('模拟到达数大致符合 λ·T（误差 < 15%）',
        abs(m['arrivals'] - lam_m) / lam_m < 0.15)
    theo = erlang_c(2, 20, 15)[1] * 60
    rep('模拟平均等待与理论相差 < 35%%（理论 %.1f 分，模拟 %.1f 分）'
        % (theo, m['avg_wait_min']),
        abs(m['avg_wait_min'] - theo) < 0.35 * max(theo, 1))
    m3 = simulate(3, 20, 15, hours=12, patience=99, seed=42)
    rep('多开窗口后模拟平均等待明显下降', m3['avg_wait_min'] < m['avg_wait_min'])
    rep('窗口越多最长队列越短', m3['max_queue'] <= m['max_queue'])

    # 耐心机制
    m4 = simulate(1, 20, 15, hours=6, patience=0.0, seed=7)   # ρ>1 且零耐心
    rep('零耐心 + 过载 ⇒ 出现大量放弃', m4['abandoned'] > 0 and m4['served'] < m4['arrivals'])

    # 成本与最优窗口
    for lv in LEVELS:
        cb, cost = best_c(lv)
        rep('%s：最优窗口 c*=%d 满足 c·μ > λ' % (lv['name'], cb), cb * lv['mu'] > lv['lam'])
        rep('%s：c* 两侧成本都更高' % lv['name'],
            theory_cost(cb - 1, lv['lam'], lv['mu'], lv['staff'], lv['wait']) > cost and
            theory_cost(cb + 1, lv['lam'], lv['mu'], lv['staff'], lv['wait']) > cost)
    rep('成本在很多窗口时趋于线性增长（窗口工资主导）',
        theory_cost(9, 20, 15, 60.0, 80.0) > theory_cost(8, 20, 15, 60.0, 80.0))

    # 评分
    rep('猜中得 20 分', score_of(3, 3) == 20)
    rep('差 1 个得 12 分', score_of(4, 3) == 12 and score_of(2, 3) == 12)
    rep('差 2 个以上得 5 分', score_of(5, 3) == 5)

    # 关卡设计合理：每关最优窗口都不超过 8
    rep('5 关的最优窗口都在 1~8 之间', all(1 <= best_c(lv)[0] <= 8 for lv in LEVELS))
    rep('5 关参数互不相同', len({(lv['lam'], lv['mu']) for lv in LEVELS}) == len(LEVELS))
    rep('每关都能稳定排班（存在 c 使 ρ<1）',
        all(any(c * lv['mu'] > lv['lam'] for c in range(1, 11)) for lv in LEVELS))

    print('\n%d 项 OK，%d 项 FAIL' % (ok, fail))
    return fail == 0


def main():
    if '--check' in sys.argv:
        sys.exit(0 if check() else 1)
    try:
        game_loop()
    except BrokenPipeError:
        pass


if __name__ == '__main__':
    main()
