# -*- coding: utf-8 -*-
"""每帧的游戏循环：实体推进与碰撞、旗杆判定、画面网格与 HUD。

GameLoop 只提供方法，状态全部来自 GameBase（马里奥.py 里二者组合成 Game）。
"""

import math

from 核心 import *  # noqa: F401,F403
from 敌人 import *  # noqa: F401,F403
from 玩家 import *  # noqa: F401,F403
from 物件 import *  # noqa: F401,F403


class GameLoop:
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
                    if o.kind == "boss":
                        if overlapping(e, o):
                            e.alive = False
                            self.boss_hit(o)
                        continue
                    if o.kind == "bossfire":
                        if overlapping(e, o):
                            e.alive = False
                            o.alive = False
                        continue
                    if o.kind == "ball":
                        # 火球对撞炮弹：两边一起炸，炮弹算 50 分
                        if overlapping(e, o):
                            e.alive = False
                            o.alive = False
                            self.score += BALL_SCORE
                        continue
                    if o.kind == "cannon":
                        # 火球端掉炮台：整座炮口炸掉，200 分
                        if overlapping(e, o):
                            e.alive = False
                            o.alive = False
                            self.score += CANNON_SCORE
                        continue
                    if o.kind == "hammerproj":
                        # 火球打掉飞锤：两边一起碎，飞锤算 50 分
                        if overlapping(e, o):
                            e.alive = False
                            o.alive = False
                            self.score += HAMMER_HIT_SCORE
                        continue
                    if o.kind == "hammer":
                        # 火球打中锤子兄弟：整只端掉，200 分
                        if overlapping(e, o):
                            e.alive = False
                            o.alive = False
                            self.score += HAMMER_SCORE
                        continue
                    if o.kind == "piranha" and not o.out:
                        continue     # 还缩在管子里，火球打不着
                    if o.kind not in ("goomba", "koopa", "cheep", "para", "spiky", "hopper",
                                      "piranha"):
                        continue
                    if overlapping(e, o):
                        e.alive = False
                        o.alive = False
                        self.score += 100
                        break
                continue
            if e.kind == "star":
                e.update(self.level, dt)
                if not e.alive:
                    continue
                if overlapping(p, e):
                    e.alive = False
                    p.star_t = STAR_TIME
                    self.score += STAR_SCORE
                    self.message = "吃到无敌星！{} 秒内碰谁谁倒".format(int(STAR_TIME))
                continue
            if e.kind == "cheep":
                e.update_cheep(self.level, dt)
            elif e.kind == "hopper":
                e.update_hopper(self.level, dt)
            elif e.kind == "piranha":
                e.update_piranha(self.level, dt, p)
            elif e.kind == "para":
                e.update_para(self.level, dt)
            elif e.kind == "boss":
                e.update_boss(self.level, dt)
                if e.fire_t <= 0.0:
                    if getattr(e, "phase", 1) == 2:
                        # 狂暴形态一次吐三颗：上中下一条扇形，跳过去也容易挨着
                        e.fire_t = BOSS2_FIRE_CD
                        if e.alive and abs(p.x - e.x) < 18.0:
                            toward = 1 if p.x >= e.x else -1
                            bx = e.x + (e.w - 0.5) / 2
                            by = e.y + e.h * 0.45
                            for dv in (-4.2, -2.0, 0.6):
                                self.entities.append(BossFire(bx, by, toward, dv))
                    else:
                        e.fire_t = BOSS_FIRE_CD
                        if e.alive and abs(p.x - e.x) < 18.0:
                            toward = 1 if p.x >= e.x else -1
                            self.entities.append(
                                BossFire(e.x + (e.w - 0.5) / 2, e.y + e.h * 0.45, toward))
            elif e.kind == "bossfire":
                e.update(self.level, dt)
                if e.alive and overlapping(p, e):
                    e.alive = False
                    self.hurt()
                continue
            elif e.kind == "cannon":
                shot = e.update_cannon(self.level, dt, p)
                if shot is not None:
                    self.entities.append(Ball(shot[0], shot[1], shot[2]))
            elif e.kind == "hammer":
                shot = e.update_hammer_bro(self.level, dt, p)
                if shot is not None:
                    self.entities.append(Hammer(shot[0], shot[1], shot[2]))
            elif e.kind == "hammerproj":
                e.update(self.level, dt)
                if e.alive and overlapping(p, e):
                    e.alive = False
                    if p.star_t > 0.0:
                        # 无敌星状态下飞锤砸不动人，碎掉的是锤子
                        self.score += HAMMER_HIT_SCORE
                    else:
                        self.hurt()
                continue
            elif e.kind == "ball":
                e.update(self.level, dt)
                if e.alive and overlapping(p, e):
                    e.alive = False
                    if p.star_t > 0.0:
                        # 无敌星状态下炮弹也撞不动人，炸掉的反而是炮弹
                        self.score += BALL_SCORE
                    else:
                        self.hurt()
                continue
            elif e.kind == "jet":
                # 岩浆喷口：喷起来的这一柱是死区，碰到就受伤；它自己不会被火球打掉
                e.update_jet(self.level, dt)
                if e.hits_player(p):
                    self.hurt()
                continue
            else:
                e.move(self.level, dt)
            if e.kind == "koopa" and e.state == "slide":
                for o in self.entities:
                    if o is e or not o.alive or o.kind not in ("goomba", "spiky", "hopper",
                                                              "piranha", "cannon", "hammer"):
                        continue
                    if o.kind == "piranha" and not o.out:
                        continue
                    if overlapping(e, o):
                        o.alive = False
                        self.score += 100
            if e.kind == "piranha" and not e.out:
                continue     # 缩在管子里那半秒不参与碰撞，免得凭空把人撞掉一条命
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
            if e.kind == "clock":
                e.alive = False
                self.time_left = min(999.0, self.time_left + CLOCK_TIME)
                self.score += 200
                self.message = "吃到时钟，时间 +50 秒"
                continue
            if p.star_t > 0.0 and e.kind in ("goomba", "koopa", "cheep", "para", "spiky", "hopper",
                                            "piranha", "cannon", "hammer"):
                # 无敌星还没过：不管从哪边撞上，倒下的都是对方
                e.alive = False
                self.score += STAR_KILL
                continue
            if e.kind == "boss":
                if stomp or p.star_t > 0.0:
                    self.boss_hit(e)
                    p.vy = -11.0
                else:
                    self.hurt()
                continue
            if e.kind == "cannon":
                # 炮台是铁疙瘩：踩头能端掉（+200 分），从侧面撞上就是自己受伤
                if stomp:
                    e.alive = False
                    self.score += CANNON_SCORE
                    p.vy = -9.0
                else:
                    self.hurt()
                continue
            if e.kind == "hammer":
                # 锤子兄弟跟普通小怪一样：踩头端掉（+200 分），侧面撞上就是自己受伤
                if stomp:
                    e.alive = False
                    self.score += HAMMER_SCORE
                    p.vy = -9.0
                else:
                    self.hurt()
                continue
            if e.kind == "para":
                if stomp:
                    e.become_walker()
                    # 踩完把脚放到这只新乌龟头顶，免得下一帧还嵌在一起被判成侧撞
                    p.y = e.y - p.h - 1e-6
                    self.score += 100
                    p.vy = -9.0
                    self.message = "踩掉飞行龟的翅膀"
                else:
                    self.hurt()
                continue
            if e.kind == "cheep":
                if stomp:
                    e.alive = False
                    self.score += 100
                    p.vy = -9.0
                else:
                    self.hurt()
                continue
            if e.kind == "spiky":
                # 背上全是刺：从哪边碰上都只有自己受伤，踩是踩不死的
                self.hurt()
                continue
            if e.kind == "piranha":
                # 花头上没地方下脚：从上面落下也照样是咬你一口
                self.hurt()
                continue
            if e.kind == "goomba" or e.kind == "hopper":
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

    def foot_crumbles(self):
        """踩着会碎的砖：把脚下那几格标记成「裂开中」。"""
        p = self.player
        if not p.on_ground or not self.crumbles:
            return
        row = int(math.floor(p.y + p.h + 0.05))
        for c in p._cols():
            if self.level.at(c, row) != CRUMBLE:
                continue
            for cr in self.crumbles:
                if cr.row == row and cr.col == c:
                    cr.touch()
                    break

    def handle_crumbles(self, dt):
        for cr in self.crumbles:
            cr.update(self, dt)

    def step(self, keys, dt=DT):
        if self.over or self.cleared:
            return
        self.frame += 1
        p = self.player
        for lift in self.lifts:
            lift.tick(dt)
        for mv in self.movers:
            mv.tick(dt)
        p.update(self, keys, dt)
        self.push_cd = max(0.0, getattr(self, "push_cd", 0.0) - dt)
        self.push_stones(keys)
        self.stone_gravity()
        if not self.dive_into_water(keys):
            if p.on_ground and ("s" in keys or "S" in keys):
                self.try_warp()
        if "f" in keys or "F" in keys:
            self.throw_fireball()
        self.pickup_keys()
        self.try_doors()
        self.handle_entities(dt)
        self.foot_crumbles()
        self.handle_crumbles(dt)
        if hasattr(self, "power_tick"):
            self.power_tick(dt)
        self.pickup_coins()
        self.time_left = max(0.0, self.time_left - dt)
        if self.time_left <= 0.0:
            self.lose_life()
        p = self.player
        if p.y > H + 1:
            self.lose_life()
            p = self.player
        if self.lava_touch():
            # 岩浆不实心，碰一下就当场掉命；掉命之后人回到出生点，这一帧就到这里
            self.lose_life("掉进岩浆里了")
            p = self.player
        limit = max(0.0, self.level.width - W)
        if self.scroll_speed > 0.0:
            # 强制卷轴：屏幕自己往右推，推到关底就停住不再加码
            self.scroll_x = min(self.scroll_x + self.scroll_speed * dt, limit)
        self.cam = clamp(max(p.x - W * 0.4, getattr(self, "scroll_x", 0.0)), 0.0, limit)
        if self.scroll_speed > 0.0 and p.x + p.w * 0.5 < self.cam:
            # 跑得比卷轴慢，被左侧的卷轴追上来挤出画面：这一下照样算掉一条命
            self.lose_life("被卷轴挤出了画面左边缘")
            return
        if self.level.flag:
            if p.x + p.w >= self.level.flag[0] + 0.05:
                if self.has_live_boss():
                    # 城堡关的旗杆被库巴压着：它没倒下就不算通关
                    self.message = "先打倒库巴，旗杆才升得起来"
                else:
                    self.cleared = True
                    self.score += int(self.time_left) * 10 + 1000
                    self.on_cleared()

    def has_live_boss(self):
        return any(e.kind == "boss" and e.alive for e in self.entities)

    def boss_hit(self, e):
        """打中库巴一下：扣血 / 变身 / 打倒，分数与提示按当前形态结算。

        第一形态血打空不算打倒，而是当场变成狂暴形态（第二形态）；
        第二形态血打空才是真的打倒，旗杆这一关才升得起来。
        """
        kill = e.hit()
        if kill:
            self.score += BOSS2_SCORE if getattr(e, "phase", 1) == 2 else BOSS_SCORE
            self.message = "库巴被打倒了！"
        elif getattr(e, "turned", False):
            e.turned = False
            self.score += BOSS_HIT_SCORE
            self.message = "库巴变身为狂暴形态！血条重来一次"
        else:
            self.score += BOSS2_HIT_SCORE if getattr(e, "phase", 1) == 2 else BOSS_HIT_SCORE
        return kill

    def visible(self):
        gx = int(self.cam)
        grid = []
        power = bool(getattr(self.level, "power_on", False))
        for r in range(H):
            row = []
            for c in range(W):
                ch = self.level.at(gx + c, r)
                if ch == POLE:
                    ch = PIPE
                elif ch == HIDDEN:
                    ch = EMPTY
                elif ch == GATE and power:
                    # 通电的虚线砖画成亮白实心块，一眼能看出「现在踩得住」
                    ch = GATE_ON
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

        for mv in self.movers:
            row = int(math.floor(mv.y))
            col = int(math.floor(mv.x)) - gx
            for k in range(int(round(mv.w))):
                if 0 <= row < H and 0 <= col + k < W:
                    grid[row][col + k] = MOVER

        for cr in getattr(self, "crumbles", []):
            # 正在裂的砖画成红色的 x，塌掉的那一格地形里已经是空的
            if cr.cracks() and 0 <= cr.row < H and 0 <= cr.col - gx < W:
                grid[cr.row][cr.col - gx] = CRUMBLE_CRACK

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
            elif e.kind == "para":
                paint(e.x, e.y, PARA, True)
            elif e.kind == "spiky":
                paint(e.x, e.y, SPIKY, True)
            elif e.kind == "hopper":
                paint(e.x, e.y, HOPPER, True)
            elif e.kind == "piranha":
                # 缩在管子里就不画，探出头来才看得见那一朵红花
                if e.out:
                    paint(e.x, e.y, PIRANHA, True)
            elif e.kind == "star":
                paint(e.x, e.y, "*", False)
            elif e.kind == "fire":
                paint(e.x, e.y, "@", False)
            elif e.kind == "bossfire":
                paint(e.x, e.y, "b", False)
            elif e.kind == "clock":
                paint(e.x, e.y, "c", False)
            elif e.kind == "boss":
                # 库巴两格高（狂暴形态两格半）：按当前身高逐行画，横向占两列
                for k in range(max(1, int(round(e.h)))):
                    paint(e.x, e.y + k, BOSS, True)
            elif e.kind == "cannon":
                paint(e.x, e.y, CANNON, False)
            elif e.kind == "ball":
                paint(e.x, e.y, BALL, False)
            elif e.kind == "hammer":
                paint(e.x, e.y, HAMMER_BRO, True)
            elif e.kind == "hammerproj":
                paint(e.x, e.y, HAMMER, False)
            elif e.kind == "jet":
                # 喷口一直画在那一格上；火柱按当前高度从喷口往上铺一格一格的岩浆
                paint(e.x, e.y, JET, False)
                h = e.jet_height()
                if h > 0.05:
                    top = int(math.floor(e.jet_top()))
                    for r in range(top, int(math.floor(e.y)) + 1):
                        paint(e.x, float(r), LAVA, False)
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
        line = "分数 {:06d}   金币 x{:02d}   世界 {}   时间 {:03d}   命 x{}   形态 {}".format(
            self.score, self.coins, self.level.name, int(self.time_left), self.lives, form)
        for e in self.entities:
            if e.kind == "boss" and e.alive:
                if getattr(e, "phase", 1) == 2:
                    line += "   库巴·狂暴 {}/{}".format(e.hp, BOSS2_HP)
                else:
                    line += "   库巴 {}/{}".format(e.hp, BOSS_HP)
                break
        best = int(getattr(self, "save", {}).get("best", 0) or 0)
        if best > 0:
            line += "   最高 {:06d}".format(best)
        if getattr(p, "star_t", 0.0) > 0.0:
            line += "   无敌 {:.1f}s".format(p.star_t)
        if getattr(self, "scroll_speed", 0.0) > 0.0:
            # 强制卷轴关：告诉玩家推屏速度，贴到左边缘就提醒一句
            line += "   卷轴 {:.1f} 格/秒".format(self.scroll_speed)
            if p.x - self.cam < 8.0:
                line += " 逼近!"
        if getattr(self, "power_t", 0.0) > 0.0:
            # 闸门通电中：倒计时写在 HUD 上，跑桥的时候知道还剩几秒
            line += "   闸门通 {:0.1f}s".format(self.power_t)
        if getattr(self.level, "key_total", 0) > 0:
            # 有钥匙的关卡：把「手里几把」写在 HUD 上，开门前先看清楚
            line += "   钥匙 x{}".format(int(getattr(self, "keys", 0)))
        return line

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
