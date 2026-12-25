# -*- coding: utf-8 -*-
"""
终端马里奥 v0.12.0 —— 纯标准库实现。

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
      （约 7.6 格高），借它摸高台、或老一口气飞过深坑；小怪踩上去不会被弹。
      跳跳板栗仔（J）一路小跑、每 1.5 秒自己往上蹦一下，蹦在半空照样能踩头踩死。
      1-9 打完旗杆就解锁世界 2 第一关 2-1 星尘浮桥，2-1 解锁 2-2 断桥工坊，
      2-2 再解锁 2-3 弹簧高塔（也可 --level 2-1 / 2-2 / 2-3 直接进）。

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
                 record_clear)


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
终端马里奥 v0.12.0  操作说明
--------------------------
/a / d          左右移动
/aAdDwWqSs fF 输入
""".strip()


def run_game(level_name=None, use_save=True):
    pass
