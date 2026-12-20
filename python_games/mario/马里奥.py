#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
终端马里奥 v0.7.0 —— 纯标准库实现。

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
      1-7 城堡里守着库巴（Z）：踩着它头顶或拿火球砸，打满 5 下才倒下，
      它会隔着距离朝你吐火球（画面下的 b）；它没倒下前旗杆升不起来。
      顶黄色时钟块（T）会掉出时钟，吃到时间 +50 秒；金币满 100 枚自动 1UP。

引擎结构：本文件是唯一入口与游戏循环（Game / 渲染 / 键盘 / 命令行），
物理与关卡解析在同级 核心.py，自检用例在 自检.py（--check 自动加载）。
三者都是纯标准库，拷这三个 .py 文件 + levels/ 就能直接跑。
"""

import sys

from 核心 import *  # noqa: F401,F403  —— 常量、Level、Entity、Player、各类道具与碰撞工具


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
                    if o.kind == "boss":
                        if overlapping(e, o):
                            e.alive = False
                            kill = o.hit()
                            self.score += BOSS_SCORE if kill else BOSS_HIT_SCORE
                            if kill:
                                self.message = "库巴被打倒了！"
                        continue
                    if o.kind == "bossfire":
                        if overlapping(e, o):
                            e.alive = False
                            o.alive = False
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
            elif e.kind == "boss":
                e.update_boss(self.level, dt)
                if e.fire_t <= 0.0:
                    e.fire_t = BOSS_FIRE_CD
                    if e.alive and abs(p.x - e.x) < 18.0:
                        toward = 1 if p.x >= e.x else -1
                        self.entities.append(BossFire(e.x + (e.w - 0.5) / 2, e.y + e.h * 0.45, toward))
            elif e.kind == "bossfire":
                e.update(self.level, dt)
                if e.alive and overlapping(p, e):
                    e.alive = False
                    self.hurt()
                continue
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
            if e.kind == "clock":
                e.alive = False
                self.time_left = min(999.0, self.time_left + CLOCK_TIME)
                self.score += 200
                self.message = "吃到时钟，时间 +50 秒"
                continue
            if e.kind == "boss":
                if stomp:
                    kill = e.hit()
                    self.score += BOSS_SCORE if kill else BOSS_HIT_SCORE
                    p.vy = -11.0
                    if kill:
                        self.message = "库巴被打倒了！"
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
                if self.has_live_boss():
                    # 城堡关的旗杆被库巴压着：它没倒下就不算通关
                    self.message = "先打倒库巴，旗杆才升得起来"
                else:
                    self.cleared = True
                    self.score += int(self.time_left) * 10 + 1000

    def has_live_boss(self):
        return any(e.kind == "boss" and e.alive for e in self.entities)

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
            elif e.kind == "bossfire":
                paint(e.x, e.y, "b", False)
            elif e.kind == "clock":
                paint(e.x, e.y, "c", False)
            elif e.kind == "boss":
                # 库巴两格高：上下各画一格，横向占两列
                paint(e.x, e.y, BOSS, True)
                paint(e.x, e.y + 1, BOSS, True)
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
                line += "   库巴 {}/{}".format(e.hp, BOSS_HP)
                break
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
终端马里奥 v0.7.0  操作说明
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
库巴（Z）       1-7 城堡的关底 Boss，头顶踩一下或火球打一发各扣 1 点血，
                打满 5 下才倒下（+2000 分）；它会来回踱步并朝你吐火球（b），
                火球可以拿自己的火球打掉，也可以跳过去；它没倒下时旗杆升不起来
时钟块（T）     顶一下弹出一只时钟（c），吃到时间 +50 秒，另加 200 分
命数规则        开局 3 条命；金币每攒满 100 枚自动 1UP（命数 +1，计数清零）
目标：踩扁板栗仔、乌龟与鱼、撞问号块拿金币、顶出隐藏砖、吃蘑菇变大、
     吃火焰花变火球形态、用火球远距离打敌人、钻水管抄近路、
     踩升降台跨过深渊、下水游过整关、打倒库巴，抵达旗杆过关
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
    """自检用例放在同级 自检.py 里：--check 行为不变，引擎仍是纯标准库、单入口。"""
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
