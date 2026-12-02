#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
期权定价室 —— 用蒙特卡洛模拟给一份看涨期权报价

【说明】
你是一家期权做市商的报价员。客户来买一份"欧式看涨期权"：今天付一笔权利金，
到期那天如果股价高于行权价，就按行权价买入，赚差价；否则作废，只损失权利金。
公平的权利金就是到期收益的期望值，按无风险利率折回今天。

理论上它由 Black-Scholes 公式给出：
    C = S·N(d1) − K·e^(−rT)·N(d2)
    d1 = [ln(S/K) + (r + σ²/2)T] / (σ√T)，  d2 = d1 − σ√T
但真实世界里你未必信这个公式，所以本游戏允许你"跑模拟"：
假设股价服从几何布朗运动，随机生成成千上万条到期价格，取收益平均后再折现。

【玩法】
  info              看合约参数（标的价 S、行权价 K、无风险利率 r、波动率 σ、期限 T）
  sim               用 20000 条路径模拟一次，给出估计价、标准误与 95% 区间
  sim 80000         指定路径数（2000 ~ 400000，越多越准也越慢）
  bid 10.45         提交你的报价
  hint              直接看理论价（本关得分封顶 12）
  status / next / help / q

【评分】报价与理论价相对误差 ≤1% 得 25 分，≤3% 得 20 分，≤7% 得 12 分，其余 5 分。
提示用过则封顶 12 分。

【运行】python3 2026-12-02_期权定价室.py        自检：python3 2026-12-02_期权定价室.py --check
"""

import math
import random
import sys

LEVELS = [
    {"name": "第一关 · 平值标准合约", "S": 100.0, "K": 100.0, "r": 0.05, "sigma": 0.20, "T": 1.0,
     "note": "最经典的教科书参数，先熟悉一下数量级。"},
    {"name": "第二关 · 虚值短周期", "S": 100.0, "K": 110.0, "r": 0.03, "sigma": 0.25, "T": 0.5,
     "note": "行权价比现价高，只有涨上去才有价值，权利金会明显变薄。"},
    {"name": "第三关 · 高波动标的", "S": 50.0, "K": 45.0, "r": 0.04, "sigma": 0.50, "T": 2.0,
     "note": "波动率 50%，两年期限，尾部很厚，模拟需要更多路径才稳。"},
    {"name": "第四关 · 长周期低波动", "S": 200.0, "K": 200.0, "r": 0.02, "sigma": 0.15, "T": 3.0,
     "note": "时间很长但波动很小，注意折现因子和 σ√T 的共同作用。"},
    {"name": "第五关 · 深度实值短周期", "S": 120.0, "K": 100.0, "r": 0.06, "sigma": 0.30, "T": 0.25,
     "note": "大概率会行权，价格接近 S − K·e^(−rT)，别报成内在价值。"},
]


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_call(S, K, r, sigma, T):
    """Black-Scholes 欧式看涨期权理论价。"""
    if T <= 0:
        return max(S - K, 0.0)
    if sigma <= 0:
        return max(S - K * math.exp(-r * T), 0.0)
    d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    return S * norm_cdf(d1) - K * math.exp(-r * T) * norm_cdf(d2)


def bs_put(S, K, r, sigma, T):
    if T <= 0:
        return max(K - S, 0.0)
    if sigma <= 0:
        return max(K * math.exp(-r * T) - S, 0.0)
    d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    return K * math.exp(-r * T) * norm_cdf(-d2) - S * norm_cdf(-d1)


def mc_call(S, K, r, sigma, T, paths=20000, seed=1, antithetic=True):
    """蒙特卡洛估计看涨期权价，返回 (估计价, 标准误, 样本数)。"""
    if paths < 2:
        raise ValueError("路径数至少为 2")
    rng = random.Random(seed)
    disc = math.exp(-r * T)
    drift = (r - 0.5 * sigma * sigma) * T
    vol = sigma * math.sqrt(T)
    total = 0.0
    total_sq = 0.0
    count = 0
    pairs = paths // 2 if antithetic else paths
    for _ in range(pairs):
        z = rng.gauss(0.0, 1.0)
        zs = (z, -z) if antithetic else (z,)
        for zz in zs:
            st = S * math.exp(drift + vol * zz)
            pay = max(st - K, 0.0) * disc
            total += pay
            total_sq += pay * pay
            count += 1
    mean = total / count
    if count > 1:
        var = max(total_sq / count - mean * mean, 0.0) * count / (count - 1)
        se = math.sqrt(var / count)
    else:
        se = 0.0
    return mean, se, count


def score_for(bid, theory, used_hint):
    if theory <= 0:
        return 12
    err = abs(bid - theory) / theory
    if err <= 0.01:
        s = 25
    elif err <= 0.03:
        s = 20
    elif err <= 0.07:
        s = 12
    else:
        s = 5
    if used_hint:
        s = min(s, 12)
    return s


def fmt_level(level):
    return (f"  S={level['S']:.2f}  K={level['K']:.2f}  r={level['r'] * 100:.1f}%  "
            f"σ={level['sigma'] * 100:.0f}%  T={level['T']:.2f} 年")


def play():
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    print("=" * 62)
    print("  期权定价室 · 用模拟给欧式看涨期权报价")
    print("=" * 62)
    print("  输入 help 看命令，q 退出。\n")
    total_score = 0
    idx = 0
    while idx < len(LEVELS):
        level = LEVELS[idx]
        used_hint = False
        sims = 0
        theory = bs_call(level["S"], level["K"], level["r"], level["sigma"], level["T"])
        print("\n" + "-" * 62)
        print(f"  {level['name']}")
        print(f"  {level['note']}")
        print(fmt_level(level))
        print("-" * 62)
        while True:
            try:
                raw = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见。")
                return
            if not raw:
                continue
            parts = raw.replace("，", " ").split()
            cmd = parts[0].lower()
            if cmd in ("q", "quit", "exit"):
                print(f"\n本次总分：{total_score} 分。再见。")
                return
            if cmd == "help":
                print("  info / sim [路径数] / bid 报价 / hint / status / next / q")
            elif cmd == "info":
                print(fmt_level(level))
                print(f"  已模拟 {sims} 次。权利金 = 到期收益期望的现值，单位与 S、K 相同。")
            elif cmd == "sim":
                n = 20000
                if len(parts) > 1:
                    try:
                        n = int(parts[1])
                    except ValueError:
                        print("  用法：sim 或 sim 路径数（2000 ~ 400000）")
                        continue
                if not 2000 <= n <= 400000:
                    print("  路径数请给 2000 到 400000 之间。")
                    continue
                sims += 1
                est, se, cnt = mc_call(level["S"], level["K"], level["r"], level["sigma"],
                                       level["T"], n, seed=level["seed"] if "seed" in level else 1000 + idx * 37 + sims)
                low, high = est - 1.96 * se, est + 1.96 * se
                print(f"  模拟 {cnt} 条路径：估计价 {est:.4f}")
                print(f"  标准误 {se:.4f}，95% 置信区间 [{low:.4f}, {high:.4f}]")
                print("  想更准就加大路径数；注意区间本身也有随机性，别只信一次。")
            elif cmd == "bid":
                if len(parts) < 2:
                    print("  用法：bid 10.45")
                    continue
                try:
                    bid = float(parts[1])
                except ValueError:
                    print("  报价要是数字。")
                    continue
                if bid <= 0:
                    print("  权利金必须为正。")
                    continue
                ok = bid >= 0
                err = abs(bid - theory) / theory if theory > 0 else 0.0
                gain = score_for(bid, theory, used_hint)
                total_score += gain
                print(f"  你的报价 {bid:.4f}，理论价 {theory:.4f}，相对误差 {err * 100:.2f}%。")
                if err <= 0.01:
                    print(f"  定价精准！本关 {gain} 分。")
                elif err <= 0.03:
                    print(f"  很接近了，本关 {gain} 分。")
                elif err <= 0.07:
                    print(f"  偏差略大，本关 {gain} 分。")
                else:
                    print(f"  离公允价太远，本关 {gain} 分。")
                print(f"  累计 {total_score} 分。输入 next 进入下一关。")
                break
            elif cmd == "hint":
                used_hint = True
                print(f"  理论价（Black-Scholes）：{theory:.4f}（本关得分封顶 12）")
            elif cmd == "status":
                print(f"  第 {idx + 1}/{len(LEVELS)} 关，已模拟 {sims} 次，总分 {total_score}。")
            elif cmd == "next":
                print("  先 bid 报个价。")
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

    # 正态分布与 BS 基准
    t(abs(norm_cdf(0.0) - 0.5) < 1e-12, "N(0)=0.5")
    t(abs(norm_cdf(1.96) - 0.975) < 1e-3, "N(1.96)≈0.975")
    c = bs_call(100, 100, 0.05, 0.2, 1)
    t(abs(c - 10.4506) < 1e-3, f"经典 BS 价 10.4506（实得 {c:.4f}）")

    # 看跌期权与平价关系
    p = bs_put(100, 100, 0.05, 0.2, 1)
    t(abs((c - p) - (100 - 100 * math.exp(-0.05))) < 1e-9, "买卖权平价关系成立")
    for S, K, r, sg, T in [(80, 100, 0.02, 0.3, 1.5), (150, 90, 0.06, 0.15, 0.5), (100, 100, 0.0, 0.4, 2)]:
        lhs = bs_call(S, K, r, sg, T) - bs_put(S, K, r, sg, T)
        rhs = S - K * math.exp(-r * T)
        t(abs(lhs - rhs) < 1e-9, f"平价关系在 {S}/{K}/{r}/{sg}/{T} 成立")

    # 零波动极限
    t(abs(bs_call(120, 100, 0.06, 0.0, 0.25) - (120 - 100 * math.exp(-0.06 * 0.25))) < 1e-9,
      "零波动时价格等于折现后的内在价值")
    t(bs_call(80, 100, 0.05, 0.0, 1) == 0.0, "零波动且虚值时价格为 0")
    t(bs_call(100, 100, 0.05, 0.2, 0.0) == 0.0, "到期平值价格为 0")

    # 单调性
    t(bs_call(110, 100, 0.05, 0.2, 1) > bs_call(100, 100, 0.05, 0.2, 1), "标的价越高看涨越贵")
    t(bs_call(100, 90, 0.05, 0.2, 1) > bs_call(100, 100, 0.05, 0.2, 1), "行权价越低看涨越贵")
    t(bs_call(100, 100, 0.05, 0.4, 1) > bs_call(100, 100, 0.05, 0.2, 1), "波动率越高看涨越贵")
    t(bs_call(100, 100, 0.05, 0.2, 2) > bs_call(100, 100, 0.05, 0.2, 1), "期限越长看涨越贵")

    # 蒙特卡洛收敛
    est, se, cnt = mc_call(100, 100, 0.05, 0.2, 1, paths=200000, seed=2026)
    t(cnt == 200000, "模拟样本数等于路径数")
    t(abs(est - c) < 0.05, f"20 万条路径的模拟值接近理论价（{est:.4f} vs {c:.4f}）")
    t(se > 0, "标准误为正")
    t(abs(est - c) < 4 * se + 0.02, "模拟值落在理论价附近")

    # 复现性
    a = mc_call(100, 100, 0.05, 0.2, 1, 10000, 77)
    b = mc_call(100, 100, 0.05, 0.2, 1, 10000, 77)
    t(a[0] == b[0] and a[1] == b[1], "同种子同路径数结果一致")
    d = mc_call(100, 100, 0.05, 0.2, 1, 10000, 78)
    t(d[0] != a[0], "不同种子结果不同")

    # 标准误随路径数下降
    s1 = mc_call(100, 100, 0.05, 0.2, 1, 10000, 5)[1]
    s2 = mc_call(100, 100, 0.05, 0.2, 1, 200000, 5)[1]
    t(s2 < s1 * 0.5, "路径数增加 20 倍后标准误明显下降")

    # 对偶变量降低方差
    plain = mc_call(100, 100, 0.05, 0.2, 1, 40000, 9, antithetic=False)[1]
    anti = mc_call(100, 100, 0.05, 0.2, 1, 40000, 9, antithetic=True)[1]
    t(anti <= plain, f"对偶抽样标准误不大于普通抽样（{anti:.4f} vs {plain:.4f}）")

    # 非法路径数
    try:
        mc_call(100, 100, 0.05, 0.2, 1, paths=1)
        t(False, "路径数过小应报错")
    except ValueError:
        t(True, "路径数过小抛错")

    # 极端参数不崩
    t(bs_call(1, 1000, 0.05, 0.2, 1) >= 0, "深度虚值价非负")
    t(bs_call(1000, 1, 0.05, 0.2, 1) > 0, "深度实值价为正")

    # 关卡数据
    t(len(LEVELS) == 5, "共 5 关")
    t(len({lv["name"] for lv in LEVELS}) == 5, "关卡名不重复")
    for lv in LEVELS:
        t(lv["S"] > 0 and lv["K"] > 0, f"{lv['name']} 价格为正")
        t(lv["sigma"] > 0 and lv["T"] > 0, f"{lv['name']} 波动率与期限为正")
        th = bs_call(lv["S"], lv["K"], lv["r"], lv["sigma"], lv["T"])
        t(th > 0, f"{lv['name']} 理论价为正")
        t(th < lv["S"], f"{lv['name']} 理论价不超过标的价")

    # 评分
    th = 10.0
    t(score_for(10.05, th, False) == 25, "1% 内 25 分")
    t(score_for(10.2, th, False) == 20, "3% 内 20 分")
    t(score_for(10.5, th, False) == 12, "7% 内 12 分")
    t(score_for(12.0, th, False) == 5, "超出 5 分")
    t(score_for(10.0, th, True) == 12, "用过提示封顶 12 分")

    print(f"\n  {ok} 项 OK，{fail} 项 FAIL")
    return fail == 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if _check() else 1)
    play()
