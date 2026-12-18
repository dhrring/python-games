#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
终端马里奥 v0.5.0 —— 纯标准库、单文件引擎。

用法：
    python3 马里奥.py              进入游戏
    python3 马里奥.py --check      跑自检
    python3 马里奥.py --demo 300   无交互跑 300 帧，打印状态
    python3 马里奥.py --help       看操作说明

操作：a / d 左右移动，按住 Shift（即输入大写 A / D）奔跑，空格或 w 跳跃，
      s 站在亮绿色水管上钻入（传送），f 发射火球（需先吃火焰花），q 退出。
      升降台会自动上下往复，站上去就会被带着走，可在上面起跳换台。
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
                    row[c] = EMPTY
                elif ch == ENEMY:
                    self.ent_specs.append(("goomba", float(c), float(r)))
                    row[c] = EMPTY
                elif ch == KOOPA:
                    self.ent_specs.append(("koopa", float(c), float(r)))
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
        if self.riding is not None and self.on_ground:
            # 站在升降台上：跟着台面一起升降，不会被甩下来
            self.y += self.riding.dy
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
        if left != right:
            self.facing = -1 if left else 1
            rate = ACCEL if running else ACCEL * 0.75
            self.vx += rate * self.facing * dt
            self.vx = clamp(self.vx, -maxv, maxv)
        else:
            if abs(self.vx) <= FRICTION * dt:
                self.vx = 0.0
            else:
                self.vx -= math.copysign(FRICTION * dt, self.vx)
        if not running and abs(self.vx) > WALK_MAX:
            self.vx -= math.copysign(min(FRICTION * dt, abs(self.vx) - WALK_MAX), self.vx)

        if self.buffer > 0.0 and self.coyote > 0.0:
            self.vy = self.jump_vy()
            self.buffer = 0.0
            self.coyote = 0.0
            self.on_ground = False
            self.riding = None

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

    def update(self, level, dt):
        self.life -= dt
        if self.life <= 0.0:
            self.alive = False
            return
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
                    if o.kind not in ("goomba", "koopa"):
                        continue
                    if overlapping(e, o):
                        e.alive = False
                        o.alive = False
                        self.score += 100
                        break
                continue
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
终端马里奥 v0.5.0  操作说明
--------------------------
a / d          左右移动
A / D          按住 Shift 输入大写，即奔跑
空格 或 w      跳跃（按住可连跳）
s              站在亮绿色水管（U）顶上时按下，钻进去传送
f              发射火球（要先吃到火焰花，间隔 0.35 秒一发）
q              退出
升降台          绿色横条，会自动上下往复；踩上去就会跟着走，
                从下方跳上来可以穿过台面，只在落下时被接住
目标：踩扁板栗仔与乌龟、撞问号块拿金币、顶出隐藏砖、吃蘑菇变大、
     吃火焰花变火球形态、用火球远距离打敌人、钻水管抄近路、
     踩升降台跨过深渊、抵达旗杆过关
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
    ok = 0
    bad = 0

    def check(cond, name):
        nonlocal ok, bad
        if cond:
            ok += 1
            print("  OK  " + name)
        else:
            bad += 1
            print("  FAIL " + name)

    print("自检开始")

    lv = load_level("1-1")
    check(lv.width == 210, "1-1 宽度 210")
    check(len(lv.rows) == H, "1-1 高度 15")
    check(lv.flag is not None, "1-1 存在旗杆")
    check(lv.solid(5, 13), "地面在 row 13 是实体")
    check(not lv.solid(97, 13), "坑洞 96-98 无实体")
    check(lv.coins_total >= 6, "关卡金币不少于 6 枚")

    g = Game(lv)
    drive(g, set(), 6)
    check(abs(g.player.y + g.player.h - 13.0) < 0.05, "出生点落地在 row 13")

    g2 = Game(load_level("1-1"))
    drive(g2, set("d"), 60)
    check(WALK_MAX - 0.2 < g2.player.vx <= WALK_MAX + 0.05, "走路速度封顶 5.5")

    g3 = Game(load_level("1-1"))
    drive(g3, set("D"), 60)
    check(g3.player.vx > 7.5, "按住 Shift 奔跑速度超过 7.5")

    lv4 = load_level("1-1")
    g4 = Game(lv4)
    g4.player.x = 28.4
    g4.player.y = 11.6
    g4.player.h = 0.95
    g4.player.w = 0.72
    drive(g4, set("d"), 20)
    check(g4.player.x + g4.player.w < 30.05, "撞水管被挡住")
    check(g4.player.vx == 0.0, "撞墙后横向速度归零")

    lv5 = load_level("1-1")
    g5 = Game(lv5)
    g5.player.x = 5.0
    g5.player.y = 12.0
    top = 12.0
    for i in range(60):
        keys = set(" ") if i < 1 else set()
        g5.step(keys)
        top = min(top, g5.player.y)
    height = 12.0 - top
    check(2.3 < height < 3.0, "原地跳最高约 2.6 格（实测 {:.2f}）".format(height))

    lv6 = load_level("1-1")
    g6 = Game(lv6)
    g6.player.x = 5.0
    g6.player.y = 5.0
    drive(g6, set(), 40)
    check(abs(g6.player.y + g6.player.h - 13.0) < 0.06, "从空中下落停在地面")

    lv7 = load_level("1-1")
    g7 = Game(lv7)
    g7.bump(9, 22)
    check(lv7.at(22, 9) == "X", "撞问号块后变成已用砖块")
    check(g7.coins == 1 and g7.score == 100, "问号块给 1 枚金币与 100 分")

    lv8 = load_level("1-1")
    g8 = Game(lv8)
    coins_before = g8.coins
    g8.player.x = 22.2
    g8.player.y = 9.55
    g8.player.vy = -12.0
    for _ in range(25):
        g8.step(set())
    check(g8.coins == coins_before + 1, "跳起用头顶撞到问号块")

    lv9 = load_level("1-1")
    g9 = Game(lv9)
    g9.entities = [Entity("goomba", 26.0, 12.0)]
    g9.player.x = 26.02
    g9.player.y = 10.4
    g9.player.vy = 6.0
    score_before = g9.score
    for _ in range(12):
        g9.step(set())
    check(not g9.entities[0].alive, "从上方踩死板栗仔")
    check(g9.score == score_before + 100, "踩敌加 100 分")
    check(g9.lives == 3, "踩敌不掉命")

    lv10 = load_level("1-1")
    g10 = Game(lv10)
    g10.player.x = 18.2
    g10.player.y = 9.55
    g10.player.vy = -12.0
    for _ in range(20):
        g10.step(set())
    mushes = [e for e in g10.entities if e.kind == "mushroom"]
    check(len(mushes) >= 1, "撞蘑菇块生成蘑菇")

    lv11 = load_level("1-1")
    g11 = Game(lv11)
    g11.player.x = 150.0
    g11.step(set())
    check(abs(g11.cam - clamp(150.0 - W * 0.4, 0, lv11.width - W)) < 0.01, "镜头跟随并夹紧边界")

    lv12 = load_level("1-1")
    g12 = Game(lv12)
    lines = g12.plain_lines()
    check(all(len(l) == W for l in lines), "每帧渲染行宽都是 60")
    check(len(lines) == H, "每帧渲染 15 行")

    lv13 = load_level("1-1")
    g13 = Game(lv13)
    g13.player.x = 189.4
    g13.step(set())
    check(g13.cleared, "到达旗杆判定通关")

    g14 = Game(load_level("1-1"))
    script = []
    for i in range(300):
        keys = set("D")
        if i % 40 < 6:
            keys.add(" ")
        g14.step(keys)
    check(g14.player.x > 10.0, "脚本跑 300 帧后确实前进")
    check(not g14.over or g14.lives <= 3, "脚本运行不抛异常")

    lv15 = load_level("1-1")
    g15 = Game(lv15)
    g15.player.grow()
    check(g15.player.h > 1.5 and g15.player.big, "变大后身高 1.6")
    g15.hurt()
    check(g15.player.big is False and g15.lives == 3, "变大挨打只掉形态不掉命")

    lv16 = load_level("1-2")
    check(lv16.width == 140, "1-2 宽度 140")
    check(lv16.flag is not None, "1-2 存在旗杆")
    check(len([s for s in lv16.ent_specs if s[0] == "koopa"]) >= 4, "1-2 至少 4 只乌龟")

    lv17 = load_level("1-1")
    g17 = Game(lv17)
    check(len([e for e in g17.entities if e.kind == "koopa"]) >= 3, "1-1 同时放入 3 只乌龟")

    g18 = Game(load_level("1-2"))
    g18.entities = [Entity("koopa", 20.0, 12.0)]
    g18.player.x = 20.02
    g18.player.y = 10.2
    g18.player.vy = 6.0
    for _ in range(10):
        g18.step(set())
    check(g18.entities[0].state == "shell", "踩乌龟后缩成龟壳")
    check(abs(g18.entities[0].h - 0.55) < 0.01, "龟壳高度 0.55")
    check(g18.lives == 3, "踩乌龟不掉命")

    g19 = Game(load_level("1-2"))
    g19.entities = [Entity("koopa", 30.0, 12.0)]
    g19.entities[0].to_shell()
    g19.player.x = 29.0
    g19.player.y = 12.0
    for _ in range(20):
        g19.step(set("d"))
    check(g19.entities[0].state == "slide" and g19.entities[0].vx > 0, "从左侧碰壳，壳被踢向右")

    g20 = Game(load_level("1-2"))
    sh = Entity("koopa", 38.0, 12.0)
    sh.to_shell()
    sh.kick(2.0)
    g20.entities = [sh] + [Entity("goomba", float(x), 12.0) for x in (40, 41, 42)]
    g20.player.x = 2.0
    score0 = g20.score
    for _ in range(40):
        g20.step(set())
    dead = sum(1 for e in g20.entities if e.kind == "goomba" and not e.alive)
    check(dead == 3, "滑行龟壳连撞三只板栗仔（实测 {} 只）".format(dead))
    check(g20.score == score0 + 300, "连撞三只各加 100 分")

    g21 = Game(load_level("1-2"))
    shell21 = Entity("koopa", 30.0, 12.0)
    shell21.to_shell()
    shell21.kick(2.0)
    shell21.y = 12.0
    shell21.x = 30.0
    g21.entities = [shell21]
    g21.player.x = 30.1
    g21.player.y = 11.4
    g21.player.vy = 6.0
    for _ in range(6):
        g21.step(set())
    check(g21.entities[0].state == "shell" and g21.entities[0].vx == 0.0, "踩住滑行的龟壳让它停下")

    g22 = Game(load_level("1-2"))
    lines22 = g22.plain_lines()
    check(any("K" in ln for ln in lines22), "画面能画出乌龟")


    lv23 = load_level("1-1")
    has_u = any(PIPE_IN in "".join(r) for r in ["".join(row) for row in lv23.rows])
    check(has_u, "1-1 存在可钻入水管 U")
    check((30, 11) in lv23.warps, "1-1 的 U 管顶挂上了 warp 目标")

    lv24 = load_level("1-3")
    check(lv24.width == 120, "1-3 宽度 120")
    check(len(lv24.warps) >= 2, "1-3 出口管有 warp 目标")
    check(lv24.solid(10, 0) and lv24.solid(10, 1), "1-3 有砖砌天花板")

    g25 = Game(load_level("1-1"))
    g25.player.x = 30.1
    g25.player.y = 10.05
    g25.player.vy = 0.0
    g25.step(set("s"))
    check(g25.level.name == "1-3", "站在 U 管顶按 s 钻进地下 1-3")
    check(abs(g25.player.x - 4.0) < 0.01, "传送落点在 1-3 第 4 列")

    g26 = Game(load_level("1-1"))
    g26.player.x = 30.1
    g26.player.y = 10.05
    g26.player.vy = 0.0
    g26.step(set())
    check(g26.level.name == "1-1", "不按 s 就不会传送（防止误触）")

    g27 = Game(load_level("1-1"))
    g27.score = 1234
    g27.coins = 7
    g27.player.x = 30.1
    g27.player.y = 10.05
    g27.player.vy = 0.0
    g27.step(set("s"))
    check(g27.score == 1234 and g27.coins == 7 and g27.lives == 3, "传送保留分数、金币与命数")

    g28 = Game(load_level("1-3"))
    g28.player.x = 108.1
    g28.player.y = 10.05
    g28.player.vy = 0.0
    g28.step(set("s"))
    check(g28.level.name == "1-1", "1-3 出口管钻回 1-1")
    check(abs(g28.player.x - 132.0) < 0.01, "回到 1-1 的第 132 列")

    lv29 = load_level("1-1")
    check(not lv29.solid(71, 9), "隐藏砖块一开始不实心")
    g29 = Game(lv29)
    lines29 = g29.plain_lines()
    check(not any("h" in ln for ln in lines29), "隐藏砖块画面上看不见")

    lv30 = load_level("1-1")
    g30 = Game(lv30)
    g30.player.x = 71.1
    g30.player.y = 12.0
    g30.player.vy = -14.0
    c0 = g30.coins
    for _ in range(20):
        g30.step(set())
    check(lv30.at(71, 9) == USED, "顶到的隐藏砖现形并变成已用块")
    check(g30.coins == c0 + 1, "顶出隐藏砖拿到 1 枚金币")

    g31 = Game(load_level("1-3"))
    for i in range(60):
        keys = set("D")
        if i % 30 < 6:
            keys.add(" ")
        g31.step(keys)
    check(g31.level.name == "1-3" and not g31.over, "1-3 脚本跑 60 帧不崩")
    check("1-3" in g31.hud(), "HUD 显示当前世界为 1-3")

    # ---- v0.4.0：火焰花、火球与 1-4 火球走廊 ----
    lv32 = load_level("1-4")
    check(lv32.width == 96, "1-4 宽度 96")
    check(lv32.flag is not None, "1-4 存在旗杆")
    check(any(FIRE_BLOCK in "".join(row) for row in lv32.rows), "1-4 摆有火焰花块")

    lv33 = load_level("1-1")
    check(any(FIRE_BLOCK in "".join(row) for row in lv33.rows), "1-1 也放了一朵火焰花块")

    g34 = Game(load_level("1-4"))
    g34.player.x = 12.2
    g34.player.y = 9.55
    g34.player.vy = -12.0
    for _ in range(20):
        g34.step(set())
    check(len([e for e in g34.entities if e.kind == "flower"]) >= 1, "顶火焰花块弹出火焰花")

    g35 = Game(load_level("1-1"))
    g35.player.x = 20.4
    g35.player.y = 12.2
    g35.entities = [Entity("flower", 20.0, 11.6)]
    score35 = g35.score
    for _ in range(10):
        g35.step(set())
    check(g35.player.fire and g35.player.big, "吃到火焰花变成火球形态")
    check(g35.score == score35 + 200, "吃火焰花加 200 分")

    g36 = Game(load_level("1-1"))
    for _ in range(5):
        g36.step(set("f"))
    check(len([e for e in g36.entities if e.kind == "fire"]) == 0, "没吃火焰花按 f 不出火球")

    g37 = Game(load_level("1-2"))
    g37.player.become_fire()
    g37.step(set("f"))
    fires37 = [e for e in g37.entities if e.kind == "fire"]
    check(len(fires37) == 1 and fires37[0].vx > 0, "火球形态按 f 发出朝右的火球")
    for _ in range(9):
        g37.step(set("f"))
    check(len([e for e in g37.entities if e.kind == "fire"]) == 1, "冷却 0.35 秒内连按只出一发")

    g38 = Game(load_level("1-4"))
    g38.player.become_fire()
    g38.entities = [Entity("goomba", 20.0, 12.0)]
    g38.player.x = 14.0
    g38.player.y = 12.05
    score38 = g38.score
    for i in range(40):
        g38.step(set("f") if i == 0 else set())
    check(not g38.entities[0].alive, "火球打中板栗仔直接消灭")
    check(g38.score == score38 + 100, "火球击杀加 100 分")

    fb39 = Fireball(45.5, 10.5, 1)
    lv39 = load_level("1-1")
    for _ in range(22):
        fb39.update(lv39, DT)
    check(fb39.alive and fb39.y < 12.0, "火球落地后反弹升高")

    g40 = Game(load_level("1-2"))
    g40.player.become_fire()
    g40.player.x = 84.0
    g40.player.y = 12.05
    g40.step(set("f"))
    for _ in range(20):
        g40.step(set())
    fires40 = [e for e in g40.entities if e.kind == "fire"]
    check(len(fires40) >= 1 and all(not e.alive for e in fires40), "火球撞到水管即消失")

    fb41 = Fireball(6.0, 12.5, 1)
    lv41 = load_level("1-1")
    for _ in range(120):
        fb41.update(lv41, DT)
    check(not fb41.alive, "火球存活 2.6 秒后自动消失")

    g42 = Game(load_level("1-1"))
    g42.player.become_fire()
    g42.hurt()
    check(not g42.player.fire and g42.player.big and g42.lives == 3,
          "火球形态挨打掉回大号状态，不掉命")

    g43 = Game(load_level("1-2"))
    g43.player.x = 88.1
    g43.player.y = 10.05
    g43.step(set("s"))
    check(g43.level.name == "1-4", "1-2 的亮绿水管通向 1-4")

    g44 = Game(load_level("1-4"))
    for i in range(60):
        keys = set("D")
        if i % 30 < 6:
            keys.add(" ")
        g44.step(keys)
    check(g44.level.name == "1-4" and not g44.over, "1-4 脚本跑 60 帧不崩")
    check("1-4" in g44.hud(), "HUD 显示当前世界为 1-4")

    g45 = Game(load_level("1-4"))
    g45.player.become_fire()
    g45.step(set("f"))
    for _ in range(6):
        g45.step(set())
    check(any("@" in ln for ln in g45.plain_lines()), "画面能画出飞行中的火球")

    # ---- v0.5.0：升降台与 1-5 空中升降梯 ----
    lv46 = load_level("1-5")
    check(lv46.width == 110, "1-5 宽度 110")
    check(lv46.flag is not None, "1-5 存在旗杆")
    check(len(lv46.lift_specs) >= 4, "1-5 摆有 4 台以上升降台")
    check(not lv46.solid(35, 13) and not lv46.solid(60, 13) and not lv46.solid(88, 13),
          "1-5 三处深渊都没有地面")
    check(not lv46.solid(35, 12), "升降台不是关卡实体（画面外不影响碰撞）")
    check(len(load_level("1-1").lift_specs) == 0, "旧关卡 1-1 没有升降台")

    lf47 = Lift(10, 6, 12, 4.0)
    check(abs(lf47.y - 6.0) < 0.01, "升降台从最高点出发")
    lf47.tick(2.0)
    check(abs(lf47.y - 12.0) < 0.01, "升降台 2 秒后走到最低点")
    lf47.tick(2.0)
    check(abs(lf47.y - 6.0) < 0.01, "再过 2 秒回到最高点")

    g48 = Game(load_level("1-5"))
    g48.player.x = 35.0
    g48.player.y = 6.0
    for _ in range(45):
        g48.step(set())
    check(g48.player.riding is not None and g48.player.on_ground, "从空中落下站上升降台")
    y48 = g48.player.y
    for _ in range(30):
        g48.step(set())
    lift48 = g48.player.riding
    check(lift48 is not None and abs(g48.player.y - (lift48.y - g48.player.h)) < 0.05,
          "站在升降台上一秒不差地贴着台面")
    check(abs(g48.player.y - y48) > 0.2, "被升降台带着走了（高度变化 {:.2f}）".format(abs(g48.player.y - y48)))
    check(g48.lives == 3, "被升降台带着走不会掉命")

    g49 = Game(load_level("1-5"))
    g49.lifts = [Lift(35, 11, 11, 4.0)]
    g49.player.x = 35.2
    g49.player.y = 12.0
    g49.player.on_ground = True
    for i in range(40):
        g49.step(set(" ") if i == 0 else set())
    check(g49.player.riding is not None and abs(g49.player.y + g49.player.h - 11.0) < 0.06,
          "从下方跳起能穿过台面，落下时被接住")

    g50 = Game(load_level("1-5"))
    g50.player.x = 20.0
    g50.player.y = 12.05
    drive(g50, set("d"), 130)
    check(g50.lives == 2, "跑出地面掉进深渊扣一条命")

    g51 = Game(load_level("1-4"))
    g51.player.x = 66.1
    g51.player.y = 10.05
    g51.step(set("s"))
    check(g51.level.name == "1-5", "1-4 的亮绿水管通向 1-5")

    g52 = Game(load_level("1-5"))
    check(any("=" in ln for ln in g52.plain_lines()), "画面能画出升降台")

    g53 = Game(load_level("1-5"))
    for i in range(90):
        keys = set("D")
        if i % 30 < 5:
            keys.add(" ")
        g53.step(keys)
    check("1-5" in g53.hud() and not g53.over, "1-5 脚本跑 90 帧不崩")

    g54 = Game(load_level("1-5"))
    crossed = False
    for i in range(1200):
        p = g54.player
        keys = set("D")
        if p.on_ground:
            row = int(math.floor(p.y + p.h + 0.02))
            ahead = p.x + p.w + 0.7
            support = g54.level.solid(int(ahead), row)
            for lf in g54.lifts:
                if lf.x - 0.2 <= ahead <= lf.x + lf.w and abs(lf.y - row) < 1.3:
                    support = True
            if (not support) or p.vx < 1.0:
                keys.add(" ")
        g54.step(keys)
        if g54.cleared or g54.over:
            crossed = g54.cleared
            break
    check(crossed and g54.lives == 3, "自动脚本踩着升降台跨过三处深渊并通关")

    print("自检完成：{} 项 OK，{} 项 FAIL".format(ok, bad))
    return 0 if bad == 0 else 1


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
