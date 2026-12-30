# -*- coding: utf-8 -*-
"""游戏状态主体：关卡切换、金币与命数、受伤复活、平台接住判定。

主循环各帧的逻辑（实体推进、旗杆判定、画面渲染）在 游戏循环.py 的 GameLoop 里，
两者由 马里奥.py 组合成 Game；v0.9.0 叠了一层存档：通关即记下最高分与下一关；
v0.10.0 又给玩家加了无敌星状态（星没吃完之前 hurt() 一律不算数）；
v0.11.0 加了一组「会碎的砖」——踩上去裂、过会儿塌、再自己长回来；
v0.14.0 又加了强制卷轴（整关往右推屏、被追到左边缘掉命）与岩浆（碰一下当场掉命）；
v0.15.0 再加电源闸门：顶开关块给全场虚线砖通电，倒计时到点自动断电。
v0.16.0 又加了一套「钥匙 + 锁门」：钥匙走上去就捡，贴近锁门时消耗一把把整扇门打开。
v0.17.0 再加「可推石柱」（站地上朝它走就整根推走一格，悬空会往下掉、能碾倒小怪）。
"""

import math

from 核心 import *  # noqa: F401,F403
from 敌人 import *  # noqa: F401,F403
from 玩家 import *  # noqa: F401,F403
from 物件 import *  # noqa: F401,F403
from 存档 import default_save, level_index, record_clear, write_save


def crush_score(e):
    """石柱碾倒一只敌人算多少分：炮台 / 锤子兄弟 / 刺壳龟 / 食人花按自己的身价，其余 200。"""
    return {"cannon": CANNON_SCORE, "hammer": HAMMER_SCORE,
            "spiky": SPIKY_SCORE, "piranha": PIRANHA_SCORE}.get(e.kind, PUSH_SCORE)


class GameBase:
    def __init__(self, level, lives=3, save=None):
        self.level = level
        self.lives = lives
        self.save = save if save is not None else default_save()
        self.save_file = None   # 只有真正开跑时才指向 save.json；--demo 与自检都在内存里跑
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
        self.movers = [Mover(*spec) for spec in lvl.mover_specs]
        self.crumbles = [Crumble(c, r) for (c, r) in lvl.crumble_specs]
        self.scroll_speed = lvl.scroll_speed   # 换关之后卷轴也换成新关那一档（旧关卡是 0）
        self.scroll_x = 0.0
        self.power_t = 0.0                     # 换关之后闸门重新断电，虚线砖都是虚的
        lvl.power_on = False
        self.keys = 0                          # 钥匙按关算：换关之后手里一把都没有
        self.push_cd = 0.0                     # 推石柱的冷却也重新计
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
        self.movers = [Mover(*spec) for spec in self.level.mover_specs]
        self.crumbles = [Crumble(c, r) for (c, r) in self.level.crumble_specs]
        for (c, r) in self.level.crumble_specs:
            # 重新开跑时把塌掉的碎砖全部长回来，桥上不该留着上一把打出来的洞
            self.level.put(c, r, CRUMBLE)
        self.time_left = 320.0
        # 强制卷轴：每局（含掉命重开）都从左边界重新推，不会把人一开局就挤出去
        self.scroll_speed = self.level.scroll_speed
        self.scroll_x = 0.0
        # 闸门：掉命重开也重新断电，虚线砖回到默认的「空」状态
        self.power_t = 0.0
        self.level.power_on = False
        # 钥匙与锁门：捡过的钥匙、开过的门全部退回原样，重来一遍自己再去捡
        for (c, r) in getattr(self.level, "door_specs", []):
            self.level.put(c, r, LOCK)
        for (c, r) in getattr(self.level, "key_specs", []):
            self.level.put(c, r, KEY)
        self.keys = 0
        # 可推石柱：推走的、掉进岩浆的柱子全部按原样摆回去，重来一遍自己再推
        if getattr(self.level, "has_push", False):
            for r in range(H):
                for c in range(self.level.width):
                    if self.level.at(c, r) == PUSH:
                        self.level.put(c, r, EMPTY)
            for (c, r) in getattr(self.level, "push_specs", []):
                self.level.put(c, r, PUSH)
        self.push_cd = 0.0

    def lava_touch(self):
        """玩家身上有没有哪一格踩进了岩浆：岩浆不实心，碰一下就是掉命。"""
        p = self.player
        if p is None:
            return False
        for r in p._rows():
            for c in p._cols():
                if self.level.at(c, r) == LAVA:
                    return True
        return False

    def platforms(self):
        """所有可站的单向平台：升降台 + 横移台。"""
        return self.lifts + self.movers

    def landing_lift(self, p, bottom_prev):
        """下落时接住玩家的平台：只在玩家从上方穿过台面那一刻算落地。"""
        bottom_now = p.y + p.h
        for lift in self.platforms():
            if p.x + p.w <= lift.x + 1e-6 or lift.x + lift.w <= p.x + 1e-6:
                continue
            if bottom_prev <= lift.y + 0.05 and bottom_now >= lift.y:
                return lift
        return None

    def add_coin(self, n=1):
        """收金币：每枚 100 分，攒满 100 枚自动 1UP（命数 +1，计数清零）。"""
        self.coins += n
        self.score += 100 * n
        while self.coins >= ONEUP_COINS:
            self.coins -= ONEUP_COINS
            self.lives += 1
            self.message = "金币攒满 100 枚，1UP！"

    def bump(self, row, col):
        ch = self.level.at(col, row)
        if ch == QBLOCK:
            self.level.put(col, row, USED)
            self.add_coin(1)
        elif ch == CLOCK_BLOCK:
            self.level.put(col, row, USED)
            self.entities.append(Entity("clock", float(col), row - 0.85))
        elif ch == STAR_BLOCK:
            self.level.put(col, row, USED)
            self.entities.append(Star(float(col), row - 0.85))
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
        elif ch == SWITCH_BLOCK:
            # 开关块：顶一下全场虚线砖通电 POWER_TIME 秒，顶完之后块还在，可以再顶一次续上
            self.power_t = POWER_TIME
            self.level.power_on = True
            self.score += 50
            self.message = "闸门通电 {} 秒！".format(int(POWER_TIME))

    def power_tick(self, dt):
        """闸门倒计时：通电时间一到就断电，虚线砖重新变虚、站上去的人往下掉。"""
        if getattr(self, "power_t", 0.0) <= 0.0:
            return
        self.power_t = max(0.0, self.power_t - dt)
        if self.power_t <= 0.0:
            self.level.power_on = False
            self.message = "断电了，虚线砖又变虚了"

    def push_stones(self, keys):
        """站在地上朝石柱走，就把整根石柱往那个方向推一格；目标那几格全空才推得动。

        石柱是一列上下相连的 &：推之前先把它这一列顶到底的全高找出来，
        再检查目标那一列同样的高度上是不是一格不剩地空着——
        有空隙就能整根推过去，推完这一段路就通了。
        """
        p = self.player
        if p is None or not getattr(self.level, "has_push", False):
            return False
        if not p.on_ground or getattr(self, "push_cd", 0.0) > 0.0:
            return False
        left = ("a" in keys) or ("A" in keys)
        right = ("d" in keys) or ("D" in keys)
        if left == right:
            return False
        d = 1 if right else -1
        col = int(math.floor(p.x + p.w + 0.02)) if right else int(math.floor(p.x - 0.02))
        rows = [r for r in p._rows() if self.level.at(col, r) == PUSH]
        if not rows:
            return False
        top, bottom = min(rows), max(rows)
        while self.level.at(col, top - 1) == PUSH:
            top -= 1
        while self.level.at(col, bottom + 1) == PUSH:
            bottom += 1
        target = col + d
        if target < 0 or target >= self.level.width:
            return False
        for r in range(top, bottom + 1):
            ch = self.level.at(target, r)
            if self.level.solid(target, r) or ch == LAVA or ch == WATER:
                return False
        for r in range(top, bottom + 1):
            self.level.put(col, r, EMPTY)
            self.level.put(target, r, PUSH)
        self.push_cd = PUSH_CD
        self.message = "推了一下石柱"
        self.crush_stones(target, top, bottom)
        return True

    def crush_stones(self, col, top, bottom):
        """石柱挪到 / 落到哪一格，就把那一格里的敌人碾倒（按它的身价加分）。"""
        felled = 0
        for e in self.entities:
            if not e.alive or e.kind in ("boss", "bossfire", "star", "mushroom", "flower", "clock",
                                        "fire", "ball", "hammerproj", "jet"):
                continue
            if not (col <= e.x + e.w - 0.05 and e.x + 0.05 < col + 1):
                continue
            if not (top <= e.y + e.h - 0.05 and e.y + 0.05 < bottom + 1):
                continue
            e.alive = False
            self.score += crush_score(e)
            felled += 1
        if felled:
            self.message = "石柱碾倒了 {} 只小怪".format(felled)

    def stone_fall(self, col, top, bottom):
        """一根石柱脚下是空的就整根往下掉一格；掉进岩浆就熔掉，人站在下面则压住不动。"""
        lv = self.level
        below = bottom + 1
        if below >= H:
            for r in range(top, bottom + 1):
                lv.put(col, r, EMPTY)
            return True
        ch = lv.at(col, below)
        if ch == LAVA:
            # 石柱掉进岩浆：整根化掉，提示一句，别让人以为它还在下面
            for r in range(top, bottom + 1):
                lv.put(col, r, EMPTY)
            self.message = "石柱掉进岩浆，熔掉了"
            return True
        if lv.solid(col, below):
            return False
        p = self.player
        if p is not None and (p.x < col + 1 and col < p.x + p.w and
                              p.y < below + 1 and below < p.y + p.h):
            return False     # 人正好在下面：石柱压在他头顶停住，不砸人
        for r in range(top, bottom + 1):
            lv.put(col, r, EMPTY)
        for r in range(top + 1, bottom + 2):
            lv.put(col, r, PUSH)
        self.crush_stones(col, top + 1, bottom + 1)
        return True

    def stone_gravity(self):
        """每帧扫一遍石柱：悬空的整根往下掉，压到小怪就碾倒。"""
        lv = self.level
        if not getattr(lv, "has_push", False):
            return
        for col in range(lv.width):
            r = H - 1
            while r >= 0:
                if lv.at(col, r) != PUSH:
                    r -= 1
                    continue
                bottom = r
                top = r
                while lv.at(col, top - 1) == PUSH:
                    top -= 1
                self.stone_fall(col, top, bottom)
                r = top - 1

    def pickup_keys(self):
        """捡钥匙：身体碰到的格子是钥匙就收进兜里，一件 200 分。"""
        p = self.player
        got = 0
        for r in p._rows():
            for c in p._cols():
                if self.level.at(c, r) == KEY:
                    self.level.put(c, r, EMPTY)
                    got += 1
        if got:
            self.keys += got
            self.score += KEY_SCORE * got
            self.message = "捡到钥匙 x{}（手里 {} 把）".format(got, self.keys)

    def try_doors(self):
        """贴着一扇锁门、身上还有钥匙：消耗一把，把这一整列门打开。

        锁门都是一列宽的竖门，所以按「列」开：同一列上所有 N 一起变成开着的门，
        人下一帧就走得过去。没有钥匙就只是被门挡住，不会白扣分。
        """
        p = self.player
        if p is None or self.keys <= 0:
            return False
        rows = p._rows()
        front = int(math.floor(p.x + p.w + 0.05))
        back = int(math.floor(p.x - 0.05))
        cols = []
        for r in rows:
            for c in (front, back):
                if self.level.at(c, r) == LOCK and c not in cols:
                    cols.append(c)
        if not cols:
            return False
        col = cols[0]
        opened = 0
        for r in range(H):
            if self.level.at(col, r) == LOCK:
                self.level.put(col, r, LOCK_OPEN)
                opened += 1
        self.keys -= 1
        self.score += DOOR_SCORE
        self.message = "用一把钥匙开了锁门（还剩 {} 把）".format(self.keys)
        return opened > 0

    def pickup_coins(self):
        p = self.player
        for r in p._rows():
            for c in p._cols():
                if self.level.at(c, r) == COIN:
                    self.level.put(c, r, EMPTY)
                    self.add_coin(1)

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
        if getattr(p, "star_t", 0.0) > 0.0:
            # 无敌星还没过：这一下不算数，形态和命都不动
            return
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

    def on_cleared(self):
        """通关一关：刷新最高分、解锁下一关并落盘（没设 save_file 就只更新内存）。"""
        self.save, nxt = record_clear(self.save, self.level.name, self.score)
        if self.save_file:
            write_save(self.save, self.save_file)
        if nxt:
            self.message = "通关！已解锁 {}".format(nxt)
        elif self.level.name.startswith("1-"):
            self.message = "世界 1 全部通关！"
        else:
            self.message = "全部关卡通关！"

    def start_level(self):
        """从存档记录的那一关开始（--continue / 直接开跑都走这里）。"""
        name = self.save.get("unlocked")
        if name and level_index(name) > 0:
            lvl = load_level(name)
            self.level = lvl
            self.respawn()
            self.cam = 0.0
            self.message = "从存档继续：{}".format(name)
            return name
        return self.level.name

    def lose_life(self, message=None):
        self.lives -= 1
        if self.lives <= 0:
            self.over = True
            self.message = "游戏结束，按 q 退出"
            return
        self.respawn()
        self.message = message or "掉了一条命，重新开始"
