# -*- coding: utf-8 -*-
"""玩家与库巴的火球、炮弹、飞锤、无敌星、会碎的砖、升降台与横移台这些「物件」。
"""

from 核心 import *  # noqa: F401,F403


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
    """库巴吐出的火球（b）：抛物线飞过来，碰到玩家受伤，撞到方块就焰掉。"""

    kind = "bossfire"

    def __init__(self, x, y, direction, vy=-2.0):
        self.x = float(x)
        self.y = float(y)
        self.w = 0.5
        self.h = 0.5
        self.vx = BOSS_FIRE_SPEED if direction >= 0 else -BOSS_FIRE_SPEED
        self.vy = float(vy)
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


class Ball:
    """炮台的炮弹（0）：从炮口朝玩家方向水平直飞，不吃重力、不弹跳。

    - 撞到实心方块（含通电的虚线砖、水管、砖头）当场炸掉，不会穿墙；
    - 飞出关卡两头、或者飞满 BALL_LIFE 秒就自己消失，不会在关底越积越多；
    - 碰到玩家就是一次受伤（无敌星状态下炸掉的是炮弹自己）；
    - 玩家的火球也能把它打掉（+50 分）。
    """

    kind = "ball"

    def __init__(self, x, y, direction):
        self.x = float(x)
        self.y = float(y)
        self.w = 0.5
        self.h = 0.5
        self.vx = BALL_SPEED if direction >= 0 else -BALL_SPEED
        self.vy = 0.0
        self.alive = True
        self.life = BALL_LIFE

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
        if self.x + self.w < -2.0 or self.x > level.width + 2.0:
            self.alive = False
            return
        rows = self._rows()
        col = int(math.floor(self.x + self.w - 1e-6)) if self.vx > 0 else int(math.floor(self.x))
        if any(level.solid(col, r) for r in rows):
            self.alive = False


class Hammer:
    """锤子兄弟甩出来的飞锤（y）：先往上抛、再落下来，抛物线砸向玩家。

    - 撞到实心方块、落到地上、或者飞满 HAMMER_LIFE 秒就碎掉，不会在地上弹；
    - 碰到玩家就是一次受伤（无敌星状态下碎掉的是锤子自己，+50 分）；
    - 玩家的火球也能把它打掉（+50 分）。
    """

    kind = "hammerproj"

    def __init__(self, x, y, direction):
        self.x = float(x)
        self.y = float(y)
        self.w = 0.5
        self.h = 0.5
        self.vx = HAMMER_VX if direction >= 0 else -HAMMER_VX
        self.vy = HAMMER_VY
        self.alive = True
        self.life = HAMMER_LIFE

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
        if self.vy > 0:
            row = int(math.floor(self.y + self.h - 1e-6))
            if any(level.solid(c, row) for c in cols):
                # 砸到地面 / 砖头：飞锤就地碎掉，不会弹起来
                self.y = row - self.h - 1e-6
                self.alive = False
        elif self.vy < 0:
            row = int(math.floor(self.y + 1e-6))
            if any(level.solid(c, row) for c in cols):
                self.y = row + 1 + 1e-6
                self.vy = 1.0
        if self.y > H + 1:
            self.alive = False


class Star:
    """无敌星（*）：从星星块里弹出来，自己在地上左右弹跳，撞墙就掉头。

    吃到之后一段时间内玩家无敌：碰到什么敌人都是对方倒下，自己不掉血。
    星在场上待满 STAR_LIFE 秒就自己消失，不催你但也不会一直躺着。
    """

    kind = "star"

    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.w = 0.8
        self.h = 0.8
        self.vx = STAR_SPEED
        self.vy = -3.0
        self.alive = True
        self.life = STAR_LIFE
        self.on_ground = False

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
                self.x = col - self.w - 1e-6
                self.vx = -abs(self.vx)
        else:
            col = int(math.floor(self.x))
            if any(level.solid(col, r) for r in rows):
                self.x = col + 1 + 1e-6
                self.vx = abs(self.vx)
        self.vy = min(FALL_MAX, self.vy + GRAVITY * dt)
        self.y += self.vy * dt
        cols = self._cols()
        self.on_ground = False
        if self.vy > 0:
            row = int(math.floor(self.y + self.h - 1e-6))
            if any(level.solid(c, row) for c in cols):
                self.y = row - self.h - 1e-6
                self.vy = -STAR_BOUNCE
                self.on_ground = True
        elif self.vy < 0:
            row = int(math.floor(self.y + 1e-6))
            if any(level.solid(c, row) for c in cols):
                self.y = row + 1 + 1e-6
                self.vy = 0.0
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
        """三角波：匀速上、匀速下，到两端也停不住（不会突然反向）。"""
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

    @property
    def dx(self):
        return 0.0


class Mover:
    """横移台：沿同一行在起点与起点+travel 之间左右往复，站上去会被带着横着走。

    和升降台一样是单向平台：从下方跳上来可以穿过台面，只有下落时才被接住；
    台面横向位移时玩家跟着走，撞到墙就停住（不会把人挤进方块里）。
    """

    kind = "mover"

    def __init__(self, col, row, width, travel, period, phase=0.0):
        self.x0 = float(col)
        self.x = float(col)
        self.y = float(row)
        self.w = max(1.0, float(width))
        self.h = MOVER_H
        self.travel = max(0.0, float(travel))
        self.period = max(0.5, float(period))
        self.t = (float(phase) % 1.0) * self.period
        self.prev_x = self.x

    def pos_at(self, t):
        ph = (t / self.period) % 1.0
        tri = 2.0 * ph if ph < 0.5 else 2.0 * (1.0 - ph)
        return self.x0 + self.travel * tri

    def tick(self, dt):
        self.prev_x = self.x
        self.t += dt
        self.x = self.pos_at(self.t)
        return self.x - self.prev_x

    @property
    def dx(self):
        return self.x - self.prev_x

    @property
    def vx(self):
        """当前横向速度：三角波前半程满速向右，后半程满速向左。"""
        speed = 2.0 * self.travel / self.period
        ph = (self.t / self.period) % 1.0
        return speed if ph < 0.5 else -speed

    @property
    def dy(self):
        return 0.0


class Crumble:
    """会碎的砖（C）：站上去就裂开（画面上变成红色的 x），CRUMBLE_TIME 秒后塌掉。

    塌掉之后 CRUMBLE_BACK 秒自己长回来，一关里可以反复踩；塌着的时候
    那一格不再实心，站在上面的人和小怪都会掉下去。玩家要是正好掉在
    那一格里，就等它离开再长回来，免得方块长在人身上。
    """

    kind = "crumble"

    def __init__(self, col, row):
        self.col = int(col)
        self.row = int(row)
        self.x = float(col)
        self.y = float(row)
        self.w = 1.0
        self.h = 1.0
        self.timer = None       # 玩家踩上来之后开始倒数，None 表示还没人踩
        self.back = 0.0         # 塌掉之后还要多久长回来
        self.broken = False

    def cracks(self):
        """是不是正在裂（已经踩上去了但还没塌）。"""
        return (not self.broken) and self.timer is not None

    def touch(self):
        """玩家踩上来：开始倒计时。已经在倒计时或者已经塌了就不再重置。"""
        if self.broken or self.timer is not None:
            return False
        self.timer = CRUMBLE_TIME
        return True

    def _player_inside(self, game):
        p = getattr(game, "player", None)
        if p is None:
            return False
        return (p.x < self.col + 1.0 and self.col < p.x + p.w and
                p.y < self.row + 1.0 and self.row < p.y + p.h)

    def update(self, game, dt):
        """推一帧；返回 True 表示这一帧塌掉或者长回来了。"""
        lvl = game.level
        if self.broken:
            self.back -= dt
            if self.back > 0.0:
                return False
            if self._player_inside(game):
                self.back = 0.0      # 人还卡在这一格里，等它走了再长
                return False
            if lvl.at(self.col, self.row) != EMPTY:
                return False         # 这一格被别的东西占了（比如被顶成了别的块）
            lvl.put(self.col, self.row, CRUMBLE)
            self.broken = False
            self.timer = None
            return True
        if self.timer is None:
            return False
        self.timer -= dt
        if self.timer > 0.0:
            return False
        lvl.put(self.col, self.row, EMPTY)
        self.broken = True
        self.back = CRUMBLE_BACK
        self.timer = None
        return True
