#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""马尔可夫赝品铺 —— 从六句话里揪出机器仿写的三句

玩法
----
小店挂出六句话：三句摘自原文，三句由「马尔可夫链」照猫画虎拼出来。
你要把三句赝品全部指出来，且不能冤枉真句。

  马尔可夫链只会统计“上一个字后面跟过什么字”，它不懂意思。
  所以赝品常常：每个词都眼熟、半句也通顺，接起来却东一榔头西一棒槌。

三关难度由“跳转概率”决定：模型走到一半突然换个句子开头接着写。
跳得越勤，赝品越碎、越好认；跳得越少，句子越顺，越难分辨。

每关满分 25：漏掉一句赝品 −5，冤枉一句真句 −5，最低 5 分。
用 `疑 N` 可以让掌柜悄悄告诉你第 N 句的真假，但再扣 5 分。

命令
----
  show           重新显示六句话
  选 1 3 6       提交你认为是赝品的编号（必须正好 3 个）
  疑 2           花 5 分问第 2 句的真假
  status         查看本关状态
  next           一关结束后进入下一关
  help           重看玩法
  q              退出

运行：python3 2026-12-06_马尔可夫赝品铺.py
自检：python3 2026-12-06_马尔可夫赝品铺.py --check
"""

import random
import re
import sys

ORDER = 2  # 二阶：看前两个字猜下一个字

CORPORA = [
    (
        "第一关 · 巷口的秋天（跳转 30%，破绽明显）",
        "秋天的风穿过巷口，把梧桐叶吹得满地都是。老人坐在门槛上晒太阳，一只黄猫蜷在他脚边。"
        "巷子尽头有一家小面馆，热气从门缝里挤出来。孩子们放学了，书包在背后一跳一跳。"
        "天慢慢暗下来，灯一盏一盏亮起。风又起了，叶子在地上打着旋。"
        "卖糖葫芦的老汉推着车走过，铃铛响了一路。有人在楼上收衣服，竹竿碰着窗框。",
        0.30,
    ),
    (
        "第二关 · 海边的清晨（跳转 12%）",
        "海面很静，只有浪花轻轻拍着船舷。渔夫收网的时候，天边刚泛出一点鱼肚白。"
        "网里有几条银亮的小鱼，还有一只不肯松钳的螃蟹。他把船拴在木桩上，沿着沙滩慢慢走回家。"
        "炊烟从屋顶升起来，像一根细细的线。潮水退下去，沙滩上留下浅浅的水痕。"
        "邻家的狗摇着尾巴迎出来，围着鱼篓转了两圈。远处的灯塔还亮着，光柱慢慢地扫过海面。",
        0.12,
    ),
    (
        "第三关 · 深夜的实验室（跳转 4%，最难）",
        "实验室的灯一直亮到深夜，示波器上的曲线来回跳动。他盯着屏幕，把旋钮又拧小了半格。"
        "数据终于稳定下来，像一条安静的河。窗外的城市已经睡了，只有远处的高架桥还亮着灯。"
        "他合上笔记本，听见自己心跳的声音。走廊尽头的灯闪了一下，又归于平静。"
        "第二天的报告还没写完，他把草稿摊在桌上，一行一行地改。咖啡凉了，他又去接了一杯。"
        "同事推门进来，说楼下的机器出了故障，两个人披上外套往楼下跑。",
        0.04,
    ),
]


def split_sentences(text):
    """按句末标点切句，保留标点。"""
    out, buf = [], ""
    for ch in text:
        buf += ch
        if ch in "。！？!?":
            out.append(buf)
            buf = ""
    if buf.strip():
        out.append(buf)
    return out


def build_chain(text, order=ORDER):
    """返回 {前 order 个字: [可能的后一个字, ...]}。"""
    chain = {}
    for i in range(len(text) - order):
        key = text[i:i + order]
        chain.setdefault(key, []).append(text[i + order])
    return chain


def sentence_starts(text, order=ORDER):
    """所有句首的 order 字片段。"""
    starts = set()
    for i in range(len(text) - order):
        if i == 0 or text[i - 1] in "。！？":
            starts.add(text[i:i + order])
    return sorted(starts)


def longest_common(a, b):
    """最长公共子串长度。"""
    best = 0
    prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best = cur[j]
        prev = cur
    return best


def tidy(s):
    """收拾拼接产生的重复标点。"""
    s = re.sub("，+", "，", s)
    s = re.sub("、+", "、", s)
    s = re.sub("，。", "。", s)
    s = re.sub("。+", "。", s)
    return s


def generate(chain, starts, rng, jump, min_len=16, max_len=36):
    """沿链行走生成一句赝品；jump 是中途换句首接着写的概率。"""
    s = rng.choice(starts)
    anchor = len(s)
    while len(s) < max_len:
        nxt = chain.get(s[-ORDER:])
        if not nxt:
            break
        if len(s) - anchor >= 5 and rng.random() < jump:
            s += "，" + rng.choice(starts)
            anchor = len(s)
            continue
        s += rng.choice(nxt)
        if s[-1] in "。！？" and len(s) >= min_len:
            break
    s = tidy(s)
    if not s.endswith("。"):
        s = s.rstrip("，、；：") + "。"
    return s


def make_round(title, text, jump, seed):
    rng = random.Random(seed)
    chain = build_chain(text)
    starts = sentence_starts(text)
    originals = [x for x in split_sentences(text) if len(x) >= 12]

    real = []
    pool = originals[:]
    rng.shuffle(pool)
    for x in pool:
        if x not in real:
            real.append(x)
        if len(real) == 3:
            break

    fakes, seen = [], set(originals)
    for _ in range(20000):
        if len(fakes) == 3:
            break
        cand = generate(chain, starts, rng, jump)
        if not 16 <= len(cand) <= 36:
            continue
        if cand[0] in "，。！？、；：" or cand in seen:
            continue
        if any(longest_common(cand, o) >= 10 for o in originals):
            continue
        seen.add(cand)
        fakes.append(cand)

    items = [(x, False) for x in real] + [(x, True) for x in fakes]
    rng.shuffle(items)
    return {
        "title": title, "text": text, "jump": jump,
        "items": items, "real": real, "fakes": fakes,
    }


ROUNDS = [make_round(t, txt, jump, 20261206 + i)
          for i, (t, txt, jump) in enumerate(CORPORA)]


def score_of(errors):
    """漏判 + 误判各扣 5，最低 5 分。"""
    return max(5, 25 - 5 * errors)


def show_help():
    print("""
【玩法】六句话里三句真的、三句是马尔可夫链拼的。
  赝品的每个片段都能在原文找到出处，但拼在一起就不成意思。
每关满分 25，漏一个赝品或冤枉一句真句各 -5，最低 5 分；`疑 N` 再扣 5 分。
输入：show / 选 1 3 6 / 疑 2 / status / next / help / q
""")


def print_items(items):
    for i, (s, _) in enumerate(items, 1):
        print("  %d. %s" % (i, s))


def play_round(idx, rnd):
    print("\n" + "=" * 62)
    print(rnd["title"])
    print("二阶马尔可夫链，跳转概率 %.0f%%" % (rnd["jump"] * 100))
    print("=" * 62)
    print_items(rnd["items"])
    print("\n哪三句是赝品？输入「选 1 3 6」提交。")

    revealed = set()
    while True:
        try:
            raw = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。")
            return None
        if raw in ("q", "quit", "exit"):
            print("已退出。")
            return None
        if raw == "help":
            show_help()
            continue
        if raw == "show":
            print_items(rnd["items"])
            continue
        if raw == "status":
            print("第 %d 关，已揭示 %d 句，等待输入「选 ...」"
                  % (idx + 1, len(revealed)))
            continue
        if raw.startswith("疑"):
            parts = raw.split()
            if len(parts) != 2 or not parts[1].isdigit():
                print("用法：疑 2（查看第 2 句的真假）")
                continue
            n = int(parts[1])
            if not 1 <= n <= len(rnd["items"]):
                print("编号范围是 1–%d。" % len(rnd["items"]))
                continue
            if n in revealed:
                print("第 %d 句已经揭示过了。" % n)
                continue
            revealed.add(n)
            fake = rnd["items"][n - 1][1]
            print("第 %d 句是%s。（扣 5 分）" % (n, "赝品" if fake else "原文"))
            continue
        if raw.startswith("选"):
            parts = raw.replace("，", " ").replace(",", " ").split()
            nums, bad = [], False
            for p in parts[1:]:
                if not p.isdigit():
                    bad = True
                    break
                nums.append(int(p))
            if bad or len(nums) != 3 or len(set(nums)) != 3:
                print("请给出 3 个不同编号，例如：选 1 3 6")
                continue
            if any(not 1 <= n <= len(rnd["items"]) for n in nums):
                print("编号范围是 1–%d。" % len(rnd["items"]))
                continue

            chosen = set(nums)
            actual = {i for i, (_, f) in enumerate(rnd["items"], 1) if f}
            missed = len(actual - chosen)
            wrong = len(chosen - actual)

            print("\n正确答案：赝品是 " + " ".join(str(i) for i in sorted(actual)))
            for i, (s, f) in enumerate(rnd["items"], 1):
                mark = "✔" if (i in chosen) == f else "✘"
                print("  %s %d. [%s] %s" % (mark, i, "赝品" if f else "原文", s))
            score = max(5, score_of(missed + wrong) - 5 * len(revealed))
            print("漏判 %d，误判 %d，揭示 %d 句，本关得分 %d/25"
                  % (missed, wrong, len(revealed), score))
            print("说明：赝品每一小段都来自原文，只是把不同的句子接在了一起——"
                  "字都对，意思却散了。")
            print("输入 next 进入下一关。")
            return score
        print("未识别的命令。可输入 show / 选 1 3 6 / 疑 2 / status / help / q")


def play():
    print("""
============================================================
  马 尔 可 夫 赝 品 铺
  六句话，三真三假，你能全揪出来吗？
============================================================""")
    show_help()
    scores = []
    for idx, rnd in enumerate(ROUNDS):
        s = play_round(idx, rnd)
        if s is None:
            return
        scores.append(s)
        if idx < len(ROUNDS) - 1:
            input("按回车继续下一关……")
    print("\n" + "=" * 62)
    print("总分：%d / %d" % (sum(scores), 25 * len(ROUNDS)))
    print("跳转越少，赝品越顺。这正是早期语言模型的通病：接字很准，说话没谱。")
    print("=" * 62)


# ---------------------------- 自检 ----------------------------

def self_test():
    ok = 0
    fails = []

    def check(cond, msg):
        nonlocal ok
        if cond:
            ok += 1
        else:
            fails.append(msg)

    check(ORDER == 2, "采用二阶模型")

    for i, ((title, text, jump), rnd) in enumerate(zip(CORPORA, ROUNDS)):
        sents = split_sentences(text)
        check("".join(sents) == text, "切句后可无损拼回原文：" + title)
        check(all(s.endswith(("。", "！", "？")) for s in sents), "每句以句末标点结尾")
        check(len(sents) >= 5, "语料至少 5 句：" + title)

        chain = build_chain(text)
        check(all(len(k) == ORDER for k in chain), "键长度等于阶数")
        check(all(k in text for k in chain), "键都来自语料")
        check(all(c in text for v in chain.values() for c in v), "后继字都来自语料")
        starts = sentence_starts(text)
        check(len(starts) >= 4, "句首片段不少于 4 个")
        check(all(text.find(st) >= 0 for st in starts), "句首片段可在原文定位")
        check(0 < jump < 1, "跳转概率在 (0,1) 内")

        items = rnd["items"]
        check(len(items) == 6, "每关 6 句：" + title)
        check(sum(1 for _, f in items if f) == 3, "恰好 3 句赝品")
        check(len({s for s, _ in items}) == 6, "六句互不相同")
        check(all(len(s) >= 16 for s, _ in items), "每句不短于 16 字")
        check(all(s.endswith("。") for s, _ in items), "每句以句号收尾")
        check(all(s[0] not in "，。！？、；：" for s, _ in items), "句子不以标点起头")
        check(all("，，" not in s and "，。" not in s for s, _ in items), "无重复标点")
        check(all(s in set(sents) for s, f in items if not f), "真句必须原文照录")
        for s, f in items:
            if not f:
                continue
            check(s not in set(sents), "赝品不与原文句子重复")
            check(max(longest_common(s, o) for o in sents) < 10,
                  "赝品没有长段照抄：" + s[:8])
            grams = [s[k:k + ORDER] for k in range(len(s) - ORDER)]
            check(sum(1 for g in grams if g in text) >= max(1, len(grams) // 3),
                  "赝品多数片段能在语料找到出处：" + s[:8])

        same = make_round(title, text, jump, 20261206 + i)
        check([x[0] for x in same["items"]] == [x[0] for x in items],
              "同种子结果一致：" + title)

    check([c[2] for c in CORPORA] == [0.30, 0.12, 0.04], "三关跳转概率递减")
    check(all(len(r["fakes"]) == 3 for r in ROUNDS), "三关都成功造出三句赝品")
    check(len({s for r in ROUNDS for s, f in r["items"] if f}) == 9, "九句赝品互不相同")

    # 计分
    check(score_of(0) == 25, "全对 25")
    check(score_of(1) == 20, "错一处 20")
    check(score_of(3) == 10, "错三处 10")
    check(score_of(10) == 5, "最低 5")
    check(max(5, score_of(2) - 5) == 10, "错两处再揭示一句 = 10")

    # 编号解析
    nums = []
    for p in "选 1，3 6".replace("，", " ").split()[1:]:
        check(p.isdigit(), "解析出的编号是数字")
        nums.append(int(p))
    check(nums == [1, 3, 6], "中文逗号也能正确解析")

    # 标点清理
    check(tidy("a，。b") == "a。b", "清理逗号紧接句号")
    check(tidy("a，，b") == "a，b", "合并重复逗号")
    check(tidy("a。。") == "a。", "合并重复句号")

    print("\n自检完成：%d 项 OK，%d 项 FAIL" % (ok, len(fails)))
    for f in fails:
        print("  FAIL:", f)
    return 0 if not fails else 1


def main():
    if "--check" in sys.argv:
        sys.exit(self_test())
    play()


if __name__ == "__main__":
    main()
