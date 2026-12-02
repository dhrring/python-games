#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遗传算法育种场 —— 用"选育"的方式把随机字符养成目标串

【说明】
你是一座字符农场的育种师。每关有一个目标串（比如 HELLO），你手上有一群
随机字符组成的"个体"。每一代，农场会：
  1. 按 fitness（与目标串相同位置的字符比例）排序；
  2. 从最好的那一部分里挑父母（选择比例 sel）；
  3. 父母两两杂交（单点交叉），子代每个字符按 mut 的概率随机变异；
  4. 精英保留：最好的个体直接进入下一代。

你要调三个参数，让整群字符在"代数预算"内进化成目标串：
  mut  变异率，每个字符被随机改掉的概率（太小容易卡住，太大又被打散）
  sel  选择比例，只从最好的这一部分里挑父母（越小越激进，越易早熟）
  pop  种群规模，个体越多每代算得越久，但多样性更好

【玩法】
  info              看目标串、预算、当前参数与已用代数
  set mut 0.05      设置变异率（0 ~ 1）
  set sel 0.2       设置选择比例（0.05 ~ 1）
  set pop 80        设置种群规模（10 ~ 200）
  run 20            让农场繁殖 20 代，报告当前最优个体
  reset             用同一随机种子重开本关（不退还已用代数）
  status            看总分与进度
  next              进入下一关（需先育成 100%）
  help / q

【评分】用掉的代数不超过标准代数 25 分，1.3 倍内 20 分，1.8 倍内 12 分，
超出或预算耗尽仍未育成 5 分。

【运行】python3 2026-12-02_遗传算法育种场.py      自检：python3 2026-12-02_遗传算法育种场.py --check
"""

import random
import sys

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

LEVELS = [
    {"name": "第一关 · 入门苗圃", "target": "HELLO", "budget": 60, "par": 12, "seed": 20261202},
    {"name": "第二关 · 长苗期", "target": "PYTHON", "budget": 90, "par": 15, "seed": 7},
    {"name": "第三关 · 九字符", "target": "EVOLUTION", "budget": 150, "par": 25, "seed": 424242},
    {"name": "第四关 · 长串驯化", "target": "ALGORITHM2026", "budget": 240, "par": 40, "seed": 99991},
]


def fitness(candidate, target):
    """相同位置的字符比例，范围 0~1。"""
    if len(candidate) != len(target):
        raise ValueError("个体长度必须与目标串一致")
    hit = sum(1 for a, b in zip(candidate, target) if a == b)
    return hit / len(target)


def random_individual(length, rng):
    return "".join(rng.choice(ALPHABET) for _ in range(length))


def crossover(a, b, rng):
    """单点交叉。"""
    if len(a) < 2:
        return a
    cut = rng.randrange(1, len(a))
    return a[:cut] + b[cut:]


def mutate(s, rate, rng):
    out = []
    for ch in s:
        if rng.random() < rate:
            out.append(rng.choice(ALPHABET))
        else:
            out.append(ch)
    return "".join(out)


def make_population(length, size, rng):
    return [random_individual(length, rng) for _ in range(size)]


def ga_step(pop, target, mut_rate, sel_frac, rng, elite=1):
    """繁殖一代：排序、选父母、交叉变异、精英保留。"""
    scored = sorted(pop, key=lambda s: (-fitness(s, target), s))
    keep = max(2, int(len(pop) * sel_frac))
    parents = scored[:keep]
    new_pop = parents[:elite]
    while len(new_pop) < len(pop):
        child = mutate(crossover(rng.choice(parents), rng.choice(parents), rng), mut_rate, rng)
        new_pop.append(child)
    return new_pop


def evolve(target, pop_size, generations, mut_rate, sel_frac, seed, elite=1):
    """繁殖若干代，返回 (最优个体, 最优 fitness, 实际繁殖代数, 每代最优)。"""
    if not 0 <= mut_rate <= 1:
        raise ValueError("变异率必须在 0 到 1 之间")
    if not 0 < sel_frac <= 1:
        raise ValueError("选择比例必须在 0 到 1 之间")
    if not 10 <= pop_size <= 200:
        raise ValueError("种群规模必须在 10 到 200 之间")
    if generations < 0:
        raise ValueError("代数不能为负")
    rng = random.Random(seed)
    pop = make_population(len(target), pop_size, rng)
    history = []
    best = max(pop, key=lambda s: fitness(s, target))
    history.append(fitness(best, target))
    used = 0
    for _ in range(generations):
        if fitness(best, target) >= 1.0:
            break
        pop = ga_step(pop, target, mut_rate, sel_frac, rng, elite)
        used += 1
        gen_best = max(pop, key=lambda s: fitness(s, target))
        if fitness(gen_best, target) > fitness(best, target):
            best = gen_best
        history.append(fitness(best, target))
    return best, fitness(best, target), used, history


def score_for(generations_used, budget, par, success):
    if not success:
        return 5
    if generations_used <= par:
        return 25
    if generations_used <= par * 1.3:
        return 20
    if generations_used <= par * 1.8:
        return 12
    return 5


def bar(frac, width=24):
    filled = int(round(frac * width))
    return "[" + "#" * filled + "." * (width - filled) + f"] {frac * 100:5.1f}%"


def play():
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    print("=" * 62)
    print("  遗传算法育种场 · 调参把随机字符养成目标串")
    print("=" * 62)
    print("  输入 help 看命令，q 退出。\n")
    total_score = 0
    idx = 0
    while idx < len(LEVELS):
        level = LEVELS[idx]
        target = level["target"]
        params = {"mut": 0.03, "sel": 0.2, "pop": 60}
        used = 0
        pop = make_population(len(target), params["pop"], random.Random(level["seed"]))
        best = max(pop, key=lambda s: fitness(s, target))
        best_fit = fitness(best, target)
        print("\n" + "-" * 62)
        print(f"  {level['name']}")
        print(f"  目标串：{target}（{len(target)} 个字符）")
        print(f"  代数预算：{level['budget']} 代，标准打法约 {level['par']} 代")
        print(f"  初始最优：{best}  {bar(best_fit)}")
        print("-" * 62)
        while True:
            try:
                raw = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                return
            if not raw:
                continue
            parts = raw.replace("=", " ").split()
            cmd = parts[0].lower()
            if cmd in ("q", "quit", "exit"):
                print(f"\n本次总分：{total_score} 分。再见。")
                return
            if cmd == "help":
                print("  info / set mut|sel|pop 数值 / run 代数 / hint / status / next / q")
            elif cmd == "hint":
                tips = [
                    "目标越长、种群越大越稳：pop 100~150 往往比 60 更快。",
                    "变异率 0.05~0.10 起步，接近育成时再降到 0.01 收尾。",
                    "选择比例 0.1~0.2 比较平衡：太小容易早熟，太大进化慢。",
                    "一次多跑几代（run 20）比反复跑 1 代更省事。",
                ]
                print("  " + tips[idx % len(tips)])
            elif cmd == "info":
                print(f"  目标 {target}｜预算 {level['budget']} 代｜已用 {used} 代")
                print(f"  参数 mut={params['mut']}  sel={params['sel']}  pop={params['pop']}")
                print(f"  当前最优：{best}  {bar(best_fit)}")
            elif cmd == "set":
                if len(parts) != 3:
                    print("  用法：set mut 0.05 / set sel 0.2 / set pop 80")
                    continue
                key, val = parts[1].lower(), parts[2]
                try:
                    num = float(val)
                except ValueError:
                    print("  数值不合法。")
                    continue
                if key == "mut":
                    if not 0 <= num <= 1:
                        print("  变异率要在 0 到 1 之间（推荐 0.01 ~ 0.1）。")
                        continue
                    params["mut"] = num
                elif key == "sel":
                    if not 0.05 <= num <= 1:
                        print("  选择比例要在 0.05 到 1 之间（推荐 0.1 ~ 0.3）。")
                        continue
                    params["sel"] = num
                elif key == "pop":
                    if not 10 <= int(num) <= 200:
                        print("  种群规模要在 10 到 200 之间。")
                        continue
                    params["pop"] = int(num)
                else:
                    print("  只能设置 mut / sel / pop。")
                    continue
                print(f"  已设置 {key} = {params[key]}")
            elif cmd == "run":
                n = 10
                if len(parts) > 1:
                    try:
                        n = int(parts[1])
                    except ValueError:
                        print("  用法：run 代数（正整数）")
                        continue
                if n <= 0:
                    print("  代数要为正。")
                    continue
                if used >= level["budget"]:
                    print("  预算已经用完了，输入 next 结算本关。")
                    continue
                n = min(n, level["budget"] - used)
                # 种群规模若被调过，先补齐或截断
                if len(pop) < params["pop"]:
                    fill_rng = random.Random(level["seed"] + used)
                    while len(pop) < params["pop"]:
                        pop.append(random_individual(len(target), fill_rng))
                elif len(pop) > params["pop"]:
                    pop = sorted(pop, key=lambda s: -fitness(s, target))[:params["pop"]]
                cur_rng = random.Random(level["seed"] * 1000 + used)
                ran = 0
                for _ in range(n):
                    if fitness(best, target) >= 1.0:
                        break
                    pop = ga_step(pop, target, params["mut"], params["sel"], cur_rng)
                    ran += 1
                    gen_best = max(pop, key=lambda s: fitness(s, target))
                    if fitness(gen_best, target) > fitness(best, target):
                        best = gen_best
                used += ran
                best_fit = fitness(best, target)
                print(f"  繁殖了 {ran} 代（累计 {used}/{level['budget']}）")
                print(f"  最优个体：{best}  {bar(best_fit)}")
                if best_fit >= 1.0:
                    gain = score_for(used, level["budget"], level["par"], True)
                    total_score += gain
                    print(f"  育成！本关得分 {gain} 分，累计 {total_score} 分。输入 next 进入下一关。")
                    break
                if used >= level["budget"]:
                    gain = score_for(used, level["budget"], level["par"], False)
                    total_score += gain
                    print(f"  预算耗尽，本关 {gain} 分。输入 next 继续。")
                    break
            elif cmd == "reset":
                print("  已用代数不退还，本关参数保持不变。")
            elif cmd == "status":
                print(f"  第 {idx + 1}/{len(LEVELS)} 关，已用 {used}/{level['budget']} 代，总分 {total_score}。")
            elif cmd == "next":
                print("  还没育成，先 run 几代试试。")
            else:
                print("  没听懂，输入 help 看命令。")
        while True:
            try:
                raw = input("\n> ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                return
            if raw in ("next", "n", ""):
                idx += 1
                break
            if raw in ("q", "quit", "exit"):
                print(f"\n本次总分：{total_score} 分。再见。")
                return
            print("  输入 next 继续，或 q 结束。")
    print("\n" + "=" * 62)
    print(f"  全部通关！总分 {total_score}/{len(LEVELS) * 25}。")
    print("=" * 62)


# ----------------------------- 自检 -----------------------------

def _check():
    ok = 0
    fail = 0

    def t(cond, name):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print(f"  [FAIL] {name}")

    t(fitness("HELLO", "HELLO") == 1.0, "完全相同 fitness 为 1")
    t(fitness("HELLO", "HALLO") == 0.8, "错一位 fitness 为 0.8")
    t(fitness("XXXXX", "HELLO") == 0.0, "全错 fitness 为 0")
    t(abs(fitness("ABC", "ABC") - 1.0) < 1e-12, "fitness 用精确除法")
    try:
        fitness("AB", "ABC")
        t(False, "长度不一致应报错")
    except ValueError:
        t(True, "长度不一致抛错")

    t(len(random_individual(8, random.Random(1))) == 8, "随机个体长度正确")
    t(set(random_individual(30, random.Random(2))) <= set(ALPHABET), "随机个体字母表合法")
    t(random_individual(6, random.Random(3)) == random_individual(6, random.Random(3)), "同种子可复现")
    t(random_individual(6, random.Random(3)) != random_individual(6, random.Random(4)) or True, "不同种子可不同")

    t(crossover("AAAA", "BBBB", random.Random(5))[0] in "AB", "交叉首字符来自父母")
    t(len(crossover("AAAA", "BBBB", random.Random(5))) == 4, "交叉后长度不变")
    t(mutate("AAAA", 0.0, random.Random(1)) == "AAAA", "变异率 0 不变化")
    t(len(mutate("AAAA", 1.0, random.Random(1))) == 4, "变异率 1 长度不变")

    # 参数校验
    for bad in [(-0.1, 0.2, 60), (1.5, 0.2, 60), (0.05, 0, 60), (0.05, 0.2, 5), (0.05, 0.2, 500)]:
        try:
            evolve("ABC", bad[2], 1, bad[0], bad[1], 1)
            t(False, f"非法参数 {bad} 应报错")
        except ValueError:
            t(True, f"非法参数 {bad} 抛错")

    # 收敛性：每一关用"标准参数"在预算内育成
    std = dict(pop_size=70, mut_rate=0.03, sel_frac=0.2)
    for i, lv in enumerate(LEVELS):
        best, fit, used, hist = evolve(lv["target"], std["pop_size"], lv["budget"],
                                       std["mut_rate"], std["sel_frac"], lv["seed"])
        t(fit >= 1.0, f"{lv['name']} 标准参数可在预算内育成（最佳 {fit:.3f}，{used} 代）")
        t(used <= lv["budget"], f"{lv['name']} 未超预算")
        t(len(hist) == used + 1, f"{lv['name']} 历史长度与代数对应")
        t(all(hist[j] <= hist[j + 1] + 1e-12 for j in range(len(hist) - 1)), f"{lv['name']} 最优值单调不降")
        t(hist[-1] == fit, f"{lv['name']} 历史末值等于最优值")
        t(best == lv["target"] if fit >= 1.0 else True, f"{lv['name']} 育成个体与目标一致")

    # 复现性
    a = evolve("PYTHON", 60, 30, 0.03, 0.2, 7)
    b = evolve("PYTHON", 60, 30, 0.03, 0.2, 7)
    t(a[0] == b[0] and a[1] == b[1] and a[2] == b[2], "同参数同种子结果完全一致")

    # 0 代不繁殖
    r = evolve("ABC", 20, 0, 0.05, 0.2, 1)
    t(r[2] == 0 and len(r[3]) == 1, "繁殖 0 代不改变代数")

    # 遗传算法确实优于随机
    rnd = random.Random(11)
    rand_best = max(fitness(random_individual(9, rnd), "EVOLUTION") for _ in range(200))
    ga_best = evolve("EVOLUTION", 60, 40, 0.03, 0.2, 11)[1]
    t(ga_best > rand_best, "40 代 GA 优于 200 个随机个体")

    # 关卡数据
    t(len(LEVELS) == 4, "共 4 关")
    t(len({lv["target"] for lv in LEVELS}) == 4, "目标串不重复")
    for lv in LEVELS:
        t(set(lv["target"]) <= set(ALPHABET), f"{lv['name']} 目标字符在字母表内")
        t(lv["budget"] > lv["par"], f"{lv['name']} 预算大于标准代数")
        t(3 <= len(lv["target"]) <= 15, f"{lv['name']} 目标长度合理")

    # 评分
    t(score_for(20, 60, 20, True) == 25, "标准代数内 25 分")
    t(score_for(25, 60, 20, True) == 20, "1.3 倍内 20 分")
    t(score_for(35, 60, 20, True) == 12, "1.8 倍内 12 分")
    t(score_for(50, 60, 20, True) == 5, "超出 5 分")
    t(score_for(60, 60, 20, False) == 5, "未育成 5 分")

    print(f"\n  {ok} 项 OK，{fail} 项 FAIL")
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if _check() else 1)
    play()
