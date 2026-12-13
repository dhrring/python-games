# -*- coding: utf-8 -*-
"""后缀表达式工坊 · 调度场算法手动版

中缀表达式人读着舒服，机器读着难受：括号要配、优先级要记、结合性还得靠约定。
把它翻成后缀式（逆波兰式），括号消失、优先级消失，只剩一个栈从头推到尾。

三关：
  第一关  3 + 4 * 2        先乘后加
  第二关  8 / 2 / 2        同优先级，左结合，别搞反
  第三关  2 ^ 3 ^ 2        幂运算右结合，天生反骨

玩法：python3 2026-12-13_后缀表达式工坊.py
命令：
  转 <式子>     用调度场算法把中缀翻成后缀，同时求值（照抄式子的写法，如 转 3+4*2）
  答 <后缀>     提交答案，空格分隔，如 答 3 4 2 * +
  值 <后缀>     只求值不判题，用来试算
  提示          看本题要点
  状态          看当前分数与关卡
  下一关        验收通过后推进
  帮助          命令表
  退出          离开

运算符：+ - * / ^（^ 为乘方）。只支持非负整数，暂不支持一元负号（写 0-3 代替 -3）。
"""

import sys
from fractions import Fraction

LEVEL_POINTS = 25
PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3}
RIGHT_ASSOC = {"^"}
OPS = set(PREC)


def tokenize(expr):
    """把中缀表达式切成 token。数字可多位，允许空格。"""
    toks = []
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]
        if ch in " \t":
            i += 1
            continue
        if ch.isdigit():
            j = i
            while j < n and expr[j].isdigit():
                j += 1
            toks.append(expr[i:j])
            i = j
            continue
        if ch in OPS or ch in "()":
            toks.append(ch)
            i += 1
            continue
        raise ValueError("看不懂的字符「%s」" % ch)
    return toks


def to_rpn(toks):
    """调度场算法：中缀 token 序列 -> 后缀 token 序列。"""
    out = []
    stack = []
    for t in toks:
        if t.isdigit():
            out.append(t)
        elif t in OPS:
            while stack and stack[-1] in OPS:
                top = stack[-1]
                if PREC[top] > PREC[t] or (PREC[top] == PREC[t] and t not in RIGHT_ASSOC):
                    out.append(stack.pop())
                else:
                    break
            stack.append(t)
        elif t == "(":
            stack.append(t)
        elif t == ")":
            while stack and stack[-1] != "(":
                out.append(stack.pop())
            if not stack:
                raise ValueError("右括号多了一个")
            stack.pop()
        else:
            raise ValueError("奇怪的 token「%s」" % t)
    while stack:
        top = stack.pop()
        if top == "(":
            raise ValueError("左括号没有闭合")
        out.append(top)
    return out


def apply_op(op, a, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        if b == 0:
            raise ZeroDivisionError("除数是 0")
        return Fraction(a) / Fraction(b)
    if op == "^":
        if b.denominator != 1 or b < 0:
            raise ValueError("指数只能是非负整数")
        e = int(b)
        if e > 200:
            raise ValueError("指数太大，会算出天文数字")
        return Fraction(a) ** e
    raise ValueError("未知运算符「%s」" % op)


def eval_rpn(toks):
    """后缀式求值，栈只剩一个数就是答案。"""
    stack = []
    for t in toks:
        if t.isdigit():
            stack.append(Fraction(int(t)))
        elif t in OPS:
            if len(stack) < 2:
                raise ValueError("运算符「%s」缺操作数" % t)
            b = stack.pop()
            a = stack.pop()
            stack.append(apply_op(t, a, b))
        else:
            raise ValueError("后缀式里不该出现「%s」" % t)
    if len(stack) != 1:
        raise ValueError("算完栈里还剩 %d 个数，式子没配平" % len(stack))
    return stack[0]


def frac_str(v):
    if v.denominator == 1:
        return str(v.numerator)
    return "%s（≈%.4f）" % (v, float(v))


def rpn_text(toks):
    return " ".join(toks)


def split_answer(text):
    """把玩家输入的答案切成 token 列表；容忍多空格。"""
    parts = text.replace("（", "(").replace("）", ")").split()
    if not parts:
        raise ValueError("答案不能是空的")
    return parts


LEVELS = [
    {
        "title": "第一关 · 先乘后加",
        "task": "把 3 + 4 * 2 翻成后缀式。乘除法级别高于加减，所以 * 必须先落到输出里。",
        "expr": "3 + 4 * 2",
        "answer": ["3", "4", "2", "*", "+"],
        "expect": Fraction(11),
        "hint": "读到 * 时，栈顶的 + 级别更低，不许弹；读到末尾再把 + 弹出来。所以中间那段是 4 2 *，最后跟一个 +。",
    },
    {
        "title": "第二关 · 左结合陷阱",
        "task": "把 8 / 2 / 2 翻成后缀式。两个除号同级，同级要按从左往右算，即先算 8/2 再除以 2。",
        "expr": "8 / 2 / 2",
        "answer": ["8", "2", "/", "2", "/"],
        "expect": Fraction(2),
        "hint": "第二个 / 进栈时，栈顶是同级且左结合的 /，必须立刻弹出。若写成 8 2 2 / /，就变成右结合 8/(2/2)=8，差四倍。",
    },
    {
        "title": "第三关 · 幂运算右结合",
        "task": "把 2 ^ 3 ^ 2 翻成后缀式。乘方是右结合的，2^(3^2)，不是 (2^3)^2。",
        "expr": "2 ^ 3 ^ 2",
        "answer": ["2", "3", "2", "^", "^"],
        "expect": Fraction(512),
        "hint": "第二个 ^ 进栈时，栈顶 ^ 是同级但右结合，不许弹。所以两个 ^ 都在栈里，最后一起弹出。左结合会算成 64，差八倍。",
    },
]


class Game:
    def __init__(self):
        self.level = 0
        self.score = 0
        self.answered = [False] * len(LEVELS)

    def current(self):
        return LEVELS[self.level]

    def banner(self):
        lv = self.current()
        print()
        print("=" * 58)
        print("【%s】  当前分数：%d / %d" % (lv["title"], self.score, LEVEL_POINTS * len(LEVELS)))
        print("-" * 58)
        print("任务：" + lv["task"])
        print("待翻译的中缀式：" + lv["expr"])
        print("=" * 58)
        print()

    def show_status(self):
        lv = self.current()
        print("当前关卡：%d / %d（%s）" % (self.level + 1, len(LEVELS), lv["title"].split(" · ")[1]))
        print("得分：%d / %d" % (self.score, LEVEL_POINTS * len(LEVELS)))
        if self.answered[self.level]:
            print("本关：已通过 ✓")
        else:
            print("本关：还没答对")

    def do_convert(self, arg):
        if not arg.strip():
            print("用法：转 3+4*2（直接写中缀式子，不要带「转」）")
            return
        try:
            toks = tokenize(arg)
            rpn = to_rpn(toks)
        except ValueError as e:
            print("转不了：" + str(e))
            return
        print("中缀：" + " ".join(toks))
        print("后缀：" + rpn_text(rpn) + "   （%d 个 token）" % len(rpn))
        try:
            v = eval_rpn(rpn)
            print("求值：" + frac_str(v))
        except (ValueError, ZeroDivisionError) as e:
            print("求值失败：" + str(e))

    def do_eval(self, arg):
        if not arg.strip():
            print("用法：值 3 4 2 * +")
            return
        try:
            toks = split_answer(arg)
            v = eval_rpn(toks)
        except (ValueError, ZeroDivisionError) as e:
            print("算不出来：" + str(e))
            return
        print("这个后缀式的值：" + frac_str(v))

    def do_answer(self, arg):
        lv = self.current()
        if not arg.strip():
            print("用法：答 3 4 2 * +（token 之间用空格）")
            return
        if self.answered[self.level]:
            print("本关已经过了，输入「下一关」继续。")
            return
        try:
            got = split_answer(arg)
        except ValueError as e:
            print(str(e))
            return
        want = lv["answer"]
        # 先查值：值对了但顺序不对，说明是结合性/优先级问题，值得单独提示
        try:
            got_val = eval_rpn(got)
        except (ValueError, ZeroDivisionError) as e:
            print("这个式子算不出数（%s），先输「值 <后缀>」检查写法。" % str(e))
            return
        if got == want:
            self.answered[self.level] = True
            self.score += LEVEL_POINTS
            print("对了！%s  ⇒  %s" % (rpn_text(got), frac_str(got_val)))
            print("+%d 分，当前 %d 分。" % (LEVEL_POINTS, self.score))
            if self.level + 1 < len(LEVELS):
                print("输入「下一关」进入下一题。")
            else:
                print("三关全通，总分 %d。" % self.score)
            return
        if got_val == lv["expect"]:
            print("算出来的值对了（%s），但 token 顺序不对。" % frac_str(got_val))
            print("提示：再走一遍栈，看哪个运算符该先输出。")
        else:
            print("不对。你这个式子的值是 %s，标准的应该是 %s。" % (frac_str(got_val), frac_str(lv["expect"])))
            print("提示：先用「值」命令验证你写的后缀式能不能还原出正确结果。")

    def do_hint(self):
        print("提示：" + self.current()["hint"])

    def next_level(self):
        if not self.answered[self.level]:
            print("还没答对，不能过关。按「提示」看看要点。")
            return
        if self.level + 1 >= len(LEVELS):
            print("已经是最后一关，三关全通，总分 %d / %d。" % (self.score, LEVEL_POINTS * len(LEVELS)))
            return
        self.level += 1
        self.banner()

    def help(self):
        print(
            "命令表：\n"
            "  转 <中缀>   调度场算法翻译并求值，如 转 3+4*2\n"
            "  答 <后缀>   提交答案，token 空格分隔，如 答 3 4 2 * +\n"
            "  值 <后缀>   只求值，用来验证写法\n"
            "  提示        本题要点\n"
            "  状态        分数与关卡\n"
            "  下一关      过关后推进\n"
            "  帮助        这张表\n"
            "  退出        结束\n"
            "\n"
            "运算符 + - * / ^，只认非负整数；一元负号不支持，请写 0-3。\n"
            "后缀式里数字之间一定要留空格，否则 12 和 1 2 分不清。"
        )

    def loop(self):
        print("后缀表达式工坊 · 调度场算法手动版")
        print("把中缀式子翻成后缀式，让括号和优先级从式子里消失。")
        self.banner()
        while True:
            try:
                line = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                return
            if not line:
                continue
            cmd, _, arg = line.partition(" ")
            if cmd == "转":
                self.do_convert(arg)
            elif cmd == "答":
                self.do_answer(arg)
            elif cmd == "值":
                self.do_eval(arg)
            elif cmd == "提示":
                self.do_hint()
            elif cmd == "状态":
                self.show_status()
            elif cmd == "下一关":
                self.next_level()
            elif cmd == "帮助":
                self.help()
            elif cmd in ("退出", "quit", "exit", "q"):
                print("本局得分 %d / %d，再见。" % (self.score, LEVEL_POINTS * len(LEVELS)))
                return
            else:
                print("没这个命令，输入「帮助」看表。")


def check():
    """自检：不依赖 input，直接断言核心算法。"""
    ok = 0
    fail = 0

    def raises(fn):
        try:
            fn()
        except Exception:
            return
        raise AssertionError("本应报错，却顺利通过")

    def t(name, fn):
        nonlocal ok, fail
        try:
            fn()
            ok += 1
        except Exception as e:
            fail += 1
            print("FAIL %s：%s" % (name, e))

    t("tokenize 多位数字", lambda: tokenize("12 + 340").__len__() == 3)
    t("tokenize 空格无害", lambda: tokenize("  3+ 4 ").__len__() == 3)
    t("tokenize 非法字符被拒", lambda: raises(lambda: tokenize("3 % 4")))
    t("后缀 3+4*2", lambda: to_rpn(tokenize("3+4*2")) == ["3", "4", "2", "*", "+"])
    t("后缀 (1+2)*3", lambda: to_rpn(tokenize("(1+2)*3")) == ["1", "2", "+", "3", "*"])
    t("后缀 8/2/2 左结合", lambda: to_rpn(tokenize("8/2/2")) == ["8", "2", "/", "2", "/"])
    t("后缀 2^3^2 右结合", lambda: to_rpn(tokenize("2^3^2")) == ["2", "3", "2", "^", "^"])
    t("后缀 3+4*2^2", lambda: to_rpn(tokenize("3+4*2^2")) == ["3", "4", "2", "2", "^", "*", "+"])
    t("后缀 嵌套括号", lambda: to_rpn(tokenize("((1+2)*(3+4))")) == ["1", "2", "+", "3", "4", "+", "*"])
    t("后缀 减号左结合", lambda: to_rpn(tokenize("5-3-1")) == ["5", "3", "-", "1", "-"])
    t("求值 3+4*2=11", lambda: eval_rpn(to_rpn(tokenize("3+4*2"))).__eq__(Fraction(11)))
    t("求值 8/2/2=2", lambda: eval_rpn(to_rpn(tokenize("8/2/2"))).__eq__(Fraction(2)))
    t("求值 2^3^2=512", lambda: eval_rpn(to_rpn(tokenize("2^3^2"))).__eq__(Fraction(512)))
    t("求值 1/3 保留分数", lambda: eval_rpn(["1", "3", "/"]).__eq__(Fraction(1, 3)))
    t("求值 括号", lambda: eval_rpn(to_rpn(tokenize("(1+2)*(3+4)"))).__eq__(Fraction(21)))
    t("除零被拦", lambda: raises(lambda: eval_rpn(["1", "0", "/"])))

    def _unclosed():
        to_rpn(tokenize("(1+2"))

    def _extra_close():
        to_rpn(tokenize("1+2)"))

    t("缺右括号被拒", lambda: raises(_unclosed))
    t("多右括号被拒", lambda: raises(_extra_close))
    t("后缀缺操作数被拒", lambda: raises(lambda: eval_rpn(["1", "+"])))
    t("后缀剩多余数被拒", lambda: raises(lambda: eval_rpn(["1", "2"])))
    t("后缀含非法 token 被拒", lambda: raises(lambda: eval_rpn(["1", "2", "?"])))
    t("幂指数非整数被拒", lambda: raises(lambda: eval_rpn(["2", "1", "2", "/", "^"])))
    t("frac_str 整数", lambda: frac_str(Fraction(11)) == "11")
    t("frac_str 分数带近似", lambda: frac_str(Fraction(1, 6)).startswith("1/6"))
    t("split_answer 多空格", lambda: split_answer("3   4   2  *  +") == ["3", "4", "2", "*", "+"])
    t("norpn 空答案被拒", lambda: raises(lambda: split_answer("   ")))
    t("三关答案顺序与值都对", lambda: all(
        to_rpn(tokenize(lv["expr"])) == lv["answer"] and eval_rpn(lv["answer"]) == lv["expect"]
        for lv in LEVELS))
    t("三关答案互不相同", lambda: len({tuple(lv["answer"]) for lv in LEVELS}) == 3)

    # 错误答案不会被判对：把第二关写成右结合
    t("右结合写法确实算错", lambda: eval_rpn(["8", "2", "2", "/", "/"]).__eq__(Fraction(8)))
    t("左结合幂确实算错", lambda: eval_rpn(["2", "3", "^", "2", "^"]).__eq__(Fraction(64)))

    print("自检完成：%d 项 OK，%d 项 FAIL" % (ok, fail))
    return 0 if fail == 0 else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        sys.exit(check())
    Game().loop()


if __name__ == "__main__":
    main()
