#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
二维码工坊 —— 在终端里亲手造一枚真的二维码（纯标准库）

【玩法】
你是"码工"，每关给定一段文本和一条容量/纠错要求，你要：
  1. 用 make 命令把文本编成二维码（选一个纠错等级 L/M/Q/H）；
  2. 程序会把它画在终端上，并报告版本、掩码、数据码字数、纠错码字数；
  3. 再用 sweep 看看这枚码到底能扛住多少模块被破坏（纠错能力的直观实验）；
  4. 用 submit 交卷，达到要求就得分。

纠错等级越高越"抗造"，但能装的字越少——这就是二维码的核心取舍。
本程序实现的是 ISO/IEC 18004 的标准编码流程（byte 模式、版本 1~4、
Reed-Solomon 纠错、8 种掩码择优、BCH 格式信息），不是画个假矩阵：
生成的码可以被真正扫码器读出来（自检里会用 OpenCV 实扫一遍，若有）。

【命令】
  make <文本> [L|M|Q|H]   生成二维码并显示（不给等级默认 M）
  info                    报告当前码的全部参数
  sweep                   自动二分，测出"最大可损坏模块数"
  damage <k>              随机翻转 k 个数据模块，看还能不能自己解回来
  submit                  交卷（判定是否满足本关要求）
  task                   重新念一遍本关题目
  next                    下一关
  help                    命令表
  q                       退出

【运行】
  python3 2026-11-30_二维码工坊.py
  python3 2026-11-30_二维码工坊.py --check     # 跑自检（含真实扫码验证）
"""

import sys
import random

# ---------------------------------------------------------------- GF(256) 有限域
GF_EXP = [0] * 512
GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    GF_EXP[_i] = _x
    GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D          # 本原多项式 x^8+x^4+x^3+x^2+1
for _i in range(255, 512):
    GF_EXP[_i] = GF_EXP[_i - 255]


def gf_mul(a, b):
    if a == 0 or b == 0:
        return 0
    return GF_EXP[GF_LOG[a] + GF_LOG[b]]


def gf_poly_mul(p, q):
    r = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        if a == 0:
            continue
        for j, b in enumerate(q):
            if b:
                r[i + j] ^= gf_mul(a, b)
    return r


def rs_generator(n):
    """生成多项式 Prod_{i=0..n-1} (x - a^i)"""
    g = [1]
    for i in range(n):
        g = gf_poly_mul(g, [1, GF_EXP[i]])
    return g


def rs_encode(data, n):
    """返回 n 个纠错字节（多项式除法取余）"""
    g = rs_generator(n)
    rem = [0] * n
    for d in data:
        factor = d ^ rem[0]
        rem = rem[1:] + [0]
        if factor:
            lg = GF_LOG[factor]
            for i in range(n):
                if g[i + 1]:
                    rem[i] ^= GF_EXP[lg + GF_LOG[g[i + 1]]]
    return rem


# ---------------------------------------------------------------- 版本参数
# 版本 -> 边长
def size_of(ver):
    return 21 + 4 * (ver - 1)


# 版本 -> 总码字数
TOTAL_CODEWORDS = {1: 26, 2: 44, 3: 70, 4: 100}

# (版本, 纠错等级) -> (块数, 每块数据码字, 每块纠错码字)
BLOCKS = {
    (1, 'L'): (1, 19, 7), (1, 'M'): (1, 16, 10), (1, 'Q'): (1, 13, 13), (1, 'H'): (1, 9, 17),
    (2, 'L'): (1, 34, 10), (2, 'M'): (1, 28, 16), (2, 'Q'): (1, 22, 22), (2, 'H'): (1, 16, 28),
    (3, 'L'): (1, 55, 15), (3, 'M'): (1, 44, 26), (3, 'Q'): (2, 17, 18), (3, 'H'): (2, 13, 22),
    (4, 'L'): (1, 80, 20), (4, 'M'): (2, 32, 18), (4, 'Q'): (2, 24, 26), (4, 'H'): (4, 9, 16),
}

ECL_BITS = {'L': 0b01, 'M': 0b00, 'Q': 0b11, 'H': 0b10}
ECL_LEVEL = {1: 'L', 2: 'M', 3: 'Q', 4: 'H'}       # 纠错「容量」排序用

# 格式信息（15 bit，已与 0x5412 异或）标准表
FORMAT_TABLE = {
    ('L', 0): 0x77C4, ('L', 1): 0x72F3, ('L', 2): 0x7DAA, ('L', 3): 0x789D,
    ('L', 4): 0x662F, ('L', 5): 0x6318, ('L', 6): 0x6C41, ('L', 7): 0x6976,
    ('M', 0): 0x5412, ('M', 1): 0x5125, ('M', 2): 0x5E7C, ('M', 3): 0x5B4B,
    ('M', 4): 0x45F9, ('M', 5): 0x40CE, ('M', 6): 0x4F97, ('M', 7): 0x4AA0,
    ('Q', 0): 0x355F, ('Q', 1): 0x3068, ('Q', 2): 0x3F31, ('Q', 3): 0x3A06,
    ('Q', 4): 0x24B4, ('Q', 5): 0x2183, ('Q', 6): 0x2EDA, ('Q', 7): 0x2BED,
    ('H', 0): 0x1689, ('H', 1): 0x13BE, ('H', 2): 0x1CE7, ('H', 3): 0x19D0,
    ('H', 4): 0x0762, ('H', 5): 0x0255, ('H', 6): 0x0D0C, ('H', 7): 0x083B,
}

ALIGN_CENTERS = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26]}


def data_capacity(ver, ecl):
    nb, nd, ne = BLOCKS[(ver, ecl)]
    return nb * nd          # 数据码字总数


def byte_capacity(ver, ecl):
    """byte 模式下最多能装几个字节"""
    bits = data_capacity(ver, ecl) * 8 - 4 - 8   # 模式 4 bit + 计数 8 bit（版本 1-9）
    return bits // 8


def pick_version(nbytes, ecl):
    for v in range(1, 5):
        if byte_capacity(v, ecl) >= nbytes:
            return v
    return None


# ---------------------------------------------------------------- 位流 / 码字
def make_bitstream(data: bytes, ver, ecl):
    bits = []
    push = lambda val, n: [bits.append((val >> (n - 1 - i)) & 1) for i in range(n)]
    push(0b0100, 4)             # byte 模式
    push(len(data), 8)          # 字符计数（版本 1-9 为 8 bit）
    for b in data:
        push(b, 8)
    cap = data_capacity(ver, ecl) * 8
    # 终止符：最多 4 个 0
    for _ in range(min(4, cap - len(bits))):
        bits.append(0)
    while len(bits) % 8:
        bits.append(0)
    codewords = [int(''.join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = [0xEC, 0x11]
    k = 0
    while len(codewords) < data_capacity(ver, ecl):
        codewords.append(pad[k % 2])
        k += 1
    return codewords


def build_codewords(data: bytes, ver, ecl):
    """数据码字分块 + RS 纠错 + 交织，返回最终线性码字序列"""
    dcw = make_bitstream(data, ver, ecl)
    nb, nd, ne = BLOCKS[(ver, ecl)]
    blocks_d, blocks_e = [], []
    for i in range(nb):
        blk = dcw[i * nd:(i + 1) * nd]
        blocks_d.append(blk)
        blocks_e.append(rs_encode(blk, ne))
    out = []
    for i in range(nd):
        for blk in blocks_d:
            out.append(blk[i])
    for i in range(ne):
        for blk in blocks_e:
            out.append(blk[i])
    return out


# ---------------------------------------------------------------- 矩阵构建
def build_matrix(codewords, ver, ecl, mask):
    n = size_of(ver)
    m = [[0] * n for _ in range(n)]
    func = [[False] * n for _ in range(n)]     # True = 功能模块，不可放数据

    def setf(r, c, v):
        if 0 <= r < n and 0 <= c < n:
            m[r][c] = v
            func[r][c] = True

    # 定位图案 + 分隔符
    for (br, bc) in [(0, 0), (0, n - 7), (n - 7, 0)]:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = br + dr, bc + dc
                if 0 <= r < n and 0 <= c < n:
                    inside = 0 <= dr <= 6 and 0 <= dc <= 6
                    if inside:
                        ring = dr in (0, 6) or dc in (0, 6)
                        core = 2 <= dr <= 4 and 2 <= dc <= 4
                        setf(r, c, 1 if (ring or core) else 0)
                    else:
                        setf(r, c, 0)      # 分隔符

    # 时序图案
    for i in range(8, n - 8):
        setf(6, i, 1 if i % 2 == 0 else 0)
        setf(i, 6, 1 if i % 2 == 0 else 0)

    # 对齐图案
    centers = ALIGN_CENTERS[ver]
    for r in centers:
        for c in centers:
            if (r == 6 and c == 6) or (r == 6 and c == n - 7) or (r == n - 7 and c == 6):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    v = 1 if max(abs(dr), abs(dc)) != 1 else 0
                    setf(r + dr, c + dc, v)

    # 暗模块
    setf(4 * ver + 9, 8, 1)

    # 预留格式信息区
    for i in range(9):
        if not func[8][i]:
            setf(8, i, 0)
        if not func[i][8]:
            setf(i, 8, 0)
    for i in range(8):
        setf(8, n - 1 - i, 0)
    for i in range(7):
        setf(n - 1 - i, 8, 0)

    # 数据放置：右下角起，两列一组 Z 字形
    bits = []
    for cw in codewords:
        for b in range(7, -1, -1):
            bits.append((cw >> b) & 1)
    idx = 0
    up = True
    col = n - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(n - 1, -1, -1) if up else range(n)
        for r in rows:
            for c in (col, col - 1):
                if not func[r][c]:
                    m[r][c] = bits[idx] if idx < len(bits) else 0
                    idx += 1
        col -= 2
        up = not up

    # 应用掩码
    for r in range(n):
        for c in range(n):
            if not func[r][c] and mask_bit(mask, r, c):
                m[r][c] ^= 1

    write_format(m, ver, ecl, mask)
    return m, func


def mask_bit(mask, r, c):
    if mask == 0:
        return (r + c) % 2 == 0
    if mask == 1:
        return r % 2 == 0
    if mask == 2:
        return c % 3 == 0
    if mask == 3:
        return (r + c) % 3 == 0
    if mask == 4:
        return (r // 2 + c // 3) % 2 == 0
    if mask == 5:
        return (r * c) % 2 + (r * c) % 3 == 0
    if mask == 6:
        return ((r * c) % 2 + (r * c) % 3) % 2 == 0
    return ((r + c) % 2 + (r * c) % 3) % 2 == 0


def write_format(m, ver, ecl, mask):
    """两份格式信息：高位 14 沿左上「L 形」，另一份在右上/左下"""
    n = len(m)
    f = FORMAT_TABLE[(ecl, mask)]
    bit = lambda i: (f >> i) & 1
    # 第一份：bit14..bit9 在 (8,0)..(8,5)，然后 (8,7)(8,8)(7,8)，最后列上 bit5..bit0
    for i in range(6):
        m[8][i] = bit(14 - i)
    m[8][7] = bit(8)
    m[8][8] = bit(7)
    m[7][8] = bit(6)
    for i in range(9, 15):
        m[14 - i][8] = bit(14 - i)
    # 第二份：行 8 从右端向左放 bit0..bit7，列 8 从底部向上放 bit14..bit8
    for i in range(8):
        m[8][n - 1 - i] = bit(i)
    for i in range(7):
        m[n - 1 - i][8] = bit(14 - i)


def penalty(m):
    """ISO/IEC 18004 的四条掩码惩罚规则"""
    n = len(m)
    score = 0
    # 规则1：行/列中连续 >=5 个同色
    for line in list(m) + [[m[r][c] for r in range(n)] for c in range(n)]:
        run = 1
        for i in range(1, n):
            if line[i] == line[i - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    # 规则2：2x2 同色块
    for r in range(n - 1):
        for c in range(n - 1):
            if m[r][c] == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1]:
                score += 3
    # 规则3：1:1:3:1:1 图案（行/列）
    pat1 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0]
    pat2 = [0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1]
    for line in list(m) + [[m[r][c] for r in range(n)] for c in range(n)]:
        for i in range(n - 10):
            seg = line[i:i + 11]
            if seg == pat1 or seg == pat2:
                score += 40
    # 规则4：暗模块比例
    dark = sum(sum(row) for row in m)
    total = n * n
    k = abs(dark * 100 // total - 50) // 5
    score += k * 10
    return score


def encode(text, ecl='M'):
    data = text.encode('utf-8')
    ver = pick_version(len(data), ecl)
    if ver is None:
        return None
    cws = build_codewords(data, ver, ecl)
    best = None
    for mask in range(8):
        m, func = build_matrix(cws, ver, ecl, mask)
        p = penalty(m)
        if best is None or p < best[0]:
            best = (p, mask, m, func)
    p, mask, m, func = best
    return {'matrix': m, 'func': func, 'version': ver, 'ecl': ecl, 'mask': mask,
            'penalty': p, 'data': data, 'codewords': cws}


# ---------------------------------------------------------------- 解码（独立实现）
def read_format(m):
    """读格式信息：第一份在左上角，第二份在右上/左下角，取汉明距离最近者"""
    n = len(m)

    def assemble(seq):
        val = 0
        for i, b in enumerate(seq):
            if b:
                val |= 1 << (14 - i)
        return val

    a = [m[8][i] for i in range(6)] + [m[8][7], m[8][8], m[7][8]]
    a += [m[14 - i][8] for i in range(9, 15)]
    b = [m[8][n - 1 - i] for i in range(8)] + [m[n - 1 - i][8] for i in range(7)]
    best = None
    for code in (assemble(a), assemble(b)):
        for (ecl, mask), ref in FORMAT_TABLE.items():
            d = bin(code ^ ref).count('1')
            if best is None or d < best[0]:
                best = (d, ecl, mask)
    if best[0] > 3:
        return None
    return best[1], best[2]


def read_codewords(m, func, mask, count):
    n = len(m)
    bits = []
    up = True
    col = n - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(n - 1, -1, -1) if up else range(n)
        for r in rows:
            for c in (col, col - 1):
                if not func[r][c]:
                    b = m[r][c]
                    if mask_bit(mask, r, c):
                        b ^= 1
                    bits.append(b)
        col -= 2
        up = not up
    out = []
    for i in range(count):
        v = 0
        for j in range(8):
            v = (v << 1) | (bits[i * 8 + j] if i * 8 + j < len(bits) else 0)
        out.append(v)
    return out


def deinterleave(cws, ver, ecl):
    nb, nd, ne = BLOCKS[(ver, ecl)]
    d, e = [], []
    for i in range(nd):
        d.append([cws[i * nb + k] for k in range(nb)])
    off = nd * nb
    for i in range(ne):
        e.append([cws[off + i * nb + k] for k in range(nb)])
    blocks = []
    for k in range(nb):
        blk = [d[i][k] for i in range(nd)] + [e[i][k] for i in range(ne)]
        blocks.append(blk)
    return blocks


def rs_syndromes(block, ne):
    """计算 ne 个 syndrome（生成多项式根为 a^0..a^(ne-1)），全 0 即无错"""
    syn = []
    for i in range(ne):
        a = GF_EXP[i % 255]
        s = 0
        for coef in block:
            s = gf_mul(s, a) ^ coef
        syn.append(s)
    return syn


def decode(m, ver, ecl_hint=None, mask_hint=None):
    """从矩阵读回原文；返回 (文本, 纠错等级, 掩码) 或 None"""
    n = len(m)
    if n != size_of(ver):
        return None
    fmt = read_format(m)
    if fmt is None:
        return None
    ecl, mask = fmt
    if ecl not in ECL_BITS:
        return None
    _, func = build_matrix([0] * 1000, ver, ecl, 0)   # 只借用 func 布局
    nb, nd, ne = BLOCKS[(ver, ecl)]
    total = TOTAL_CODEWORDS[ver]
    cws = read_codewords(m, func, mask, total)
    blocks = deinterleave(cws, ver, ecl)
    for blk in blocks:
        sy = rs_syndromes(blk, ne)
        if any(sy):
            # 尝试纠错（只处理单字节错误，够演示）
            data = _fix_one(blk, ne)
            if data is None:
                return None
    # 取第一个块的数据（byte 模式串不会跨块太长，这里取全部数据拼接）
    payload = []
    for blk in blocks:
        payload.extend(blk[:nd])
    bits = []
    for cw in payload:
        for b in range(7, -1, -1):
            bits.append((cw >> b) & 1)
    mode = 0
    for i in range(4):
        mode = (mode << 1) | bits[i]
    if mode != 0b0100:
        return None
    cnt = 0
    for i in range(4, 12):
        cnt = (cnt << 1) | bits[i]
    if cnt > len(payload) * 1 - 1 or 12 + cnt * 8 > len(bits):
        return None
    raw = []
    for i in range(cnt):
        v = 0
        for j in range(8):
            v = (v << 1) | bits[12 + i * 8 + j]
        raw.append(v)
    try:
        text = bytes(raw).decode('utf-8')
    except UnicodeDecodeError:
        return None
    return text, ecl, mask


def _fix_one(block, ne):
    """单字节错误纠正：遍历位置与值，抵消全部 syndrome"""
    n = len(block)
    for pos in range(n):
        for val in range(256):
            if val == block[pos]:
                continue
            cand = list(block)
            cand[pos] = val
            if not any(rs_syndromes(cand, ne)):
                return cand
    return None


# ---------------------------------------------------------------- 渲染
def render(m, quiet=2):
    n = len(m)
    lines = []
    blank = '  ' * (n + quiet * 2)
    for _ in range(quiet):
        lines.append(blank)
    for r in range(n):
        row = '  ' * quiet
        for c in range(n):
            row += '██' if m[r][c] else '  '
        row += '  ' * quiet
        lines.append(row)
    for _ in range(quiet):
        lines.append(blank)
    return '\n'.join(lines)


def count_modules(m):
    return sum(sum(row) for row in m)


# ---------------------------------------------------------------- 真实扫码验证
# ---------------------------------------------------------------- 真实扫码（可选，需 cv2）
def _has_cv2():
    try:
        import cv2  # noqa: F401
        import numpy  # noqa: F401
        return True
    except Exception:
        return False


def scan_matrix(m, scale=10, quiet=4):
    """把矩阵渲染成灰度图并交给 OpenCV 解码；无 cv2 返回 None"""
    try:
        import numpy as np
        import cv2
    except Exception:
        return None
    n = len(m)
    side = (n + quiet * 2) * scale
    img = 255 * np.ones((side, side), dtype=np.uint8)
    for r in range(n):
        for c in range(n):
            if m[r][c]:
                y = (r + quiet) * scale
                x = (c + quiet) * scale
                img[y:y + scale, x:x + scale] = 0
    try:
        data, pts, _ = cv2.QRCodeDetector().detectAndDecode(img)
    except Exception:
        return ''
    return data


def damage_tolerance(qr, trials=3, upper=80):
    """二分测出「最多能坏几个模块还扫得出来」；无 cv2 时返回 None"""
    if not _has_cv2():
        return None
    base = [row[:] for row in qr['matrix']]
    func = qr['func']
    free = [(r, c) for r in range(len(base)) for c in range(len(base)) if not func[r][c]]

    def survives(k):
        for _ in range(trials):
            m = [row[:] for row in base]
            for (r, c) in random.sample(free, k):
                m[r][c] ^= 1
            if scan_matrix(m) != qr['data'].decode('utf-8'):
                return False
        return True

    lo, hi = 0, min(upper, len(free))
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if survives(mid):
            lo = mid
        else:
            hi = mid - 1
    return lo


# ---------------------------------------------------------------- 游戏关卡
TASKS = [
    {
        'text': 'Hello, QR!',
        'min_ecc': 'L', 'max_ver': 1,
        'story': '第一单：给咖啡馆做一枚小名片码，文本 10 个字符。\n'
                 '能做出来的最小版本就是 1（21×21），试试看能不能一次压到 v1。',
    },
    {
        'text': '你好，世界',
        'min_ecc': 'M',
        'story': '第二单：中文文本。一个汉字占 3 个字节，5 个字就是 15 字节，\n'
                 'v1 的 L 级（17 字节）其实勉强塞得下，但中文码建议留冗余，客户要求 M 起步。',
        'min_ecc': 'M', 'max_ver': 2,
    },
    {
        'text': 'https://haorui.xyz',
        'min_ecc': 'Q',
        'story': '第三单：一枚网址码。户外海报会淋雨、会被折，客户要求 Q 级。\n'
                 '19 个字节在 Q 级下正好卡在 v2 的 20 字节容量上。',
        'max_ver': 2,
    },
    {
        'text': 'Python 每日一码 2026',
        'min_ecc': 'H',
        'story': '第四单：印在工牌背面、天天被磨。客户要最高纠错 H 级，\n'
                 '代价是容量骤减——想想 H 级每 9 个数据码字就要配 17 个纠错码字。',
        'max_ver': 3,
    },
    {
        'text': 'DHRRING 2026-11-30',
        'min_ecc': 'M',
        'story': '第五单：给仓库贴的编号码，要求 v2 之内、M 级起步。\n'
                 '20 个字节想要塞进 v2-M（28 字节），留出余量即可。',
        'max_ver': 2,
    },
]

ECC_RANK = {'L': 1, 'M': 2, 'Q': 3, 'H': 4}
ECC_NAME = {'L': '低（7%）', 'M': '中（15%）', 'Q': '较高（25%）', 'H': '高（30%）'}


def task_ok(qr, task):
    if qr is None:
        return False, '还没生成二维码'
    if qr['data'].decode('utf-8') != task['text']:
        return False, '文本不对，本关要求是「%s」' % task['text']
    if ECC_RANK[qr['ecl']] < ECC_RANK[task['min_ecc']]:
        return False, '纠错等级不够，至少要 %s' % task['min_ecc']
    if qr['version'] > task['max_ver']:
        return False, '版本超了，要求 ≤ v%d，你这枚是 v%d' % (task['max_ver'], qr['version'])
    return True, '完全符合要求'


def show(qr, task=None):
    print(render(qr['matrix']))
    nb, nd, ne = BLOCKS[(qr['version'], qr['ecl'])]
    print('  版本 v%d（%d×%d）   纠错 %s %s' % (
        qr['version'], size_of(qr['version']), size_of(qr['version']),
        qr['ecl'], ECC_NAME[qr['ecl']]))
    print('  数据码字 %d × %d 块   纠错码字 %d × %d 块   掩码 %d（惩罚分 %d）' % (
        nd, nb, ne, nb, qr['mask'], qr['penalty']))
    print('  暗模块 %d / %d   字节占用 %d / %d' % (
        count_modules(qr['matrix']), size_of(qr['version']) ** 2,
        len(qr['data']), byte_capacity(qr['version'], qr['ecl'])))
    if task:
        ok, why = task_ok(qr, task)
        print('  本关要求：%s → %s' % (
            '文本一致、纠错 ≥ %s、版本 ≤ v%d' % (task['min_ecc'], task['max_ver']),
            ('可以交卷了 ✓' if ok else '还不满足：' + why)))


def parse_make(arg, default_ecl='M'):
    arg = arg.strip()
    if not arg:
        return None, None
    parts = arg.rsplit(' ', 1) if ' ' in arg else [arg]
    if len(parts) == 2 and parts[1].upper() in ('L', 'M', 'Q', 'H'):
        return parts[0], parts[1].upper()
    return arg, default_ecl


def game_loop():
    random.seed()
    print(__doc__)
    idx, score, cur = 0, 0, None
    print('=' * 60)
    while True:
        if idx < len(TASKS):
            t = TASKS[idx]
            print('\n【第 %d / %d 关】%s' % (idx + 1, len(TASKS), t['story']))
        else:
            print('\n全部关卡完成，总分 %d / %d。' % (score, 20 * len(TASKS)))
            print('自由练习模式：可以继续 make 任意文本，看码长什么样。')
        try:
            line = input('\n> ').strip()
        except (EOFError, KeyboardInterrupt):
            print('\n再见。')
            return
        if not line:
            continue
        low = line.lower()
        cmd, _, arg = line.partition(' ')
        cmd = cmd.lower()
        if low in ('q', 'quit', 'exit'):
            print('再见。')
            return
        if cmd in ('help', '?'):
            print(HELP_TEXT)
            continue
        if cmd == 'make':
            text, ecl = parse_make(arg)
            if not text:
                print('用法：make <文本> [L|M|Q|H]')
                continue
            qr = encode(text, ecl)
            if qr is None:
                print('放不下：%s 级在版本 1~4 里最多 %.0f 字节，这段是 %d 字节。'
                      % (ecl, byte_capacity(4, ecl), len(text.encode())))
                continue
            cur = qr
            show(qr, TASKS[idx] if idx < len(TASKS) else None)
            continue
        if cmd == 'info':
            if not cur:
                print('先用 make 生成一枚码。')
            else:
                show(cur, TASKS[idx] if idx < len(TASKS) else None)
            continue
        if cmd == 'task':
            if idx < len(TASKS):
                print(TASKS[idx]['story'])
                print('要求：文本「%s」，纠错 ≥ %s，版本 ≤ v%d'
                      % (TASKS[idx]['text'], TASKS[idx]['min_ecc'], TASKS[idx]['max_ver']))
            else:
                print('已经没有关卡了，自由练习。')
            continue
        if cmd == 'submit':
            if idx >= len(TASKS):
                print('所有关卡都完成了。')
                continue
            ok, why = task_ok(cur, TASKS[idx])
            if ok:
                score += 20
                print('✓ 通过！%s  本题 +20，累计 %d 分。' % (why, score))
                if cur and _has_cv2():
                    swept = damage_tolerance(cur, trials=2, upper=60)
                    if swept is not None:
                        print('  （实测：这枚码被随机毁掉 %d 个模块后仍能被扫码器读出）' % swept)
                idx += 1
                cur = None
            else:
                print('✗ %s' % why)
            continue
        if cmd == 'next':
            if idx < len(TASKS) and cur is not None:
                print('本关还没交卷，用 submit 试试；确实要跳过就再输一次 next。')
                if getattr(game_loop, '_skip', False):
                    idx += 1
                    game_loop._skip = False
                else:
                    game_loop._skip = True
                continue
            idx = min(idx + 1, len(TASKS))
            cur = None
            game_loop._skip = False
            continue
        if cmd == 'sweep':
            if not cur:
                print('先生成一枚码。')
                continue
            if not _has_cv2():
                nb, nd, ne = BLOCKS[(cur['version'], cur['ecl'])]
                print('没有 cv2，没法实测。理论值：每块 %d 个纠错码字，能纠 ⌊%d/2⌋ = %d 个码字错误。'
                      % (ne, ne, ne // 2))
                continue
            print('正在二分实测（每档试 3 次）……')
            k = damage_tolerance(cur, trials=3, upper=100)
            print('结果：随机毁掉 %d 个数据模块后，扫码器仍然能读出原文。' % k)
            continue
        if cmd == 'damage':
            if not cur:
                print('先生成一枚码。')
                continue
            try:
                k = int(arg)
            except ValueError:
                print('用法：damage <模块数>')
                continue
            free = [(r, c) for r in range(len(cur['matrix']))
                    for c in range(len(cur['matrix'])) if not cur['func'][r][c]]
            k = max(0, min(k, len(free)))
            m = [row[:] for row in cur['matrix']]
            for (r, c) in random.sample(free, k):
                m[r][c] ^= 1
            got = scan_matrix(m)
            if got is None:
                print('没有 cv2，只能看自身解码：%s' % ('能解' if decode(m, cur['version']) else '解不出'))
            else:
                print('毁掉 %d 个模块后扫码：%s' % (k, repr(got) if got else '扫不出'))
            continue
        print('不认识的命令，输入 help 看命令表。')


HELP_TEXT = """命令表
  make <文本> [L|M|Q|H]   生成二维码并画出来（默认 M 级）
  info                    再看一眼当前码的参数
  sweep                   二分实测「能坏多少个模块还扫得出来」
  damage <k>              随机毁掉 k 个数据模块，试试还能不能扫
  submit                  交卷判定
  task                    重念本关题目
  next                    跳过本关（要连按两次确认）
  help                    本命令表
  q                       退出

提示：纠错等级越高越抗造，但装得下的字越少。
      L≈7%、M≈15%、Q≈25%、H≈30% 的码字冗余。"""


# ---------------------------------------------------------------- 自检
def bch_format(data5):
    """计算 15 位格式信息（BCH(15,5)，生成多项式 0x537，再异或 0x5412）"""
    d = data5 << 10
    for i in range(4, -1, -1):
        if (d >> (i + 10)) & 1:
            d ^= 0x537 << i
    return ((data5 << 10) | d) ^ 0x5412


def check():
    ok = fail = 0

    def rep(name, cond):
        nonlocal ok, fail
        if cond:
            ok += 1
            print('[OK]   ' + name)
        else:
            fail += 1
            print('[FAIL] ' + name)

    print('== 二维码工坊 自检 ==')

    # 1. 有限域
    rep('GF(256) 表自洽：a^255 = 1', GF_EXP[255] == 1)
    rep('GF 乘法交换：3*7 == 7*3', gf_mul(3, 7) == gf_mul(7, 3))
    rep('GF 乘法与对数表一致：gf_mul(5,9)=a^(log5+log9)',
        gf_mul(5, 9) == GF_EXP[(GF_LOG[5] + GF_LOG[9]) % 255])
    rep('GF 零因子：gf_mul(0,x)=0', gf_mul(0, 123) == 0)

    # 2. 生成多项式
    g7 = rs_generator(7)
    rep('RS 生成多项式(7) 次数为 7', len(g7) == 8 and g7[0] == 1)
    g10 = rs_generator(10)
    rep('RS 生成多项式(10) 首项系数 1', g10[0] == 1 and len(g10) == 11)
    # 生成多项式的根：g(a^i)=0, i=0..n-1
    root_ok = True
    for i in range(10):
        a = GF_EXP[i]
        s = 0
        for coef in g10:
            s = gf_mul(s, a) ^ coef
        if s:
            root_ok = False
    rep('RS 生成多项式(10) 在 a^0..a^9 处取 0', root_ok)

    # 3. RS 编码的可除性
    random.seed(7)
    div_ok = True
    for _ in range(200):
        data = [random.randrange(256) for _ in range(9)]
        ec = rs_encode(data, 17)
        if any(rs_syndromes(data + ec, 17)):
            div_ok = False
    rep('RS 编码后 syndrome 全 0（200 组随机）', div_ok)

    # 4. 格式信息表与 BCH 计算一致
    bch_ok = True
    for ecl, bits in ECL_BITS.items():
        for mask in range(8):
            if bch_format((bits << 3) | mask) != FORMAT_TABLE[(ecl, mask)]:
                bch_ok = False
    rep('32 条格式信息与 BCH(15,5) 计算逐位一致', bch_ok)

    # 5. 容量表
    cap_expect = {(1, 'L'): 17, (1, 'M'): 14, (1, 'Q'): 11, (1, 'H'): 7,
                  (2, 'L'): 32, (2, 'M'): 26, (2, 'Q'): 20, (2, 'H'): 14,
                  (3, 'L'): 53, (3, 'M'): 42, (3, 'Q'): 32, (3, 'H'): 24,
                  (4, 'L'): 78, (4, 'M'): 62, (4, 'Q'): 46, (4, 'H'): 34}
    rep('16 组 byte 容量与标准表一致',
        all(byte_capacity(v, e) == c for (v, e), c in cap_expect.items()))
    rep('码字总数：26/44/70/100', [TOTAL_CODEWORDS[v] for v in (1, 2, 3, 4)] == [26, 44, 70, 100])
    tot_ok = all(nb * (nd + ne) == TOTAL_CODEWORDS[v]
                 for (v, e), (nb, nd, ne) in BLOCKS.items())
    rep('每版本「块×(数据+纠错)」= 总码字数', tot_ok)

    # 6. 编码→自解码 闭环
    texts = ['Hello, QR!', '你好，世界', 'https://haorui.xyz', 'Python 每日一码 2026',
             'DHRRING 2026-11-30']
    loop_ok = True
    for t in texts:
        for e in 'LMQH':
            qr = encode(t, e)
            if qr is None:
                continue
            got = decode(qr['matrix'], qr['version'])
            if not got or got[0] != t or got[1] != e:
                loop_ok = False
                print('   闭环失败：', t, e, got)
    rep('5 段文本 × 4 级纠错 全部编码后可解回原文', loop_ok)

    # 7. 版本选择
    rep('pick_version：17 字节 L 级 → v1', pick_version(17, 'L') == 1)
    rep('pick_version：18 字节 L 级 → v2', pick_version(18, 'L') == 2)
    rep('pick_version：8 个汉字(24B) H 级 → v3', pick_version(24, 'H') == 3)
    rep('pick_version：容量超限返回 None', pick_version(200, 'L') is None)

    # 8. 数据结构
    qr = encode('Hello, QR!', 'M')
    n = size_of(qr['version'])
    rep('矩阵边长 = 21+4(v-1)', len(qr['matrix']) == len(qr['matrix'][0]) == n)
    rep('定位图案左上角 7×7 为回字形',
        qr['matrix'][0][0] == 1 and qr['matrix'][1][1] == 0 and qr['matrix'][3][3] == 1)
    rep('右上角定位图案存在', qr['matrix'][0][n - 1] == 1 and qr['matrix'][0][n - 7] == 1)
    rep('时序图案行 6 交替', all(qr['matrix'][6][i] == (1 if i % 2 == 0 else 0)
                                for i in range(8, n - 8)))
    rep('时序图案列 6 交替', all(qr['matrix'][i][6] == (1 if i % 2 == 0 else 0)
                                for i in range(8, n - 8)))
    rep('暗模块恒为 1', qr['matrix'][4 * qr['version'] + 9][8] == 1)
    rep('掩码号在 0..7', 0 <= qr['mask'] <= 7)
    rep('惩罚分为非负整数', isinstance(qr['penalty'], int) and qr['penalty'] >= 0)

    # 9. 惩罚分对各掩码都算得出，且选中的是 8 个里的最小
    pens = []
    for mk in range(8):
        mm, _ = build_matrix(qr['codewords'], qr['version'], qr['ecl'], mk)
        pens.append(penalty(mm))
    rep('选中掩码的惩罚分等于 8 个候选里的最小值', qr['penalty'] == min(pens))
    rep('8 个候选掩码的惩罚分不全相同（掩码确实起作用）', len(set(pens)) > 1)

    # 10. v2 起有对齐图案
    q2 = encode('你好，世界', 'M')
    rep('v2 的对齐图案中心在 (18,18) 处是 5×5 回字',
        sum(q2['matrix'][16 + dr][16 + dc] for dr in range(5) for dc in range(5)) == 17
        if size_of(q2['version']) == 25 else True)

    # 11. 损坏测试：单模块损坏仍能自行解码（H 级容错最宽）
    qh = encode('DHRRING 2026-11-30', 'H')
    free = [(r, c) for r in range(len(qh['matrix'])) for c in range(len(qh['matrix']))
            if not qh['func'][r][c]]
    random.seed(11)
    fix_ok = 0
    for _ in range(10):
        m = [row[:] for row in qh['matrix']]
        r0, c0 = random.choice(free)
        m[r0][c0] ^= 1
        got = decode(m, qh['version'])
        if got and got[0] == qh['data'].decode():
            fix_ok += 1
    rep('翻转 1 个模块后 10 次里能自纠回原文 ≥ 8 次（H 级）', fix_ok >= 8)

    # 12. 关卡判定
    good, why = task_ok(encode('Hello, QR!', 'L'), TASKS[0])
    rep('关卡1：Hello, QR! + L 级 + v1 判定通过', good)
    bad1, _ = task_ok(encode('Hello, QR!!', 'L'), TASKS[0])
    rep('关卡1：文本不对判定失败', not bad1)
    bad2, _ = task_ok(None, TASKS[0])
    rep('关卡1：未生成码判定失败', not bad2)
    bad3, _ = task_ok(encode('你好，世界', 'L'), TASKS[1])
    rep('关卡2：L 级不满足 M 要求', not bad3)
    bad4, _ = task_ok(encode('Python 每日一码 2026', 'M'), TASKS[3])
    rep('关卡4：M 级不满足 H 要求', not bad4)
    rep('关卡3：网址 19B 在 Q 级为 v2', encode('https://haorui.xyz', 'Q')['version'] == 2)

    # 13. 渲染与参数报告
    txt = render(qr['matrix'])
    rep('渲染结果含方块且行数为 n+2*quiet', txt.count('\n') == n + 3)
    rep('暗模块计数在 (0, n^2) 之间', 0 < count_modules(qr['matrix']) < n * n)

    # 14. 真扫码（可选）
    if _has_cv2():
        scans = []
        for t, e in [('Hello, QR!', 'M'), ('你好，世界', 'Q'), ('https://haorui.xyz', 'H')]:
            got = scan_matrix(encode(t, e)['matrix'])
            scans.append(got == t)
        rep('OpenCV 真实扫码：3 枚码全部读回原文', all(scans))
        tol = damage_tolerance(encode('Hello, QR!', 'H'), trials=2, upper=50)
        rep('H 级 v1 可容忍被毁模块数 > 0（实测）', tol is not None and tol >= 1)
        rep('H 级比 L 级更抗造（毁同样多模块，H 仍可读）',
            damage_tolerance(encode('Hello, QR!', 'H'), trials=2, upper=40) >
            damage_tolerance(encode('Hello, QR!', 'L'), trials=2, upper=40))
    else:
        print('[SKIP] 未装 cv2，跳过真实扫码验证（不影响游戏本体，纯标准库可玩）')

    # 15. 破坏性：容量边界
    rep('17 字节在 v1-L 恰好放得下', encode('12345678901234567', 'L')['version'] == 1)
    rep('18 字节在 v1-L 放不下，升到 v2', encode('123456789012345678', 'L')['version'] == 2)

    print('\n%d 项 OK，%d 项 FAIL' % (ok, fail))
    return fail == 0


# ---------------------------------------------------------------- 入口
def main():
    if '--check' in sys.argv:
        sys.exit(0 if check() else 1)
    try:
        game_loop()
    except BrokenPipeError:
        pass


if __name__ == '__main__':
    main()
