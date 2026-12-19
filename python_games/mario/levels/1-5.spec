; 世界 1-5 空中升降梯 —— 从 1-4 的亮绿水管钻进来
; 三处深渊，每处都有一台升降台上下往复：踩上去等着它升高再跳，
; 也可以在它落到底部时直接跳过去。lift <列> <最高行> <最低行> <周期秒> [相位]
width 110
fill # 0-30 13-14
fill _ 31-42 13-14
fill # 43-56 13-14
fill _ 57-68 13-14
fill # 69-82 13-14
fill _ 83-92 13-14
fill # 93-109 13-14
tile ! 10 9
tile ? 14 9
tile h 18 9
tile ? 22 9
tile o 26 12
tile o 28 12
lift 34 8 12 3.6
lift 39 9 12 2.8 0.4
lift 60 8 12 4.2 0.5
lift 86 8 12 3.2 0.2
tile o 36 6
tile o 41 7
tile o 62 6
tile o 88 6
tile o 90 6
tile G 47 12
tile K 52 12
tile o 50 10
tile B 54-55 9
tile G 74 12
tile K 78 12
tile o 76 10
tile G 96 12
tile G 97 12
stair # 100 3 12
pole l 105 4-11
tile F 105 12
spawn 2 12

; 最后一道深渊的底部是一口水塘（入水口）：泡进 83-85 列的水里按 s 直接潜到 1-6
fill ~ 83-91 11-13
warp 83 11 1-6 3 11
warp 84 11 1-6 3 11
warp 85 11 1-6 3 11
warp 83 12 1-6 3 11
warp 84 12 1-6 3 11
warp 85 12 1-6 3 11
warp 83 13 1-6 3 11
warp 84 13 1-6 3 11
warp 85 13 1-6 3 11
