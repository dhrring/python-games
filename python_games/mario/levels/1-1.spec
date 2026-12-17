; 世界 1-1 关卡描述
; 指令格式：fill <字符> <列范围> <行范围> / tile 同上 / stair <字符> <起始列> <级数> <底行> / pole <字符> <列> <行范围> / spawn <列> <行>
; K 为乌龟出生点，U 为可钻入水管，h 为隐藏砖块，* 为火焰花块
; 字符 _ 表示清空
fill # 0-209 13-14
fill _ 96-98 13-14
tile B 15-17 9
tile ! 18 9
tile B 19-20 9
tile ? 22 9
tile U 30-31 11-12        ; 亮绿水管：站上去按 s 钻入 1-3
tile | 42-43 10-12
tile | 54-55 10-12
tile = 62-68 8
tile o 63 7
tile o 65 7
tile o 67 7
tile G 24 12
tile G 35 12
tile G 47 12
tile K 45 12
tile K 78 12
tile K 112 12
tile G 72 12
tile G 88 12
tile G 108 12
tile G 120 12
tile * 92 9                 ; 火焰花块：顶一下弹出火焰花
tile B 74-76 9
tile h 71 9
tile ? 77 9
tile = 104-111 10
tile o 106 9
tile o 108 9
tile o 110 9
stair # 158 5 12
warp 30 11 1-3 4 11
warp 31 11 1-3 4 11
pole l 190 4-11
tile F 190 12
spawn 2 12
