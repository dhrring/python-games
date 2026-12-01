#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
决策树医生（ID3 信息增益）—— 终端交互小游戏 / 纯标准库

【它是什么】
桌上摆着一摞历史记录：天气怎么样、湿度多高、最后到底去没去打球。
你要像一位诊断医生那样，挑出「最能一刀把样本分开」的那个特征当树根。
系统用 ID3 算法（信息增益最大者胜）算出标准答案，你每关猜一次根属性。

【怎么玩】
    python3 2026-12-01_决策树医生.py
进入后按提示输入命令：

    table            打印本关的样本表
    gain             先算好各属性的信息增益（会扣分，见下）
    pick 天气         你选这个属性当根节点
    tree             展开 ID3 建出的完整决策树（等于看答案）
    next             下一关
    status           看当前得分与进度
    help             再看一遍帮助
    q                退出

【计分（每关 20 分）】
    不看增益、一次选对          → 20 分
    看过 gain 后选对            → 10 分
    选错（每关只有一次机会）    → 0 分，系统公布答案

【自检】
    python3 2026-12-01_决策树医生.py --check

【实现说明】
    熵 H(S) = -Σ p·log2(p)；信息增益 Gain(S,A) = H(S) - Σ (|Sv|/|S|)·H(Sv)。
    增益并列时按属性书写顺序取靠前的那个（保证结果可复现）。
"""
import sys
import math

# ---------------------------------------------------------------- ID3 核心


def entropy(rows, label):
    if not rows:
        return 0.0
    counts = {}
    for r in rows:
        counts[r[label]] = counts.get(r[label], 0) + 1
    h = 0.0
    n = len(rows)
    for c in counts.values():
        p = c / float(n)
        h -= p * math.log2(p)
    return h


def info_gain(rows, attr, label):
    base = entropy(rows, label)
    groups = {}
    for r in rows:
        groups.setdefault(r[attr], []).append(r)
    n = float(len(rows))
    rest = sum(len(g) / n * entropy(g, label) for g in groups.values())
    return base - rest


def best_attr(rows, attrs, label):
    """返回 (属性名, 增益)。并列时取 attrs 中靠前的。"""
    best = None
    for a in attrs:
        g = info_gain(rows, a, label)
        if best is None or g > best[1] + 1e-12:
            best = (a, g)
    return best


def build_tree(rows, attrs, label, depth=0, max_depth=6):
    """返回嵌套元组：('leaf', 标签) 或 ('node', 属性, [(取值, 子树), ...])"""
    labels = set(r[label] for r in rows)
    if not rows:
        return ("leaf", "?")
    if len(labels) == 1 or not attrs or depth >= max_depth:
        counts = {}
        for r in rows:
            counts[r[label]] = counts.get(r[label], 0) + 1
        major = max(sorted(counts), key=lambda k: counts[k])
        return ("leaf", major)
    attr, _ = best_attr(rows, attrs, label)
    rest = [a for a in attrs if a != attr]
    branches = []
    for v in sorted(set(r[attr] for r in rows)):
        sub = [r for r in rows if r[attr] == v]
        branches.append((v, build_tree(sub, rest, label, depth + 1, max_depth)))
    return ("node", attr, branches)


def render_tree(tree, indent=0, prefix="根"):
    pad = "   " * indent
    if tree[0] == "leaf":
        return ["{}{} → 判定：{}".format(pad, prefix, tree[1])]
    lines = ["{}{}：按「{}」分叉".format(pad, prefix, tree[1])]
    for v, sub in tree[2]:
        lines.extend(render_tree(sub, indent + 1, "{}={} ".format(tree[1], v)))
    return lines


# ---------------------------------------------------------------- 数据集

DATASETS = [
    {
        "name": "周末去打球吗",
        "label": "打球",
        "attrs": ["天气", "温度", "湿度", "风力"],
        "rows": [
            {"天气": "晴", "温度": "高", "湿度": "高", "风力": "弱", "打球": "否"},
            {"天气": "晴", "温度": "高", "湿度": "高", "风力": "强", "打球": "否"},
            {"天气": "阴", "温度": "高", "湿度": "高", "风力": "弱", "打球": "是"},
            {"天气": "雨", "温度": "中", "湿度": "高", "风力": "弱", "打球": "是"},
            {"天气": "雨", "温度": "低", "湿度": "正常", "风力": "弱", "打球": "是"},
            {"天气": "雨", "温度": "低", "湿度": "正常", "风力": "强", "打球": "否"},
            {"天气": "阴", "温度": "低", "湿度": "正常", "风力": "强", "打球": "是"},
            {"天气": "晴", "温度": "中", "湿度": "高", "风力": "弱", "打球": "否"},
            {"天气": "晴", "温度": "低", "湿度": "正常", "风力": "弱", "打球": "是"},
            {"天气": "雨", "温度": "中", "湿度": "正常", "风力": "弱", "打球": "是"},
            {"天气": "晴", "温度": "中", "湿度": "正常", "风力": "强", "打球": "是"},
            {"天气": "阴", "温度": "中", "湿度": "高", "风力": "强", "打球": "是"},
            {"天气": "阴", "温度": "高", "湿度": "正常", "风力": "弱", "打球": "是"},
            {"天气": "雨", "温度": "中", "湿度": "高", "风力": "强", "打球": "否"},
        ],
    },
    {
        "name": "贷款批不批",
        "label": "结论",
        "attrs": ["收入", "负债", "信用"],
        "rows": [
            {"收入": "高", "负债": "无", "信用": "好", "结论": "批"},
            {"收入": "高", "负债": "无", "信用": "一般", "结论": "批"},
            {"收入": "高", "负债": "有", "信用": "好", "结论": "批"},
            {"收入": "中", "负债": "无", "信用": "好", "结论": "批"},
            {"收入": "中", "负债": "无", "信用": "一般", "结论": "批"},
            {"收入": "中", "负债": "有", "信用": "好", "结论": "拒"},
            {"收入": "中", "负债": "有", "信用": "一般", "结论": "拒"},
            {"收入": "低", "负债": "无", "信用": "好", "结论": "批"},
            {"收入": "低", "负债": "无", "信用": "一般", "结论": "拒"},
            {"收入": "低", "负债": "有", "信用": "好", "结论": "拒"},
            {"收入": "低", "负债": "有", "信用": "一般", "结论": "拒"},
            {"收入": "高", "负债": "有", "信用": "差", "结论": "拒"},
            {"收入": "中", "负债": "无", "信用": "差", "结论": "拒"},
            {"收入": "低", "负债": "无", "信用": "差", "结论": "拒"},
        ],
    },
    {
        "name": "这单外卖点不点",
        "label": "下单",
        "attrs": ["时段", "天气", "饥饿"],
        "rows": [
            {"时段": "午", "天气": "晴", "饥饿": "很饿", "下单": "是"},
            {"时段": "午", "天气": "晴", "饥饿": "一般", "下单": "是"},
            {"时段": "午", "天气": "雨", "饥饿": "很饿", "下单": "是"},
            {"时段": "午", "天气": "雨", "饥饿": "不饿", "下单": "否"},
            {"时段": "晚", "天气": "晴", "饥饿": "很饿", "下单": "是"},
            {"时段": "晚", "天气": "晴", "饥饿": "一般", "下单": "否"},
            {"时段": "晚", "天气": "雨", "饥饿": "很饿", "下单": "是"},
            {"时段": "晚", "天气": "雨", "饥饿": "一般", "下单": "否"},
            {"时段": "夜", "天气": "晴", "饥饿": "一般", "下单": "否"},
            {"时段": "夜", "天气": "晴", "饥饿": "不饿", "下单": "否"},
            {"时段": "夜", "天气": "雨", "饥饿": "一般", "下单": "否"},
            {"时段": "夜", "天气": "雨", "饥饿": "不饿", "下单": "否"},
        ],
    },
    {
        "name": "出门带伞吗",
        "label": "带伞",
        "attrs": ["云量", "气压", "湿度"],
        "rows": [
            {"云量": "多", "气压": "低", "湿度": "高", "带伞": "是"},
            {"云量": "多", "气压": "低", "湿度": "低", "带伞": "是"},
            {"云量": "多", "气压": "高", "湿度": "高", "带伞": "是"},
            {"云量": "少", "气压": "低", "湿度": "高", "带伞": "是"},
            {"云量": "少", "气压": "低", "湿度": "低", "带伞": "否"},
            {"云量": "少", "气压": "高", "湿度": "高", "带伞": "否"},
            {"云量": "少", "气压": "高", "湿度": "低", "带伞": "否"},
            {"云量": "多", "气压": "高", "湿度": "低", "带伞": "否"},
            {"云量": "多", "气压": "中", "湿度": "高", "带伞": "是"},
            {"云量": "少", "气压": "中", "湿度": "高", "带伞": "否"},
        ],
    },
    {
        "name": "今晚看什么片",
        "label": "选择",
        "attrs": ["心情", "同伴", "片长"],
        "rows": [
            {"心情": "累", "同伴": "独看", "片长": "短", "选择": "喜剧"},
            {"心情": "累", "同伴": "独看", "片长": "长", "选择": "喜剧"},
            {"心情": "累", "同伴": "约人", "片长": "短", "选择": "喜剧"},
            {"心情": "闲", "同伴": "独看", "片长": "短", "选择": "纪录片"},
            {"心情": "闲", "同伴": "独看", "片长": "长", "选择": "文艺片"},
            {"心情": "闲", "同伴": "约人", "片长": "短", "选择": "喜剧"},
            {"心情": "闲", "同伴": "约人", "片长": "长", "选择": "文艺片"},
            {"心情": "兴奋", "同伴": "约人", "片长": "短", "选择": "动作片"},
            {"心情": "兴奋", "同伴": "约人", "片长": "长", "选择": "动作片"},
            {"心情": "兴奋", "同伴": "独看", "片长": "短", "选择": "动作片"},
            {"心情": "累", "同伴": "约人", "片长": "长", "选择": "喜剧"},
            {"心情": "兴奋", "同伴": "独看", "片长": "长", "选择": "动作片"},
        ],
    },
]


def ds_answer(ds):
    attr, gain = best_attr(ds["rows"], ds["attrs"], ds["label"])
    return attr, gain


# ---------------------------------------------------------------- 显示


def cw(text):
    """按终端显示宽度算长度：中文等宽字符占 2 格。"""
    import unicodedata
    n = 0
    for ch in str(text):
        n += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return n


def pad(text, width, align="center"):
    """按显示宽度补齐/居中。"""
    text = str(text)
    space = max(0, width - cw(text))
    if align == "left":
        return text + " " * space
    if align == "right":
        return " " * space + text
    left = space // 2
    return " " * left + text + " " * (space - left)


def draw_table(ds):
    attrs = ds["attrs"]
    label = ds["label"]
    widths = []
    for a in attrs + [label]:
        w = max([cw(a)] + [cw(r[a]) for r in ds["rows"]])
        widths.append(w + 3)
    head = pad("#", 4, "right") + "  " + "".join(pad(a, w) for a, w in zip(attrs + [label], widths))
    print("   " + head)
    print("   " + "-" * cw(head))
    for i, r in enumerate(ds["rows"], 1):
        line = pad(i, 4, "right") + "  " + "".join(pad(r[a], w) for a, w in zip(attrs + [label], widths))
        print("   " + line)
    print()


def draw_gains(ds):
    label = ds["label"]
    print("   总熵 H(S) = {:.4f} bit（{} 条样本）".format(entropy(ds["rows"], label), len(ds["rows"])))
    print("   各属性信息增益：")
    rows = []
    for a in ds["attrs"]:
        rows.append((a, info_gain(ds["rows"], a, label)))
    for a, g in sorted(rows, key=lambda x: -x[1]):
        bar = "█" * max(1, int(round(g * 60)))
        print("     {:<6s} {:.4f}  {}".format(a, g, bar))
    print("   （增益越高，越能一刀把样本分开）")
    print()


# ---------------------------------------------------------------- 游戏主循环

INTRO = """\
============================================================
  决策树医生 · ID3 信息增益              （输入 help 看命令）
============================================================
给你一张样本表，请挑出「最该做树根」的属性。
评分：不看提示一次选对 20 分；看过 gain 后选对 10 分；选错 0 分。
"""


def play(datasets=DATASETS):
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    print(INTRO)
    total = 0
    idx = 0
    answered = [False] * len(datasets)
    while idx < len(datasets):
        ds = datasets[idx]
        attr, gain = ds_answer(ds)
        used_gain = False
        print("=" * 62)
        print("  第 {}/{} 关：{}    （判定列：{}）".format(idx + 1, len(datasets), ds["name"], ds["label"]))
        print("=" * 62)
        draw_table(ds)

        while True:
            try:
                raw = input("诊断 > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n门诊结束，随时再来。")
                return total
            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0].lower()

            if cmd in ("q", "quit", "exit"):
                print("门诊结束，随时再来。")
                return total

            elif cmd in ("help", "h", "?"):
                print("""
   table            再看样本表
   gain             计算各属性信息增益（本关只能拿 10 分）
   pick 天气         选一个属性做根节点
   tree             展开 ID3 完整决策树（等于看答案，本关 0 分）
   status           总分与进度
   next             下一关
   q                退出

   可选属性：{}
""".format("、".join(ds["attrs"])))

            elif cmd == "table":
                draw_table(ds)

            elif cmd == "gain":
                used_gain = True
                draw_gains(ds)

            elif cmd == "status":
                print("   当前总分 {} / {}，已完成 {} / {} 关。".format(
                    total, 20 * len(datasets), sum(answered), len(datasets)))

            elif cmd == "pick":
                if len(parts) < 2:
                    print("   用法：pick 天气（从 {} 里选）".format("、".join(ds["attrs"])))
                    continue
                choice = parts[1]
                if choice not in ds["attrs"]:
                    print("   没有这个属性，可选：{}".format("、".join(ds["attrs"])))
                    continue
                if answered[idx]:
                    print("   本关已经作答过了，用 next 进入下一关。")
                    continue
                right = (choice == attr)
                pts = 0
                if right:
                    pts = 10 if used_gain else 20
                total += pts
                answered[idx] = True
                if right:
                    print("   正确！根属性是「{}」，信息增益 {:.4f}。本关 +{} 分。".format(attr, gain, pts))
                else:
                    print("   不对。你选「{}」的增益是 {:.4f}，".format(
                        choice, info_gain(ds["rows"], choice, ds["label"])))
                    print("   而「{}」的增益更高：{:.4f}。本关 0 分。".format(attr, gain))
                print("   当前总分：{} 分。想看完整树就输入 tree。".format(total))

            elif cmd == "tree":
                if not answered[idx]:
                    answered[idx] = True
                    print("   （你提前看了答案，本关不得分）")
                print("   ID3 建出的决策树：")
                for line in render_tree(build_tree(ds["rows"], ds["attrs"], ds["label"])):
                    print("     " + line)
                print()

            elif cmd == "next":
                if not answered[idx]:
                    print("   先 pick 作答，或 tree 看答案后再走。")
                    continue
                idx += 1
                break

            else:
                print("   没听懂「{}」，输入 help。".format(raw))

    print("=" * 62)
    print("  五关结束，总分 {} / {}。".format(total, 20 * len(datasets)))
    print("  ID3 的全部智能，就来自一句：每次挑增益最大的属性分家。")
    print("=" * 62)
    return total


# ---------------------------------------------------------------- 自检


def self_check():
    ok = fail = 0

    def chk(cond, msg):
        nonlocal ok, fail
        if cond:
            ok += 1
            print("[OK]   " + msg)
        else:
            fail += 1
            print("[FAIL] " + msg)

    tennis = DATASETS[0]
    rows, label = tennis["rows"], tennis["label"]
    chk(abs(entropy(rows, label) - 0.9403) < 1e-3, "经典打球数据集总熵 0.940")
    chk(abs(entropy(rows[:5], label) - 0.9710) < 1e-3, "前 5 条子集熵 0.971")
    chk(abs(info_gain(rows, "天气", label) - 0.2467) < 1e-3, "天气增益 0.247（教材值）")
    chk(abs(info_gain(rows, "温度", label) - 0.0292) < 1e-3, "温度增益 0.029（教材值）")
    chk(abs(info_gain(rows, "湿度", label) - 0.1518) < 1e-3, "湿度增益 0.152（教材值）")
    chk(abs(info_gain(rows, "风力", label) - 0.0481) < 1e-3, "风力增益 0.048（教材值）")
    chk(best_attr(rows, tennis["attrs"], label)[0] == "天气", "打球数据集根属性 = 天气")

    # 纯节点
    pure = [{"天": "晴", "玩": "是"}, {"天": "晴", "玩": "是"}]
    chk(abs(entropy(pure, "玩")) < 1e-12, "纯样本熵为 0")
    chk(best_attr(pure, ["天"], "玩")[1] == 0.0, "纯样本上任何属性增益都是 0")
    chk(build_tree(pure, ["天"], "玩")[0] == "leaf", "纯样本直接成叶子")

    # 单属性完全决定标签
    perfect = [{"雨": "是", "伞": "带"} for _ in range(3)] + [{"雨": "否", "伞": "不带"} for _ in range(3)]
    chk(abs(info_gain(perfect, "雨", "伞") - 1.0) < 1e-9, "完美划分的属性增益 = 1 bit")
    tr = build_tree(perfect, ["雨"], "伞")
    chk(tr[0] == "node" and len(tr[2]) == 2, "完美属性建出二叉节点")
    chk(all(sub[0] == "leaf" for _, sub in tr[2]), "完美属性下每个分支都是叶子")

    # 每个数据集结构合法
    for i, ds in enumerate(DATASETS):
        n = len(ds["rows"])
        chk(all(set(ds["attrs"]) | {ds["label"]} == set(r.keys()) for r in ds["rows"]),
            "第{}关 每行字段与属性表一致".format(i + 1))
        chk(len(set(tuple(sorted(r.items())) for r in ds["rows"])) == n,
            "第{}关 无重复样本".format(i + 1))
        chk(len(set(r[ds["label"]] for r in ds["rows"])) >= 2,
            "第{}关 标签不单一（否则无信息可分）".format(i + 1))
        a, g = ds_answer(ds)
        chk(a in ds["attrs"] and g >= 0, "第{}关 能算出根属性且增益非负".format(i + 1))
        lines = render_tree(build_tree(ds["rows"], ds["attrs"], ds["label"]))
        chk(len(lines) >= 2 and lines[0].startswith("根"), "第{}关 决策树可渲染且以根开头".format(i + 1))

    # 增益上限不超过总熵
    bad = 0
    for ds in DATASETS:
        h = entropy(ds["rows"], ds["label"])
        for a in ds["attrs"]:
            if info_gain(ds["rows"], a, ds["label"]) > h + 1e-9:
                bad += 1
    chk(bad == 0, "任何属性增益都不超过总熵")

    # 并列时取靠前的属性
    tie = [{"甲": "x", "乙": "x", "标": "正"}, {"甲": "y", "乙": "y", "标": "负"},
           {"甲": "x", "乙": "y", "标": "正"}, {"甲": "y", "乙": "x", "标": "正"}]
    chk(best_attr(tie, ["甲", "乙"], "标")[0] == "甲", "增益并列时取书写顺序靠前的属性")

    # 五个数据集根属性互不为空且覆盖不同算法分支
    roots = [ds_answer(ds)[0] for ds in DATASETS]
    chk(all(r in ds["attrs"] for r, ds in zip(roots, DATASETS)), "五关根属性都落在本关属性表内")
    chk(len(DATASETS) == 5, "共 5 关")

    print()
    print("{} 项 OK，{} 项 FAIL".format(ok, fail))
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if self_check() else 1)
    play()
