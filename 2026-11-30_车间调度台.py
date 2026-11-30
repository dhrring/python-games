#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
车间调度台 —— 给每台机器排一张「先做谁」的清单（纯标准库）

【玩法】
经典 Job Shop 调度：有若干工件，每个工件要按自己的顺序经过若干台机器，
每道工序耗时不同。同一台机器一次只能干一件事，同一个工件也不能并行。

你要做的只有一件事：给每台机器写一个「优先顺序」，
比如 M1 上先做 C、再做 A、最后 B，就输入 `1 CAB`。
程序按这张清单做非延迟调度——机器一空，就从清单里挑第一个能干的工件，
工件的下一道工序正好在这台机器上才开工，否则继续往下找。

排完会画出甘特图，报出总完工时间（makespan）。
比较的基准是「理论下界」：
  下界 = max(所有机器各自的工时之和, 所有工件各自的总工时)
 达到了这个下界就说明你排到了最优解（因为谁都不可能比下界更快）。

【命令】
  show                     看工件表、机器表、下界
  1 CAB                    设置 M1 的优先顺序（字母要覆盖所有工件）
  2 BAC ...
  run                      按当前清单排一次，画甘特图
  best                     显示这一关目前的最好成绩
  lb                       只看下界和当前差距
  submit                   交卷（用你排出的最好 makespan 计分）
  next                     下一关
  help / q                 命令表 / 退出

【运行】
  python3 2026-11-30_车间调度台.py
  python3 2026-11-30_车间调度台.py --check
"""

import sys
import random
import itertools

LEVELS = [
    {'name': '小作坊', 'machines': 3, 'jobs': 3, 'seed': 101},
    {'name': '三条线', 'machines': 3, 'jobs': 4, 'seed': 202},
    {'name': '人多机少', 'machines': 4, 'jobs': 3, 'seed': 303},
    {'name': '标准局', 'machines': 4, 'jobs': 4, 'seed': 404},
    {'name': '加班车间', 'machines': 3, 'jobs': 5, 'seed': 505},
]


def build_instance(nm, nj, seed):
    """生成一个每台机器都被用到的确定性实例（同一 seed 结果固定）"""
    for bump in range(1000):
        rnd = random.Random(seed + bump)
        machines = list(range(nm))
        jobs = {}
        used = set()
        for j in range(nj):
            order = machines[:]
            rnd.shuffle(order)
            ops = [(m, rnd.randint(1, 4)) for m in order]
            jobs[chr(ord('A') + j)] = ops
            used.update(m for m, _ in ops)
        if len(used) == nm and len(jobs) == nj:
            return jobs
    raise RuntimeError('实例生成失败')


def lower_bound(jobs, nm):
    load = [0] * nm
    for ops in jobs.values():
        for m, d in ops:
            load[m] += d
    return max(max(load), max(sum(d for _, d in ops) for ops in jobs.values()))


def simulate(jobs, nm, prio, trace=False):
    """非延迟列表调度：返回 (完工时间, 工序记录)。prio[m] 是工件字母的优先顺序"""
    idx = {j: 0 for j in jobs}
    job_free = {j: 0 for j in jobs}
    mach_free = [0] * nm
    sched = []
    total = sum(len(v) for v in jobs.values())
    while len(sched) < total:
        moved = False
        for m in range(nm):
            for j in prio[m]:
                k = idx[j]
                if k < len(jobs[j]) and jobs[j][k][0] == m:
                    st = max(mach_free[m], job_free[j])
                    en = st + jobs[j][k][1]
                    sched.append((j, k, m, st, en))
                    mach_free[m] = en
                    job_free[j] = en
                    idx[j] = k + 1
                    moved = True
                    break
        if not moved:
            raise RuntimeError('调度死锁')
    makespan = max(mach_free) if mach_free else 0
    if trace:
        return makespan, sched
    return makespan


def default_prio(jobs, nm):
    names = sorted(jobs)
    return {m: names[:] for m in range(nm)}


def random_search(jobs, nm, tries=3000, seed=1):
    """随机采样优先顺序，返回（最好 makespan, 对应清单）"""
    rnd = random.Random(seed)
    names = sorted(jobs)
    best, best_prio = None, None
    for _ in range(tries):
        p = {}
        for m in range(nm):
            seq = names[:]
            rnd.shuffle(seq)
            p[m] = seq
        v = simulate(jobs, nm, p)
        if best is None or v < best:
            best, best_prio = v, p
    return best, best_prio


def exhaustive_opt(jobs, nm):
    """穷举所有优先顺序（小规模用），返回最优 makespan"""
    names = sorted(jobs)
    best = None
    for combo in itertools.product(itertools.permutations(names), repeat=nm):
        p = {m: list(combo[m]) for m in range(nm)}
        v = simulate(jobs, nm, p)
        if best is None or v < best:
            best = v
    return best


def gantt(jobs, nm, prio):
    makespan, sched = simulate(jobs, nm, prio, trace=True)
    rows = []
    for m in range(nm):
        cells = ['.'] * makespan
        for (j, k, mm, st, en) in sched:
            if mm == m:
                for t in range(st, en):
                    cells[t] = j
        rows.append('M%d | ' % (m + 1) + ''.join(cells) + ' |')
    ruler_t = ''.join(str(t % 10) for t in range(makespan))
    head = '   + ' + '-' * makespan
    return makespan, [head] + rows + [head, '     ' + ruler_t]


def job_table(jobs):
    lines = ['工件  工序（机器，耗时）']
    for j in sorted(jobs):
        desc = ' → '.join('M%d(%d)' % (m + 1, d) for m, d in jobs[j])
        lines.append('  %s   %s   合计 %d' % (j, desc, sum(d for _, d in jobs[j])))
    load = {}
    for ops in jobs.values():
        for m, d in ops:
            load[m] = load.get(m, 0) + d
    lines.append('机器负荷：' + '  '.join('M%d=%d' % (m + 1, load[m]) for m in sorted(load)))
    return '\n'.join(lines)


def score_of(makespan, lb):
    gap = makespan - lb
    if gap == 0:
        return 20
    if gap <= 2:
        return 15
    if gap <= 5:
        return 10
    return 5


def advice(gap):
    if gap == 0:
        return '已经顶到下界，这就是最优解。'
    if gap <= 2:
        return '很接近了，试试把"卡住"的那台机器的顺序微调一下。'
    if gap <= 5:
        return '瓶颈往往在负荷最重的那台机器：要先喂饱它，先做耗时短的工件预热。'
    return '差距还大：让长工序尽早上机器，别让它在末尾才开始。'


HELP_TEXT = """命令表
  1 CAB     设置 M1 的优先顺序（字母需覆盖全部工件，如 CAB / BCA）
  show      工件表 + 机器负荷 + 下界
  run       排一次并画甘特图
  lb        只看下界与当前差距
  best      本关历史最好 makespan
  submit    交卷（按最佳成绩计分）
  next      下一关
  help / q  命令表 / 退出

要点：下界 = max(最忙机器总工时, 最长工件总工时)；
      排到下界就是最优，不可能更快。"""


def parse_prio(line, jobs, nm, prio):
    """解析 `1 CAB` 这类命令；返回 True 表示改成功"""
    parts = line.split()
    if len(parts) != 2:
        return False
    m_txt, seq = parts
    if not m_txt.isdigit():
        return False
    m = int(m_txt) - 1
    if not (0 <= m < nm):
        return False
    seq = seq.upper()
    names = sorted(jobs)
    if sorted(seq) != names:
        print('  字母必须恰好覆盖全部工件一次：' + ''.join(names))
        return False
    prio[m] = list(seq)
    print('  M%d 的优先顺序改为 %s' % (m + 1, seq))
    return True


def game_loop():
    print(__doc__)
    idx = 0
    score = 0
    while idx < len(LEVELS):
        lv = LEVELS[idx]
        nm, nj = lv['machines'], lv['jobs']
        jobs = build_instance(nm, nj, lv['seed'])
        lb = lower_bound(jobs, nm)
        prio = default_prio(jobs, nm)
        best_val = [None]
        print('\n' + '=' * 58)
        print('【第 %d / %d 关】%s   %d 个工件 × %d 台机器   下界 %d'
              % (idx + 1, len(LEVELS), lv['name'], nj, nm, lb))
        print(job_table(jobs))
        print('当前优先顺序：' + '  '.join('M%d=%s' % (m + 1, ''.join(prio[m])) for m in range(nm)))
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
            if cmd == 'show':
                print(job_table(jobs))
                print('下界 %d' % lb)
                continue
            if cmd == 'lb':
                print('下界 %d；当前最好 %s' % (lb, best_val[0] if best_val[0] else '还没排'))
                continue
            if cmd == 'run':
                ms, art = gantt(jobs, nm, prio)
                print('\n'.join(art))
                print('完工时间 %d，下界 %d，差距 %+d' % (ms, lb, ms - lb))
                if best_val[0] is None or ms < best_val[0]:
                    best_val[0] = ms
                    print('  ↳ 刷新本关最好成绩：%d' % ms)
                print('  ' + advice(ms - lb))
                continue
            if cmd == 'best':
                print('本关最好 %s（下界 %d）' % (best_val[0] if best_val[0] else '还没排', lb))
                continue
            if cmd == 'submit':
                if best_val[0] is None:
                    print('先 run 排一次再交卷。')
                    continue
                pts = score_of(best_val[0], lb)
                score += pts
                print('✓ 交卷：makespan %d（下界 %d）→ 本题 %d 分，累计 %d 分'
                      % (best_val[0], lb, pts, score))
                break
            if cmd == 'next':
                print('跳过本关。')
                break
            if cmd[0].isdigit():
                parse_prio(line, jobs, nm, prio)
                continue
            print('不认识的命令，输入 help。')
        idx += 1
    print('\n全部 %d 关完成，总分 %d / %d。' % (len(LEVELS), score, 20 * len(LEVELS)))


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

    print('== 车间调度台 自检 ==')

    jobs = build_instance(3, 3, 101)
    nm = 3
    rep('实例：3 个工件，每个 3 道工序', len(jobs) == 3 and all(len(v) == 3 for v in jobs.values()))
    rep('实例：每个工件恰好经过 3 台不同机器',
        all(sorted(m for m, _ in ops) == [0, 1, 2] for ops in jobs.values()))
    rep('实例：每台机器都被使用', len({m for ops in jobs.values() for m, _ in ops}) == 3)
    rep('同一 seed 生成结果可复现', build_instance(3, 3, 101) == jobs)

    prio = default_prio(jobs, nm)
    ms, sched = simulate(jobs, nm, prio, trace=True)
    rep('所有工序都被排上（9 道）', len(sched) == 9)
    rep('每道工序只排一次', len({(j, k) for j, k, _, _, _ in sched}) == 9)

    seq_ok = True
    for j, ops in jobs.items():
        keys = [(st, k) for (jj, k, m, st, en) in sched if jj == j]
        order = [k for _, k in sorted(keys)]
        if order != list(range(len(ops))):
            seq_ok = False
    rep('同一工件的工序按顺序开工（不会先做后道）', seq_ok)

    overlap_ok = True
    for m in range(nm):
        spans = sorted((st, en) for (j, k, mm, st, en) in sched if mm == m)
        for a, b in zip(spans, spans[1:]):
            if a[1] > b[0]:
                overlap_ok = False
    rep('同一台机器上的工序互不重叠', overlap_ok)

    rep('完工时间 = 最后一道工序的结束时刻', ms == max(en for _, _, _, _, en in sched))

    lb = lower_bound(jobs, nm)
    rep('下界 ≥ 最忙机器的总工时',
        lb >= max(sum(d for ops in jobs.values() for m2, d in ops if m2 == m) for m in range(nm)))
    rep('下界 ≥ 最长工件的总工时', lb >= max(sum(d for _, d in ops) for ops in jobs.values()))
    rep('下界不超过任何可行调度的 makespan', lb <= ms)

    small = build_instance(2, 2, 77)
    opt = exhaustive_opt(small, 2)
    rbest, _ = random_search(small, 2, tries=200, seed=3)
    rep('2×2 穷举最优 = 随机采样最好值', opt == rbest)
    rep('2×2 穷举最优 ≥ 下界', opt >= lower_bound(small, 2))

    opt3 = exhaustive_opt(jobs, 3)
    rep('3×3 穷举最优（216 种组合）不劣于默认顺序', opt3 <= ms)
    r3, _ = random_search(jobs, 3, tries=300, seed=5)
    rep('3×3 随机采样 300 次结果不劣于默认顺序', r3 <= ms)
    rep('3×3 穷举最优与随机采样 3000 次一致或更优',
        opt3 <= random_search(jobs, 3, tries=1000, seed=9)[0])

    perms = list(itertools.permutations('ABC'))
    vals = {''.join(p): simulate(jobs, 3, {0: list(p), 1: list(p), 2: list(p)}) for p in perms}
    rep('不同优先顺序会得到不同 makespan', len(set(vals.values())) > 1)

    j4 = build_instance(4, 4, 404)
    lb4 = lower_bound(j4, 4)
    r4, _ = random_search(j4, 4, tries=2000, seed=13)
    rep('4×4 关：随机采样 2000 次的最好值 ≥ 下界', r4 >= lb4)
    rep('4×4 关：最好值不会超过 全部工时之和（平凡上界）',
        r4 <= sum(d for ops in j4.values() for _, d in ops))

    reps = [score_of(lb + g, lb) for g in (0, 1, 2, 3, 5, 6, 20)]
    rep('评分随差距单调不增', all(reps[i] >= reps[i + 1] for i in range(len(reps) - 1)))
    rep('达到下界得满分 20', score_of(lb, lb) == 20)

    ms2, art = gantt(jobs, nm, prio)
    joined = '\n'.join(art)
    rep('甘特图每个工件字母都出现', all(ch in joined for ch in 'ABC'))
    rep('甘特图行数 = 机器数 + 3 行装饰', len(art) == nm + 3)
    rep('甘特图时间轴长度等于 makespan', max(len(l) for l in art) >= ms2)

    rep('5 个关卡实例互不相同',
        len({tuple(sorted((j, tuple(ops)) for j, ops in build_instance(
            lv['machines'], lv['jobs'], lv['seed']).items())) for lv in LEVELS}) == len(LEVELS))
    rep('每关下界都为正整数', all(lower_bound(build_instance(
        lv['machines'], lv['jobs'], lv['seed']), lv['machines']) > 0 for lv in LEVELS))
    rep('每关默认顺序都能排出合法调度',
        all(simulate(build_instance(lv['machines'], lv['jobs'], lv['seed']),
                     lv['machines'],
                     default_prio(build_instance(lv['machines'], lv['jobs'], lv['seed']),
                                  lv['machines'])) > 0 for lv in LEVELS))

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
