#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图灵机沙盘 —— 用五元组规则指挥一台纸带机器（纯标准库，终端交互）

【这是什么】
图灵机只有四样东西：一条格子纸带、一个读写头、一组有限状态、一张规则表。
规则写成五元组：

    q0 1 -> q0 0 L

读作：当我在状态 q0、读到符号 1 时，把它改写成 0，读写头向左移一格，然后进入状态 q0。
移向只能是 L（左）/ R（右）/ N（不动）。符号 `_` 表示空格（纸带空白）。
状态写 `halt` 表示接受停机，写 `rej` 表示拒绝停机。

【怎么玩】
一共有三关，每关都预先规定好初始纸带和读写头位置，你要写出规则让机器算出正确结果：

  第 1 关  二进制加一   纸带如 1011，头在最右一位，要变成 1100
  第 2 关  一进制加法   纸带如 111+11，头在最左，要变成 11111（把 + 变成一个 1、再删掉末尾一个 1）
  第 3 关  aⁿbⁿ 判定   纸带如 aaabbb，等量 a 后接等量 b 则接受，否则拒绝

每关满分 25 分。用一次 hint（看参考解）扣 5 分，每关最多看两次，最低留 5 分。

【命令表】
  add q0 1 -> q0 0 L   添加（或覆盖）一条规则
  del 3                删除第 3 条规则（编号见 rules）
  clear                清空本关全部规则
  rules                列出当前规则
  run 1011             在指定纸带上空跑一次，显示每一步
  test                 跑本关全部测试用例，告诉你过没过
  hint                 看参考解（扣 5 分）
  status               看关卡与得分
  next                 过完本关后进入下一关
  help                 再看一遍命令
  q                    退出

【运行】
  python3 2026-12-07_图灵机沙盘.py
  python3 2026-12-07_图灵机沙盘.py --check    # 不玩，只跑内置自检
"""

import sys

BLANK = "_"
HALT = "halt"
REJECT = "rej"


# ----------------------------------------------------------------------------
# 纸带机器
# ----------------------------------------------------------------------------
def parse_rule(line):
    """把 'q0 1 -> q0 0 L' 解析成 ((state, sym), (new_state, write, move))。"""
    if "->" not in line and "=>" not in line:
        return None, "缺少 -> 箭头"
    left, right = line.replace("=>", "->").split("->", 1)
    lt = [t for t in left.replace(",", " ").split() if t]
    rt = [t for t in right.replace(",", " ").split() if t]
    if len(lt) != 2:
        return None, "箭头左边要恰好两个词：状态 和 读到的符号"
    if len(rt) != 3:
        return None, "箭头右边要恰好三个词：新状态 新符号 移动方向"
    state, sym = lt
    nstate, write, move = rt[0], rt[1], rt[2].upper()
    if len(sym) != 1:
        return None, "读到的符号必须是单个字符（空格请写 _）"
    if len(write) != 1:
        return None, "写入的符号必须是单个字符（空格请写 _）"
    if move not in ("L", "R", "N"):
        return None, "移动方向只能是 L / R / N"
    return ((state, sym), (nstate, write, move)), None


def run(tape, rules, head=0, max_steps=400, trace=False):
    """执行纸带机器。返回 dict：tape/status/steps/trace。"""
    cells = {i: ch for i, ch in enumerate(tape) if ch != BLANK}
    pos, state, steps = head, "q0", 0
    log = []
    status = "running"
    while steps < max_steps:
        sym = cells.get(pos, BLANK)
        if state == HALT:
            status = "halt"
            break
        if state == REJECT:
            status = "rej"
            break
        rule = rules.get((state, sym))
        if rule is None:
            status = "stuck"
            break
        if trace and len(log) < 40:
            log.append((steps, state, pos, render(cells, pos)))
        nstate, write, move = rule
        if write == BLANK:
            cells.pop(pos, None)
        else:
            cells[pos] = write
        pos += {"L": -1, "R": 1, "N": 0}[move]
        state = nstate
        steps += 1
    else:
        status = "loop"
    if trace and len(log) < 40:
        log.append((steps, state, pos, render(cells, pos)))
    return {"tape": tape_text(cells), "status": status, "steps": steps, "trace": log}


def tape_text(cells):
    if not cells:
        return BLANK
    lo, hi = min(cells), max(cells)
    return "".join(cells.get(i, BLANK) for i in range(lo, hi + 1)).strip(BLANK) or BLANK


def render(cells, pos):
    """把纸带画出来，读写头所在格用方括号套住。"""
    if cells:
        lo, hi = min(min(cells), pos), max(max(cells), pos)
    else:
        lo = hi = pos
    out = []
    for i in range(lo, hi + 1):
        ch = cells.get(i, BLANK)
        out.append("[" + ch + "]" if i == pos else " " + ch + " ")
    return "".join(out)


# ----------------------------------------------------------------------------
# 关卡
# ----------------------------------------------------------------------------
# cases 里 mode=equal 表示要求纸带内容等于 expect；mode=halt / rej 表示只看停机状态
LEVELS = [
    {
        "name": "二进制加一",
        "brief": "纸带上是二进制数，读写头停在最右一位。加一后结果留在同一条纸带上。",
        "head": "right",
        "cases": [
            ("1011", "equal", "1100"),
            ("111", "equal", "1000"),
            ("1000", "equal", "1001"),
            ("0", "equal", "1"),
        ],
        "hint": [
            "q0 1 -> q0 0 L",
            "q0 0 -> halt 1 N",
            "q0 _ -> halt 1 N",
        ],
        "tip": "进位只往左传：碰 1 就改成 0 继续左移，碰 0 改成 1 停机；全是 1 时在左边补一个 1。",
    },
    {
        "name": "一进制加法",
        "brief": "纸带形如 111+11，数字用 1 的个数表示。头在最左。算完只留下结果（+ 变成一个 1，末尾再删掉一个 1）。",
        "head": "left",
        "cases": [
            ("111+11", "equal", "11111"),
            ("1+1", "equal", "11"),
            ("11+111", "equal", "11111"),
        ],
        "hint": [
            "q0 1 -> q0 1 R",
            "q0 + -> q0 1 R",
            "q0 _ -> q1 _ L",
            "q1 1 -> halt _ N",
        ],
        "tip": "先一路右行、顺手把 + 改写成 1，走到空格后退一格，把最后那个 1 擦掉就是和。",
    },
    {
        "name": "aⁿbⁿ 判定",
        "brief": "纸带上是若干 a 后面接若干 b。数量相等就 halt（接受），否则 rej（拒绝）。建议把走过的 a 改成 X、b 改成 Y 做标记。",
        "head": "left",
        "cases": [
            ("aaabbb", "halt", None),
            ("ab", "halt", None),
            ("_", "halt", None),
            ("aabbb", "rej", None),
            ("aabb", "halt", None),
            ("ba", "rej", None),
        ],
        "hint": [
            "q0 a -> q1 X R",
            "q0 Y -> q0 Y R",
            "q0 X -> q0 X R",
            "q0 _ -> halt _ N",
            "q0 b -> rej b N",
            "q1 a -> q1 a R",
            "q1 Y -> q1 Y R",
            "q1 b -> q2 Y L",
            "q1 _ -> rej _ N",
            "q2 a -> q2 a L",
            "q2 Y -> q2 Y L",
            "q2 X -> q0 X R",
        ],
        "tip": "一轮只配一对：划掉最左的 a（改 X），右行找到最后一个还没划掉的 b（改 Y），再左行回到 X 处重新开始。多出来的 b 会让 q0 直接撞上 b，那就是拒绝。",
    },
]


def initial_head(tape, head):
    if head == "right":
        return max(len(tape) - 1, 0)
    return 0


def check_level(level, rules):
    """返回 (是否全过, [(输入, 期望描述, 实际, 是否通过)])"""
    rows, ok_all = [], True
    for tape, mode, expect in level["cases"]:
        res = run(tape, rules, head=initial_head(tape, level["head"]))
        if mode == "equal":
            ok = res["status"] == "halt" and res["tape"] == expect
            want = "停机且纸带=" + expect
        elif mode == "halt":
            ok = res["status"] == "halt"
            want = "接受停机"
        else:
            ok = res["status"] == "rej"
            want = "拒绝停机"
        actual = res["tape"] + " / " + res["status"]
        rows.append((tape, want, actual, ok))
        ok_all = ok_all and ok
    return ok_all, rows


# ----------------------------------------------------------------------------
# 交互
# ----------------------------------------------------------------------------
BANNER = """
==========================================================
                 图 灵 机 沙 盘
   一条纸带 · 一个读写头 · 一张规则表，就够算了
==========================================================
"""


def show_status(level_i, rules, score, hints_used, passed):
    lv = LEVELS[level_i]
    print("\n第 %d 关：%s" % (level_i + 1, lv["name"]))
    print("  " + lv["brief"])
    print("  规则 %d 条   hint 已用 %d 次（每次 -5）" % (len(rules), hints_used))
    print("  本关得分 %d / 25   累计 %d / %d" % (score[level_i], sum(score), 25 * len(LEVELS)))
    if passed[level_i]:
        print("  状态：已通过，输入 next 进入下一关")
    else:
        print("  状态：未通过，写好规则后 test")
    print("\n  本关用例：")
    for tape, mode, expect in lv["cases"]:
        if mode == "equal":
            tail = "→ 必须停机且纸带变成 %s" % expect
        elif mode == "halt":
            tail = "→ 必须接受停机"
        else:
            tail = "→ 必须拒绝停机"
        print("    %-8s %s" % (tape, tail))


def play():
    print(BANNER)
    print("  目标：写出五元组规则，让机器把每关的纸带算对。输入 help 看命令。")
    level_i = 0
    score = [0] * len(LEVELS)
    hints_used = [0] * len(LEVELS)
    passed = [False] * len(LEVELS)
    rules = {}
    while True:
        lv = LEVELS[level_i]
        try:
            raw = input("\n[第%d关] > " % (level_i + 1)).strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            return
        if not raw:
            continue
        cmd, _, arg = raw.partition(" ")
        cmd = cmd.lower()
        arg = arg.strip()

        if cmd in ("q", "quit", "exit"):
            print("本日累计 %d / %d 分，下次再来。" % (sum(score), 25 * len(LEVELS)))
            return
        elif cmd == "help":
            print("  add 规则 | del 编号 | clear | rules | run 纸带 | test | hint | status | next | q")
        elif cmd == "add":
            key, err = parse_rule(arg)
            if err:
                print("  规则格式不对：" + err)
            else:
                rules[key[0]] = key[1]
                print("  已添加：%s %s -> %s %s %s" % (key[0][0], key[0][1], key[1][0], key[1][1], key[1][2]))
        elif cmd == "del":
            try:
                n = int(arg)
            except ValueError:
                print("  用法：del 3")
                continue
            items = list(rules.items())
            if 1 <= n <= len(items):
                k = items[n - 1][0]
                del rules[k]
                print("  已删除第 %d 条" % n)
            else:
                print("  编号超出范围（共 %d 条）" % len(items))
        elif cmd == "clear":
            rules = {}
            print("  已清空规则")
        elif cmd == "rules":
            if not rules:
                print("  （还没有规则）")
            for i, ((st, sy), (ns, wr, mv)) in enumerate(rules.items(), 1):
                print("  %2d. %s %s -> %s %s %s" % (i, st, sy, ns, wr, mv))
        elif cmd == "run":
            tape = arg
            if not tape:
                print("  用法：run 1011")
                continue
            res = run(tape, rules, head=initial_head(tape, lv["head"]), trace=True)
            print("  初始纸带（头位置）：")
            for step, st, pos, pic in res["trace"]:
                print("    %3d  %-5s %s" % (step, st, pic))
            print("  结果：%s / %s / 共 %d 步" % (res["tape"], res["status"], res["steps"]))
        elif cmd == "test":
            ok, rows = check_level(lv, rules)
            print()
            for tape, want, actual, good in rows:
                print("  [%s] %-8s 期望 %-18s 实际 %s" % ("OK" if good else "×", tape, want, actual))
            if ok:
                passed[level_i] = True
                got = max(5, 25 - 5 * hints_used[level_i])
                score[level_i] = max(score[level_i], got)
                print("\n  过关！第 %d 关得 %d / 25（hint 用了 %d 次）。" % (level_i + 1, score[level_i], hints_used[level_i]))
                if level_i == len(LEVELS) - 1:
                    print("  三关全清，累计 %d / 75。你今天亲手编程了一台图灵机。" % sum(score))
                else:
                    print("  输入 next 进入下一关。")
            else:
                print("\n  还没全过。可以 run 某个用例看机器到底走到哪一步。")
        elif cmd == "hint":
            if hints_used[level_i] >= 2:
                print("  本关 hint 次数已用完。")
            else:
                hints_used[level_i] += 1
                print("  参考解（-5 分）：")
                for line in lv["hint"]:
                    print("    " + line)
                print("  " + lv["tip"])
        elif cmd == "status":
            show_status(level_i, rules, score, hints_used[level_i], passed)
        elif cmd == "next":
            if not passed[level_i]:
                print("  本关还没通过。")
            elif level_i == len(LEVELS) - 1:
                print("  已经是最后一关了。")
            else:
                level_i += 1
                rules = {}
                print("\n  进入第 %d 关：%s" % (level_i + 1, LEVELS[level_i]["name"]))
                print("  " + LEVELS[level_i]["brief"])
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

    # 规则解析
    k, err = parse_rule("q0 1 -> q0 0 L")
    chk(err is None and k == (("q0", "1"), ("q0", "0", "L")), "解析标准规则")
    k, err = parse_rule("q0,1 => q1,X,R")
    chk(err is None and k[1] == ("q1", "X", "R"), "解析逗号与箭头变体")
    chk(parse_rule("q0 1 q1 0 L")[1] is not None, "缺箭头报错")
    chk(parse_rule("q0 1 -> q0 0 U")[1] is not None, "非法方向报错")
    chk(parse_rule("q0 11 -> q0 0 L")[1] is not None, "多字符符号报错")

    # 三关参考解全部通过
    for lv in LEVELS:
        rs = {}
        for line in lv["hint"]:
            kk, e = parse_rule(line)
            assert e is None, line
            rs[kk[0]] = kk[1]
        good, rows = check_level(lv, rs)
        chk(good, "参考解通过 " + lv["name"])
        for tape, want, actual, g in rows:
            chk(g, "%s 用例 %s" % (lv["name"], tape))

    # 空规则表应卡住
    r = run("1011", {}, head=3)
    chk(r["status"] == "stuck", "没有规则时状态为 stuck")

    # 死循环要被步数上限截住
    loop_rules = {("q0", BLANK): ("q0", BLANK, "R")}
    r = run("111", loop_rules, head=10, max_steps=50)
    chk(r["status"] == "loop", "空白格上空转被步数上限截住")
    # 单条右移规则走到纸带尽头会卡住（没有空格规则）
    chk(run("111", {("q0", "1"): ("q0", "1", "R")}, head=0)["status"] == "stuck", "右移出界判定为卡住")

    # 纸带渲染：头位置用方括号标出
    pic = render({0: "1", 1: "0"}, 1)
    chk(pic == " 1 [0]", "头位置标记正确")

    # 加一的具体结果
    rs = {("q0", "1"): ("q0", "0", "L"), ("q0", "0"): (HALT, "1", "N"), ("q0", BLANK): (HALT, "1", "N")}
    chk(run("1011", rs, head=3)["tape"] == "1100", "1011+1=1100")
    chk(run("1", rs, head=0)["tape"] == "10", "1+1=10（补位）")

    # 一进制加法
    rs = {
        ("q0", "1"): ("q0", "1", "R"),
        ("q0", "+"): ("q0", "1", "R"),
        ("q0", BLANK): ("q1", BLANK, "L"),
        ("q1", "1"): (HALT, BLANK, "N"),
    }
    chk(run("111+11", rs, head=0)["tape"] == "11111", "3+2=5")
    chk(run("1+1", rs, head=0)["tape"] == "11", "1+1=2")

    # aⁿbⁿ：参考解应为 6 个用例全过
    lv3 = LEVELS[2]
    rs = {}
    for line in lv3["hint"]:
        kk, _ = parse_rule(line)
        rs[kk[0]] = kk[1]
    good, rows = check_level(lv3, rs)
    chk(good and len(rows) == 6, "aⁿbⁿ 六个用例全过")

    print("自检完成：%d 项 OK，%d 项 FAIL" % (ok, fail))
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if self_check() else 1)
    play()
