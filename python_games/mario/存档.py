# -*- coding: utf-8 -*-
"""存档与进度：记录解锁到哪一关、最高分、通关次数，落在 mario 目录的 save.json。

v1 格式：{"version": 1, "best": 0, "unlocked": "1-1", "clears": 0, "coins": 0}
迁移：早期版本可能把进度写成 {"level": 3} / {"unlocked": 3} / {"world": "1-3"}，
甚至整份文件只有一个数字；load_save 都会收拢成 v1，读不懂的字段退回默认值，
坏文件不抛异常——存档永远不该让游戏起不来。

进度链条：1-1 → 1-2 → … → 1-9 → 2-1 → … → 2-9 → 3-1 → 3-2
（v0.10.0 起世界 2 开门，v0.11.0 接上 2-2，v0.12.0 再接一关 2-3，v0.13.0 接上 2-4，
v0.14.0 接上 2-5，v0.15.0 接上 2-6，v0.16.0 接上 2-7，v0.17.0 接上 2-8，
v0.18.0 接上 2-9，v0.19.0 起世界 3 开门、接上 3-1，v0.20.0 接上 3-2）；存档格式
没变，老存档里的 "1-1"…"2-9" 照旧认得，只是在 2-9 之后多接了一关。
"""

import json
import os

SAVE_VERSION = 1
LEVELS = ("1-1", "1-2", "1-3", "1-4", "1-5", "1-6", "1-7", "1-8", "1-9", "2-1", "2-2",
          "2-3", "2-4", "2-5", "2-6", "2-7", "2-8", "2-9", "3-1", "3-2")
SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")


def default_save():
    """没有存档时的起点：从 1-1 开始，最高分 0。"""
    return {"version": SAVE_VERSION, "best": 0, "unlocked": LEVELS[0],
            "clears": 0, "coins": 0}


def level_name(value):
    """把 3 / "3" / "1-3" / "世界 1-3" 都归一到关卡名；认不出来就返回 None。"""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        n = value
    else:
        text = str(value).strip().replace("_", "-")
        if text in LEVELS:
            return text
        tail = text.split("-")[-1].strip()
        if not tail.isdigit():
            return None
        n = int(tail)
    if 1 <= n <= len(LEVELS):
        return LEVELS[n - 1]
    return None


def level_index(name):
    return LEVELS.index(name) if name in LEVELS else -1


def next_level(name):
    """这一关之后还有没有关；已是最后一关时返回 None。"""
    i = level_index(name)
    if i < 0 or i + 1 >= len(LEVELS):
        return None
    return LEVELS[i + 1]


def _as_int(value, fallback=0):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return fallback
    return n if n >= 0 else fallback


def migrate(raw):
    """把任何年代写下的存档收拢成 v1；类型不对就退回默认值，从不抛异常。"""
    base = default_save()
    if not isinstance(raw, dict):
        # 极旧格式：整份文件只写了「到第几关」，例如 3 或 "1-3"
        data = dict(base)
        name = level_name(raw)
        if name:
            data["unlocked"] = name
        return data
    if raw.get("version") == SAVE_VERSION:
        return {
            "version": SAVE_VERSION,
            "best": _as_int(raw.get("best")),
            "unlocked": level_name(raw.get("unlocked")) or base["unlocked"],
            "clears": _as_int(raw.get("clears")),
            "coins": _as_int(raw.get("coins")),
        }
    # v0 的扁平存档：关卡字段叫法五花八门，分数也可能叫 high / score
    name = None
    for key in ("unlocked", "level", "world", "stage"):
        if key in raw:
            name = level_name(raw[key])
            if name:
                break
    best = 0
    for key in ("best", "high", "score", "best_score"):
        if key in raw:
            best = max(best, _as_int(raw[key]))
    return {
        "version": SAVE_VERSION,
        "best": best,
        "unlocked": name or base["unlocked"],
        "clears": _as_int(raw.get("clears")),
        "coins": _as_int(raw.get("coins")),
    }


def load_save(path=None):
    """读存档；文件不存在、不是 JSON、字段乱写，一律给出能用的 v1 存档。"""
    p = path or SAVE_PATH
    try:
        with open(p, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (IOError, OSError, ValueError):
        return default_save()
    return migrate(raw)


def write_save(data, path=None):
    """先写临时文件再替换，断电也不会留下半截存档；失败只返回 False。"""
    p = path or SAVE_PATH
    data = migrate(data)
    tmp = p + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, sort_keys=True)
        os.replace(tmp, p)
    except (IOError, OSError, ValueError):
        return False
    return True


def record_clear(data, name, score=0):
    """通关一关：刷新最高分、解锁下一关、通关次数 +1。返回 (存档, 新解锁的关卡或 None)。"""
    data["best"] = max(_as_int(data.get("best")), _as_int(score))
    data["clears"] = _as_int(data.get("clears")) + 1
    nxt = next_level(name)
    if nxt is not None and level_index(nxt) > level_index(data.get("unlocked")):
        data["unlocked"] = nxt
    data["version"] = SAVE_VERSION
    return data, nxt
