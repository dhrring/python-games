# -*- coding: utf-8 -*-
"""核心常量与数据结构：屏幕尺寸、物理参数、关卡字符解析、瓦片存取、实体与飞行物。

纯标准库；只依赖 math。游戏主循环在 马里奥.py，玩家在 玩家.py，
敌人与机关的具体行为在 游戏.py，存档在 存档.py。

关卡字符表（写 levels/*.spec 用，空格 = 空气）：
  # 地面 / 岩壁      B 硬砖            ? 问号块（出金币）    X 多金币砖
  | 水管            = 悬空平台        o 金币               l 旗杆
  F 旗子            P 水管口          ! 蘑菇块              G 板栗仔
  K 库巴            U 1UP 蘑菇块      h 隐藏砖（顶一下才现身）
  * 火焰花          ~ 水              > 右向横移台        < 左向横移台
  Z 升降台（上下）    T 时钟块          ^ 弹簧踏板            S 刺壳龟
  V 无敌星块        C 碎砖            Y 岩浆                J 跳跳板栗仔
  I 食人花          p 卷轴区左端        L 卷轴区右端        D 电源闸门
  Q 电源开关块      t 炮台            0 炮弹                y 飞锤
  N 钥匙孔          n 钥匙            k 锁门                A 锤子兄弟
  & 可推石柱        j 岩浆喷口        [ 左向传送带        ] 右向传送带
  v 藤蔓（可穿过、能抓着上下爬）
"""

import math

W, H = 60, 15
FPS = 30
DT = 1.0 / FPS

EMPTY = " "
GROUND = "#"
BRICK = "B"
QBLOCK = "?"
MUSH_BLOCK = "!"
USED = "x"
PIPE = "|"
PIPE_IN = "P"
PLAT = "="
FLAG = "F"
POLE = "l"
MUSH = "m"
ONEUP = "u"
COIN = "o"
GOOMBA = "G"
KOOPA = "K"
FIRE_FLOWER = "*"
FIREBALL = "f"
WATER = "~"
FISH = "f"
FIRE_BLOCK = "V"
CLOCK_BLOCK = "T"
STAR_BLOCK = "$"
STAR = "t"
CRUMBLE = "C"
SPRING = "^"
ICE = "i"
PIRANHA = "I"
LAVA = "Y"
GATE = "D"
SWITCH_BLOCK = "Q"
CANNON = "t"
BALL = "0"
KEY = "n"
LOCK = "k"
HAMMER_BRO = "A"
HIDDEN = "h"
PUSH = "&"
JET = "j"
BELT_L = "["
BELT_R = "]"
CLIMB = "v"

SPRITE = {
    GROUND: "#", BRICK: "B", QBLOCK: "?", MUSH_BLOCK: "!", USED: "=",
    PIPE: "|", PIPE_IN: "|", PLAT: "=", FLAG: "F", POLE: "l",
    MUSH: "m", ONEUP: "u", COIN: "o", GOOMBA: "G", KOOPA: "K",
    FIRE_FLOWER: "*", WATER: "~", FISH: "f", FIRE_BLOCK: "V",
    CLOCK_BLOCK: "T", STAR_BLOCK: "$", STAR: "t", CRUMBLE: "C",
    SPRING: "^", ICE: "i", PIRANHA: "I", LAVA: "Y", GATE: "D",
    SWITCH_BLOCK: "Q", CANNON: "t", BALL: "0", KEY: "n", LOCK: "k",
    HAMMER_BRO: "A", PUSH: "&", JET: "j", BELT_L: "[", BELT_R: "]",
    CLIMB: "v",
}

SOLID = (GROUND, BRICK, QBLOCK, MUSH_BLOCK, USED, PIPE, PIPE_IN, PLAT, FIRE_BLOCK,
         CLOCK_BLOCK, STAR_BLOCK, CRUMBLE, SPRING, ICE, SWITCH_BLOCK, LOCK, PUSH,
         BELT_L, BELT_R)
# 藤蔓不在 SOLID 里：它是可穿过的，只有玩家主动去抓才算站稳

COLORS = {
    "#": "22", "B": "33", "?": "33", "!": "33", "=": "90",
    "|": "32", "P": "32", "l": "37", "F": "31", "o": "33",
    "m": "31", "u": "32", "G": "31", "K": "32", "*": "31",
    "~": "34", "f": "33", "V": "31", "T": "36", "$": "33",
    "t": "33", "C": "33", "^": "35", "i": "36", "I": "32",
    "Y": "31", "D": "35", "Q": "35", "0": "37", "n": "33",
    "k": "33", "A": "31", "&": "37", "j": "31", "[": "35",
    "]": "35", "v": "35",
}

WALK_MAX = 5.5
RUN_MAX = 8.8
ACCEL = 16.0
FRICTION = 14.0
GRAVITY = 32.0
JUMP_BASE = 13.5
JUMP_BONUS = 0.35
FALL_MAX = 26.0
COYOTE = 0.09
BUFFER = 0.12

WATER_DRAG = 0.62
SWIM_VY = 8.0
SWIM_CD = 0.22
GRAVITY_W = 10.0
FALL_MAX_W = 5.0

SPRING_POWER = 22.0
HOP_CD = 0.55
HOP_VY = 10.5
HOPPER_SPEED = 2.4

ICE_FRICTION = 0.12
ICE_ACCEL = 0.45

CRUMBLE_TIME = 0.45
CRUMBLE_BACK = 3.0

BELT_SPEED = 2.2

CLIMB_SPEED = 3.2
CLIMB_SIDE = 2.2
CLIMB_JUMP = 0.85
CLIMB_SIDE_JUMP = 3.0
VINE_CD = 0.18

SHELL_SPEED = 6.5