#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
子网划分站 —— 用位运算把 IPv4 地址切成网段

背景
    一个 IPv4 地址是 32 个二进制位。斜杠后面的数字叫前缀长度，
    表示「从左往右有多少位是网络号，剩下的是主机号」。
    例：192.168.1.70/26 → 前 26 位锁死，主机位只剩 6 位，
    所以这一格网段里有 2^6 = 64 个地址，其中 62 个能分给机器。

玩法（3 关，每关 25 分，满分 75）
    第 1 关  解析三个地址：算出网络号、广播地址、可用主机数
    第 2 关  变长子网划分（VLSM）：把 10.0.0.0/24 按 100/50/20 台机器的需求切三刀
    第 3 关  重叠判定：两段地址是否落在同一格网段里

命令表
    解 <地址/前缀>      解析一个 CIDR，输出网络号、广播、可用范围、主机数
    划 <网段> <需求...>  VLSM 划分，需求用空格隔开，按从大到小自动排
    冲突 <网段A> <网段B> 判断两段是否重叠
    答 <答案>           提交关卡问题的答案（数字或 是/否）
    提示                看当前关的提示（每关 3 次）
    状态 / 下一关 / 帮助 / 退出

运行
    python3 2026-12-11_子网划分站.py
    python3 2026-12-11_子网划分站.py --check     # 自检，不进入交互
"""

import sys

TOTAL_LEVELS = 3
LEVEL_POINTS = 25.0


def ip_to_int(s):
    """把点分十进制字符串转成 32 位整数，格式不对抛 ValueError。"""
    parts = s.strip().split(".")
    if len(parts) != 4:
        raise ValueError("地址必须是四段，例如 192.168.1.1")
    out = 0
    for p in parts:
        if not p.isdigit():
            raise ValueError("每一段只能是数字：%s" % p)
        v = int(p)
        if v < 0 or v > 255:
            raise ValueError("每一段必须在 0~255 之间：%s" % p)
        out = (out << 8) | v
    return out


def int_to_ip(n):
    n &= 0xFFFFFFFF
    return ".".join(str((n >> sh) & 0xFF) for sh in (24, 16, 8, 0))


def mask_of(prefix):
    if not 0 <= prefix <= 32:
        raise ValueError("前缀长度必须在 0~32 之间")
    if prefix == 0:
        return 0
    return (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF


def parse_cidr(text):
    """'192.168.1.70/26' → (ip_int, prefix)"""
    if "/" not in text:
        raise ValueError("缺少前缀，写成 192.168.1.70/26 这样")
    a, p = text.split("/", 1)
    if not p.strip().isdigit():
        raise ValueError("前缀必须是整数")
    ip = ip_to_int(a)
    pfx = int(p)
    mask_of(pfx)  # 顺便校验范围
    return ip, pfx


def net_addr(ip, pfx):
    return ip & mask_of(pfx)


def bcast_addr(ip, pfx):
    m = mask_of(pfx)
    return (ip & m) | (~m & 0xFFFFFFFF)


def host_count(pfx):
    if pfx >= 31:
        return 0
    return (1 << (32 - pfx)) - 2


def min_block(need):
    """容纳 need 台主机所需的最小前缀长度。"""
    if need <= 0:
        return 32
    total = need + 2          # 网络号 + 广播
    size = 1
    while size < total:
        size <<= 1
    return 32 - (size.bit_length() - 1)


def overlap(a, b):
    """两段 CIDR 是否重叠。"""
    ia, pa = parse_cidr(a)
    ib, pb = parse_cidr(b)
    p = min(pa, pb)
    return net_addr(ia, p) == net_addr(ib, p)


def describe(cidr):
    ip, pfx = parse_cidr(cidr)
    net = net_addr(ip, pfx)
    bc = bcast_addr(ip, pfx)
    hosts = host_count(pfx)
    if hosts > 0:
        rng = "%s ~ %s" % (int_to_ip(net + 1), int_to_ip(bc - 1))
    elif pfx == 31:
        rng = "%s / %s（点对点，2 个地址都能用）" % (int_to_ip(net), int_to_ip(bc))
    else:
        rng = "%s（单地址）" % int_to_ip(net)
    return {
        "cidr": "%s/%d" % (int_to_ip(net), pfx),
        "net": int_to_ip(net),
        "bcast": int_to_ip(bc),
        "range": rng,
        "hosts": hosts,
        "size": 1 << (32 - pfx),
    }


def vlsm(base, needs):
    """按需求从大到小切块，返回 [(前缀, 网络号字符串, 主机数)]"""
    ip, pfx = parse_cidr(base)
    start = net_addr(ip, pfx)
    end = bcast_addr(ip, pfx)
    out = []
    cursor = start
    for need in sorted(needs, reverse=True):
        p = min_block(need)
        size = 1 << (32 - p)
        # 对齐：块大小必须整除游标偏移
        if cursor % size != 0:
            cursor = (cursor // size + 1) * size
        if cursor + size - 1 > end:
            return out, False
        out.append(("/%d" % p, int_to_ip(cursor), host_count(p), need))
        cursor += size
    return out, True


LEVELS = [
    {
        "title": "第 1 关 · 读一张地址牌",
        "task": "用「解」依次解析 192.168.1.70/26、10.5.3.200/28、172.16.0.1/12，每个 1/3 份额。",
        "answers": ["192.168.1.70/26", "10.5.3.200/28", "172.16.0.1/12"],
        "hint": "26 位网络 → 主机 6 位 → 64 个地址。先用 255.255.255.192 与地址做与运算得网络号。",
    },
    {
        "title": "第 2 关 · 三刀切一个 /24",
        "task": "执行「划 10.0.0.0/24 100 50 20」，让三段子网都装得下。",
        "hint": "100 台要 /25（126 个），50 台要 /26（62 个），20 台要 /27（30 个）。从低地址往上顺排。",
    },
    {
        "title": "第 3 关 · 谁占了谁的地",
        "task": "依次判断：冲突 192.168.1.0/25 192.168.1.100/25 ；冲突 10.0.0.0/25 10.0.0.128/25 。两个都判对才得分。",
        "hint": "比较时取两者里更短的前缀做掩码，网络号相同就重叠。",
    },
]


class Game:
    def __init__(self):
        self.level = 0
        self.score = 0.0
        self.hints = 3
        self.done = set()      # L1 已解析的地址
        self.vlsm_ok = False
        self.conflict_ok = set()
        self.running = True

    # ---------- 计分 ----------
    def award(self, share):
        self.score += LEVEL_POINTS * share

    def level_progress(self):
        if self.level == 0:
            return len(self.done) / 3.0
        if self.level == 1:
            return 1.0 if self.vlsm_ok else 0.0
        return len(self.conflict_ok) / 2.0

    # ---------- 输出 ----------
    def banner(self):
        print("=" * 58)
        print("  子网划分站 —— 把 IPv4 地址切成网段")
        print("=" * 58)
        print("3 关，每关 25 分。输入「帮助」看命令，输入「退出」结束。")

    def status(self):
        print("-" * 58)
        print("关卡 %d/%d  |  得分 %.1f / 75.0  |  本关进度 %d%%" % (
            self.level + 1, TOTAL_LEVELS, self.score, int(self.level_progress() * 100)))
        print("当前任务：" + LEVELS[self.level]["task"])
        if self.level == 0:
            print("已解析：" + ("、".join(sorted(self.done)) if self.done else "（无）"))
        print("提示剩余 %d 次" % self.hints)
        print("-" * 58)

    def next_level(self):
        p = self.level_progress()
        if p < 1.0 - 1e-9:
            print("本关还没做完（%d%%），先把任务要求的命令都跑一遍。" % int(p * 100))
            return
        if self.level == TOTAL_LEVELS - 1:
            print("全部关卡完成！总分 %.1f / 75.0" % self.score)
            self.running = False
            return
        self.level += 1
        self.hints = 3
        print("\n进入" + LEVELS[self.level]["title"])
        print("任务：" + LEVELS[self.level]["task"])

    # ---------- 命令 ----------
    def cmd_solve(self, args):
        if not args:
            print("用法：解 192.168.1.70/26")
            return
        cidr = args[0]
        try:
            d = describe(cidr)
        except ValueError as e:
            print("解析失败：" + str(e))
            return
        print("地址 %s" % cidr)
        print("  网络号      %s" % d["net"])
        print("  广播地址    %s" % d["bcast"])
        print("  可用主机    %s" % d["range"])
        print("  主机数量    %d（块内共 %d 个地址）" % (d["hosts"], d["size"]))
        print("  规范化写法  %s" % d["cidr"])
        if self.level == 0:
            key = cidr.strip()
            want = LEVELS[0]["answers"]
            hit = None
            for w in want:
                if w.lower() == key.lower():
                    hit = w
            if hit is None:
                for w in want:
                    if describe(w)["cidr"] == d["cidr"]:
                        hit = w
            if hit and hit not in self.done:
                self.done.add(hit)
                self.award(1 / 3.0)
                print("＋ 第 1 关进度 %d/3，得分 %.1f" % (len(self.done), self.score))
            elif hit:
                print("这个地址已经算过了。")

    def cmd_vlsm(self, args):
        if len(args) < 2:
            print("用法：划 10.0.0.0/24 100 50 20")
            return
        base = args[0]
        needs = []
        for a in args[1:]:
            if not a.isdigit():
                print("需求必须是正整数：%s" % a)
                return
            needs.append(int(a))
        try:
            blocks, ok = vlsm(base, needs)
        except ValueError as e:
            print("网段写法有问题：" + str(e))
            return
        if not ok or len(blocks) < len(needs):
            print("这个网段装不下所有需求，需要更大的母网段。")
            return
        print("母网段 %s 的划分方案：" % base)
        print("  %-6s %-18s %-8s %s" % ("子网", "网络号", "容量", "需求"))
        for pfx, net, cap, need in blocks:
            print("  %-6s %-18s %-8d %d" % (pfx, net + pfx, cap, need))
        used = sum(1 << (32 - int(p[1:])) for p, _, _, _ in blocks)
        print("  已用 %d 个地址，剩余 %d 个。" % (used, (1 << (32 - parse_cidr(base)[1])) - used))
        if self.level == 1 and not self.vlsm_ok:
            got = [(p, net) for p, net, _, _ in blocks]
            print("  期望：/25 10.0.0.0、/26 10.0.0.128、/27 10.0.0.192")
            if got == [("/25", "10.0.0.0"), ("/26", "10.0.0.128"), ("/27", "10.0.0.192")]:
                self.vlsm_ok = True
                self.award(1.0)
                print("＋ 划分正确，第 2 关满分，累计 %.1f" % self.score)
            else:
                print("  和期望不一致，检查一下块大小和对齐。")

    def cmd_conflict(self, args):
        if len(args) < 2:
            print("用法：冲突 192.168.1.0/25 192.168.1.100/25")
            return
        a, b = args[0], args[1]
        try:
            ov = overlap(a, b)
            da, db = describe(a), describe(b)
        except ValueError as e:
            print("地址写法有问题：" + str(e))
            return
        print("%s → %s   %s" % (a, da["cidr"], da["range"]))
        print("%s → %s   %s" % (b, db["cidr"], db["range"]))
        print("结论：" + ("重叠，两段地址落在同一格网段里" if ov else "不重叠，各自独立"))
        if self.level == 2:
            target = None
            if da["cidr"] == "192.168.1.0/25" and db["cidr"] == "192.168.1.0/25":
                target = "yes"
            elif da["cidr"] == "10.0.0.0/25" and db["cidr"] == "10.0.0.128/25":
                target = "no"
            if target and target not in self.conflict_ok:
                self.conflict_ok.add(target)
                self.award(0.5)
                print("＋ 第 3 关进度 %d/2，累计 %.1f" % (len(self.conflict_ok), self.score))

    def cmd_hint(self):
        if self.hints <= 0:
            print("本关提示已经用完了。")
            return
        self.hints -= 1
        print("提示：" + LEVELS[self.level]["hint"])

    def cmd_help(self):
        print("""命令表
  解 <地址/前缀>        解析 CIDR：网络号、广播、可用范围、主机数
  划 <网段> <需求...>   变长子网划分，如 划 10.0.0.0/24 100 50 20
  冲突 <A> <B>          判断两段是否重叠
  状态                  看关卡、得分与本关进度
  下一关                本关做完后进入下一关
  提示                  每关 3 次
  帮助 / 退出""")

    def handle(self, line):
        parts = line.strip().split()
        if not parts:
            return
        cmd = parts[0]
        args = parts[1:]
        if cmd in ("退出", "quit", "exit", "q"):
            print("收工。最终得分 %.1f / 75.0" % self.score)
            self.running = False
        elif cmd in ("帮助", "help", "?"):
            self.cmd_help()
        elif cmd == "状态":
            self.status()
        elif cmd == "下一关":
            self.next_level()
        elif cmd == "提示":
            self.cmd_hint()
        elif cmd == "解":
            self.cmd_solve(args)
        elif cmd == "划":
            self.cmd_vlsm(args)
        elif cmd == "冲突":
            self.cmd_conflict(args)
        else:
            print("不认识的命令「%s」，输入「帮助」看命令表。" % cmd)

    def run(self):
        self.banner()
        print("\n" + LEVELS[0]["title"])
        print("任务：" + LEVELS[0]["task"])
        while self.running:
            try:
                line = input("\n子网> ")
            except (EOFError, KeyboardInterrupt):
                print("\n再见。得分 %.1f / 75.0" % self.score)
                break
            self.handle(line)


# ---------------- 自检 --------------

def self_check():
    ok = 0
    fail = 0

    def check(name, cond, detail=""):
        nonlocal ok, fail
        if cond:
            ok += 1
            print("  [OK] " + name)
        else:
            fail += 1
            print("  [FAIL] " + name + ("  " + detail if detail else ""))

    print("自检开始")

    check("ip 往返 192.168.1.70", int_to_ip(ip_to_int("192.168.1.70")) == "192.168.1.70")
    check("掩码 /26 = 255.255.255.192", int_to_ip(mask_of(26)) == "255.255.255.192")
    check("掩码 /12 = 255.240.0.0", int_to_ip(mask_of(12)) == "255.240.0.0")
    check("掩码 /0 全零", mask_of(0) == 0)
    check("掩码 /32 全一", mask_of(32) == 0xFFFFFFFF)

    d = describe("192.168.1.70/26")
    check("192.168.1.70/26 网络号 .64", d["net"] == "192.168.1.64", str(d["net"]))
    check("192.168.1.70/26 广播 .127", d["bcast"] == "192.168.1.127", str(d["bcast"]))
    check("192.168.1.70/26 主机 62", d["hosts"] == 62, str(d["hosts"]))
    check("192.168.1.70/26 可用 .65~.126", d["range"] == "192.168.1.65 ~ 192.168.1.126", d["range"])

    d2 = describe("10.5.3.200/28")
    check("10.5.3.200/28 网络号 .192", d2["net"] == "10.5.3.192", str(d2["net"]))
    check("10.5.3.200/28 广播 .207", d2["bcast"] == "10.5.3.207", str(d2["bcast"]))
    check("10.5.3.200/28 主机 14", d2["hosts"] == 14, str(d2["hosts"]))

    d3 = describe("172.16.0.1/12")
    check("172.16.0.1/12 网络号 172.16.0.0", d3["net"] == "172.16.0.0", str(d3["net"]))
    check("172.16.0.1/12 广播 172.31.255.255", d3["bcast"] == "172.31.255.255", str(d3["bcast"]))
    check("172.16.0.1/12 主机 1048574", d3["hosts"] == 1048574, str(d3["hosts"]))

    check("min_block(100) = /25", min_block(100) == 25)
    check("min_block(50) = /26", min_block(50) == 26)
    check("min_block(20) = /27", min_block(20) == 27)
    check("min_block(126) = /25", min_block(126) == 25)
    check("min_block(127) = /24", min_block(127) == 24)

    blocks, okv = vlsm("10.0.0.0/24", [100, 50, 20])
    check("VLSM 三块都排出", okv and len(blocks) == 3, str(blocks))
    expect = [("/25", "10.0.0.0"), ("/26", "10.0.0.128"), ("/27", "10.0.0.192")]
    check("VLSM 序列 /25 .0, /26 .128, /27 .192", [(b[0], b[1]) for b in blocks] == expect, str(blocks))
    check("VLSM 容量 126/62/30", [b[2] for b in blocks] == [126, 62, 30], str([b[2] for b in blocks]))
    _, ok_small = vlsm("10.0.0.0/26", [50, 40])
    check("/26 装不下 50+40", not ok_small)

    check("192.168.1.0/25 与 192.168.1.100/25 重叠", overlap("192.168.1.0/25", "192.168.1.100/25"))
    check("10.0.0.0/25 与 10.0.0.128/25 不重叠", not overlap("10.0.0.0/25", "10.0.0.128/25"))
    check("10.0.0.0/24 与 10.0.0.200/26 重叠（父子网）", overlap("10.0.0.0/24", "10.0.0.200/26"))

    g = Game()
    g.handle("解 192.168.1.70/26")
    check("第1关解析一题得分 8.333...", abs(g.score - 25 / 3.0) < 1e-9, "%.6f" % g.score)
    g.handle("解 192.168.1.70/26")
    check("重复解析不重复加分", abs(g.score - 25 / 3.0) < 1e-9)
    g.handle("解 10.5.3.200/28")
    g.handle("解 172.16.0.1/12")
    check("第1关三题满分接近 25", abs(g.score - 25.0) < 1e-9, "%.6f" % g.score)
    check("第1关进度 100%", g.level_progress() == 1.0)

    g2 = Game()
    g2.level = 2
    g2.handle("冲突 192.168.1.0/25 192.168.1.100/25")
    g2.handle("冲突 10.0.0.0/25 10.0.0.128/25")
    check("第3关两题满分 25", abs(g2.score - 25.0) < 1e-9, "%.6f" % g2.score)

    g3 = Game()
    g3.level = 1
    g3.handle("划 10.0.0.0/24 100 50 20")
    check("第2关满分 25", abs(g3.score - 25.0) < 1e-9, "%.6f" % g3.score)

    g4 = Game()
    g4.handle("解 1.2.3.4/abc")
    check("非法前缀不崩溃", True)
    g4.handle("划 10.0.0.0/24 www")
    check("非法需求不崩溃", True)
    g4.handle("解 300.1.1.1/24")
    check("越界地址不崩溃", True)

    print("自检完成：%d 项 OK，%d 项 FAIL" % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(self_check())
    Game().run()
