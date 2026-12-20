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


class BossFire:
    """库巴吐出的火球（b）：抛物线飞过来，碰到玩家受伤，撞到方块就熄掉。"""

    kind = "bossfire"

    def __init__(self, x, y, direction):
        self.x = float(x)
        self.y = float(y)
        self.w = 0.5
        self.h = 0.5
        self.vx = BOSS_FIRE_SPEED if direction >= 0 else -BOSS_FIRE_SPEED
        self.vy = -2.0
        self.alive = True
        self.life = BOSS_FIRE_LIFE

    def _rows(self):
        return range(int(math.floor(self.y + 1e-6)),
                     int(math.floor(self.y + self.h - 1e-6)) + 1)

    def _cols(self):
        return range(int(math.floor(self.x + 1e-6)),
                     int(math.floor(self.x + self.w - 1e-6)) + 1)

    def update(self, level, dt):
        self.life -= dt
        if self.life <= 0.0:
            self.alive = False
            return
        self.x += self.vx * dt
        rows = self._rows()
        col = int(math.floor(self.x + self.w - 1e-6)) if self.vx > 0 else int(math.floor(self.x))
        if any(level.solid(col, r) for r in rows):
            self.alive = False
            return
        self.vy = min(FALL_MAX, self.vy + GRAVITY * dt)
        self.y += self.vy * dt
        cols = self._cols()
        row = int(math.floor(self.y + self.h - 1e-6)) if self.vy > 0 else int(math.floor(self.y + 1e-6))
        if any(level.solid(c, row) for c in cols):
            self.alive = False
            return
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



def overlapping(a, b):
    ax, ay, aw, ah = a.x, a.y, a.w, a.h
    bx, by, bw, bh = b.x, b.y, b.w, b.h
    if ax + aw <= bx or bx + bw <= ax:
        return False
    if ay + ah <= by or by + bh <= ay:
        return False
    return True

