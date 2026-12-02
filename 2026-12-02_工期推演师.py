#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工期推演师 —— 找出一张工程网络里的关键路径

【说明】
每个项目由若干任务组成：每个任务有工期（天），并且要等某些前置任务做完才能开工。
工程总工期 = 从开工到全部完工的最短天数，它由最长的那条任务链决定，这条链就叫
"关键路径"：链上任何一个任务拖一天，整个工期就拖一天。

你的任务：在每一关里，把这条关键路径按先后顺序报出来。

【玩法】
  table            看任务表（任务、工期、前置任务）
  calc             让系统算出每个任务的最早/最晚开始时间与总时差（用了会压分）
  submit 拆旧 水电 防水 贴砖 刷墙 验收
                   按顺序提交你认为是关键路径的任务链
  hint             只告诉你关键路径的第一个任务
  status           看当前关、总分、已提交次数
  next             下一关（需先答对）
  help             看命令
  q                退出

【判定】提交的链必须满足：相邻两个任务确有依赖关系、链上每个任务总时差为 0、
首任务可以立刻开工、末任务完工时间等于总工期、链上工期之和等于总工期。
有多条关键路径时，任一条都算对。

【评分】第一次就答对 25 分；两次内 20 分；四次内 12 分；更多次 5 分。
用过 calc 或 hint，本关得分封顶 12 分。

【运行】python3 2026-12-02_工期推演师.py        自检：python3 2026-12-02_工期推演师.py --check
"""

import sys

LEVELS = [
    {
        "name": "第一关 · 老房翻新",
        "story": "一套老房子要翻新，工序之间有先后，看看哪条链真正卡住了工期。",
        "dur": {"拆旧": 2, "水电": 3, "防水": 1, "贴砖": 4, "木工": 3, "刷墙": 2, "验收": 1},
        "deps": {
            "拆旧": [],
            "水电": ["拆旧"],
            "防水": ["水电"],
            "贴砖": ["防水"],
            "木工": ["水电"],
            "刷墙": ["木工", "贴砖"],
            "验收": ["刷墙"],
        },
    },
    {
        "name": "第二关 · 新版本上线",
        "story": "前后端并行开发，哪一边拖住了联调？",
        "dur": {"需求": 3, "设计": 4, "前端": 6, "后端": 7, "联调": 3, "测试": 2, "上线": 1},
        "deps": {
            "需求": [],
            "设计": ["需求"],
            "前端": ["设计"],
            "后端": ["设计"],
            "联调": ["前端", "后端"],
            "测试": ["联调"],
            "上线": ["测试"],
        },
    },
    {
        "name": "第三关 · 展会搭建",
        "story": "物料到场后才能进场，搭建和灯光音响可以同时干。",
        "dur": {"方案": 2, "物料采购": 5, "展台搭建": 4, "灯光音响": 3, "布展": 2, "彩排": 1, "开幕": 1},
        "deps": {
            "方案": [],
            "物料采购": ["方案"],
            "展台搭建": ["物料采购"],
            "灯光音响": ["物料采购"],
            "布展": ["展台搭建", "灯光音响"],
            "彩排": ["布展"],
            "开幕": ["彩排"],
        },
    },
    {
        "name": "第四关 · 新药审批",
        "story": "有一条支线任务查得慢，但它是不是关键路径？算一算总时差。",
        "dur": {"立项": 2, "临床前": 6, "伦理审查": 4, "临床I": 5, "临床II": 7,
                "临床III": 9, "申报": 4, "审评": 8, "上市": 1},
        "deps": {
            "立项": [],
            "临床前": ["立项"],
            "伦理审查": ["立项"],
            "临床I": ["临床前", "伦理审查"],
            "临床II": ["临床I"],
            "临床III": ["临床II"],
            "申报": ["临床III"],
            "审评": ["申报"],
            "上市": ["审评"],
        },
    },
    {
        "name": "第五关 · 大型演出",
        "story": "三条支线同时推进，只有一条真正决定开演时间。",
        "dur": {"立项": 3, "场地": 4, "审批": 6, "宣传": 8, "搭建": 5, "物料": 7, "彩排": 3, "演出": 2},
        "deps": {
            "立项": [],
            "场地": ["立项"],
            "审批": ["立项"],
            "宣传": ["立项"],
            "搭建": ["场地", "审批"],
            "物料": ["审批"],
            "彩排": ["搭建", "物料"],
            "演出": ["彩排", "宣传"],
        },
    },
]


def topo_order(dur, deps):
    """卡恩拓扑排序，同层按任务名字典序，保证结果稳定。"""
    names = sorted(dur)
    indeg = {n: len(deps[n]) for n in names}
    succ = {n: [] for n in names}
    for n in names:
        for d in deps[n]:
            succ[d].append(n)
    ready = sorted([n for n in names if indeg[n] == 0])
    order = []
    while ready:
        n = ready.pop(0)
        order.append(n)
        for m in succ[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                ready.append(m)
        ready.sort()
    if len(order) != len(names):
        raise ValueError("任务依赖存在环，无法排期")
    return order


def cpm(dur, deps):
    """关键路径法：返回 (总工期, ES, EF, LS, LF, 总时差, 拓扑序)。"""
    order = topo_order(dur, deps)
    es, ef = {}, {}
    for n in order:
        es[n] = max([ef[d] for d in deps[n]], default=0)
        ef[n] = es[n] + dur[n]
    total = max(ef.values()) if ef else 0
    succ = {n: [] for n in dur}
    for n in dur:
        for d in deps[n]:
            succ[d].append(n)
    ls, lf = {}, {}
    for n in reversed(order):
        if not succ[n]:
            lf[n] = total
        else:
            lf[n] = min(ls[m] for m in succ[n])
        ls[n] = lf[n] - dur[n]
    slack = {n: ls[n] - es[n] for n in dur}
    return total, es, ef, ls, lf, slack, order


def critical_tasks(slack):
    return sorted([n for n, s in slack.items() if s == 0])


def check_path(path, dur, deps):
    """校验一条任务链是否为合法关键路径，返回 (是否通过, 说明)。"""
    total, es, ef, ls, lf, slack, _ = cpm(dur, deps)
    if not path:
        return False, "没有提交任何任务。"
    unknown = [n for n in path if n not in dur]
    if unknown:
        return False, f"任务表里没有：{'、'.join(unknown)}"
    if len(set(path)) != len(path):
        return False, "同一条链里出现了重复任务。"
    if es[path[0]] != 0:
        return False, f"{path[0]} 不是能立刻开工的任务（最早开始 {es[path[0]]} 天）。"
    for a, b in zip(path, path[1:]):
        if a not in deps[b]:
            return False, f"{b} 并不直接依赖 {a}，它们之间接不上。"
    zero = [n for n in path if slack[n] != 0]
    if zero:
        detail = "、".join(f"{n}(时差{slack[n]})" for n in zero)
        return False, f"这些任务有空闲余量，不是关键任务：{detail}"
    if ef[path[-1]] != total:
        return False, f"{path[-1]} 完工在第 {ef[path[-1]]} 天，但总工期是 {total} 天，链条没到头。"
    span = sum(dur[n] for n in path)
    if span != total:
        return False, f"这条链工期合计 {span} 天，短于总工期 {total} 天。"
    return True, f"正确！这条链 {span} 天，正好等于总工期。"


def show_table(level):
    dur, deps = level["dur"], level["deps"]
    total, es, ef, ls, lf, slack, _ = cpm(dur, deps)
    print("\n  任务          工期   前置任务")
    print("  " + "-" * 46)
    for n in topo_order(dur, deps):
        pre = "、".join(deps[n]) if deps[n] else "—"
        print(f"  {n:<8}{dur[n]:>6}   {pre}")
    print(f"\n  任务数 {len(dur)} 条，工程总工期未知（自己推）。")


def show_calc(level):
    dur, deps = level["dur"], level["deps"]
    total, es, ef, ls, lf, slack, order = cpm(dur, deps)
    print("\n  任务     最早开始  最早完成  最晚开始  最晚完成  总时差")
    print("  " + "-" * 58)
    for n in order:
        print(f"  {n:<7}{es[n]:>8}{ef[n]:>10}{ls[n]:>10}{lf[n]:>10}{slack[n]:>8}")
    print(f"\n  工程总工期：{total} 天。时差为 0 的任务都在关键路径上。")


def score_for(attempts, used_help):
    if attempts <= 1:
        s = 25
    elif attempts <= 2:
        s = 20
    elif attempts <= 4:
        s = 12
    else:
        s = 5
    if used_help:
        s = min(s, 12)
    return s


def play():
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    print("=" * 60)
    print("  工期推演师 · 找出决定总工期的那条链")
    print("=" * 60)
    print("  输入 help 看命令，q 退出。\n")
    total_score = 0
    idx = 0
    while idx < len(LEVELS):
        level = LEVELS[idx]
        attempts = 0
        used_help = False
        print("\n" + "-" * 60)
        print(f"  {level['name']}")
        print(f"  {level['story']}")
        print("-" * 60)
        show_table(level)
        while True:
            try:
                raw = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                return
            if not raw:
                continue
            parts = raw.replace("，", " ").replace(",", " ").split()
            cmd = parts[0].lower()
            if cmd in ("q", "quit", "exit"):
                print(f"\n本次总分：{total_score} 分。再见。")
                return
            if cmd == "help":
                print("  table / calc / submit 任务1 任务2 … / hint / status / next / q")
            elif cmd == "table":
                show_table(level)
            elif cmd == "calc":
                used_help = True
                show_calc(level)
            elif cmd == "hint":
                used_help = True
                total, es, _, _, _, slack, _ = cpm(level["dur"], level["deps"])
                firsts = sorted([n for n in slack if slack[n] == 0 and es[n] == 0])
                print(f"  关键路径从这些任务之一出发：{'、'.join(firsts)}（本关得分封顶 12）")
            elif cmd == "status":
                print(f"  第 {idx + 1}/{len(LEVELS)} 关，已提交 {attempts} 次，当前总分 {total_score}。")
            elif cmd == "submit":
                path = parts[1:]
                if not path:
                    print("  用法：submit 任务1 任务2 …（按先后顺序）")
                    continue
                attempts += 1
                ok, msg = check_path(path, level["dur"], level["deps"])
                print("  " + msg)
                if ok:
                    gain = score_for(attempts, used_help)
                    total_score += gain
                    print(f"  本关得分 {gain} 分，累计 {total_score} 分。输入 next 进入下一关。")
                    break
            elif cmd == "next":
                print("  还没答对，先 submit 一条关键路径。")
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
    print("\n" + "=" * 60)
    print(f"  全部通关！总分 {total_score}/{len(LEVELS) * 25}。")
    print("=" * 60)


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

    # 基础 CPM
    dur = {"A": 2, "B": 3, "C": 4}
    deps = {"A": [], "B": ["A"], "C": ["A"]}
    total, es, ef, ls, lf, slack, order = cpm(dur, deps)
    t(total == 6, "总工期取最长链")
    t(es["A"] == 0 and ef["A"] == 2, "首任务最早开始/完成")
    t(es["B"] == 2 and ef["B"] == 5, "依赖任务不早于前置完成")
    t(ls["C"] == 2 and lf["C"] == 6, "末端任务最晚完成等于总工期")
    t(slack["A"] == 0, "串行链起始任务无时差")
    t(slack["B"] == 1, "较短支线有时差 1")
    t(order.index("A") < order.index("B"), "拓扑序合法")

    # 时差公式
    for n in dur:
        t(lf[n] - ls[n] == dur[n], f"{n} 的最晚区间等于工期")

    # 环路检测
    try:
        topo_order({"A": 1, "B": 1}, {"A": ["B"], "B": ["A"]})
        t(False, "成环应报错")
    except ValueError:
        t(True, "成环抛 ValueError")

    # 各关数据完整性
    for lv in LEVELS:
        d, p = lv["dur"], lv["deps"]
        t(set(d) == set(p), f"{lv['name']} 任务与依赖键一致")
        t(all(v > 0 for v in d.values()), f"{lv['name']} 工期为正")
        for n, pre in p.items():
            t(all(x in d for x in pre), f"{lv['name']} 依赖都在任务表内")
        total_lv, _, _, _, _, slack_lv, _ = cpm(d, p)
        t(total_lv > 0, f"{lv['name']} 总工期为正")
        t(any(slack_lv[n] == 0 for n in d), f"{lv['name']} 至少有一个关键任务")
        t(min(slack_lv.values()) == 0, f"{lv['name']} 最小时差为 0")
        t(sum(d[n] for n in d) >= total_lv, f"{lv['name']} 工期和不少于总工期")

    # 第一关关键路径
    lv = LEVELS[0]
    path = ["拆旧", "水电", "防水", "贴砖", "刷墙", "验收"]
    okp, msg = check_path(path, lv["dur"], lv["deps"])
    t(okp, "第一关关键路径判定通过")
    t(sum(lv["dur"][n] for n in path) == 13, "第一关关键路径 13 天")
    # 错误路径：含木工（有时差）
    bad = ["拆旧", "水电", "木工", "刷墙", "验收"]
    okb, msgb = check_path(bad, lv["dur"], lv["deps"])
    t(not okb and "时差" in msgb, "含非关键任务被拒")
    # 不存在的任务
    okx, msgx = check_path(["拆旧", "刷墙"], lv["dur"], lv["deps"])
    t(not okx, "无依赖关系的链被拒")
    # 未知任务
    oku, _ = check_path(["瓦工"], lv["dur"], lv["deps"])
    t(not oku, "未知任务被拒")
    # 重复任务
    okr, _ = check_path(["拆旧", "拆旧"], lv["dur"], lv["deps"])
    t(not okr, "重复任务被拒")
    # 空链
    oke, _ = check_path([], lv["dur"], lv["deps"])
    t(not oke, "空链被拒")

    # 第二关：总工期 20，且快路径确实为 20
    lv2 = LEVELS[1]
    tot2, *_ = cpm(lv2["dur"], lv2["deps"])
    t(tot2 == 20, "第二关总工期 20 天")
    ok2, _ = check_path(["需求", "设计", "后端", "联调", "测试", "上线"], lv2["dur"], lv2["deps"])
    t(ok2, "第二关关键路径通过")
    bad2, _ = check_path(["需求", "设计", "前端", "联调", "测试", "上线"], lv2["dur"], lv2["deps"])
    t(not bad2, "第二关前端支线（短）被拒")

    # 第四关：伦理审查有 2 天时差
    lv4 = LEVELS[3]
    _, _, _, _, _, sl4, _ = cpm(lv4["dur"], lv4["deps"])
    t(sl4["伦理审查"] == 2, "第四关伦理审查时差 2 天")
    t(sl4["临床前"] == 0, "第四关临床前在关键路径上")

    # 第五关：多条支线，搭建有时差 2
    lv5 = LEVELS[4]
    t5, *_ = cpm(lv5["dur"], lv5["deps"])
    _, _, _, _, _, sl5, _ = cpm(lv5["dur"], lv5["deps"])
    t(t5 == 21, "第五关总工期 21 天")
    t(sl5["搭建"] == 2 and sl5["物料"] == 0, "第五关搭建有时差、物料无时差")
    ok5, _ = check_path(["立项", "审批", "物料", "彩排", "演出"], lv5["dur"], lv5["deps"])
    t(ok5, "第五关关键路径通过")

    # 评分
    t(score_for(1, False) == 25, "一次答对 25 分")
    t(score_for(2, False) == 20, "两次答对 20 分")
    t(score_for(4, False) == 12, "四次内 12 分")
    t(score_for(9, False) == 5, "多次 5 分")
    t(score_for(1, True) <= 12, "用过提示封顶 12 分")

    # 关卡数与命名
    t(len(LEVELS) == 5, "共 5 关")
    t(len({lv["name"] for lv in LEVELS}) == 5, "关卡名不重复")

    print(f"\n  {ok} 项 OK，{fail} 项 FAIL")
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if _check() else 1)
    play()
