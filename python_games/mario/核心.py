# -*- coding: utf-8 -*-
"""终端马里奥的引擎核心：常量、关卡解析、实体物理与各类角色。

从主引擎 马里奥.py 里拆出来，只为让每个文件都保持「一次改动推得完」的体量；
马里奥.py 仍然是唯一的入口（python3 马里奥.py 直接跑），运行时把本模块的
全部符号 star-import 进去，所以零第三方依赖、旧关卡与存档口径都不变。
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

SOLID = set([GROUND, BRICK, QBLOCK, MUSH_BLOCK, USED, PIPE, PIPE_IN, PLAT, FIRE_BLOCK, CLOCK_BLOCK])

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
}


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


class Level:
    def __init__(self, name, text, warps=None, lifts=None, movers=None):
        rows = [list(line) for line in text.splitlines()]
        self.name = name
        self.warps = dict(warps or {})
        self.lift_specs = list(lifts or [])
        self.mover_specs = list(movers or [])
        self.rows = rows
        self.width = max(len(r) for r in rows) if rows else 0
        for r in self.rows:
            while len(r) < self.width:
                r.append(EMPTY)
        self.ent_specs = []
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
                elif ch == BOSS:
                    # 库巴有两格高：出生格是它脚下那一格，往上抬一格半才对得齐地面
                    self.ent_specs.append(("boss", float(c), float(r) + 1 - BOSS_H))
                    row[c] = EMPTY
                elif ch == FLAG:
                    self.flag = (c, r)
                elif ch == COIN:
                    self.coins_total += 1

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

    def solid(self, col, row):
        if col < 0:
            return True
        return self.at(col, row) in SOLID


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
    return ["".join(r) for r in rows], warps, lifts, movers


def load_level(name):
    spec = os.path.join(LEVEL_DIR, name + ".spec")
    if os.path.exists(spec):
        with open(spec, "r", encoding="utf-8") as f:
            rows, warps, lifts, movers = build_rows(f.read())
            return Level(name, "\n".join(rows), warps, lifts, movers)
    path = os.path.join(LEVEL_DIR, name + ".txt")
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    return Level(name, text)


class Entity:
    def __init__(self, kind, x, y):
        self.kind = kind
        self.x = float(x)
        self.y = float(y)
        self.w = 0.8
        self.h = 0.9
        self.vx = 1.7 if kind == "goomba" else 1.5
        if kind == "koopa":
            self.vx = 1.2
        self.vy = 0.0
        self.alive = True
        self.on_ground = False
        self.state = "walk"
        if kind == "cheep":
            # 鱼：不吃重力，在水里水平巡游 + 正弦上下起伏
            self.w = 0.9
            self.h = 0.7
            self.vx = FISH_SPEED
            self.vy = 0.0
            self.base_y = float(y)
            self.left_limit = float(x) - FISH_RANGE
            self.right_limit = float(x) + FISH_RANGE
            self.phase = float(x) * 0.35
            self.t = 0.0
        elif kind == "para":
            # 飞行龟：不吃重力，在空中上下起伏地来回飞，踩一下掉翅膀变普通乌龟
            self.w = 0.85
            self.h = 0.85
            self.vx = PARA_SPEED
            self.vy = 0.0
            self.base_y = float(y)
            self.left_limit = float(x) - PARA_RANGE
            self.right_limit = float(x) + PARA_RANGE
            self.phase = float(x) * 0.4
            self.t = 0.0
            self.wings = True
        elif kind == "boss":
            # 库巴：两格高、走得比板栗仔快一点，在自己那一片场地里来回走
            self.w = BOSS_W
            self.h = BOSS_H
            self.vx = BOSS_SPEED
            self.hp = BOSS_HP
            self.hit_cd = 0.0
            self.fire_t = BOSS_FIRE_CD
            self.left_limit = float(x) - BOSS_RANGE
            self.right_limit = float(x) + BOSS_RANGE
        elif kind == "clock":
            self.vx = 1.2

    def to_shell(self):
        if self.state == "shell":
            return
        self.state = "shell"
        self.y += 0.9 - 0.55
        self.h = 0.55
        self.vx = 0.0

    def kick(self, from_x):
        self.state = "slide"
        self.vx = SHELL_SPEED if self.x > from_x else -SHELL_SPEED

    def _rows(self):
        return range(int(math.floor(self.y + 1e-6)),
                     int(math.floor(self.y + self.h - 1e-6)) + 1)

    def _cols(self):
        return range(int(math.floor(self.x + 1e-6)),
                     int(math.floor(self.x + self.w - 1e-6)) + 1)

    def move(self, level, dt):
        dx = self.vx * dt
        self.x += dx
        rows = self._rows()
        if dx > 0:
            col = int(math.floor(self.x + self.w - 1e-6))
            if any(level.solid(col, r) for r in rows):
                self.x = col - self.w - 1e-6
                self.vx = -abs(self.vx)
        elif dx < 0:
            col = int(math.floor(self.x))
            if any(level.solid(col, r) for r in rows):
                self.x = col + 1 + 1e-6
                self.vx = abs(self.vx)
        self.vy = min(FALL_MAX, self.vy + GRAVITY * dt)
        self.y += self.vy * dt
        cols = self._cols()
        if self.vy > 0:
            row = int(math.floor(self.y + self.h - 1e-6))
            if any(level.solid(c, row) for c in cols):
                self.y = row - self.h - 1e-6
                self.vy = 0.0
                self.on_ground = True
        else:
            row = int(math.floor(self.y + 1e-6))
            if any(level.solid(c, row) for c in cols):
                self.y = row + 1 + 1e-6
                self.vy = 0.0
        self.on_ground = False
        if self.vy > 0:
            row = int(math.floor(self.y + self.h - 1e-6))
            if any(level.solid(c, row) for c in cols):
                self.on_ground = True
        if self.y > H + 3:
            self.alive = False

    def update_cheep(self, level, dt):
        """鱼的自有轨迹：水平来回巡游（到巡逻边界或撞墙就掉头），上下正弦起伏。"""
        self.t += dt
        self.x += self.vx * dt
        rows = self._rows()
        if self.vx > 0:
            if self.x >= self.right_limit:
                self.x = self.right_limit
                self.vx = -abs(self.vx)
            elif any(level.solid(int(math.floor(self.x + self.w - 1e-6)), r) for r in rows):
                self.vx = -abs(self.vx)
        else:
            if self.x <= self.left_limit:
                self.x = self.left_limit
                self.vx = abs(self.vx)
            elif any(level.solid(int(math.floor(self.x)), r) for r in rows):
                self.vx = abs(self.vx)
        self.y = self.base_y + math.sin(self.phase + self.t * FISH_BOB) * FISH_AMP
        self.on_ground = False

    def update_para(self, level, dt):
        """飞行龟：到巡逻边界或撞墙就掉头，纵向跟着正弦起伏，完全不吃重力。"""
        self.t += dt
        self.x += self.vx * dt
        rows = self._rows()
        if self.vx > 0:
            if self.x >= self.right_limit:
                self.x = self.right_limit
                self.vx = -abs(self.vx)
            elif any(level.solid(int(math.floor(self.x + self.w - 1e-6)), r) for r in rows):
                self.vx = -abs(self.vx)
        else:
            if self.x <= self.left_limit:
                self.x = self.left_limit
                self.vx = abs(self.vx)
            elif any(level.solid(int(math.floor(self.x)), r) for r in rows):
                self.vx = abs(self.vx)
        self.y = self.base_y + math.sin(self.phase + self.t * PARA_BOB) * PARA_AMP
        self.on_ground = False

    def become_walker(self):
        """飞行龟被踩：翅膀掉下来，就地变成一只普通乌龟（之后照常能缩壳、被踢）。"""
        if not self.wings:
            return
        self.wings = False
        self.kind = "koopa"
        self.state = "walk"
        self.w = 0.8
        self.h = 0.9
        self.vx = 1.2
        self.vy = 0.0
        self.on_ground = False

    def update_boss(self, level, dt):
        """库巴：在自己场地里来回踱步（到边界掉头、撞墙掉头），吐火球的计时往下走。"""
        self.hit_cd = max(0.0, self.hit_cd - dt)
        self.fire_t -= dt
        if self.vx < 0 and self.x <= self.left_limit:
            self.x = self.left_limit
            self.vx = abs(self.vx)
        elif self.vx > 0 and self.x + self.w >= self.right_limit + self.w:
            self.x = self.right_limit
            self.vx = -abs(self.vx)
        self.move(level, dt)

    def hit(self):
        """挨一下：扣 1 点血、进入短暂无敌；血量清零就倒下。返回是否被打倒。"""
        if self.hit_cd > 0.0 or not self.alive:
            return False
        self.hit_cd = BOSS_HIT_CD
        self.hp -= 1
        if self.hp <= 0:
            self.alive = False
            return True
        return False
