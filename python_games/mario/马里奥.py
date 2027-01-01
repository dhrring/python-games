# -*- coding: utf-8 -*-
"""
终端马里奥 v0.19.0 —— 纯标准库实现。

用法：
    python3 马里奥.py              进入游戏
    python3 马里奥.py --check      跑自检
    python3 马里奥.py --continue   从存档记录的那一关接着玩
    python3 马里奥.py --reset-save 清掉存档（回到 1-1）
    python3 马里奥.py --demo 300   无交互跑 300 帧，打印状态
    python3 马里奥.py --help       看操作说明

操作：a / d 左右移动，按住 Shift（即输入大写 A / D）奔跑，空格或 w 跳跃，
      s 站在亮绿色水管上钻入（传送），f 发射火球（需先吃火焰花），q 退出。
      升降台会自动上下往复，站上去就会被带着走，可在上面起跳换台。
      掉进蓝色水格会切到游泳状态：速度变慢、下沉变缓，连按空格 / w
      蹬水往上浮；水面上的空气区照常跳跃。鱼（> ）在水里上下起伏游动。
      1-7 城堡里守着库巴（Z）：踩着它头顶或拿火球砸，打满 5 下才倒下，
      它会隔着距离朝你吐火球（画面下的 b）；它没倒下前旗杆升不起来。
      横移台（一排 -）沿固定的一行左右往复，站上去会被带着横着走；
      飞行龟（^）在空中起伏巡游，踩头只会踩掉翅膀，落地就变普通乌龟。
      顶黄色时钟块（T）会掉出时钟，吃到时间 +50 秒；金币满 100 枚自动 1UP。
      刺壳龟（S）背上一圈刺：踩上去受伤的是你自己，只能拿火球打或用滑行
      龟壳撞；通关一关会把解锁进度写进 save.json，下次 --continue 接着玩。
      星星块（V）顶一下会弹出一颗无敌星（*），它自己在地上左右弹跳，吃到
      之后 4.5 秒无敌：碰谁谁倒、自己不掉血，HUD 上有倒计时。
      会碎的砖（C）踩上去就裂成红色 x，0.7 秒后塌掉、再过 3.2 秒自己长回来：
      塌了那一格就不再实心，站在上面的人和敌人都往下掉。
      弹簧踏板（Y）跟地面齐平：跑着经过、或者从上面摔下来都会被弹到半空
      （约 7.6 格高），借它摸高台、或者一口气飞过深坑；小怪踩上去不会被弹。
      跳跳板栗仔（J）一路小跑、每 1.5 秒自己往上蹦一下，蹦在半空照样能踩头踩死。
      冰面（I）照样站得住，但摩擦力只剩一成多：松开方向键会一路滑出去，
      起步和变向也慢半拍，冰上想停住得提前松手。
      食人花（p）蹲在水管口上，平时缩在管子里，隔一会儿探头；花头踩不得，
      碰一下就是自己受伤，只能拿火球打、带无敌星撞或者用滑行龟壳撞。
      岩浆（L）是橙红色的死地：不实心也踩不住，碰一下当场掉一条命。
      强制卷轴（关卡写了 scroll 3.4）时画面会自己往右推，镜头不再只跟着你走：
      发呆约 7 秒就被左边缘追上掉命，得一直往前跑才甩得开，HUD 上有速度与「逼近!」提示。
      电源闸门（虚线砖 D + 开关块 Q）：虚线砖平时是空的，踩不住也挡不住炮弹；
      从下面顶一下 M 形的开关块，全场虚线砖通电 8 秒变成亮白实心块，能当桥走、
      也能挡炮弹，时间一到自动断电（旧关卡一格虚线砖都没有，等于没有这套）。
      炮台（t）钉在地上，你进到 16 格以内它就朝你打一发炮弹（0）：炮弹水平直飞、
      不吃重力、撞墙就炸，跳过去躲、拿火球打掉、或者踩上炮口把它端掉。
      钥匙（k）是黄色小件，走上去就捡（+200 分）；锁门（N）是一整列实心铁栅，
      身上有钥匙时贴上去就消耗一把、把这整列门打开（变成半开的 n，之后谁都能过）；
      没钥匙只是被门挡住。掉命重开、换关之后钥匙与门全部退回原样。
      锤子兄弟（A）站在地上来回走，你进到 11 格以内它就每 2.4 秒甩一把飞锤（y）：
      飞锤先往上抛 0.9 格再砸下来，落地就碎。踩头、火球、无敌星、滑行龟壳都能解决它。
      1-9 打完旗杆就解锁世界 2 第一关 2-1 星尘浮桥，2-1 解锁 2-2 断桥工坊，
      2-2 再解锁 2-3 弹簧高塔，2-3 再解锁 2-4 冰封花圃，2-4 再解锁 2-5 熔岩奔逃，
      石柱（&）是一根两格高的石头，站在地上朝它走就能把它整根推走一格：
      推一格歇 0.08 秒，推得动的前提是目标那两格全空（有墙、岩浆、水就推不动）；
      悬空的那根石柱会自己往下掉，砸到小怪直接碾倒（+200 分一只），掉进岩浆里熔掉，
      你正好站在它下面的话它压在你头顶停住、不会砸人。掉命重开时所有石柱摆回原位。
      岩浆喷口（j）钉在地上，按「歇 2.2 秒 / 升 0.5 秒 / 停 1.1 秒 / 缩 0.5 秒」的节奏
      把一根 7 格高的火柱喷出来：火柱在的时候那一整列都是死区，碰到掉一条命；
      它缩回去的时候那一格照常能走。火柱打不掉（火球、龟壳穿过去都不算数），只能等它歇。
      传送带（[ 向左 / ] 向右）跟地面一样实心，站上去每帧被皮带横着拖 2.2 格/秒：
      顺着跑是 5.5+2.2，逆着跑只剩 5.5-2.2，逆流带得提前按住 Shift 才不被打回原地；
      架在岩浆上方的皮带桥更有用——站上去什么都不用按，它自己把你送到对岸。
      库巴从这一版起是两段血：第一形态 5 点血打空它不倒，而是「变身狂暴」——
      长高半格、走速 1.4→2.4、每 2 秒原地蹦一次、每 1.8 秒朝你吐三颗扇形火球，
      血条重来一遍（3 点血），再打空才算真的打倒（+5000 分，HUD 写「库巴·狂暴」）。
      藤蔓（v）不实心、能直接穿过去，身上压到藤条格就抓住：w / W 往上爬（3.2 格/秒）、
      s 往下缩、什么都不按就挂在原处不掉；只有空格是「蹬出去跳」，会顺手往面朝的方向甩出去。
      2-6 再解锁 2-7 锁厅回廊，2-7 再解锁 2-8 推石火廊，2-8 再解锁 2-9 熔炉终端，
      打完 2-9 就开世界 3，接上 3-1 藤蔓石窟
      （也可 --level 2-1 / … / 2-9 / 3-1 直接进）。

引擎结构：本文件是唯一入口，Game 由 游戏.py（GameBase，状态与关卡切换）与
游戏循环.py（GameLoop，每帧推进与渲染）组合而成；常量与关卡解析在 核心.py，
敌人 / 玩家 / 物件 分别在 敌人.py、玩家.py、物件.py，自检用例在 自检.py。
全部纯标准库，拷这些 .py 文件 + levels/ 就能直接跑。
"""

import sys

from 核心 import *  # noqa: F401,F403
from 敌人 import *  # noqa: F401,F403
from 玩家 import *  # noqa: F401,F403
from 物件 import *  # noqa: F401,F403
from 游戏 import GameBase
from 游戏循环 import GameLoop
from 存档 import (SAVE_PATH, SAVE_VERSION, default_save, load_save, write_save,
                 record_clear, next_level, level_name)


class Game(GameBase, GameLoop):
    """两半拼起来就是 v0.7.0 那个 Game：状态在 GameBase，循环在 GameLoop。"""

    pass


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
终端马里奥 v0.19.0  操作说明
--------------------------
a / d          左右移动
A / D          按住 Shift 输入大写，即奔跑
空格 或 w      跳跃（按住可连跳）；在水里则是一次「蹬水」，把身体往上送
s              站在亮绿色水管（U）顶上时按下，钻进去传送
f              发射火球（要先吃到火焰花，间隔 0.35 秒一发）
q              退出
升降台          绿色横条，会自动上下往复；踩上去就会跟着走，
                从下方跳上来可以穿过台面，只在落下时被接住
横移台          一排「-」的薄板，沿固定的一行左右往复，站上去会被带着
                横着走，到两头折返；同样只在落下时被接住却不会卡住横向
水（~）        蓝色水格，进去就切换成游泳：走路变慢、下沉很缓，
                连按空格 / w 能一格格往上浮；游出水面立刻恢复正常
鱼（> ）       在水里左右巡游 + 上下起伏，踩头或火球都能干掉
飞行龟（^）     在空中左右巡游 + 上下起伏，踩头只踩掉翅膀（+100 分），
                它落地就变成一只普通乌龟；侧面撞上受伤，火球能直接打掉
入水口          1-5 最后一道深渊的水塘，落进去会直接潜到 1-6 水下废墟
库巴（Z）       1-7 / 2-9 的关底 Boss，是「两段血」：第一形态 5 点血（+200 分/下），
                头顶踩一下或火球打一发各扣 1 点；打空之后它不倒，而是当场「变身狂暴」——
                个头从 2.0 格长到 2.6 格、走速 1.4→2.4 格/秒、每 2 秒原地蹦一次、
                每 1.8 秒朝你吐三颗扇形火球（初速分别是往上偏 4.2 / 2.0 和往下偏 0.6），
                血条重来一遍 3 点血（+300 分/下），再打空才真的倒下（+5000 分），
                HUD 从「库巴 5/5」变成「库巴·狂暴 3/3」；它没倒下时旗杆升不起来
藤蔓（v）       洞窟里从岩顶垂下来的藤条：不实心、能直接穿过去，身上压到藤条格就抓住；
                w / W 往上爬（3.2 格/秒）、s 往下缩，松开就挂在原处不掉；
                只有空格是「蹬出去跳」（比地面跳矮一点，顺手往面朝方向甩出去）；
                水里不抓藤，踩在藤上不算落地——藤蔓石窟（3-1）里靠它上下岩架
传送带（[ ]）   跟地面一样实心，站上去每帧被皮带横着拖 2.2 格/秒：
                「]」向右送（顺着跑 5.5+2.2，飞快）、「[」向左送（逆着跑只剩 3.3，得按住 Shift）；
                站着不动也会被拖着走，在空中不算数；掉命重开时人回出生点，皮带照转
刺壳龟（S）     背上长刺，踩上去只会自己受伤；拿火球打或用滑行龟壳撞才死
星星块（V）     顶一下弹出无敌星（*）：它自己左右弹跳，吃到后 4.5 秒无敌，
                碰谁谁倒（+100 分一只）、自己不掉血，HUD 上有「无敌 x.xs」倒计时
碎砖（C）       踩上去就裂（画面变红色 x），0.7 秒后塌掉、3.2 秒后长回来；
                塌掉的那一格不再实心，站在上面的你和敌人都会掉下去——
                断桥关（2-2）里别停在桥上，跑起来一口气冲过去
弹簧（Y）       跟地面齐平的弹跳板：跑着经过、或从上面摔下来都会被弹起
                约 7.6 格高，比助跑跳还高一截；小怪踩上去不会被弹
                弹簧高塔（2-3）里靠它摸高台、飞过两道 8 格宽的深坑
跳跳板栗仔（J） 一路小跑、每 1.5 秒自己蹦一下（约 1.4 格高），速度比板栗仔
                快一点；蹦在半空时照样能踩头踩死，侧撞照常受伤
冰面（I）       浅蓝色的冰，照样站得住，但摩擦力只剩一成多：松开方向键会一路
                滑出去（比实地多滑两三格），起步与变向也慢半拍——
                冰封花圃（2-4）里想在坑边停住，得提前松手
食人花（p）     蹲在水管口上：缩在管子里休息 1.8 秒、探出头待 1.5 秒再缩回去；
                花头踩不得（从上面落下也照样掉命），只能拿火球打（+100 分）、
                带无敌星撞，或用滑行龟壳撞；你贴到管口 1.7 格以内它就不冒头
                过这种水管要看时机：花缩回去的时候提前两个格子起跳
时钟块（T）     顶一下弹出一只时钟（c），吃到时间 +50 秒，另加 200 分
岩浆（L）       橙红色的岩浆，不实心也踩不住：碰一下当场掉一条命（提示「掉进岩浆里了」），
                比深坑干脆——掉坑是先掉出画面，岩浆是一碰到就结算
强制卷轴        关卡写了 scroll 时画面自己往右推（2-5 是 3.4 格/秒）：镜头不再只跟着你，
                发呆、慢走约 7 秒就会被左边缘追上，掉一条命并回出生点重来；
                按住 Shift 跑（8.8 格/秒）或正常走（5.5 格/秒）都比它快，
                HUD 上写着卷轴速度，贴边时会多一句「逼近!」
电源闸门        虚线砖（D，暗灰虚格）平时是空的：踩不住、挡不住炮弹；
                从下面顶一下开关块（Q，洋红方块），全场虚线砖通电 8 秒，
                这 8 秒里变成亮白实心块（H）：能踩着过桥、也能把炮弹挡下来；
                时间一到自动断电，块还在、还能再顶一次续上，HUD 上有「闸门通 x.xs」
炮台（t）       钉在地上不动的铁炮口：你进到 16 格以内它就朝你打一发炮弹（0），
                炮弹水平直飞、不吃重力、撞墙就炸；跳过去躲、拿火球打掉（+50 分）、
                或者踩上炮口把炮台端掉（+200 分）；侧撞炮台是自己受伤
钥匙（k）       黄色小件，走上去就自动捡起（+200 分），HUD 上写「钥匙 x几」
锁门（N）       一整列实心铁栅（5-12 行封死，跳不过去）：没钥匙就被挡住，不掉命不扣分；
                身上有钥匙时贴着门走一步，消耗一把把整列门打开（+100 分，变成半开的 n），
                掉命重开 / 换关之后钥匙与门全部退回原样，钥匙不跨关带走
锤子兄弟（A）   站在地上来回慢走（出生点左右各 2.5 格），你进 11 格以内它就每 2.4 秒
                甩一把飞锤（y）：抛物线先抛起约 0.9 格再砸下来，落地就碎、不会弹；
                踩头（+200 分）、火球、无敌星、滑行龟壳都能解决它，侧撞是自己受伤，
                火球还能把半空的飞锤打掉（+50 分）
石柱（&）       一根两格高的石头，站在地上朝它走一步就整根推走一格（推一格歇 0.08 秒）：
                目标那两格全空才推得动，撞上墙 / 岩浆 / 水就推不动、人也跟着被挡住；
                悬空的石柱会自己往下掉，砸到小怪就碾倒（+200 分），掉进岩浆里熔掉，
                人正好在下面的话它压住不动、不砸人；掉命重开时石柱全部摆回原位
岩浆喷口（j）   钉在地上的喷口，按「歇 2.2s / 升 0.5s / 停 1.1s / 缩 0.5s」的节奏喷出一柱
                7 格高的火柱：火柱在的那一整列都是死区，碰到掉一条命；缩回去时能走；
                火柱打不掉，火球与龟壳穿过去都不算数，只能掐着「歇」的那两秒冲过去
命数规则        开局 3 条命；金币每攒满 100 枚自动 1UP（命数 +1，计数清零）
存档（save.json）通关一关就记下最高分与解锁的下一关，下次 --continue 接着玩；
                 --reset-save 清档重回 1-1，进度坏了会自动退回默认值
目标：踩扁板栗仔、乌龟与鱼、撞问号块拿金币、顶出隐藏砖、吃蘑菇变大、
     吃火焰花变火球形态、用火球远距离打敌人、钻水管抄近路、
     踩升降台跨过深渊、下水游过整关、打倒库巴、
     踩着横移台渡过 1-8 的四道深渊，绕开刺壳龟打完 1-9 尖刺回廊，抵达旗杆过关，
     再拿无敌星硬闯 2-1 星尘浮桥的三道浮桥与混编小怪，
     跑过 2-2 断桥工坊的三座碎砖断桥，在 2-3 弹簧高塔踩着一串弹簧飞过两道深坑，
     最后在 2-4 冰封花圃踩着冰面滑过两道坑、绕开四朵食人花，
     再到 2-5 熔岩奔逃：在卷轴背后推着的一路助跑里跳过三道岩浆坑，跑到 138 列旗杆，
     再到 2-6 断电工坊：顶开电源闸门踩着虚线桥过两道深坑、躲开三座炮台的炮弹，跑到 132 列旗杆，
     再到 2-7 锁厅回廊：捡齐三把钥匙开三道锁门，在两道深坑与两只锤子兄弟的飞锤之间一路跑到 152 列旗杆，
     再进 2-8 推石火廊：把四根两格高的石柱推进两段矮走廊、推着当掩体挡炮弹，
     掐着四口岩浆喷口的「歇」那两秒冲过去，跑到 160 列旗杆；
     最后是终局关 2-9 熔炉终端：顺着传送带长廊跑起来、在逆流带上硬顶回去，
     踩着岩浆上方的皮带桥什么都不按就飘到对岸，躲开两口喷口与锤子兄弟，
     把库巴从第一形态打到狂暴形态再彻底打倒，跑到 166 列旗杆；
     最后进世界 3 的 3-1 藤蔓石窟：抓住 20 / 56 / 78 / 108 列垂下来的藤往上爬，
     在洞顶的岩架上横着走过去抄近路，再顺着藤滑下来，跑到 142 列旗杆
""".strip()


def run_game(level_name=None, use_save=True):
    save = load_save() if use_save else default_save()
    start = level_name or save.get("unlocked") or "1-1"
    game = Game(load_level(start), save=save)
    if use_save:
        game.save_file = SAVE_PATH
    if level_name is None:
        game.start_level()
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
                sys.stdout.write("\n{}  得分 {}，按 q 退出\x1b[K".format(
                    game.message or "通关！", game.score))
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
    print("离开游戏，得分 {}，最高 {}".format(game.score, game.save.get("best", 0)))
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
    if "--reset-save" in argv:
        try:
            os.remove(SAVE_PATH)
            print("存档已清除，下次从 1-1 开始")
        except OSError:
            print("本来就没有存档，下次从 1-1 开始")
        return 0
    cont = "--continue" in argv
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
    return run_game(None if cont else name)


if __name__ == "__main__":
    sys.exit(main())
