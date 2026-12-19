#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
终端马里奥 v0.6.0 —— 纯标准库、单文件引擎。

用法：
    python3 马里奥.py              进入游戏
    python3 马里奥.py --check      跑自检
    python3 马里奥.py --demo 300   无交互跑 300 帧，打印状态
    python3 马里奥.py --help       看操作说明

操作：a / d 左右移动，按住 Shift（即输入大写 A / D）奔跑，空格或 w 跳跃，
      s 站在亮绿色水管上钻入（传送），f 发射火球（需先吃火焰花），q 退出。
      升降台会自动上下往复，站上去就会被带着走，可在上面起跳换台。
      掉进蓝色的水里会切到游泳状态：速度变慢、下沉变缓，连按空格 / w
      蹬水往上浮；水面上的空气区照常跳跃。鱼（> ）在水里上下起伏游动。

自检用例放在同级目录的 自检.py（--check 自动加载），引擎主体仍是单文件、
零第三方依赖，拷 马里奥.py + levels/ 就能直接跑。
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

SOLID = set([GROUND, BRICK, QBLOCK, MUSH_BLOCK, USED, PIPE, PIPE_IN, PLAT, FIRE_BLOCK])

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
}


def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


class Level:
    def __init__(self, name, text, warps=None, lifts=None):
        rows = [list(line) for line in text.splitlines()]
        self.name = name
        self.warps = dict(warps or {})
        self.lift_specs = list(lifts or [])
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
        elif op == "fish":
            # fish <列> <行>  放一条鱼，它会在这一行上下起伏 ±1 格、左右巡游 ±3 格
            col = int(parts[1])
            row = int(parts[2])
            if 0 <= row < H and 0 <= col < width:
                rows[row][col] = FISH
    return ["".join(r) for r in rows], warps, lifts


def load_level(name):
    spec = os.path.join(LEVEL_DIR, name + ".spec")
    if os.path.exists(spec):
        with open(spec, "r", encoding="utf-8") as f:
            rows, warps, lifts = build_rows(f.read())
            return Level(name, "\n".join(rows), warps, lifts)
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


class Player:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.w = 0.72
        self.h = 0.95
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.coyote = 0.0
        self.buffer = 0.0
        self.big = False
        self.fire = False
        self.fire_cd = 0.0
        self.invuln = 0.0
        self.facing = 1
        self.riding = None      # 脚下踩着的升降台（None 表示踩在地面或空中）
        self.in_water = False   # 身体下半部分泡在水里
        self.swim_cd = 0.0      # 蹬水冷却：两次上浮的最短间隔

    def check_water(self, level):
        """身体下半部分碰到水格就算在水中（只泡到脚尖时不算，避免刚出水面就变慢）。"""
        if level is None:
            return False
        rows = range(int(math.floor(self.y + self.h * 0.5)),
                     int(math.floor(self.y + self.h - 1e-6)) + 1)
        for c in self._cols():
            for r in rows:
                if level.at(c, r) == WATER:
                    return True
        return False

    def _rows(self):
        return range(int(math.floor(self.y + 1e-6)),
                     int(math.floor(self.y + self.h - 1e-6)) + 1)

    def _cols(self):
        return range(int(math.floor(self.x + 1e-6)),
                     int(math.floor(self.x + self.w - 1e-6)) + 1)

    def jump_vy(self):
        return -(JUMP_BASE + JUMP_BONUS * abs(self.vx))

    def grow(self):
        if self.big:
            return
        self.big = True
        self.h = 1.6
        self.y -= 1.6 - 0.95

    def become_fire(self):
        """吃到火焰花：先保证变大，再进入火球形态。"""
        if not self.big:
            self.grow()
        self.fire = True

    def update(self, game, keys, dt):
        self.invuln = max(0.0, self.invuln - dt)
        self.fire_cd = max(0.0, self.fire_cd - dt)
        self.swim_cd = max(0.0, self.swim_cd - dt)
        if self.riding is not None and self.on_ground:
            # 站在升降台上：跟着台面一起升降，不会被甩下来
            self.y += self.riding.dy
        in_water = self.check_water(game.level)
        self.in_water = in_water
        left = ("a" in keys) or ("A" in keys)
        right = ("d" in keys) or ("D" in keys)
        running = ("A" in keys) or ("D" in keys)
        jump = (" " in keys) or ("w" in keys) or ("W" in keys)

        if self.on_ground:
            self.coyote = COYOTE
        else:
            self.coyote = max(0.0, self.coyote - dt)
        if jump:
            self.buffer = BUFFER
        else:
            self.buffer = max(0.0, self.buffer - dt)

        maxv = RUN_MAX if running else WALK_MAX
        rate = ACCEL if running else ACCEL * 0.75
        if in_water:
            # 水里划水：上限与加速度都打折，抠着走不快也刹不住
            maxv *= WATER_DRAG
            rate *= WATER_DRAG
        if left != right:
            self.facing = -1 if left else 1
            self.vx += rate * self.facing * dt
            self.vx = clamp(self.vx, -maxv, maxv)
        else:
            if abs(self.vx) <= FRICTION * dt:
                self.vx = 0.0
            else:
                self.vx -= math.copysign(FRICTION * dt, self.vx)
        if not running and abs(self.vx) > WALK_MAX:
            self.vx -= math.copysign(min(FRICTION * dt, abs(self.vx) - WALK_MAX), self.vx)

        if in_water:
            # 水里没有“落地”这回事：按一次空格 / w 蹬一次水往上一冲
            if jump and self.swim_cd <= 0.0:
                self.vy = -SWIM_VY
                self.swim_cd = SWIM_CD
                self.riding = None
        elif self.buffer > 0.0 and self.coyote > 0.0:
            self.vy = self.jump_vy()
            self.buffer = 0.0
            self.coyote = 0.0
            self.on_ground = False
            self.riding = None

        if in_water:
            self.vy = min(FALL_MAX_W, self.vy + GRAVITY_W * dt)
        else:
            self.vy = min(FALL_MAX, self.vy + GRAVITY * dt)
        self.on_ground = False
        self.move(game.level, game, dt)
        if not self.on_ground:
            self.riding = None

    def move(self, level, game, dt):
        dx = self.vx * dt
        dy = self.vy * dt
        steps = max(1, int(math.ceil(max(abs(dx), abs(dy)) / 0.25)))
        for _ in range(steps):
            self._move_x(level, dx / steps)
            self._move_y(level, game, dy / steps)

    def _move_x(self, level, dx):
        if dx == 0.0:
            return
        self.x += dx
        rows = self._rows()
        if dx > 0:
            col = int(math.floor(self.x + self.w - 1e-6))
            if any(level.solid(col, r) for r in rows):
                self.x = col - self.w - 1e-6
                self.vx = 0.0
        else:
            col = int(math.floor(self.x))
            if any(level.solid(col, r) for r in rows):
                self.x = col + 1 + 1e-6
                self.vx = 0.0

    def _move_y(self, level, game, dy):
        if dy == 0.0:
            return
        self.y += dy
        cols = self._cols()
        if dy > 0:
            row = int(math.floor(self.y + self.h - 1e-6))
            bottom_prev = self.y + self.h - dy
            if any(level.solid(c, row) for c in cols):
                self.y = row - self.h - 1e-6
                self.vy = 0.0
                self.on_ground = True
                self.riding = None
            else:
                lift = game.landing_lift(self, bottom_prev)
                if lift is not None:
                    self.y = lift.y - self.h - 1e-6
                    self.vy = 0.0
                    self.on_ground = True
                    self.riding = lift
        else:
            row = int(math.floor(self.y + 1e-6))
            for c in cols:
                if level.at(c, row) == HIDDEN:
                    level.put(c, row, QBLOCK)
            hits = [c for c in cols if level.solid(c, row)]
            if hits:
                self.y = row + 1 + 1e-6
                self.vy = 0.0
                for c in hits:
                    game.bump(row, c)


class Fireball:
    """火球：水平飞行、落地反弹、撞墙消失，打到敌人即消灭对方。"""

    def __init__(self, x, y, direction):
        self.kind = "fire"
        self.x = float(x)
        self.y = float(y)
        self.w = 0.5
        self.h = 0.5
        self.vx = FIRE_SPEED if direction >= 0 else -FIRE_SPEED
        self.vy = 2.0
        self.alive = True
        self.life = FIRE_LIFE
        self.on_ground = False
        self.state = "fly"

    def _rows(self):
        return range(int(math.floor(self.y + 1e-6)),
                     int(math.floor(self.y + self.h - 1e-6)) + 1)

    def _cols(self):
        return range(int(math.floor(self.x + 1e-6)),
                     int(math.floor(self.x + self.w - 1e-6)) + 1)

    def in_water(self, level):
        """火球自身所在格是不是水：水里下沉更慢，能贴着鱼群那一层飞。"""
        for c in self._cols():
            for r in self._rows():
                if level.at(c, r) == WATER:
                    return True
        return False

    def update(self, level, dt):
        self.life -= dt
        if self.life <= 0.0:
            self.alive = False
            return
        wet = self.in_water(level)
        self.x += self.vx * dt
        rows = self._rows()
        if self.vx > 0:
            col = int(math.floor(self.x + self.w - 1e-6))
            if any(level.solid(col, r) for r in rows):
                self.alive = False
                return
        else:
            col = int(math.floor(self.x))
            if any(level.solid(col, r) for r in rows):
                self.alive = False
                return
        if wet:
            # 水里的火球不再下坠，贴着发射高度直线走，专门用来打鱼
            self.vy = 0.0
        else:
            self.vy = min(FALL_MAX, self.vy + GRAVITY * dt)
        self.y += self.vy * dt
        cols = self._cols()
        if self.vy > 0:
            row = int(math.floor(self.y + self.h - 1e-6))
            if any(level.solid(c, row) for c in cols):
                self.y = row - self.h - 1e-6
                self.vy = -FIRE_BOUNCE
                self.on_ground = True
        else:
            row = int(math.floor(self.y + 1e-6))
            if any(level.solid(c, row) for c in cols):
                self.y = row + 1 + 1e-6
                self.vy = 1.0
        if self.y > H + 1:
            self.alive = False


class Lift:
    """升降台：在 top 与 bottom 两行之间按周期上下往复，踩上去会被带走。

    top 是最高位置（y 较小），bottom 是最低位置（y 较大）；单向平台，
    从下方跳上来可以穿过台面，只有下落时才会被接住。
    """

    kind = "lift"

    def __init__(self, col, top, bottom, period, phase=0.0, width=LIFT_W):
        self.x = float(col)
        self.w = float(width)
        self.h = LIFT_H
        self.top = float(top)
        self.bottom = float(bottom)
        self.period = max(0.5, float(period))
        self.t = (float(phase) % 1.0) * self.period
        self.prev_y = self.top
        self.y = self.pos_at(self.t)

    def pos_at(self, t):
        """三角波：匀速上、匀速下，到两端停不住也不会突然反向。"""
        ph = (t / self.period) % 1.0
        tri = 2.0 * ph if ph < 0.5 else 2.0 * (1.0 - ph)
        return self.top + (self.bottom - self.top) * tri

    def tick(self, dt):
        self.prev_y = self.y
        self.t += dt
        self.y = self.pos_at(self.t)
        return self.y - self.prev_y

    @property
    def dy(self):
        return self.y - self.prev_y


class Game:
    def __init__(self, level, lives=3):
        self.level = level
        self.lives = lives
        self.score = 0
        self.coins = 0
        self.time_left = 320.0
        self.cam = 0.0
        self.cleared = False
        self.over = False
        self.message = ""
        self.frame = 0
        self.player = None
        self.entities = []
        self.respawn()

    def enter_level(self, name, tx, ty):
        """换关（水管传送用）：保留分数、金币、命数与剩余时间。"""
        lvl = load_level(name)
        self.level = lvl
        p = self.player
        p.x = float(tx)
        p.y = float(ty)
        p.vx = 0.0
        p.vy = 0.0
        p.on_ground = False
        p.coyote = 0.0
        p.buffer = 0.0
        self.entities = [Entity(k, x, y) for (k, x, y) in lvl.ent_specs]
        self.lifts = [Lift(*spec) for spec in lvl.lift_specs]
        self.cam = clamp(p.x - W * 0.4, 0.0, max(0.0, lvl.width - W))
        self.cleared = False

    def try_warp(self):
        p = self.player
        col = int(math.floor(p.x + p.w * 0.5))
        row = int(math.floor(p.y + p.h + 1e-6))
        spec = self.level.warps.get((col, row))
        if spec is None:
            return False
        self.enter_level(spec[0], spec[1], spec[2])
        return True

    def dive_into_water(self, keys):
        """水里的“入水口”：泡在水里按 s 就往下潜，直接换关（和钻水管同一个键）。"""
        p = self.player
        if not p.in_water or not self.level.warps:
            return False
        if "s" not in keys and "S" not in keys:
            return False
        for r in p._rows():
            for c in p._cols():
                if self.level.at(c, r) != WATER:
                    continue
                spec = self.level.warps.get((c, r))
                if spec is not None:
                    self.enter_level(spec[0], spec[1], spec[2])
                    return True
        return False

    def respawn(self):
        self.player = Player(self.level.spawn[0], self.level.spawn[1])
        self.entities = [Entity(k, x, y) for (k, x, y) in self.level.ent_specs]
        self.lifts = [Lift(*spec) for spec in self.level.lift_specs]
        self.time_left = 320.0

    def landing_lift(self, p, bottom_prev):
        """下落时接住玩家的升降台：只在玩家从上方穿过台面那一刻算落地。"""
        bottom_now = p.y + p.h
        for lift in self.lifts:
            if p.x + p.w <= lift.x + 1e-6 or lift.x + lift.w <= p.x + 1e-6:
                continue
            if bottom_prev <= lift.y + 0.05 and bottom_now >= lift.y:
                return lift
        return None

    def bump(self, row, col):
        ch = self.level.at(col, row)
        if ch == QBLOCK:
            self.level.put(col, row, USED)
            self.coins += 1
            self.score += 100
        elif ch == MUSH_BLOCK:
            self.level.put(col, row, USED)
            self.entities.append(Entity("mushroom", float(col), row - 0.95))
        elif ch == FIRE_BLOCK:
            self.level.put(col, row, USED)
            self.entities.append(Entity("flower", float(col), row - 0.95))
        elif ch == BRICK:
            if self.player and self.player.big:
                self.level.put(col, row, EMPTY)
                self.score += 50

    def pickup_coins(self):
        p = self.player
        for r in p._rows():
            for c in p._cols():
                if self.level.at(c, r) == COIN:
                    self.level.put(c, r, EMPTY)
                    self.coins += 1
                    self.score += 100

    def throw_fireball(self):
        """火球形态下按 f 发射：冷却未到或没吃花都不发射。"""
        p = self.player
        if not p.fire or p.fire_cd > 0.0:
            return False
        p.fire_cd = FIRE_COOLDOWN
        fx = p.x + (p.w - 0.5) * (1 if p.facing > 0 else -1)
        self.entities.append(Fireball(fx, p.y + p.h * 0.35, p.facing))
        return True

    def hurt(self):
        p = self.player
        if p.invuln > 0:
            return
        if p.fire:
            p.fire = False
            p.invuln = 1.5
            return
        if p.big:
            p.big = False
            p.h = 0.95
            p.invuln = 1.5
            return
        self.lose_life()

    def lose_life(self):
        self.lives -= 1
        if self.lives <= 0:
            self.over = True
            self.message = "游戏结束，按 q 退出"
            return
        self.respawn()
        self.message = "掉了一条命，重新开始"

    def handle_entities(self, dt):
        p = self.player
        for e in self.entities:
            if not e.alive:
                continue
            if e.kind == "fire":
                e.update(self.level, dt)
                if not e.alive:
                    continue
                for o in self.entities:
                    if o is e or not o.alive:
                        continue
                    if o.kind not in ("goomba", "koopa", "cheep"):
                        continue
                    if overlapping(e, o):
                        e.alive = False
                        o.alive = False
                        self.score += 100
                        break
                continue
            if e.kind == "cheep":
                e.update_cheep(self.level, dt)
            else:
                e.move(self.level, dt)
            if e.kind == "koopa" and e.state == "slide":
                for o in self.entities:
                    if o is e or not o.alive or o.kind != "goomba":
                        continue
                    if overlapping(e, o):
                        o.alive = False
                        self.score += 100
            if not overlapping(p, e):
                continue
            stomp = p.vy > 1.0 and (p.y + p.h) - e.y < 0.9
            if e.kind == "mushroom":
                e.alive = False
                p.grow()
                self.score += 200
                continue
            if e.kind == "flower":
                e.alive = False
                p.become_fire()
                self.score += 200
                continue
            if e.kind == "cheep":
                if stomp:
                    e.alive = False
                    self.score += 100
                    p.vy = -9.0
                else:
                    self.hurt()
                continue
            if e.kind == "goomba":
                if stomp:
                    e.alive = False
                    self.score += 100
                    p.vy = -9.0
                else:
                    self.hurt()
                continue
            if e.kind == "koopa":
                if e.state == "walk":
                    if stomp:
                        e.to_shell()
                        self.score += 100
                        p.vy = -9.0
                    else:
                        self.hurt()
                elif e.state == "shell":
                    e.kick(p.x)
                    if stomp:
                        p.vy = -9.0
                else:
                    if stomp:
                        e.to_shell()
                        self.score += 100
                        p.vy = -9.0
                    else:
                        self.hurt()

    def step(self, keys, dt=DT):
        if self.over or self.cleared:
            return
        self.frame += 1
        p = self.player
        for lift in self.lifts:
            lift.tick(dt)
        p.update(self, keys, dt)
        if not self.dive_into_water(keys):
            if p.on_ground and ("s" in keys or "S" in keys):
                self.try_warp()
        if "f" in keys or "F" in keys:
            self.throw_fireball()
        self.handle_entities(dt)
        self.pickup_coins()
        self.time_left = max(0.0, self.time_left - dt)
        if self.time_left <= 0.0:
            self.lose_life()
        if p.y > H + 1:
            self.lose_life()
        self.cam = clamp(p.x - W * 0.4, 0.0, max(0.0, self.level.width - W))
        if self.level.flag:
            if p.x + p.w >= self.level.flag[0] + 0.05:
                self.cleared = True
                self.score += int(self.time_left) * 10 + 1000

    def visible(self):
        gx = int(self.cam)
        grid = []
        for r in range(H):
            row = []
            for c in range(W):
                ch = self.level.at(gx + c, r)
                if ch == POLE:
                    ch = PIPE
                elif ch == HIDDEN:
                    ch = EMPTY
                row.append(ch)
            grid.append(row)

        def paint(x, y, ch, wide):
            col = int(math.floor(x)) - gx
            row = int(math.floor(y))
            if 0 <= row < H and 0 <= col < W:
                grid[row][col] = ch
                if wide and 0 <= col + 1 < W:
                    grid[row][col + 1] = ch

        for lift in self.lifts:
            row = int(math.floor(lift.y))
            col = int(math.floor(lift.x)) - gx
            for k in range(int(round(lift.w))):
                if 0 <= row < H and 0 <= col + k < W:
                    grid[row][col + k] = PLAT

        for e in self.entities:
            if not e.alive:
                continue
            if e.kind == "goomba":
                paint(e.x, e.y, "g", True)
            elif e.kind == "mushroom":
                paint(e.x, e.y, "m", True)
            elif e.kind == "koopa":
                paint(e.x, e.y, "K" if e.state == "walk" else "s", True)
            elif e.kind == "flower":
                paint(e.x, e.y, "f", True)
            elif e.kind == "cheep":
                paint(e.x, e.y, FISH, False)
            elif e.kind == "fire":
                paint(e.x, e.y, "@", False)
        p = self.player
        rows = list(p._rows())
        for r in rows:
            col = int(math.floor(p.x)) - gx
            if 0 <= r < H and 0 <= col < W:
                grid[r][col] = "W" if p.big else "M"
        return grid

    def plain_lines(self):
        grid = self.visible()
        return ["".join(row) for row in grid]

    def hud(self):
        p = self.player
        form = "火" if (p and p.fire) else ("大" if (p and p.big) else "小")
        return "分数 {:06d}   金币 x{:02d}   世界 {}   时间 {:03d}   命 x{}   形态 {}".format(
            self.score, self.coins, self.level.name, int(self.time_left), self.lives, form)

    def colored_lines(self):
        lines = []
        for row in self.visible():
            parts = []
            for ch in row:
                code = COLORS.get(ch)
                if code is None:
                    parts.append(ch)
                else:
                    parts.append("\x1b[38;5;{}m{}\x1b[0m".format(code, ch))
            lines.append("".join(parts))
        return lines


def overlapping(a, b):
    ax, ay, aw, ah = a.x, a.y, a.w, a.h
    bx, by, bw, bh = b.x, b.y, b.w, b.h
    if ax + aw <= bx or bx + bw <= ax:
        return False
    if ay + ah <= by or by + bh <= ay:
        return False
    return True


class Reader:
    def __init__(self):
        self.unix = os.name != "nt"
        self.saved = None
        self.msvcrt = None
        if self.unix:
            import termios
            import tty
            fd = sys.stdin.fileno()
            self.saved = termios.tcgetattr(fd)
            tty.setcbreak(fd)
        else:
            import msvcrt
            self.msvcrt = msvcrt

    def close(self):
        if self.unix and self.saved is not None:
            import termios
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, self.saved)
            self.saved = None

    def poll(self):
        chars = []
        if self.unix:
            fd = sys.stdin.fileno()
            while True:
                ready = select_select([fd])
                if not ready:
                    break
                try:
                    data = os.read(fd, 1)
                except OSError:
                    break
                if not data:
                    break
                chars.append(data.decode("utf-8", "ignore"))
        else:
            while self.msvcrt.kbhit():
                chars.append(self.msvcrt.getwch())
        return chars


def select_select(fds):
    import select
    try:
        return select.select(fds, [], [], 0)[0]
    except (OSError, ValueError):
        return []


HELP = """
终端马里奥 v0.6.0  操作说明
--------------------------
a / d          左右移动
A / D          按住 Shift 输入大写，即奔跑
空格 或 w      跳跃（按住可连跳）；在水里则是一次「蹬水」，把身体往上送
s              站在亮绿色水管（U）顶上时按下，钻进去传送
f              发射火球（要先吃到火焰花，间隔 0.35 秒一发）
q              退出
升降台          绿色横条，会自动上下往复；踩上去就会跟着走，
                从下方跳上来可以穿过台面，只在落下时被接住
水（~）        蓝色水格，进去就切换成游泳：走路变慢、下沉很缓，
                连按空格 / w 能一格格往上浮；游出水面立刻恢复正常
鱼（> ）       在水里左右巡游 + 上下起伏，踩头或火球都能干掉
入水口          1-5 最后一道深渊的水塘，落进去会直接潜到 1-6 水下废墟
目标：踩扁板栗仔、乌龟与鱼、撞问号块拿金币、顶出隐藏砖、吃蘑菇变大、
     吃火焰花变火球形态、用火球远距离打敌人、钻水管抄近路、
     踩升降台跨过深渊、下水游过整关，抵达旗杆过关
""".strip()


def run_game(level_name):
    level = load_level(level_name)
    game = Game(level)
    if not sys.stdin.isatty():
        print("当前环境不是交互式终端，无法实时读取按键。")
        print("可用 python3 马里奥.py --demo 300 查看无交互运行效果。")
        return 0
    reader = Reader()
    try:
        sys.stdout.write("\x1b[?25l")
        frame = 0
        while True:
            start = time.time()
            chars = reader.poll()
            keys = set(c for c in chars if c in "aAdDwWqSs fF")
            if "q" in chars:
                break
            game.step(keys)
            lines = [game.hud()] + game.colored_lines()
            out = "\x1b[H" + "\n".join(line + "\x1b[K" for line in lines)
            sys.stdout.write(out)
            sys.stdout.flush()
            frame += 1
            if game.cleared:
                sys.stdout.write("\n通关！得分 {}，按 q 退出\x1b[K".format(game.score))
                sys.stdout.flush()
                while True:
                    chars = reader.poll()
                    if "q" in chars:
                        break
                    time.sleep(0.05)
                break
            if game.over:
                time.sleep(1.0)
                break
            cost = time.time() - start
            if cost < DT:
                time.sleep(DT - cost)
    finally:
        reader.close()
        sys.stdout.write("\x1b[?25h\n")
        sys.stdout.flush()
    print("离开游戏，得分 {}".format(game.score))
    return 0


def drive(game, keys, frames, dt=DT):
    for _ in range(frames):
        game.step(keys, dt)


def run_check():
    """自检用例放在同级 自检.py 里：--check 行为不变，引擎主体仍是单文件。"""
    from 自检 import run
    return run(sys.modules[__name__])


def run_demo(frames, name="1-1"):
    game = Game(load_level(name))
    for i in range(frames):
        keys = set("D")
        if i % 45 < 8:
            keys.add(" ")
        game.step(keys)
        if i % 60 == 59:
            print("frame {:3d}  x={:.2f} y={:.2f} vx={:.2f} 分={} 金币={} 命={} 镜头={:.0f}".format(
                i + 1, game.player.x, game.player.y, game.player.vx,
                game.score, game.coins, game.lives, game.cam))
    print("末帧状态：x={:.2f} y={:.2f} 分={} 金币={} 通关={} 结束={}".format(
        game.player.x, game.player.y, game.score, game.coins, game.cleared, game.over))
    print("\n".join(game.plain_lines()))
    return 0


def main():
    argv = sys.argv[1:]
    if "--help" in argv or "-h" in argv:
        print(HELP)
        return 0
    if "--check" in argv:
        return run_check()
    name = "1-1"
    if "--level" in argv:
        idx = argv.index("--level")
        if idx + 1 < len(argv):
            name = argv[idx + 1]
    if "--demo" in argv:
        idx = argv.index("--demo")
        n = 300
        if idx + 1 < len(argv) and argv[idx + 1].isdigit():
            n = int(argv[idx + 1])
        return run_demo(n, name)
    return run_game(name)


if __name__ == "__main__":
    sys.exit(main())
