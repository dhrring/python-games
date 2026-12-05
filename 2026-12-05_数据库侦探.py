#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数据库侦探 —— 写 SQL 查案（纯标准库，用 sqlite3）

四关递进：单表筛选 → 分组聚合 → 多表连接 → 子查询/反连接。
你只需要写一条 SELECT，系统拿真实数据库执行，和标准答案逐行比对。

运行方式：
    python3 2026-12-05_数据库侦探.py          # 开始玩
    python3 2026-12-05_数据库侦探.py --check  # 跑自检（约 40 项断言）

库里有两张表：
    班级(id, 名称, 老师)   4 个班
    学生(id, 姓名, 班级, 分数)  12 名同学，班级 存的是 班级.id

命令表：
    schema          查看表结构与数据字典
    data 学生       查看某张表的前几行（表名可写 学生 或 班级）
    hint            要一条提示（本关扣 3 分）
    skip            放弃本关，看标准答案（本关得 0 分）
    status          查看当前关卡与得分
    next            通过本关后进入下一关
    help            再显示一遍命令表
    q               退出
    （其它任何输入都会被当成 SQL 执行并判定）

计分：每关 25 分。首次答对得 25，每答错一次扣 5（最少 5），用提示扣 3，skip 得 0。
满分 100。
"""

import contextlib
import io
import re
import sqlite3
import sys

# ----------------------------------------------------------------------------
# 数据库
# ----------------------------------------------------------------------------

SCHEMA_SQL = """
CREATE TABLE 班级 (
    id   INTEGER PRIMARY KEY,
    名称 TEXT NOT NULL,
    老师 TEXT NOT NULL
);
CREATE TABLE 学生 (
    id   INTEGER PRIMARY KEY,
    姓名 TEXT NOT NULL,
    班级 INTEGER NOT NULL REFERENCES 班级(id),
    分数 INTEGER NOT NULL
);
"""

CLASSES = [
    (1, "高一(1)班", "李明"),
    (2, "高一(2)班", "王芳"),
    (3, "高二(1)班", "张伟"),
    (4, "高二(2)班", "陈静"),
]

STUDENTS = [
    (1, "丁浩睿", 1, 91),
    (2, "赵敏", 1, 88),
    (3, "钱进", 2, 95),
    (4, "孙悦", 2, 79),
    (5, "李雷", 3, 62),
    (6, "韩梅梅", 3, 84),
    (7, "周杰", 4, 58),
    (8, "吴迪", 4, 97),
    (9, "郑爽", 1, 73),
    (10, "冯巩", 2, 86),
    (11, "陈数", 3, 90),
    (12, "褚岩", 4, 69),
]

STEP_LIMIT = 400000  # 单条查询最多消耗的虚拟机步数，防止死循环把程序挂住


def build_db():
    """每次判定都新建一个内存库，玩家怎么折腾都影响不到下一关。"""
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA_SQL)
    con.executemany("INSERT INTO 班级 VALUES (?,?,?)", CLASSES)
    con.executemany("INSERT INTO 学生 VALUES (?,?,?,?)", STUDENTS)
    con.commit()
    return con


class QueryAborted(Exception):
    pass


def run_query(sql):
    """执行一条查询，返回 (列名列表, 行列表)。超长查询会被强制中断。"""
    con = build_db()
    steps = [0]

    def watchdog():
        steps[0] += 1000
        return 1 if steps[0] > STEP_LIMIT else 0

    con.set_progress_handler(watchdog, 1000)
    try:
        cur = con.execute(sql)
        rows = cur.fetchall()
        cols = [d[0] for d in (cur.description or [])]
    except sqlite3.OperationalError as exc:
        if "interrupted" in str(exc).lower():
            raise QueryAborted("查询跑得太久，被强行中断（是不是写出了死循环？）")
        raise
    finally:
        con.close()
    return cols, rows


# ----------------------------------------------------------------------------
# 关卡
# ----------------------------------------------------------------------------

LEVELS = [
    {
        "n": 1,
        "title": "第一案：尖子生名单",
        "brief": "找出所有分数不低于 90 分的同学，按分数从高到低排列，只要姓名这一列。",
        "solution": "SELECT 姓名 FROM 学生 WHERE 分数 >= 90 ORDER BY 分数 DESC",
        "hints": [
            "只要一列，所以 SELECT 后面只跟 姓名。",
            "条件写在 WHERE 分数 >= 90，排序是 ORDER BY 分数 DESC。",
        ],
    },
    {
        "n": 2,
        "title": "第二案：各班最高分",
        "brief": "统计每个班级的最高分，显示班级编号和最高分，按最高分从高到低排列。",
        "solution": "SELECT 班级, MAX(分数) FROM 学生 GROUP BY 班级 ORDER BY MAX(分数) DESC",
        "hints": [
            "按班级分组：GROUP BY 班级；组内取最大：MAX(分数)。",
            "SELECT 里的列要么在 GROUP BY 里，要么被聚合函数包住。",
        ],
    },
    {
        "n": 3,
        "title": "第三案：班主任是谁",
        "brief": "列出分数达到 90 分的同学姓名和他所在班级的班主任，按分数从高到低排列。",
        "solution": (
            "SELECT 学生.姓名, 班级.老师 FROM 学生 "
            "JOIN 班级 ON 学生.班级 = 班级.id WHERE 学生.分数 >= 90 ORDER BY 学生.分数 DESC"
        ),
        "hints": [
            "班级表里存的是名字，学生表里只存了班级编号，得用 JOIN 接起来。",
            "连接条件：学生.班级 = 班级.id；两个表都有 id，所以列名前要带表名。",
        ],
    },
    {
        "n": 4,
        "title": "第四案：全员过关的班",
        "brief": "找出「班里没有任何一位同学分数低于 70」的班级，只显示班级名称，按班级编号升序。",
        "solution": (
            "SELECT 名称 FROM 班级 WHERE id NOT IN "
            "(SELECT 班级 FROM 学生 WHERE 分数 < 70) ORDER BY id"
        ),
        "hints": [
            "换个角度想：哪些班级「出现过」不及格的人？先把它查出来。",
            "用 NOT IN 加一个子查询，或者用 NOT EXISTS。",
        ],
    },
]

FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|create|alter|attach|detach|pragma|vacuum|replace|reindex)\b",
    re.IGNORECASE,
)


def norm(rows):
    out = []
    for row in rows:
        cells = []
        for value in row:
            if isinstance(value, float):
                cells.append(round(value, 6))
            else:
                cells.append(value)
        out.append(tuple(cells))
    return out


def checked_sql(sql):
    """安全检查：只放行单条查询。返回 (ok, 消息)。"""
    body = sql.strip().rstrip(";").strip()
    if not body:
        return False, "空语句。"
    if ";" in body:
        return False, "一次只允许提交一条语句，别加第二个分号。"
    if FORBIDDEN.search(body):
        return False, "这是只读案发现场，只能写 SELECT 查询，不许改数据。"
    head = body.split(None, 1)[0].upper()
    if head not in ("SELECT", "WITH"):
        return False, "查询要以 SELECT 开头（或者用 WITH 起头的公用表表达式）。"
    return True, ""


def judge(level, sql):
    """返回 (是否通过, 提示消息, 你的结果列, 你的结果行)。"""
    ok, msg = checked_sql(sql)
    if not ok:
        return False, msg, [], []
    try:
        cols, rows = run_query(sql)
    except QueryAborted as exc:
        return False, str(exc), [], []
    except sqlite3.Error as exc:
        return False, "SQL 报错：%s" % exc, [], []

    exp_cols, exp_rows = run_query(level["solution"])
    mine = norm(rows)
    truth = norm(exp_rows)

    if len(cols) != len(exp_cols):
        return False, "结果的列数不对：这一关要 %d 列，你给了 %d 列。" % (
            len(exp_cols), len(cols)), cols, rows
    if mine == truth:
        return True, "命中！结果与预期完全一致。", cols, rows
    if sorted(map(repr, mine)) == sorted(map(repr, truth)):
        return False, "内容全对，但顺序不对——检查 ORDER BY。", cols, rows
    if len(mine) != len(truth):
        return False, "行数不对：应有 %d 行，你返回了 %d 行。" % (
            len(truth), len(mine)), cols, rows
    return False, "行数和列数都对，但有格子里的值不一样。", cols, rows


# ----------------------------------------------------------------------------
# 界面
# ----------------------------------------------------------------------------

HELP = """------------- 命令表 -------------
schema          看表结构和数据字典
data 学生       看某张表（学生 / 班级）的前几行
hint            要提示（本关扣 3 分）
skip            放弃本关看答案（本关 0 分）
status          看当前关卡和得分
next            通过后进入下一关
help            再显示这份命令表
q               退出
其它输入        当成 SQL 执行并判定
----------------------------------"""


def show_table(name):
    con = build_db()
    try:
        cols = [d[0] for d in con.execute("SELECT * FROM %s LIMIT 0" % name).description]
        rows = con.execute("SELECT * FROM %s" % name).fetchall()
    except sqlite3.Error:
        return "没有这张表。可用的表：学生、班级。"
    finally:
        con.close()
    lines = ["  %s: %s" % (name, cols)]
    for row in rows[:5]:
        lines.append("    " + " | ".join(str(v) for v in row))
    if len(rows) > 5:
        lines.append("    …… 共 %d 行（data 只展示前 5 行）" % len(rows))
    return "\n".join(lines)


def print_result(cols, rows):
    if not cols:
        print("  （无结果）")
        return
    print("  " + " | ".join(str(c) for c in cols))
    for row in rows[:8]:
        print("  " + " | ".join("" if v is None else str(v) for v in row))
    if len(rows) > 8:
        print("  …… 共 %d 行" % len(rows))
    if not rows:
        print("  （0 行）")


def play():
    print("=" * 62)
    print("  数据库侦探 —— 用 SQL 查案")
    print("=" * 62)
    print("仓库里有两张表：班级(id,名称,老师)、学生(id,姓名,班级,分数)。")
    print("每关写一条 SELECT，系统会拿真实数据库执行并和标准答案比对。")
    print("输入 help 看命令表，直接敲 SQL 就是答题。\n")

    idx = 0
    score = 0
    while True:
        if idx >= len(LEVELS):
            print("=" * 62)
            print("四案全部告破！总分 %d / 100。" % score)
            if score >= 95:
                print("评价：人形查询优化器，闭着眼都能写对 JOIN。")
            elif score >= 75:
                print("评价：合格的数据库侦探，证据链基本完整。")
            elif score >= 50:
                print("评价：能办案，但还得翻手册。")
            else:
                print("评价：先把 SELECT / GROUP BY / JOIN 的顺序记熟吧。")
            print("=" * 62)
            return
        lv = LEVELS[idx]
        base = 25
        used_hint = False
        print("\n" + "-" * 62)
        print("第 %d 关｜%s" % (lv["n"], lv["title"]))
        print("-" * 62)
        print(lv["brief"])
        print("表结构不熟就敲 schema；卡住了敲 hint。")

        while True:
            try:
                raw = input("\nSQL> ").strip()
            except EOFError:
                print()
                return
            if not raw:
                continue
            low = raw.lower()
            if low in ("q", "quit", "exit", "退出"):
                print("收工。当前总分 %d 分，下次继续。" % score)
                return
            if low == "help":
                print(HELP)
                continue
            if low == "schema":
                print("  班级(id 编号, 名称, 老师)       —— 4 个班")
                print("  学生(id 编号, 姓名, 班级→班级.id, 分数) —— 12 人")
                continue
            if low.startswith("data"):
                parts = raw.split()
                print(show_table(parts[1] if len(parts) > 1 else "学生"))
                continue
            if low == "status":
                print("  第 %d 关，累计 %d 分，本关底价 %d 分。"
                      % (lv["n"], score, max(5, base)))
                continue
            if low == "hint":
                if used_hint:
                    print("  提示已经给过了：%s" % lv["hints"][-1])
                else:
                    used_hint = True
                    base = max(5, base - 3)
                    print("  提示：%s" % lv["hints"][0])
                    if len(lv["hints"]) > 1:
                        print("  （再敲一次 hint 有第二条，不再扣分）")
                    else:
                        print("  （本关得分上限降到 %d）" % base)
                continue
            if low == "next":
                print("  还没通过这一关，next 无效。")
                continue
            if low == "skip":
                print("  跳过。标准答案：")
                print("    " + lv["solution"])
                cols, rows = run_query(lv["solution"])
                print_result(cols, rows)
                score += 0
                idx += 1
                print("  本关得 0 分，累计 %d 分。" % score)
                break

            good, msg, cols, rows = judge(lv, raw)
            if good:
                print("  ✓ %s" % msg)
                print_result(cols, rows)
                score += max(5, base)
                print("  本关得 %d 分，累计 %d 分。输入 next 进入下一关。" % (max(5, base), score))
                while True:
                    try:
                        nxt = input("> ").strip().lower()
                    except EOFError:
                        return
                    if nxt in ("next", "n", ""):
                        break
                    if nxt in ("q", "quit", "exit"):
                        return
                    print("  输入 next 继续（或 q 退出）。")
                idx += 1
                break
            else:
                print("  ✗ %s" % msg)
                if cols:
                    print("  你交上来的结果：")
                    print_result(cols, rows)
                base = max(5, base - 5)
                print("  本关得分上限降到 %d，再试一次。" % base)


# ----------------------------------------------------------------------------
# 自检
# ----------------------------------------------------------------------------

def self_test():
    ok = 0
    fail = 0

    def check(name, cond, extra=""):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("  FAIL: %s %s" % (name, extra))

    con = build_db()
    check("班级 4 行", con.execute("SELECT COUNT(*) FROM 班级").fetchone()[0] == 4)
    check("学生 12 行", con.execute("SELECT COUNT(*) FROM 学生").fetchone()[0] == 12)
    check("总分 972", con.execute("SELECT SUM(分数) FROM 学生").fetchone()[0] == 972)
    check("外键都对得上",
          con.execute("SELECT COUNT(*) FROM 学生 WHERE 班级 NOT IN "
                      "(SELECT id FROM 班级)").fetchone()[0] == 0)
    con.close()

    # 四关标准答案的硬编码期望值，防止数据被悄悄改坏
    expect = [
        [("吴迪",), ("钱进",), ("丁浩睿",), ("陈数",)],
        [(4, 97), (2, 95), (1, 91), (3, 90)],
        [("吴迪", "陈静"), ("钱进", "王芳"), ("丁浩睿", "李明"), ("陈数", "张伟")],
        [("高一(1)班",), ("高一(2)班",)],
    ]
    for lv, want in zip(LEVELS, expect):
        got = norm(run_query(lv["solution"])[1])
        check("第%d关标准答案" % lv["n"], got == want, "得到 %r" % (got,))

    # 四关标准答案必须判为通过，且得满分
    for lv in LEVELS:
        good, msg, _, _ = judge(lv, lv["solution"])
        check("第%d关自解通过" % lv["n"], good, msg)

    # 等价的另一种写法也该通过（判分只看结果，不看写法）
    alt = "SELECT 姓名 FROM 学生 WHERE 分数 BETWEEN 90 AND 100 ORDER BY 分数 DESC"
    check("等价写法也通过", judge(LEVELS[0], alt)[0] is True)
    alt2 = ("SELECT b.名称 FROM 班级 b WHERE NOT EXISTS "
            "(SELECT 1 FROM 学生 s WHERE s.班级 = b.id AND s.分数 < 70) ORDER BY b.id")
    check("NOT EXISTS 等价通过", judge(LEVELS[3], alt2)[0] is True)

    # 错误答案要被拦住，并且给出对症的提示
    bad_order = "SELECT 姓名 FROM 学生 WHERE 分数 >= 90 ORDER BY 分数 ASC"
    good, msg, _, _ = judge(LEVELS[0], bad_order)
    check("顺序错被判错", good is False)
    check("顺序错提示 ORDER BY", "顺序" in msg, msg)

    bad_rows = "SELECT 姓名 FROM 学生 WHERE 分数 > 90 ORDER BY 分数 DESC"
    good, msg, _, _ = judge(LEVELS[0], bad_rows)
    check("边界错被判错", good is False)

    bad_cols = "SELECT * FROM 学生 WHERE 分数 >= 90"
    good, msg, _, _ = judge(LEVELS[0], bad_cols)
    check("列数错被指出", good is False and "列" in msg, msg)

    # 安全闸门
    check("DELETE 被拒", judge(LEVELS[0], "DELETE FROM 学生")[0] is False)
    check("DROP 被拒", judge(LEVELS[0], "DROP TABLE 学生")[0] is False)
    check("UPDATE 被拒", judge(LEVELS[0], "UPDATE 学生 SET 分数 = 100")[0] is False)
    check("多语句被拒",
          judge(LEVELS[0], "SELECT 1; SELECT 2")[0] is False)
    check("非查询被拒", judge(LEVELS[0], "hello world")[0] is False)
    check("空语句被拒", judge(LEVELS[0], "   ")[0] is False)

    # 语法错误不崩，返回报错文本
    good, msg, _, _ = judge(LEVELS[1], "SELECT FROM WHERE")
    check("语法错不崩", good is False and "SQL 报错" in msg, msg)

    # 死循环查询被看门狗掐断
    trap = ("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) "
            "SELECT COUNT(*) FROM c")
    good, msg, _, _ = judge(LEVELS[0], trap)
    check("死循环被中断", good is False and "中断" in msg, msg)

    # 大小写不敏感
    check("小写关键字可运行",
          judge(LEVELS[0], "select 姓名 from 学生 where 分数 >= 90 order by 分数 desc")[0] is True)

    # 结果渲染
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        print_result(["姓名"], [("吴迪",), ("钱进",)])
    out = buf.getvalue()
    check("渲染含表头", "姓名" in out and "吴迪" in out)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        print_result([], [])
    check("空结果有提示", "无结果" in buf.getvalue())

    # 完整对局：四关全对得 100 分
    buf = io.StringIO()
    script = []
    for lv in LEVELS:
        script += [lv["solution"], "next"]
    script.append("q")
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("\n".join(script) + "\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    out = buf.getvalue()
    check("全对满分 100", "总分 100 / 100" in out, out[-200:])

    # 完整对局：skip 四关得 0 分
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO("skip\nskip\nskip\nskip\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    check("全跳过 0 分", "总分 0 / 100" in buf.getvalue())

    # 答错扣分：错两次再对，本关得 15
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.stdin = io.StringIO(
            "SELECT 1\nSELECT 2\n" + LEVELS[0]["solution"] + "\nnext\nq\n")
        try:
            play()
        finally:
            sys.stdin = sys.__stdin__
    check("错两次后本关 15 分", "本关得 15 分" in buf.getvalue(), buf.getvalue()[-300:])

    print("%d 项 OK，%d 项 FAIL" % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(self_test())
    try:
        play()
    except KeyboardInterrupt:
        print("\n已中断。")
