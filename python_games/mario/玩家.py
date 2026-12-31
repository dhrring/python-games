# -*- coding: utf-8 -*-
"""玩家角色：移动、跳跃、游泳、变大与火球形态、无敌状态、碰撞解算。

常量与关卡在 核心.py，平台与实体的接住在 游戏.py。
"""

from 核心 import *  # noqa: F401,F403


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
        self.star_t = 0.0       # 无敌星剩余时间：大于 0 时碰谁谁倒、自己不掉血
        self.fire_cd = 0.0
        self.invuln = 0.0
        self.facing = 1
        self.riding = None      # 脚下踩着的升降台（None 表示踩在地面或空中）
        self.in_water = False   # 身体下半部分泡在水里
        self.swim_cd = 0.0      # 蹬水冷却：两次上浮的最短间隔
        self.on_ice = False     # 脚底踩在冰面上：摩擦力只剩一点点，松开键会滑出去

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

    def check_ice(self, level):
        """脚底下那一格是不是冰面：只有站在地上时才作数（空中自然不算滑）。"""
        if level is None:
            return False
        row = int(math.floor(self.y + self.h + 0.05))
        return any(level.at(c, row) == ICE for c in self._cols())

    def belt_speed(self, level):
        """脚底下有没有传送带：有就返回它拖人的速度（左负右正），没有返回 0。"""
        if level is None or not getattr(level, "has_belt", False):
            return 0.0
        row = int(math.floor(self.y + self.h + 0.05))
        for c in self._cols():
            ch = level.at(c, row)
            if ch == BELT_R:
                return BELT_SPEED
            if ch == BELT_L:
                return -BELT_SPEED
        return 0.0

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
        self.star_t = max(0.0, self.star_t - dt)
        self.fire_cd = max(0.0, self.fire_cd - dt)
        self.swim_cd = max(0.0, self.swim_cd - dt)
        if self.riding is not None and self.on_ground:
            # 站在平台上：跟着台面一起平移 / 升降，不会被甩下来
            mdx = getattr(self.riding, "dx", 0.0)
            if mdx:
                self._move_x(game.level, mdx)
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
        # 冰面：脚底下是冰就几乎刹不住车，起步和变向也拖泥带水
        on_ice = self.on_ground and self.check_ice(game.level)
        self.on_ice = on_ice
        fric = FRICTION * (ICE_FRICTION if on_ice else 1.0)
        if on_ice:
            rate *= ICE_ACCEL
        if left != right:
            self.facing = -1 if left else 1
            self.vx += rate * self.facing * dt
            self.vx = clamp(self.vx, -maxv, maxv)
        else:
            if abs(self.vx) <= fric * dt:
                self.vx = 0.0
            else:
                self.vx -= math.copysign(fric * dt, self.vx)
        if not running and abs(self.vx) > WALK_MAX:
            self.vx -= math.copysign(min(fric * dt, abs(self.vx) - WALK_MAX), self.vx)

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
        if self.on_ground:
            # 站在传送带上：这一帧额外被皮带拖着走一点，顺流更快、逆流明显拖沓；
            # 被墙挡住时 _move_x 会把人停在墙前，不会挤进方块里
            belt = self.belt_speed(game.level)
            if belt:
                self._move_x(game.level, belt * dt)
        if not self.on_ground:
            self.riding = None

    def move(self, level, game, dt):
        dx = self.vx * dt
        dy = self.vy * dt
        steps = max(1, int(math.ceil(max(abs(dx), abs(dy)) / 0.25)))
        for _ in range(steps):
            self._move_x(level, dx / steps)
            self._move_y(level, game, dy / steps)
            if dy > 0.0 and self.vy < 0.0:
                # 这一小步踩到弹簧被弹起来了：这一帧剩下的下落量不再往下推，
                # 否则同一帧里后面的小步会把人重新按回地面，把弹跳抹掉
                break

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
                if any(level.at(c, row) == SPRING for c in cols):
                    # 落点里有弹簧踏板：这一脚踩上去直接换成一次弹跳，弹得比普通跳高得多；
                    # 弹簧跟地面齐平，所以跑着经过也会被弹起来，正好借势飞过深坑
                    self.vy = -SPRING_POWER
                    self.on_ground = False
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
