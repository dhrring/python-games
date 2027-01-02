# -*- coding: utf-8 -*-
"""终端马里奥的引擎核心：常量、物理参数、Level 与 spec / txt 关卡解析。

引擎按职责拆成多个同级模块（核心 / 敌人 / 玩家 / 物件 / 游戏 / 游戏循环），
每块都保持「一次改动推得完」的体量；马里奥.py 仍是唯一入口（python3 马里奥.py
直接跑），运行时把各模块符号 star-import 进去，零第三方依赖、旧关卡与存档口径不变。
"""

import math
import os
import sys
import time

LEVEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "levels")

W, H = 60, 15
FPS = 30
DT = 1.0 / FPS

GRAVITY = 32.0
WALK_MAX = 5.5
RUN_MAX = 8.8
ACCEL = 16.0
FRICTION = 14.0
JUMP_BASE = 13.5
JUMP_BONUS = 0.5
COYOTE = 0.09
BUFFER = 0.12
FALL_MAX = 26.0

EMPTY = " "
GROUND = "#"
BRICK = "B"
QBLOCK = "?"
USED = "X"
PIPE = "|"
PLAT = "="
COIN = "o"
POLE = "l"
SPAWN = "P"
FLAG = "F"
MUSH_BLOCK = "!"
ENEMY = "G"
KOOPA = "K"
SHELL_SPEED = 6.5
PIPE_IN = "U"        # 可钻入的水管（座落它的顶部按 s 传送）
HIDDEN = "h"         # 隐藏砖块：看不见也踩不住，只有从下往上顶才会现形
FIRE_BLOCK = "*"     # 火焰花块：顶一下弹出火焰花

FIRE_SPEED = 7.6     # 火球水平速度（格/秒）
FIRE_LIFE = 2.6      # 火球存活时间（秒）
FIRE_BOUNCE = 9.0    # 火球触地反弹初速
FIRE_COOLDOWN = 0.35 # 两次发射的最小间隔（秒）

LIFT_W = 5.0         # 升降台宽度（格）
LIFT_H = 0.5         # 升降台本体厚度（格），只是薄薄一层，单向可踩

MOVER = "-"          # 横移台：沿一行左右平移，站上去会被带着横向走
MOVER_W = 4.0        # 横移台默认宽度（格）
MOVER_H = LIFT_H     # 和升降台一样的薄板，同样单向可踩
PARA = "^"           # 飞行龟：在空中上下起伏地横向巡游，踩一下掉翅膀变普通乌龟
PARA_AMP = 1.2       # 飞行龟起伏振幅（格）
PARA_BOB = 2.0       # 飞行龟起伏频率（弧度/秒）
PARA_RANGE = 2.0     # 飞行龟横向巡逻半径（格）
PARA_SPEED = 1.0     # 飞行龟横向速度（格/秒）

SPIKY = "S"          # 刺壳龟：背上一圈尖刺，踩上去只会自己受伤，只能火球或龟壳解决
SPIKY_SPEED = 1.0    # 刺壳龟走速（格/秒），比乌龟还慢一点
SPIKY_SCORE = 100    # 干掉一只刺壳龟的分

CRUMBLE = "C"        # 会碎的砖：踩上去就裂，过一会儿塌掉，再过一会儿自己长回来
CRUMBLE_TIME = 0.7   # 站上去到塌掉的时间（秒），跑起来能一口气冲过去
CRUMBLE_BACK = 3.2   # 塌掉之后多久重新长回来（秒）
CRUMBLE_CRACK = "x"  # 裂开中的样子（画面上是红色的 x）

SPRING = "Y"         # 弹簧踏板：落上去就被弹上天，比普通起跳高得多
SPRING_POWER = 22.0  # 弹簧的弹起初速（格/秒），约 7.6 格高，够从地面直接上高台
HOPPER = "J"         # 跳跳板栗仔：一边走一边隔一会儿蹦一下，在空中照样踩得死
HOP_CD = 1.5         # 跳跳板栗仔两次起跳的间隔（秒）
HOP_VY = 9.5         # 它那一蹦的初速（格/秒），约 1.4 格高
HOPPER_SPEED = 1.9   # 跳跳板栗仔的走速，比普通板栗仔快一点

ICE = "I"            # 冰面：照样能站，但踩上去刹不住车、拐弯也拖泥带水
ICE_FRICTION = 0.14  # 冰上的摩擦力只剩陆地的 14%，松开键会一路滑出去
ICE_ACCEL = 0.70     # 冰上起步 / 变向的加速度也打七折，想快跑得先滑两步

PIRANHA = "p"        # 食人花：从水管里探出头的花，踩不得，只能绕开或拿火球打
PIRANHA_HIDE = 1.8   # 缩回管子里休息多久（秒）
PIRANHA_OUT_T = 1.5  # 探头之后在外头待多久（秒）
PIRANHA_RISE = 0.35  # 探头 / 缩回去各要多久（秒）
PIRANHA_SAFE = 1.7   # 玩家离管子这么近（格）时它就不冒头，免得贴脸突袭
PIRANHA_SCORE = 100  # 火球打掉一朵食人花的分

LAVA = "L"           # 岩浆：不实心也踩不住，碰一下就当场掉命，比深坑还狠
SCROLL_DEFAULT = 0.0 # 关卡默认不卷轴；写了 `scroll 3.4` 才会自己往右推屏

GATE = "D"           # 虚线砖：默认是空的，只有通电那几秒才变成实心（能站、也能挡炮弹）
GATE_ON = "H"        # 通电时虚线砖画成的样子（亮白实心块）
SWITCH_BLOCK = "Q"   # 开关块：从下面顶一下，全场虚线砖通电一段时间，顶完还能再顶
POWER_TIME = 8.0     # 一次顶开关能通电多久（秒），过了就自动断电、虚线砖重新变虚
CANNON = "t"         # 炮台：钉在原地的炮口，隔一会儿朝玩家方向上膛打一发炮弹
CANNON_CD = 2.4      # 两发炮弹之间的间隔（秒），每座炮台相位错开
CANNON_RANGE = 16.0  # 玩家在这个距离（格）以外时炮台不开火，免得满屏乱飞
CANNON_SCORE = 200   # 端掉一座炮台的分
BALL = "0"           # 炮弹（实体，不是地形）：水平直飞、不吃重力，撞墙就炸
BALL_SPEED = 3.2     # 炮弹水平速度（格/秒），比板栗仔快、比奔跑慢
BALL_LIFE = 5.0      # 一颗炮弹最多在场上飞多久（秒）
BALL_SCORE = 50      # 拿火球打掉一颗炮弹的分

LOCK = "N"           # 锁门：一列铁栅，实心挡住去路，身上有钥匙才能打开
LOCK_OPEN = "n"      # 打开后的门：画成一扇半开的门，不再实心，谁都能过
KEY = "k"            # 钥匙：走上去就捡起来，开一道锁门要消耗一把
KEY_SCORE = 200      # 捡到一把钥匙的分
DOOR_SCORE = 100     # 用钥匙开一道门的分

HAMMER_BRO = "A"     # 锤子兄弟：在地上来回走，隔一会儿朝玩家甩一把抛物线飞锤
HAMMER_SPEED = 1.0   # 锤子兄弟的走速（格/秒），比板栗仔慢
HAMMER_PATROL = 2.5  # 它在出生点左右各走这么远就掉头
HAMMER_CD = 2.4      # 两把飞锤之间的间隔（秒），每只相位错开
HAMMER_RANGE = 11.0  # 玩家超出这个距离就不甩锤，免得一进关就被隔空砸
HAMMER_SCORE = 200   # 干掉一只锤子兄弟的分
HAMMER = "y"         # 飞锤（实体，不是地形）：先往上抛再落下来，碰地就碎
HAMMER_VX = 2.6      # 飞锤的水平初速（格/秒）
HAMMER_VY = -7.6     # 飞锤的向上初速，约 0.9 格高，然后砸下来
HAMMER_LIFE = 3.0    # 一把飞锤最多在场上飞多久（秒）
HAMMER_HIT_SCORE = 50  # 打掉一把飞锤的分

PUSH = "&"           # 可推石柱：实心，站在地上朝它走就能把它整根推走一格，悬空会往下掉
PUSH_CD = 0.08       # 两次推动之间的最短间隔（秒），推着走不会一眨眼滑出去好几格
PUSH_SCORE = 200     # 石柱砸倒 / 推倒一只小怪的分
JET = "j"            # 岩浆喷口：钉在地上不动的喷口，隔几秒朝天喷一柱岩浆，碰到就受伤
JET_H = 7            # 火柱最高几格（从喷口往上数）
JET_IDLE = 2.2       # 两次喷发之间歇多久（秒）
JET_RISE = 0.5       # 火柱升起来要多久（秒）
JET_HOLD = 1.1       # 冲到顶之后竖直停多久（秒）
JET_FALL = 0.5       # 缩回去要多久（秒）
JET_CYCLE = JET_IDLE + JET_RISE + JET_HOLD + JET_FALL   # 一轮完整周期（秒）

CLIMB = "v"          # 藤蔓：不实心、能穿过去，抓住就能上下爬（世界 3 的洞窟地形）
CLIMB_SPEED = 3.2    # 爬藤的竖直速度（格/秒），比走路慢、比水里游快
CLIMB_SIDE = 2.2     # 挂在藤上时的横向挪动上限（格/秒），离开藤条就恢复常态
CLIMB_JUMP = 0.85    # 从藤上蹬出去那一跳的初速折扣（相对 JUMP_BASE）
CLIMB_SIDE_JUMP = 3.0    # 蹬出去时顺带给的横向初速，落在藤外侧
VINE_CD = 0.18       # 蹬离藤蔓后的抓取冷却（秒），别刚跳开又被抓回去

ONEWAY = "+"         # 单向薄台：只从上面踩得住，从下面顶得穿，站在上面按 s 能钻下去
ONEWAY_DROP = 0.30   # 从薄台往下钻之后的落空时间（秒），这段时间不再被同一块板接住

BELT_L = "["         # 向左的传送带：跟地面一样实心，站上去会被它往左拽
BELT_R = "]"         # 向右的传送带：站上去会被往右拽，顺着跑更快、逆着跑明显拖沓
BELT_SPEED = 2.2     # 传送带把人横着拖的速度（格/秒），比走路慢、比站着强
BOSS2_HP = 3         # 库巴第二形态（狂暴）的血量
BOSS2_H = 2.6        # 第二形态的高度（两格半高），比第一形态再高一截
BOSS2_W = 2.4        # 第二形态的宽度
BOSS2_SPEED = 2.4    # 第二形态的走速，比第一形态快得多
BOSS2_HIT_CD = 0.35  # 第二形态挨打后的无敌时间更短，一轮能连打好几下
BOSS2_JUMP = 13.0    # 第二形态每隔一会儿原地一蹦的初速（格/秒）
BOSS2_JUMP_CD = 2.0  # 第二形态两蹦之间的间隔（秒）
BOSS2_FIRE_CD = 1.8  # 第二形态吐火球的间隔（秒），比第一形态勤
BOSS2_HIT_SCORE = 300   # 打中第二形态一下的分
BOSS2_SCORE = 5000      # 打垮第二形态（整场 Boss 战胜利）的分

STAR_BLOCK = "V"     # 星星块：顶一下弹出一颗无敌星
STAR_SPEED = 3.0     # 无敌星落地后自己左右弹跳的水平速度（格/秒）
STAR_BOUNCE = 7.0    # 无敌星落地反弹的向上初速
STAR_LIFE = 10.0     # 无敌星弹出来能在场上待多久（秒），过了就自己消失
STAR_TIME = 4.5      # 吃到星星后的无敌时间（秒）
STAR_SCORE = 1000    # 吃到星星的分
STAR_KILL = 100      # 无敌状态下撞倒一只敌人的分

WATER = "~"          # 水格：不实心、可以穿过，身体泡在里面就切到游泳物理
FISH = ">"           # 鱼（cheep）：沿水平方向来回巡游，同时上下起伏
GRAVITY_W = 11.0     # 水中重力：只有陆地的三分之一左右，下沉很慢
FALL_MAX_W = 5.5     # 水中下落速度上限
SWIM_VY = 8.2        # 一次蹬水获得的向上初速
SWIM_CD = 0.22       # 两次蹬水的最小间隔（秒），按住空格就能连续上浮
WATER_DRAG = 0.62    # 水中水平速度上限与加速度的折扣
FISH_SPEED = 1.7     # 鱼的水平速度（格/秒）
FISH_RANGE = 3.0     # 鱼的巡逻半径（格），到了就往回游
FISH_AMP = 1.0       # 鱼上下起伏的振幅（格）
FISH_BOB = 2.2       # 鱼的起伏频率（弧度/秒）

BOSS = "Z"           # 库巴：城堡关的关底敌人，踩头或火球各扣 1 点血
BOSS_HP = 5          # 库巴的血量，打满 5 下才倒下
BOSS_H = 2.0         # 库巴的高度（两格高），落位时按这个高度对齐地面
BOSS_W = 2.2
BOSS_SPEED = 1.4     # 库巴横向走速（格/秒）
BOSS_RANGE = 5.0     # 库巴在出生点左右各 5 格的范围内来回走
BOSS_FIRE_CD = 2.6   # 库巴吐火球的间隔（秒）
BOSS_FIRE_SPEED = 4.6
BOSS_FIRE_LIFE = 3.2
BOSS_HIT_CD = 0.6    # 挨一下之后的短暂无敌，防止踩一脚连扣多血
BOSS_HIT_SCORE = 200 # 每打中一下的分
BOSS_SCORE = 2000    # 打倒库巴的分

CLOCK_BLOCK = "T"    # 时钟块：顶一下弹出时钟
CLOCK_TIME = 50.0    # 时钟加的时间（秒）
ONEUP_COINS = 100    # 金币满 100 枚换一条命

SOLID = set([GROUND, BRICK, QBLOCK, MUSH_BLOCK, USED, PIPE, PIPE_IN, PLAT, FIRE_BLOCK, CLOCK_BLOCK,
             STAR_BLOCK, CRUMBLE, SPRING, ICE, SWITCH_BLOCK, LOCK, PUSH, BELT_L, BELT_R])

COLORS = {
    "#": "94",
    "B": "94",
    "?": "226",
    "!": "226",
    "X": "240",
    "|": "34",
    "=": "34",
    "o": "226",
    "l": "34",
    "F": "32",
    "M": "196",
    "W": "196",
    "g": "130",
    "m": "201",
    "K": "120",
    "s": "120",
    "U": "46",
    "*": "220",
    "@": "196",
    "f": "202",
    "~": "44",
    ">": "213",
    "T": "148",
    "c": "231",
    "Z": "196",
    "b": "208",
    "-": "46",
    "^": "40",
    "S": "165",
    "V": "226",
    "C": "250",
    "x": "196",
    "Y": "51",
    "J": "214",
    "I": "159",
    "p": "35",
    "L": "202",
    "D": "240",
    "H": "231",
    "Q": "201",
    "t": "245",
    "0": "203",
    "N": "250",
    "n": "238",
    "k": "222",
    "A": "166",
    "y": "173",
    "&": "180",
    "j": "88",
    "[": "208",
    "]": "214",
    "v": "35",
    "+": "178",
    "r": "245",
}


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


class Level:
    def __init__(self, name, text, warps=None, lifts=None, movers=None, scroll=0.0):
        rows = [list(line) for line in text.splitlines()]
        self.name = name
        self.warps = dict(warps or {})
        self.lift_specs = list(lifts or [])
        self.mover_specs = list(movers or [])
        # 强制卷轴：大于 0 时画面自己按这个速度（格/秒）往右推，被挤出左边缘就掉命
        self.scroll_speed = max(0.0, float(scroll or 0.0))
        # 虚线砖通电状态：False 是空心（默认），True 才是实心；由 GameBase 按倒计时改
        self.power_on = False
        self.rows = rows
        self.width = max(len(r) for r in rows) if rows else 0
        for r in self.rows:
            while len(r) < self.width:
                r.append(EMPTY)
        self.ent_specs = []
        self.crumble_specs = []
        self.key_specs = []      # 钥匙的位置：掉命重开时要原样摆回去
        self.door_specs = []     # 锁门的位置：掉命重开时要重新锁上
        self.spawn = (2.0, 1.0)
        self.flag = None
        self.coins_total = 0
        for r, row in enumerate(self.rows):
            for c in range(len(row)):
                ch = row[c]
                if ch == SPAWN:
                    self.spawn = (float(c), float(r))
                    # 出生点本身不占格子；如果它正好落在水里，就还它一格水
                    below = self.rows[r + 1][c] if r + 1 < len(self.rows) and c < len(self.rows[r + 1]) else EMPTY
                    row[c] = WATER if below == WATER else EMPTY
                elif ch == ENEMY:
                    self.ent_specs.append(("goomba", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == KOOPA:
                    self.ent_specs.append(("koopa", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == FISH:
                    self.ent_specs.append(("cheep", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == PARA:
                    self.ent_specs.append(("para", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == SPIKY:
                    self.ent_specs.append(("spiky", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == HOPPER:
                    self.ent_specs.append(("hopper", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == PIRANHA:
                    # 食人花写在水管顶上那一格：它是从管口里冒出来的，不占这块地形
                    self.ent_specs.append(("piranha", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == CANNON:
                    # 炮台钉在原地的炮口：写成实体，不占地形格子（底下一般垫着砖或地面）
                    self.ent_specs.append(("cannon", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == BOSS:
                    # 库巴有两格高：出生格是它脚下那一格，往上抬一格半才对得齐地面
                    self.ent_specs.append(("boss", float(c), float(r) + 1 - BOSS_H))
                    row[c] = EMPTY
                elif ch == HAMMER_BRO:
                    # 锤子兄弟：站在地上的实体，不占地形
                    self.ent_specs.append(("hammer", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == JET:
                    # 岩浆喷口：钉在地上的机关，喷出的火柱不占地形，只是「会咬人的空气」
                    self.ent_specs.append(("jet", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == KEY:
                    # 钥匙不是地形，只是一件摆在那里的收集物：记一份位置，格子留给玩家走
                    self.key_specs.append((c, r))
                elif ch == LOCK:
                    # 锁门是地形（实心），另外记一份位置，掉命重开时要把它重新锁上
                    self.door_specs.append((c, r))
                elif ch == FLAG:
                    self.flag = (c, r)
                elif ch == CRUMBLE:
                    # 会碎的砖留在格子里（它就是地形），另外记一份位置给碎砖对象
                    self.crumble_specs.append((c, r))
                elif ch == COIN:
                    self.coins_total += 1
        self.key_total = len(self.key_specs)   # 本关一共摆了几把钥匙（HUD 与进度判断用）
        # 这一关有没有可推石柱：没有就整段跳过推石 / 落石逻辑，旧关卡一点开销都不多
        self.has_push = any(PUSH in row for row in self.rows)
        # 这一关有没有传送带：没有就每帧省掉一次脚下格子查询，旧关卡一点都不多算
        self.has_belt = any((BELT_L in row) or (BELT_R in row) for row in self.rows)
        # 这一关有没有藤蔓：没有就不做攀爬判定，旧关卡的手感一个字节都不动
        self.has_vine = any(CLIMB in row for row in self.rows)
        # 这一关有没有单向薄台：没有就不做「从上面才踩得住」的判定，旧关卡完全不受影响
        self.has_oneway = any(ONEWAY in row for row in self.rows)
        # 石柱的原始位置：掉命重开时整根摆回去，免得推丢了的柱子再也不回来
        self.push_specs = [(c, r) for r in range(len(self.rows)) for c in range(len(self.rows[r]))
                           if self.rows[r][c] == PUSH]

    def at(self, col, row):
        if row < 0:
            return EMPTY
        if row >= len(self.rows):
            return EMPTY
        if col < 0:
            return GROUND
        if col >= self.width:
            return EMPTY
        line = self.rows[row]
        if col >= len(line):
            return EMPTY
        return line[col]

    def put(self, col, row, ch):
        if 0 <= row < len(self.rows) and 0 <= col < len(self.rows[row]):
            self.rows[row][col] = ch

    def oneway(self, col, row):
        """这一格是不是单向薄台：只从上面踩得住，从下面穿得过去。"""
        return self.at(col, row) == ONEWAY

    def solid(self, col, row):
        if col < 0:
            return True
        ch = self.at(col, row)
        if ch == GATE:
            # 虚线砖的实心与否看这一关通没通电（开关一顶、倒计时一过就变回去）
            return bool(getattr(self, "power_on", False))
        return ch in SOLID


def _span(tok):
    if "-" in tok:
        a, b = tok.split("-", 1)
        return list(range(int(a), int(b) + 1))
    return [int(tok)]


def build_rows(text):
    width = 210
    warps = {}
    lifts = []
    movers = []
    scroll = SCROLL_DEFAULT
    lines = []
    for raw in text.splitlines():
        line = raw.split(";")[0].strip()
        if line:
            lines.append(line.split())
    for parts in lines:
        if parts[0] == "width":
            width = int(parts[1])
    rows = [[EMPTY] * width for _ in range(H)]
    for parts in lines:
        op = parts[0]
        if op == "width":
            continue
        if op == "scroll":
            # scroll <格/秒>：这一关强制卷轴，画面自己往右推
            scroll = float(parts[1])
            continue
        if op in ("fill", "tile"):
            ch = parts[1]
            if ch == "_":
                ch = EMPTY
            cols = _span(parts[2])
            rws = _span(parts[3])
            for r in rws:
                for c in cols:
                    if 0 <= r < H and 0 <= c < width:
                        rows[r][c] = ch
        elif op == "stair":
            ch = parts[1]
            start = int(parts[2])
            steps = int(parts[3])
            base = int(parts[4])
            for i in range(steps):
                for c in range(start + i, start + steps + 1):
                    for r in range(base - i, base + 1):
                        if 0 <= r < H and 0 <= c < width:
                            rows[r][c] = ch
        elif op == "pole":
            ch = parts[1]
            col = int(parts[2])
            for r in _span(parts[3]):
                if 0 <= r < H and 0 <= col < width:
                    rows[r][col] = ch
        elif op == "spawn":
            col = int(parts[1])
            row = int(parts[2])
            rows[row][col] = SPAWN
        elif op == "warp":
            col = int(parts[1])
            row = int(parts[2])
            target = parts[3]
            tx = int(parts[4])
            ty = int(parts[5])
            warps[(col, row)] = (target, tx, ty)
        elif op == "lift":
            # lift <列> <最高行> <最低行> <周期秒> [相位]
            col = int(parts[1])
            top = int(parts[2])
            bottom = int(parts[3])
            period = float(parts[4])
            phase = float(parts[5]) if len(parts) > 5 else 0.0
            lifts.append((col, top, bottom, period, phase))
        elif op == "mover":
            # mover <列> <行> <宽度> <往返格数> <周期秒> [相位]
            col = int(parts[1])
            row = int(parts[2])
            wid = float(parts[3])
            travel = float(parts[4])
            period = float(parts[5])
            phase = float(parts[6]) if len(parts) > 6 else 0.0
            movers.append((col, row, wid, travel, period, phase))
        elif op == "fish":
            # fish <列> <行>  放一条鱼，它会在这一行上下起伏 ±1 格、左右巡游 ±3 格
            col = int(parts[1])
            row = int(parts[2])
            if 0 <= row < H and 0 <= col < width:
                rows[row][col] = FISH
    return ["".join(r) for r in rows], warps, lifts, movers, scroll


def load_level(name):
    spec = os.path.join(LEVEL_DIR, name + ".spec")
    if os.path.exists(spec):
        with open(spec, "r", encoding="utf-8") as f:
            rows, warps, lifts, movers, scroll = build_rows(f.read())
            return Level(name, "\n".join(rows), warps, lifts, movers, scroll)
    path = os.path.join(LEVEL_DIR, name + ".txt")
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    return Level(name, text)


def overlapping(a, b):
    ax, ay, aw, ah = a.x, a.y, a.w, a.h
    bx, by, bw, bh = b.x, b.y, b.w, b.h
    if ax + aw <= bx or bx + bw <= ax:
        return False
    if ay + ah <= by or by + bh <= ay:
        return False
    return True
