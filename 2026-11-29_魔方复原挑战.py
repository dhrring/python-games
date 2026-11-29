# -*- coding: utf-8 -*-
"""
魔方复原挑战 —— 三阶魔方（3×3×3）复原小游戏

【玩法简介】
电脑会把一只复原好的三阶魔方打乱（给出打乱公式），你要在限定步数内
把它转回六面同色。你输入的每一步都会真实作用在魔方状态上，屏幕会实时
画出魔方展开图。

【命令】
  直接输入转动记号，可一次输入多步，用空格分隔，例如：R U R' U'
    U / D / L / R / F / B  … 顺时针转对应面 90°（U 上、D 下、L 左、R 右、F 前、B 后）
    X'                     … 逆时针 90°（例如 R'）
    X2                     … 转 180°（例如 U2）
  help                     … 查看命令说明
  hint                     … 提示本关解法（-6 分，每关一次）
  reset                    … 重来本关（打乱序列不变）
  空行                     … 重新显示当前魔方
  q                        … 退出游戏

【计分】
  共 5 关，每关满分 20 分；用提示扣 6 分；步数用尽仍未复原则该关 0 分。

【运行】
  python3 2026-11-29_魔方复原挑战.py          正常游玩
  python3 2026-11-29_魔方复原挑战.py --check  运行内置自检
"""

import math
import random
import sys

# ---------------------------------------------------------------- 魔方核心
FACES = "URFDLB"
NORMALS = {
    "U": (0, 1, 0), "R": (1, 0, 0), "F": (0, 0, 1),
    "D": (0, -1, 0), "L": (-1, 0, 0), "B": (0, 0, -1),
}
SOLVED = [f for f in FACES for _ in range(9)]


def facelet_pos(face, r, c):
    """把 (面, 行, 列) 映射成 3D 坐标；六个面均按「正视该面」的行列约定。"""
    if face == "U":
        return (c - 1, 1, r - 1)
    if face == "D":
        return (c - 1, -1, 1 - r)
    if face == "F":
        return (c - 1, 1 - r, 1)
    if face == "B":
        return (1 - c, 1 - r, -1)
    if face == "R":
        return (1, 1 - r, 1 - c)
    return (-1, 1 - r, c - 1)          # L


POS = {(f, r, c): facelet_pos(f, r, c) for f in FACES for r in range(3) for c in range(3)}
BACK = {}
for (f, r, c), p in POS.items():
    BACK[(tuple(round(x, 6) for x in p), NORMALS[f])] = (f, r, c)


def _rot(vec, axis, deg):
    """绕 axis 按右手定则旋转 deg 度（90 的整数倍，坐标均为 -1/0/1，可精确取整）。"""
    th = math.radians(deg)
    co, si = round(math.cos(th)), round(math.sin(th))
    x, y, z = vec
    nx, ny, nz = axis
    dot = x * nx + y * ny + z * nz
    cr = (ny * z - nz * y, nz * x - nx * z, nx * y - ny * x)
    return tuple(round(vec[i] * co + cr[i] * si + axis[i] * dot * (1 - co), 6) for i in range(3))


def turn_map(face, clockwise=True):
    """生成一次面转的置换表：新魔方[dst] = 旧魔方[src]。"""
    axis = NORMALS[face]
    ang = -90 if clockwise else 90          # 站在该面外看，顺时针 = 绕外法线 -90°
    mapping = list(range(54))
    for f in FACES:
        for r in range(3):
            for c in range(3):
                src = FACES.index(f) * 9 + r * 3 + c
                p = POS[(f, r, c)]
                if p[0] * axis[0] + p[1] * axis[1] + p[2] * axis[2] != 1:
                    continue                # 不在该层，不动
                np_ = _rot(p, axis, ang)
                nn_ = _rot(NORMALS[f], axis, ang)
                nf, nr, nc = BACK[(np_, nn_)]
                mapping[FACES.index(nf) * 9 + nr * 3 + nc] = src
    return mapping


TURNS = {}
for _f in FACES:
    TURNS[_f] = turn_map(_f, True)
    TURNS[_f + "'"] = turn_map(_f, False)
    TURNS[_f + "2"] = turn_map(_f, True)


def apply_turn(cube, token):
    """执行单个记号（如 R、R'、U2），返回新魔方。"""
    if not token or token[0] not in FACES:
        raise ValueError("非法记号：" + repr(token))
    m = TURNS[token[0]]
    cnt = 1 if len(token) == 1 else (2 if token[1] == "2" else 3)
    out = list(cube)
    for _ in range(cnt):
        tmp = [None] * 54
        for dst, src in enumerate(m):
            tmp[dst] = out[src]
        out = tmp
    return out


def apply_sequence(cube, seq):
    for tok in seq.split():
        cube = apply_turn(cube, tok)
    return cube


def invert_sequence(seq):
    out = []
    for tok in seq.split()[::-1]:
        face, suf = tok[0], tok[1:]
        out.append(face + ("'" if suf == "" else "" if suf == "'" else "2"))
    return " ".join(out)


def is_solved(cube):
    return all(cube[f * 9:(f + 1) * 9] == [c] * 9 for f, c in enumerate(FACES))


def make_scramble(length, rng):
    """生成打乱序列：相邻两步不同面，且不出现同面可抵消的组合。"""
    seq = []
    last = None
    while len(seq) < length:
        face = rng.choice(FACES)
        if face == last:
            continue
        seq.append(face + rng.choice(["", "'", "2"]))
        last = face
    return " ".join(seq)


def _block(cube, face):
    i = FACES.index(face) * 9
    lines = ["┌───┬───┬───┐"]
    for r in range(3):
        lines.append("│" + "│".join(" %s " % cube[i + r * 3 + c] for c in range(3)) + "│")
        lines.append("├───┼───┼───┤" if r < 2 else "└───┴───┴───┘")
    return lines


def render(cube):
    """生成魔方展开图：上排 U，中排 L F R B，下排 D。"""
    titles = {"U": "上(U)", "D": "下(D)", "L": "左(L)", "F": "前(F)", "R": "右(R)", "B": "后(B)"}
    gap = "  "
    up = _block(cube, "U")
    lines = ["        " + titles["U"]]
    lines += ["        " + s for s in up]
    lines.append("")
    lines.append("  ".join(titles[f].center(13) for f in ("L", "F", "R", "B")))
    blocks = [_block(cube, f) for f in ("L", "F", "R", "B")]
    for j in range(7):
        lines.append(gap.join(b[j] for b in blocks))
    lines.append("")
    lines.append("        " + titles["D"])
    lines += ["        " + s for s in _block(cube, "D")]
    return "\n".join(lines)


# ---------------------------------------------------------------- 游戏主体
LEVELS = [
    {"name": "第一关 · 一手之遥", "len": 1, "budget": 3},
    {"name": "第二关 · 三步棋", "len": 3, "budget": 6},
    {"name": "第三关 · 小试身手", "len": 5, "budget": 9},
    {"name": "第四关 · 七步成诗", "len": 7, "budget": 13},
    {"name": "第五关 · 九转还魂", "len": 9, "budget": 18},
]

HELP = """【转动记号】
  U 上层顺时针   D 底层顺时针   L 左层顺时针
  R 右层顺时针   F 前层顺时针   B 后层顺时针
  加 ' 表示逆时针（R'），加 2 表示 180°（U2）
  可一次输入多步，用空格分隔

【命令】
  help   显示本说明        hint   提示本关解法（-6 分，每关一次）
  reset  重来本关          空行   重画魔方
  q      退出"""


def explain(token):
    face_cn = {"U": "上层", "D": "底层", "L": "左层", "R": "右层", "F": "前层", "B": "后层"}
    suf = token[1:]
    direction = "顺时针" if suf == "" else ("逆时针" if suf == "'" else "180°")
    return "%s %s" % (face_cn[token[0]], direction)


def parse_moves(text):
    """解析一行输入，返回 (合法记号列表, 非法记号列表)。"""
    ok, bad = [], []
    for tok in text.split():
        t = tok.strip()
        if not t:
            continue
        if t[0].upper() in FACES and t[1:] in ("", "'", "2"):
            ok.append(t[0].upper() + t[1:])
        else:
            bad.append(t)
    return ok, bad


def play_level(idx, level, rng, out, ask):
    scramble = make_scramble(level["len"], rng)
    cube = apply_sequence(SOLVED[:], scramble)
    budget = level["budget"]
    used = 0
    hinted = False
    penalty = 0

    out("")
    out("=" * 62)
    out("%s　（打乱 %d 步，限 %d 步内复原）" % (level["name"], level["len"], budget))
    out("=" * 62)
    out("打乱公式： %s" % scramble)
    out("提示：打乱公式的逆序就是一条解法，但要自己数清顺序。")
    out(render(cube))
    out("已用步数 0 / %d" % budget)

    while True:
        if is_solved(cube):
            score = max(0, 20 - penalty)
            out("★ 复原成功！本关得分 %d（用步 %d / 上限 %d）" % (score, used, budget))
            return score
        if used >= budget:
            out("✗ 步数用尽，本关未复原，得 0 分。")
            out("参考解法： %s" % invert_sequence(scramble))
            return 0
        raw = ask("第 %d 步 > " % (used + 1))
        if raw is None or raw.strip().lower() == "q":
            return None
        line = raw.strip().lower()
        if line == "":
            out(render(cube))
            out("已用步数 %d / %d" % (used, budget))
            continue
        if line == "help":
            out(HELP)
            continue
        if line == "hint":
            if hinted:
                out("本关提示已经用过了。")
            else:
                hinted = True
                penalty += 6
                out("提示：这是一条可行解法（按顺序输入）→  %s" % invert_sequence(scramble))
                out("（本关可得分数降至 %d）" % max(0, 20 - penalty))
            continue
        if line == "reset":
            cube = apply_sequence(SOLVED[:], scramble)
            used = 0
            penalty_level = penalty
            out("已重来本关（打乱不变，已用步数清零，提示扣分保留 %d）。" % penalty_level)
            out(render(cube))
            continue

        moves, bad = parse_moves(line)
        if bad:
            out("无法识别：%s（记号只用 U D L R F B 加 ' 或 2）" % " ".join(bad))
        if not moves:
            continue
        need = len(moves)
        if used + need > budget:
            out("这 %d 步会超出步数上限（剩余 %d 步），请少输几步。" % (need, budget - used))
            continue

        cube = apply_sequence(cube, " ".join(moves))
        used += need
        for tok in moves:
            out("  %-3s %s" % (tok, explain(tok)))
        out(render(cube))
        out("已用步数 %d / %d" % (used, budget))


def main(argv):
    rng = random.Random()
    buf = []

    def out(s=""):
        buf.append(str(s))
        print(s)

    def ask(prompt):
        try:
            return input(prompt)
        except EOFError:
            return None

    out("╭" + "─" * 62 + "╮")
    out("  魔方复原挑战 · 三阶魔方 3×3×3 终端版")
    out("  电脑打乱，你来复原；输入 like  R U R' U2  这样的转动记号")
    out("  输入 help 看说明，q 退出。")
    out("╰" + "─" * 62 + "╯")
    out("")

    total = 0
    for i, level in enumerate(LEVELS, 1):
        score = play_level(i, level, rng, out, ask)
        if score is None:
            out("")
            out("已退出。本局累计得分 %d 分。" % total)
            return 0
        total += score
        out("当前累计：%d 分" % total)

    out("")
    out("=" * 62)
    if total >= 96:
        rank = "魔方大师 —— 六面归位，一手干净利落"
    elif total >= 76:
        rank = "熟练玩家 —— 逆序逻辑已经刻进肌肉记忆"
    elif total >= 50:
        rank = "入门好手 —— 再练练逆序，速度还能翻倍"
    else:
        rank = "新手 —— 先记住：打乱公式倒着写就是解法"
    out("五关全部结束，总分 %d / 100" % total)
    out("评级：%s" % rank)
    out("=" * 62)
    return 0


# ---------------------------------------------------------------- 自检
def check():
    global make_scramble
    ok = True

    def case(name, got, want):
        nonlocal ok
        good = got == want
        ok = ok and good
        print("%s %s（实际 %r，期望 %r）" % ("[OK]  " if good else "[FAIL]", name, got, want))

    # 1. 单位转动 4 次 = 原状态
    lab = [f + str(i) for f in FACES for i in range(9)]
    for f in FACES:
        case("%s 面转四次复原" % f, apply_sequence(lab[:], " ".join([f] * 4)) == lab, True)
        case("%s 与 %s' 互逆" % (f, f), apply_sequence(apply_sequence(lab[:], f), f + "'") == lab, True)
        case("%s2 自逆" % f, apply_sequence(lab[:], f + "2 " + f + "2") == lab, True)

    # 2. 群论事实：<R,U> 群阶 105，(R U R' U') 阶 6
    c, n = apply_sequence(SOLVED[:], "R U"), 1
    while c != SOLVED and n < 400:
        c = apply_sequence(c, "R U")
        n += 1
    case("<R,U> 群阶", n, 105)
    c, n = apply_sequence(SOLVED[:], "R U R' U'"), 1
    while c != SOLVED and n < 100:
        c = apply_sequence(c, "R U R' U'")
        n += 1
    case("(R U R' U') 阶", n, 6)

    # 3. 贴纸守恒：每面颜色仍为 9 个
    rng = random.Random(20261129)
    for _ in range(200):
        s = make_scramble(rng.randint(1, 15), rng)
        cube = apply_sequence(SOLVED[:], s)
        if not all(cube.count(f) == 9 for f in FACES):
            case("随机打乱后颜色守恒", False, True)
            break
    else:
        case("随机打乱后颜色守恒（200 例）", True, True)

    # 4. 逆序复原
    for _ in range(200):
        s = make_scramble(rng.randint(1, 20), rng)
        if apply_sequence(apply_sequence(SOLVED[:], s), invert_sequence(s)) != SOLVED:
            case("逆序复原（200 例）", False, True)
            break
    else:
        case("逆序复原（200 例）", True, True)

    # 5. 打乱序列相邻不同面、且确实被打乱
    for L in (1, 3, 5, 7, 9, 12):
        s = make_scramble(L, rng)
        toks = s.split()
        case("长度 %d 打乱的面不连续" % L, all(toks[i][0] != toks[i + 1][0] for i in range(len(toks) - 1)), True)
        case("长度 %d 打乱非复原态" % L, apply_sequence(SOLVED[:], s) != SOLVED, True)

    # 6. 解析器
    case("解析合法输入（含小写）", parse_moves("R u2 F' b"), (["R", "U2", "F'", "B"], []))
    case("解析非法输入", parse_moves("X R3 M"), ([], ["X", "R3", "M"]))
    case("混入非法记号", parse_moves("R Q R'"), (["R", "R'"], ["Q"]))

    # 7. 关卡数据合理性
    case("五关数量", len(LEVELS), 5)
    case("每关步数上限不小于打乱长度", all(lv["budget"] > lv["len"] for lv in LEVELS), True)
    case("满分合计", sum(20 for _ in LEVELS), 100)

    # 8. 计分：提示扣分不打负
    case("提示一次得分", max(0, 20 - 6), 14)
    case("提示两次得分", max(0, 20 - 12), 8)

    # 9. 模拟游玩：按逆序输入必过关
    seq_log = []

    def fake_ask(prompt):
        return seq_log.pop(0) if seq_log else None

    orig_scramble = make_scramble
    make_scramble = lambda L, rng: "R"
    seq_log[:] = ["r'"]
    got = play_level(1, {"name": "T", "len": 1, "budget": 3}, random.Random(7), lambda s="": None, fake_ask)
    case("模拟一关逆序必过", got, 20)
    seq_log[:] = []
    got = play_level(1, {"name": "T", "len": 1, "budget": 3}, random.Random(7), lambda s="": None, fake_ask)
    case("EOF 退出返回 None", got, None)
    seq_log[:] = ["U"]
    got = play_level(1, {"name": "T", "len": 1, "budget": 1}, random.Random(7), lambda s="": None, fake_ask)
    case("步数用尽判负", got, 0)
    seq_log[:] = ["Q"]
    got = play_level(1, {"name": "T", "len": 1, "budget": 3}, random.Random(7), lambda s="": None, fake_ask)
    case("q 退出返回 None", got, None)
    seq_log[:] = ["help", "", "X", "HINT", "r'"]
    got = play_level(1, {"name": "T", "len": 1, "budget": 3}, random.Random(7), lambda s="": None, fake_ask)
    case("help/空行/非法/提示后仍可过关", got, 14)
    make_scramble = orig_scramble

    print("")
    print("自检通过 ✅" if ok else "自检失败 ❌")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    try:
        sys.exit(main(sys.argv))
    except (EOFError, KeyboardInterrupt):
        print("\n已退出。")
    except BrokenPipeError:
        sys.stdout.close()