# -*- coding: utf-8 -*-
"""终端马里奥的自检入口（python3 马里奥.py --check 时由引擎加载）。

用例按版本切成十六组放在 自检一.py～自检十六.py，避免单文件过长；
这里只负责注入引擎符号、提供 check 回调、跑完十六组并汇总。
"""

import math

from 自检一 import prepare as _p1, run as _r1
from 自检二 import prepare as _p2, run as _r2
from 自检三 import prepare as _p3, run as _r3
from 自检四 import prepare as _p4, run as _r4
from 自检五 import prepare as _p5, run as _r5
from 自检六 import prepare as _p6, run as _r6
from 自检七 import prepare as _p7, run as _r7
from 自检八 import prepare as _p8, run as _r8
from 自检九 import prepare as _p9, run as _r9
from 自检十 import prepare as _p10, run as _r10
from 自检十一 import prepare as _p11, run as _r11
from 自检十二 import prepare as _p12, run as _r12
from 自检十三 import prepare as _p13, run as _r13
from 自检十四 import prepare as _p14, run as _r14
from 自检十五 import prepare as _p15, run as _r15
from 自检十六 import prepare as _p16, run as _r16


NAMES = ("load_level", "Game", "Entity", "Fireball", "Lift", "Mover", "BossFire", "Crumble",
         "drive", "clamp",
         "H", "W", "FPS", "DT", "EMPTY", "WATER", "FISH", "FIRE_BLOCK", "PIPE_IN", "USED",
         "WALK_MAX", "RUN_MAX", "FALL_MAX_W", "WATER_DRAG", "FISH_RANGE", "FISH_AMP",
         "BOSS", "BOSS_HP", "BOSS_H", "BOSS_HIT_SCORE", "BOSS_SCORE",
         "CLOCK_BLOCK", "CLOCK_TIME", "ONEUP_COINS", "MOVER", "PARA",
         "SPIKY", "SPIKY_SPEED", "SPIKY_SCORE", "SHELL_SPEED", "COLORS",
         "SAVE_VERSION", "default_save", "load_save", "write_save", "record_clear",
         "SOLID", "Star", "STAR_BLOCK", "STAR_TIME", "STAR_SCORE", "STAR_KILL",
         "CRUMBLE", "CRUMBLE_TIME", "CRUMBLE_BACK",
         "SPRING", "SPRING_POWER", "HOPPER", "HOP_CD", "HOP_VY", "HOPPER_SPEED",
         "ICE", "ICE_FRICTION", "ICE_ACCEL",
         "PIRANHA", "PIRANHA_HIDE", "PIRANHA_OUT_T", "PIRANHA_RISE", "PIRANHA_SAFE",
         "PIRANHA_SCORE", "PIPE",
         "LAVA", "SCROLL_DEFAULT", "Level", "GROUND",
         "GATE", "GATE_ON", "SWITCH_BLOCK", "POWER_TIME",
         "CANNON", "CANNON_CD", "CANNON_RANGE", "CANNON_SCORE",
         "BALL", "BALL_SPEED", "BALL_LIFE", "BALL_SCORE", "Ball",
         "KEY", "LOCK", "LOCK_OPEN", "KEY_SCORE", "DOOR_SCORE",
         "HAMMER_BRO", "HAMMER_SPEED", "HAMMER_PATROL", "HAMMER_CD", "HAMMER_RANGE",
         "HAMMER_SCORE", "HAMMER", "HAMMER_VX", "HAMMER_VY", "HAMMER_LIFE",
         "HAMMER_HIT_SCORE", "Hammer", "BRICK",
         "PUSH", "PUSH_CD", "PUSH_SCORE",
         "JET", "JET_H", "JET_IDLE", "JET_RISE", "JET_HOLD", "JET_FALL", "JET_CYCLE",
         "BELT_L", "BELT_R", "BELT_SPEED",
         "BOSS_SPEED", "BOSS2_HP", "BOSS2_H", "BOSS2_SPEED", "BOSS2_HIT_SCORE", "BOSS2_SCORE", "BOSS2_JUMP",
         "QBLOCK",
         "CLIMB", "CLIMB_SPEED", "CLIMB_SIDE", "CLIMB_JUMP", "JUMP_BASE", "VINE_CD", "HIDDEN", "level_name",
         "ONEWAY", "ONEWAY_DROP", "MUSH_BLOCK",
         "next_level")


def run(M):
    """M 是引擎模块（运行时传入 __main__），把里面的符号注入各组用例后跑全部用例。"""
    engine = {}
    for name in NAMES:
        engine[name] = getattr(M, name)
    engine["math"] = math
    stat = {"ok": 0, "bad": 0}

    def check(cond, name):
        if cond:
            stat["ok"] += 1
            print("  OK  " + name)
        else:
            stat["bad"] += 1
            print("  FAIL  " + name)

    print("自检开始")
    for prepare, run in ((_p1, _r1), (_p2, _r2), (_p3, _r3), (_p4, _r4), (_p5, _r5), (_p6, _r6),
                         (_p7, _r7), (_p8, _r8), (_p9, _r9), (_p10, _r10), (_p11, _r11),
                         (_p12, _r12), (_p13, _r13), (_p14, _r14),
                         (_p15, _r15), (_p16, _r16)):
        prepare(engine)
        run(check)

    print("自检完成：{} 项 OK，{} 项 FAIL".format(stat["ok"], stat["bad"]))
    return 0 if stat["bad"] == 0 else 1
