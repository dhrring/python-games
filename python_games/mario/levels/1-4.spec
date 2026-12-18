; 世界 1-4 火球走廊 —— 从 1-2 的亮绿水管钻进来
; 一条长走廊，三处火焰花块，敌人成列排开，专门练火球
width 96
fill # 0-95 13-14
tile * 12 9
tile ? 16 9
tile G 20 12
tile G 21 12
tile G 22 12
tile K 26 12
tile B 28-30 9
tile * 34 9
fill _ 44-46 13-14
tile = 43-47 11
tile o 44 10
tile o 46 10
tile G 56 12
tile G 57 12
tile G 58 12
tile K 62 12
tile B 70-72 9
tile h 73 9
tile * 74 9
tile U 66-67 11-12        ; 亮绿水管：站上去按 s 钻入 1-5 空中升降梯
warp 66 11 1-5 3 11
warp 67 11 1-5 3 11
stair # 78 3 12
tile G 84 12
tile G 85 12
pole l 90 4-11
tile F 90 12
spawn 3 12
