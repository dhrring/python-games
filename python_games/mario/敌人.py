# -*- coding: utf-8 -*-
"""各类敌人的行为：板栗仔、乌龟与龟壳、鱼、飞行龟、跳跳板栗仔、食人花、库巴、炮台、锤子兄弟、
岩浆喷口。

常量与碰撞工具在 核心.py，玩家在 玩家.py；本模块只负责敌人自己的轨迹与状态。
"""

from 核心 import *  # noqa: F401,F403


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
            self.phase = 1          # 1 = 普通库巴，2 = 血打空之后的狂暴形态
            self.turned = False     # 这一下是不是刚变身（主循环拿它报一句「变身」）
            self.jump_t = BOSS2_JUMP_CD
        elif kind == "clock":
            self.vx = 1.2
        elif kind == "spiky":
            # 刺壳龟：背上长刺，走得不快；踩上去受伤的是踩它的人，只能火球或龟壳解决
            self.vx = SPIKY_SPEED
            self.w = 0.85
            self.h = 0.9
            self.spiky = True
        elif kind == "hopper":
            # 跳跳板栗仔：一路小跑，隔一会儿自己蹦一下，蹦在半空时踩头照样踩得死
            self.vx = HOPPER_SPEED
            self.hop_cd = HOP_CD
            # 每只的起跳相位错开一点，免得一排跳跳板栗仔像在跳团体操
            self.hop_t = HOP_CD * (0.2 + 0.8 * ((float(x) * 0.11) % 1.0))
        elif kind == "cannon":
            # 炮台：钉在原地不动的炮口，隔一会儿朝玩家方向打一发炮弹；相位错开
            self.w = 1.0
            self.h = 1.0
            self.vx = 0.0
            self.fire_t = CANNON_CD * (0.2 + 0.8 * ((float(x) * 0.13) % 1.0))
        elif kind == "hammer":
            # 锤子兄弟：站在地上慢慢来回走，隔一会儿朝玩家甩一把抛物线飞锤；相位错开
            self.w = 0.85
            self.h = 1.0
            self.vx = HAMMER_SPEED
            self.left_limit = float(x) - HAMMER_PATROL
            self.right_limit = float(x) + HAMMER_PATROL
            self.fire_t = HAMMER_CD * (0.3 + 0.7 * ((float(x) * 0.17) % 1.0))
        elif kind == "jet":
            # 岩浆喷口：钉在地上不动，每隔几秒把一柱岩浆顶到天上再收回去；每口相位错开
            self.w = 1.0
            self.h = 1.0
            self.vx = 0.0
            self.t = JET_CYCLE * ((float(x) * 0.37) % 1.0)
        elif kind == "piranha":
            # 食人花：写在水管顶上那一格，平时整棵缩在管子里，隔一会儿探头喘口气
            self.w = 0.8
            self.h = 0.95
            self.vx = 0.0
            self.vy = 0.0
            self.base_y = float(y)          # 完全探出头时脑袋所在的那一格
            self.drop = self.h * 1.05       # 缩回管子里时整体下移多少
            self.y = self.base_y + self.drop
            self.state = "hidden"
            self.timer = PIRANHA_HIDE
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

    def update_hopper(self, level, dt):
        """跳跳板栗仔：脚一沾地就隔 HOP_CD 秒蹦一下，走速比普通板栗仔快。

        落地之后 Entity.move 会把 vy 归零，这里用「竖直速度基本停了」当作
        「站在地上」，比 on_ground 标志可靠（那个标志只在落地那一下亮）。
        """
        self.hop_t -= dt
        if self.hop_t <= 0.0 and abs(self.vy) < 0.5:
            self.vy = -HOP_VY
            self.hop_t = self.hop_cd
            self.on_ground = False
        self.move(level, dt)

    def update_cannon(self, level, dt, player=None):
        """炮台：原地不动，只推开火倒计时。该开火了就返回炮弹的出生参数。

        返回 (x, y, 方向) 让主循环去造一颗 Ball；不该开火时返回 None。
        玩家离得比 CANNON_RANGE 还远就不打，免得整关一进门就满屏炮弹。
        """
        self.fire_t -= dt
        if self.fire_t > 0.0:
            return None
        self.fire_t = CANNON_CD
        if player is None or abs(player.x - self.x) > CANNON_RANGE:
            return None
        toward = 1 if player.x >= self.x else -1
        bx = self.x + (self.w - 0.5) if toward > 0 else self.x - 0.1
        return (bx, self.y + 0.28, toward)

    def update_hammer_bro(self, level, dt, player=None):
        """锤子兄弟：在自己那一小段地头上来回走，倒计时一到就甩一把飞锤。

        和炮台一样返回飞锤的出生参数 (x, y, 方向) 让主循环去造一把 Hammer；
        不该甩锤时返回 None。玩家离得比 HAMMER_RANGE 还远就不甩。
        """
        self.fire_t -= dt
        if self.vx < 0 and self.x <= self.left_limit:
            self.x = self.left_limit
            self.vx = abs(self.vx)
        elif self.vx > 0 and self.x + self.w >= self.right_limit + self.w:
            self.x = self.right_limit
            self.vx = -abs(self.vx)
        self.move(level, dt)
        if self.fire_t > 0.0:
            return None
        self.fire_t = HAMMER_CD
        if player is None or abs(player.x - self.x) > HAMMER_RANGE:
            return None
        toward = 1 if player.x >= self.x else -1
        hx = self.x + self.w * 0.5 - 0.25
        hy = self.y + 0.05
        return (hx, hy, toward)

    def update_jet(self, level, dt):
        """岩浆喷口：只把周期往前推，喷口本身不动、也不吃重力。"""
        self.t += dt
        self.on_ground = False

    def jet_height(self):
        """当前火柱有多高（格）：0 是缩在喷口里，JET_H 是冲到顶。"""
        t = self.t % JET_CYCLE
        if t < JET_IDLE:
            return 0.0
        t -= JET_IDLE
        if t < JET_RISE:
            return JET_H * (t / JET_RISE)
        t -= JET_RISE
        if t < JET_HOLD:
            return JET_H
        t -= JET_HOLD
        return JET_H * max(0.0, 1.0 - t / JET_FALL)

    def jet_top(self):
        """火柱顶端所在的行（浮点）：喷口那一格往上量当前高度。"""
        return self.y + 1.0 - self.jet_height()

    def hits_player(self, p):
        """火柱这一列上碰到玩家：碰到就是一次受伤（缩回去时这一列是空的）。"""
        if self.jet_height() <= 0.05:
            return False
        top = self.jet_top()
        return (p.x < self.x + 1.0 and self.x < p.x + p.w and
                p.y < self.y + 1.0 and top < p.y + p.h)

    def far_from(self, player):
        """玩家是不是离这根管子足够远（近了食人花就不冒头，免得贴脸偷袭）。"""
        if player is None:
            return True
        gap = abs((player.x + player.w * 0.5) - (self.x + self.w * 0.5))
        return gap >= PIRANHA_SAFE

    @property
    def out(self):
        """是不是已经探出去一半以上：这个高度才画出来、也才算能撞到人。"""
        if self.kind != "piranha":
            return True
        return self.y < self.base_y + self.drop * 0.5

    def update_piranha(self, level, dt, player=None):
        """食人花：缩在管子里歇 PIRANHA_HIDE 秒 → 探出头待 PIRANHA_OUT_T 秒 → 缩回去。

        玩家贴到管口旁边时它就不冒头（计时先囤着），等走开再出来；
        整棵花不吃重力、不左右走，位置只在竖直方向上下那一点点。
        """
        self.t += dt
        if self.state == "hidden":
            self.y = self.base_y + self.drop
            if self.far_from(player):
                self.timer -= dt
            else:
                self.timer = max(self.timer, 0.5)
            if self.timer <= 0.0:
                self.state = "rising"
                self.timer = PIRANHA_RISE
        elif self.state == "rising":
            self.timer -= dt
            if self.timer <= 0.0:
                self.state = "out"
                self.timer = PIRANHA_OUT_T
                self.y = self.base_y
            else:
                frac = 1.0 - self.timer / PIRANHA_RISE
                self.y = self.base_y + self.drop * (1.0 - frac)
        elif self.state == "out":
            self.y = self.base_y
            self.timer -= dt
            if self.timer <= 0.0:
                self.state = "lowering"
                self.timer = PIRANHA_RISE
        else:
            self.timer -= dt
            if self.timer <= 0.0:
                self.state = "hidden"
                self.timer = PIRANHA_HIDE
                self.y = self.base_y + self.drop
            else:
                frac = 1.0 - self.timer / PIRANHA_RISE
                self.y = self.base_y + self.drop * frac
        self.on_ground = False

    def update_boss(self, level, dt):
        """库巴：在自己场地里来回踱步（到边界掉头、撞墙掉头），吐火球的计时往下走。

        第二形态（phase == 2）走得更快，并且每隔 BOSS2_JUMP_CD 秒原地一蹦；
        碰上蹦起来的它也算侧撞，所以变身之后别贴太近。
        """
        self.hit_cd = max(0.0, self.hit_cd - dt)
        self.fire_t -= dt
        if self.vx < 0 and self.x <= self.left_limit:
            self.x = self.left_limit
            self.vx = abs(self.vx)
        elif self.vx > 0 and self.x + self.w >= self.right_limit + self.w:
            self.x = self.right_limit
            self.vx = -abs(self.vx)
        if self.phase == 2:
            self.jump_t -= dt
            if self.jump_t <= 0.0 and self.on_ground and abs(self.vy) < 0.5:
                self.vy = -BOSS2_JUMP
                self.jump_t = BOSS2_JUMP_CD
                self.on_ground = False
        self.move(level, dt)

    def become_rage(self):
        """血打空不再倒下，而是长高半格、走得更快、开始跳、一次吐三颗火球的狂暴形态。"""
        if self.phase == 2:
            return False
        self.phase = 2
        bottom = self.y + self.h
        self.w = BOSS2_W
        self.h = BOSS2_H
        self.y = bottom - self.h          # 脚底下不动，往上长高
        self.hp = BOSS2_HP
        self.vx = BOSS2_SPEED if self.vx >= 0 else -BOSS2_SPEED
        self.left_limit -= 1.0            # 狂暴之后场地也挪宽一点，逼着玩家多躲两下
        self.right_limit += 1.0
        self.hit_cd = 1.2                 # 变身那一下给玩家一点喘息，别立刻连扣
        self.fire_t = BOSS2_FIRE_CD * 0.6
        self.jump_t = BOSS2_JUMP_CD
        self.turned = True
        return True

    def hit(self):
        """挨一下：扣 1 点血、进入短暂无敌。

        第一形态血打空不算打倒，而是变身成第二形态（返回 False）；
        第二形态血打空才算真正打倒（返回 True）。
        """
        if self.hit_cd > 0.0 or not self.alive:
            return False
        self.hit_cd = BOSS2_HIT_CD if self.phase == 2 else BOSS_HIT_CD
        self.hp -= 1
        if self.hp > 0:
            return False
        if self.phase == 1:
            self.become_rage()
            return False
        self.alive = False
        return True
