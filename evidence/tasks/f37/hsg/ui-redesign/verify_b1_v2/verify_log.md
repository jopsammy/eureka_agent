# B1 Celestial Atlas v2 · 机器验收记录

- 断言：**241 / 241 通过**，失败 **0**。
- 用时：26.16s（内建 deadline 300s）。

## 用例

- [x] `1600x980` console errors = 0 — []
- [x] `1600x980` pageerror = 0 — []
- [x] `1600x980` external requests = 0 — []
- [x] `1600x980` SELF selector hit [data-anchor] > 0 — 86
- [x] `1600x980` SELF map/stage non-zero — map={'x': 0, 'y': 45, 'w': 1600, 'h': 935, 'r': 1600, 'b': 980} stage={'x': 0, 'y': 44, 'w': 1600, 'h': 936, 'r': 1600, 'b': 980}
- [x] `1600x980` SELF data file loaded 86 — 86
- [x] `1600x980` A01 anchors = 86 & unique — 86/86
- [x] `1600x980` A02 status 74/8/4 — {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `1600x980` A03 bucket 62/12/12 — {'legacy_placeholder': 62, 'legacy_unbacked': 12, 'legacy_open': 12}
- [x] `1600x980` A04 cross-table exact and no extra — {'当前不可判定|legacy_placeholder': 62, '当前不可判定|legacy_unbacked': 12, '未闭合|legacy_open': 8, '已闭合|legacy_open': 4}
- [x] `1600x980` A05 archive source / 0 active / all archived — archive active=0 status=['archived'] total=86
- [x] `1600x980` A05b archived and 已闭合 kept separate
- [x] `1600x980` C07 key labels = 8 — 8
- [x] `1600x980` C07b no closed key labels — ['未闭合', '未闭合', '未闭合', '未闭合', '未闭合', '未闭合', '未闭合', '未闭合']
- [x] `1600x980` E01 no rail/qbar/statusline/focusbar — [0, 0, 0, 0]
- [x] `1600x980` E02 right panel hidden by default — none w=0
- [x] `1600x980` E03 topbar height = 44 single line — h=44 scrollH=43
- [x] `1600x980` E04 map full-bleed edges — {'x': 0, 'y': 45, 'w': 1600, 'h': 935, 'r': 1600, 'b': 980}
- [x] `1600x980` E05 no horizontal overflow — 1600/1600
- [x] `1600x980` E06 label text equals full anchor_id (no ellipsis)
- [x] `1600x980` E06b label line count <= 2 — [1, 2, 2, 1, 2, 1, 1, 1]
- [x] `1600x980` E06c label font >= 11px — [12, 12, 12, 12, 12, 12, 12, 12]
- [x] `1600x980` E07a label pair overlaps = 0 — []
- [x] `1600x980` E07b labels inside safe area + 8 — {'safe': [32, 85, 1568, 948], 'labels': [{'x': 407.22, 'y': 256.2, 'w': 165.08, 'h': 14, 'r': 572.3, 'b': 270.2}, {'x': 407.22, 'y': 281.18, 'w': 177.84, 'h': 28.98, 'r': 585.06, 'b': 310.16}, {'x': 407.22, 'y': 321.13, 'w': 138.33, 'h': 28.98, 'r': 545.55, 'b': 350.12}, {'x': 407.22, 'y': 361.09, 'w': 112.39, 'h': 14, 'r': 519.61, 'b': 375.09}, {'x': 1061.05, 'y': 263.69, 'w': 132.15, 'h': 28.98, 'r': 1193.19, 'b': 292.68}, {'x': 1041.28, 'y': 303.65, 'w': 151.91, 'h': 14, 'r': 1193.19, 'b': 317.65}, {'x': 1041.28, 'y': 328.62, 'w': 151.91, 'h': 14, 'r': 1193.19, 'b': 342.62}, {'x': 1067.62, 'y': 353.6, 'w': 125.56, 'h': 14, 'r': 1193.18, 'b': 367.6}]}
- [x] `1600x980` E09 labels do not touch shells/titles/core/cartouche — []
- [x] `1600x980` G06 no horizontal overflow — 1600/1600
- [x] `1600x980` G06b shells and shell titles inside map (no crop) — map={'x': 0, 'y': 45, 'w': 1600, 'h': 935, 'r': 1600, 'b': 980} shells=[{'key': 'legacy_open', 'box': {'x': 613, 'y': 166.55, 'w': 374, 'h': 299.2, 'r': 987, 'b': 465.75}}, {'key': 'legacy_placeholder', 'box': {'x': 211.91, 'y': 521.85, 'w': 504.9, 'h': 392.7, 'r': 716.81, 'b': 914.55}}, {'key': 'legacy_unbacked', 'box': {'x': 1104.55, 'y': 559.25, 'w': 317.9, 'h': 280.5, 'r': 1422.45, 'b': 839.75}}] titles=[{'text': '开放 12\n先看', 'box': {'x': 758.6, 'y': 137.98, 'w': 82.8, 'h': 21.39, 'r': 841.4, 'b': 159.37}}, {'text': '占位 62', 'box': {'x': 440.66, 'y': 922.77, 'w': 46.67, 'h': 21.39, 'r': 487.34, 'b': 944.16}}, {'text': '无背书 12', 'box': {'x': 1235.6, 'y': 847.9, 'w': 56.8, 'h': 21.39, 'r': 1292.4, 'b': 869.29}}]
- [x] `1600x980` C01 chrome visible chars <= 90 — 69
- [x] `1600x980` C02 chrome+cartouche <= 130 — 69+33=102
- [x] `1600x980` C03 default total <= 350 — 308
- [x] `1600x980` C04a no period in default text
- [x] `1600x980` C04b no non-label string > 24 chars — max=21
- [x] `1600x980` C04c no visible paragraph in default — 0
- [x] `1600x980` C05a bare 86 once — 1
- [x] `1600x980` C05b 86/86 once — 1
- [x] `1600x980` C05c 归档 once — 1
- [x] `1600x980` C05d 只读 once — 1
- [x] `1600x980` C05e default closure = 0 — 0
- [x] `1600x980` C05e default seq = 0 — 0
- [x] `1600x980` C05e default sha256 = 0 — 0
- [x] `1600x980` C05e default authority = 0 — 0
- [x] `1600x980` C05e default evidence = 0 — 0
- [x] `1600x980` C05e default 导入 = 0 — 0
- [x] `1600x980` C06 persistent text elements <= 10 — 10
- [x] `1600x980` C04d no forbidden words in default — False
- [x] `1600x980` D01 four signatures 62/12/8/4 — {'empty-small': 62, 'empty-mid': 12, 'amber-gap': 8, 'ink-seal': 4}
- [x] `1600x980` D02 gap arc in [60,80]deg — 70.00086028905713
- [x] `1600x980` D02b seal ring has no dash — none
- [x] `1600x980` D03 four signatures structurally distinct — {('none', False, False, 2.6, '0.5'), ('none', False, False, 3.4, '0.75'), ('ink', False, True, 4.6, '1.0'), ('amber', True, False, 4.6, '1.0')}
- [x] `1600x980` D04 placeholder alpha .45-.55 & r<=2.8 & bbox>0 — n=62 sample={'r': 2.6, 'op': 0.5, 'fill': 'none', 'w': 5.1944580078125}
- [x] `1600x980` D04b placeholder has 0 key labels — ['未闭合', '未闭合', '未闭合', '未闭合', '未闭合', '未闭合', '未闭合', '未闭合']
- [x] `1600x980` D05 unbacked alpha .70-.80 & r 3.2-3.6 — n=12 sample={'r': 3.4, 'op': 0.75, 'fill': 'none', 'w': 6.7928466796875}
- [x] `1600x980` D05b unbacked shell line is dashed — {'legacy_open': 'none', 'legacy_placeholder': '1.5px, 4px', 'legacy_unbacked': '5px, 3px'}
- [x] `1600x980` D06 cartouche is not a table/swatch — 0
- [x] `1600x980` D06b cartouche default <= 40 chars — 33
- [x] `1600x980` D07 frame gap 12-18px — {'x': 109, 'y': 60, 'w': 14, 'h': 2, 'r': 123, 'b': 62}
- [x] `1600x980` D07b core is two hollow rings — [['9', 'none', '1px'], ['3.5', 'none', '1px']]
- [x] `1600x980` D08 cartouche glyph mapping present — cart={'seal', 'evidence-ring', 'empty-core', 'hollow', 'gap'} map={'hollow': 74, 'gap': 8, 'seal': 4}
- [x] `1600x980` D09 cartouche does not overlap stars/shells/titles/labels (collapsed) — []
- [x] `1600x980` B01 no per-claim constant attrs — 0
- [x] `1600x980` B02 no claim_type shape channel — ['circle']
- [x] `1600x980` B03 no per-claim authority ring — 0
- [x] `1600x980` B04 no per-claim evidence dot/line — 0
- [x] `1600x980` B05 no timeline/axis; 1 批 once — axis=0 batch=1
- [x] `1600x980` B06 no green=trust — 0
- [x] `1600x980` B07 no grid / 86 rays / subzones — grid=0 rays=0 subzone=0
- [x] `1600x980` B08 exactly 3 shell handles and 3 shell titles — handles=3 shellCounts=3
- [x] `1600x980` B09 no shadow/blur/gradient effects — 0
- [x] `1600x980` C04e no live/success words in default — False
- [x] `1600x980` E06d labels are complete (no …)
- [x] `1600x980` F12 honest reload tooltip + visible age — 重新读取本地快照；不连接核/网络 / 16h
- [x] `1600x980` G01 durations in {0,.16,.24,.32}s — trans=['0.16s', '0.24s'] anim=['0.32s']
- [x] `1600x980` G01b easing set <= 3 — ['ease-out', 'cubic-bezier(0.2']
- [x] `1600x980` G02 idle: running=0 infinite=0 — running=0 infinite=0
- [x] `1600x980` G03 two screenshots 650ms apart identical — 101112 bytes
- [x] `1600x980` D06c cartouche expanded <= 120 chars — 120
- [x] `1600x980` D06d cartouche expansion carries the four anti-misread definitions — 空心未作闭合声明，不是缺失。
断口即已声明未闭合。
封环即已声明已闭合，非可信。
断框即权威未定，非错误。
细环即证据文件 86/86，非支撑。
空心核即支撑 0，未核验。
点线占位 62；实线开放 12；长虚线无背书 12
1 批导入 2
- [x] `1600x980` F09a exactly one roving star tab stop — 1
- [x] `1600x980` F09b roving star is one of the 12 key claims — 未闭合
- [x] `1600x980` F11 aria-live exactly 1 polite — 1/polite
- [x] `1600x980` E08* label top check (n/a at this width) — 256.2
- [x] `1600x980` E02b panel opens at 320px — 320
- [x] `1600x980` F01 rows <= 10 — 10
- [x] `1600x980` F01b CJK <= 150 — 79
- [x] `1600x980` F01c 0 dt / 0 visible dash / 0 visible sha256 — 0/False/False
- [x] `1600x980` F02 3 groups / 2 closed details — 3/2/[False, False]
- [x] `1600x980` F02b 3 enabled actions / 0 disabled buttons / 2 aria-disabled with reason — 3/0/2/['file:// 无法解析', '无 active 锚点']
- [x] `1600x980` F03 seal >=19px; judgment area <=140px — 19/122.41999999999999
- [x] `1600x980` F03b h2 secondary size and no horizontal overflow — 13/0
- [x] `1600x980` F04 breadcrumb <=3 segments, no f37/b7 scope segment, nowrap — 2/False/nowrap
- [x] `1600x980` F05 chips <=2, all buttons — 2/True
- [x] `1600x980` F06 no kv / dl — 0/0
- [x] `1600x980` E10 selected star not covered by panel — 0
- [x] `1600x980` F01d advice is derived — derived
- [x] `1280x800` console errors = 0 — []
- [x] `1280x800` pageerror = 0 — []
- [x] `1280x800` external requests = 0 — []
- [x] `1280x800` SELF selector hit [data-anchor] > 0 — 86
- [x] `1280x800` SELF map/stage non-zero — map={'x': 0, 'y': 45, 'w': 1280, 'h': 755, 'r': 1280, 'b': 800} stage={'x': 0, 'y': 44, 'w': 1280, 'h': 756, 'r': 1280, 'b': 800}
- [x] `1280x800` SELF data file loaded 86 — 86
- [x] `1280x800` A01 anchors = 86 & unique — 86/86
- [x] `1280x800` A02 status 74/8/4 — {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `1280x800` A03 bucket 62/12/12 — {'legacy_placeholder': 62, 'legacy_unbacked': 12, 'legacy_open': 12}
- [x] `1280x800` A04 cross-table exact and no extra — {'当前不可判定|legacy_placeholder': 62, '当前不可判定|legacy_unbacked': 12, '未闭合|legacy_open': 8, '已闭合|legacy_open': 4}
- [x] `1280x800` A05 archive source / 0 active / all archived — archive active=0 status=['archived'] total=86
- [x] `1280x800` A05b archived and 已闭合 kept separate
- [x] `1280x800` C07 key labels = 8 — 8
- [x] `1280x800` C07b no closed key labels — ['未闭合', '未闭合', '未闭合', '未闭合', '未闭合', '未闭合', '未闭合', '未闭合']
- [x] `1280x800` E01 no rail/qbar/statusline/focusbar — [0, 0, 0, 0]
- [x] `1280x800` E02 right panel hidden by default — none w=0
- [x] `1280x800` E03 topbar height = 44 single line — h=44 scrollH=43
- [x] `1280x800` E04 map full-bleed edges — {'x': 0, 'y': 45, 'w': 1280, 'h': 755, 'r': 1280, 'b': 800}
- [x] `1280x800` E05 no horizontal overflow — 1280/1280
- [x] `1280x800` E06 label text equals full anchor_id (no ellipsis)
- [x] `1280x800` E06b label line count <= 2 — [1, 2, 2, 1, 2, 1, 1, 1]
- [x] `1280x800` E06c label font >= 11px — [12, 12, 12, 12, 12, 12, 12, 12]
- [x] `1280x800` E07a label pair overlaps = 0 — []
- [x] `1280x800` E07b labels inside safe area + 8 — {'safe': [28, 81, 1252, 772], 'labels': [{'x': 299.25, 'y': 204.01, 'w': 165.08, 'h': 14, 'r': 464.33, 'b': 218.01}, {'x': 299.25, 'y': 228.98, 'w': 131.73, 'h': 28.98, 'r': 430.99, 'b': 257.96}, {'x': 299.25, 'y': 268.93, 'w': 138.33, 'h': 28.98, 'r': 437.58, 'b': 297.91}, {'x': 299.25, 'y': 308.88, 'w': 112.39, 'h': 14, 'r': 411.64, 'b': 322.88}, {'x': 849.01, 'y': 211.5, 'w': 132.15, 'h': 28.98, 'r': 981.16, 'b': 240.49}, {'x': 829.25, 'y': 251.45, 'w': 151.91, 'h': 14, 'r': 981.16, 'b': 265.45}, {'x': 829.25, 'y': 276.42, 'w': 151.91, 'h': 14, 'r': 981.16, 'b': 290.42}, {'x': 855.59, 'y': 301.39, 'w': 125.56, 'h': 14, 'r': 981.15, 'b': 315.39}]}
- [x] `1280x800` E09 labels do not touch shells/titles/core/cartouche — []
- [x] `1280x800` G06 no horizontal overflow — 1280/1280
- [x] `1280x800` G06b shells and shell titles inside map (no crop) — map={'x': 0, 'y': 45, 'w': 1280, 'h': 755, 'r': 1280, 'b': 800} shells=[{'key': 'legacy_open', 'box': {'x': 489, 'y': 143.15, 'w': 302, 'h': 241.6, 'r': 791, 'b': 384.75}}, {'key': 'legacy_placeholder', 'box': {'x': 167.71, 'y': 430.05, 'w': 407.7, 'h': 317.1, 'r': 575.41, 'b': 747.15}}, {'key': 'legacy_unbacked', 'box': {'x': 882.36, 'y': 460.25, 'w': 256.7, 'h': 226.5, 'r': 1139.06, 'b': 686.75}}] titles=[{'text': '开放 12\n先看', 'box': {'x': 598.6, 'y': 114.57, 'w': 82.8, 'h': 21.39, 'r': 681.4, 'b': 135.96}}, {'text': '占位 62', 'box': {'x': 347.85, 'y': 755.38, 'w': 46.67, 'h': 21.39, 'r': 394.52, 'b': 776.77}}, {'text': '无背书 12', 'box': {'x': 982.79, 'y': 694.9, 'w': 56.8, 'h': 21.39, 'r': 1039.59, 'b': 716.29}}]
- [x] `1280x800` E02b panel opens at 320px — 320
- [x] `1280x800` F01 rows <= 10 — 10
- [x] `1280x800` F01b CJK <= 150 — 79
- [x] `1280x800` F01c 0 dt / 0 visible dash / 0 visible sha256 — 0/False/False
- [x] `1280x800` F02 3 groups / 2 closed details — 3/2/[False, False]
- [x] `1280x800` F02b 3 enabled actions / 0 disabled buttons / 2 aria-disabled with reason — 3/0/2/['file:// 无法解析', '无 active 锚点']
- [x] `1280x800` F03 seal >=19px; judgment area <=140px — 19/122.41999999999999
- [x] `1280x800` F03b h2 secondary size and no horizontal overflow — 13/0
- [x] `1280x800` F04 breadcrumb <=3 segments, no f37/b7 scope segment, nowrap — 2/False/nowrap
- [x] `1280x800` F05 chips <=2, all buttons — 2/True
- [x] `1280x800` F06 no kv / dl — 0/0
- [x] `1280x800` E10 selected star not covered by panel — 0
- [x] `1280x800` F01d advice is derived — derived
- [x] `1100x760` console errors = 0 — []
- [x] `1100x760` pageerror = 0 — []
- [x] `1100x760` external requests = 0 — []
- [x] `1100x760` SELF selector hit [data-anchor] > 0 — 86
- [x] `1100x760` SELF map/stage non-zero — map={'x': 0, 'y': 45, 'w': 1100, 'h': 715, 'r': 1100, 'b': 760} stage={'x': 0, 'y': 44, 'w': 1100, 'h': 716, 'r': 1100, 'b': 760}
- [x] `1100x760` SELF data file loaded 86 — 86
- [x] `1100x760` A01 anchors = 86 & unique — 86/86
- [x] `1100x760` A02 status 74/8/4 — {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `1100x760` A03 bucket 62/12/12 — {'legacy_placeholder': 62, 'legacy_unbacked': 12, 'legacy_open': 12}
- [x] `1100x760` A04 cross-table exact and no extra — {'当前不可判定|legacy_placeholder': 62, '当前不可判定|legacy_unbacked': 12, '未闭合|legacy_open': 8, '已闭合|legacy_open': 4}
- [x] `1100x760` A05 archive source / 0 active / all archived — archive active=0 status=['archived'] total=86
- [x] `1100x760` A05b archived and 已闭合 kept separate
- [x] `1100x760` C07 key labels = 6 — 6
- [x] `1100x760` C07b no closed key labels — ['未闭合', '未闭合', '未闭合', '未闭合', '未闭合', '未闭合']
- [x] `1100x760` E01 no rail/qbar/statusline/focusbar — [0, 0, 0, 0]
- [x] `1100x760` E02 right panel hidden by default — none w=0
- [x] `1100x760` E03 topbar height = 44 single line — h=44 scrollH=43
- [x] `1100x760` E04 map full-bleed edges — {'x': 0, 'y': 45, 'w': 1100, 'h': 715, 'r': 1100, 'b': 760}
- [x] `1100x760` E05 no horizontal overflow — 1100/1100
- [x] `1100x760` E06 label text equals full anchor_id (no ellipsis)
- [x] `1100x760` E06b label line count <= 2 — [2, 2, 1, 1, 1, 1]
- [x] `1100x760` E06c label font >= 11px — [12, 12, 12, 12, 12, 12]
- [x] `1100x760` E07a label pair overlaps = 0 — []
- [x] `1100x760` E07b labels inside safe area + 8 — {'safe': [24, 77, 1076, 736], 'labels': [{'x': 233.24, 'y': 204.9, 'w': 118.56, 'h': 28.98, 'r': 351.81, 'b': 233.88}, {'x': 233.24, 'y': 244.85, 'w': 131.73, 'h': 28.98, 'r': 364.98, 'b': 273.82}, {'x': 233.24, 'y': 284.79, 'w': 112.39, 'h': 14, 'r': 345.63, 'b': 298.79}, {'x': 715.26, 'y': 219.88, 'w': 151.91, 'h': 14, 'r': 867.16, 'b': 233.88}, {'x': 715.26, 'y': 244.85, 'w': 151.91, 'h': 14, 'r': 867.16, 'b': 258.85}, {'x': 741.6, 'y': 269.81, 'w': 125.56, 'h': 14, 'r': 867.16, 'b': 283.81}]}
- [x] `1100x760` E09 labels do not touch shells/titles/core/cartouche — []
- [x] `1100x760` G06 no horizontal overflow — 1100/1100
- [x] `1100x760` G06b shells and shell titles inside map (no crop) — map={'x': 0, 'y': 45, 'w': 1100, 'h': 715, 'r': 1100, 'b': 760} shells=[{'key': 'legacy_open', 'box': {'x': 407, 'y': 137.95, 'w': 286, 'h': 228.8, 'r': 693, 'b': 366.75}}, {'key': 'legacy_placeholder', 'box': {'x': 126.27, 'y': 409.65, 'w': 386.1, 'h': 300.3, 'r': 512.37, 'b': 709.95}}, {'key': 'legacy_unbacked', 'box': {'x': 747, 'y': 438.25, 'w': 243.1, 'h': 214.5, 'r': 990.1, 'b': 652.75}}] titles=[{'text': '开放 12\n先看', 'box': {'x': 508.6, 'y': 109.38, 'w': 82.8, 'h': 21.39, 'r': 591.4, 'b': 130.77}}, {'text': '占位 62', 'box': {'x': 295.66, 'y': 718.18, 'w': 46.67, 'h': 21.39, 'r': 342.34, 'b': 739.57}}, {'text': '无背书 12', 'box': {'x': 840.6, 'y': 660.9, 'w': 56.8, 'h': 21.39, 'r': 897.4, 'b': 682.29}}]
- [x] `1100x760` E08 1100 first label bbox.y >= 36 — 204.9
- [x] `1100x760` D09 1100 cartouche does not overlap stars/shells/titles/labels — []
- [x] `1100x760` E02b panel opens at 292px — 292
- [x] `1100x760` F01 rows <= 10 — 10
- [x] `1100x760` F01b CJK <= 150 — 79
- [x] `1100x760` F01c 0 dt / 0 visible dash / 0 visible sha256 — 0/False/False
- [x] `1100x760` F02 3 groups / 2 closed details — 3/2/[False, False]
- [x] `1100x760` F02b 3 enabled actions / 0 disabled buttons / 2 aria-disabled with reason — 3/0/2/['file:// 无法解析', '无 active 锚点']
- [x] `1100x760` F03 seal >=19px; judgment area <=140px — 19/121.06
- [x] `1100x760` F03b h2 secondary size and no horizontal overflow — 12/0
- [x] `1100x760` F04 breadcrumb <=3 segments, no f37/b7 scope segment, nowrap — 2/False/nowrap
- [x] `1100x760` F05 chips <=2, all buttons — 2/True
- [x] `1100x760` F06 no kv / dl — 0/0
- [x] `1100x760` E10 selected star not covered by panel — 0
- [x] `1100x760` F01d advice is derived — derived
- [x] `1100x760` F03c 292px panel: 40-char h2 fits without overflow — [271, 271, '12px']
- [x] `380x720` console errors = 0 — []
- [x] `380x720` pageerror = 0 — []
- [x] `380x720` external requests = 0 — []
- [x] `380x720` SELF selector hit [data-anchor] > 0 — 86
- [x] `380x720` SELF map/stage non-zero — map={'x': 0, 'y': 0, 'w': 0, 'h': 0, 'r': 0, 'b': 0} stage={'x': 0, 'y': 0, 'w': 0, 'h': 0, 'r': 0, 'b': 0}
- [x] `380x720` SELF data file loaded 86 — 86
- [x] `380x720` A01 anchors = 86 & unique — 86/86
- [x] `380x720` A02 status 74/8/4 — {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `380x720` A03 bucket 62/12/12 — {'legacy_placeholder': 62, 'legacy_unbacked': 12, 'legacy_open': 12}
- [x] `380x720` A04 cross-table exact and no extra — {'当前不可判定|legacy_placeholder': 62, '当前不可判定|legacy_unbacked': 12, '未闭合|legacy_open': 8, '已闭合|legacy_open': 4}
- [x] `380x720` A05 archive source / 0 active / all archived — archive active=0 status=['archived'] total=86
- [x] `380x720` A05b archived and 已闭合 kept separate
- [x] `380x720` C07 key labels = 0 — 0
- [x] `380x720` C07b no closed key labels — []
- [x] `380x720` E01 no rail/qbar/statusline/focusbar — [0, 0, 0, 0]
- [x] `380x720` E02 right panel hidden by default — none w=0
- [x] `380x720` E03 topbar height = 44 single line — h=44 scrollH=44
- [x] `380x720` E04 list mode uses schematic instead of full-bleed map — ellipses=3
- [x] `380x720` E05 no horizontal overflow — 380/380
- [x] `380x720` G06 no horizontal overflow — 380/380
- [x] `380x720` G08a 380 key labels = 0 — 0
- [x] `380x720` G08b 380 schematic has 3 ellipses — 3
- [x] `380x720` G08c 380 visible buttons >= 44px — 44
- [x] `380x720` E02b panel opens at 380px — 380
- [x] `380x720` F01 rows <= 10 — 10
- [x] `380x720` F01b CJK <= 150 — 79
- [x] `380x720` F01c 0 dt / 0 visible dash / 0 visible sha256 — 0/False/False
- [x] `380x720` F02 3 groups / 2 closed details — 3/2/[False, False]
- [x] `380x720` F02b 3 enabled actions / 0 disabled buttons / 2 aria-disabled with reason — 3/0/2/['file:// 无法解析', '无 active 锚点']
- [x] `380x720` F03 seal >=19px; judgment area <=140px — 19/123.06
- [x] `380x720` F03b h2 secondary size and no horizontal overflow — 12/0
- [x] `380x720` F04 breadcrumb <=3 segments, no f37/b7 scope segment, nowrap — 2/False/nowrap
- [x] `380x720` F05 chips <=2, all buttons — 2/True
- [x] `380x720` F06 no kv / dl — 0/0
- [x] `380x720` E10 selected star not covered by panel — 0
- [x] `380x720` F01d advice is derived — derived
- [x] `interactions-1600x980` F07 shell body -> 0 rows + filter chip — rows=0 chips=1
- [x] `interactions-1600x980` F08a verdict 未闭合 -> exactly 8 rows — 8
- [x] `interactions-1600x980` F08b shell title open -> exactly 12 rows — 12
- [x] `interactions-1600x980` F08c placeholder title -> 0 rows + summary + view-all — rows=0
- [x] `interactions-1600x980` F08d explicit 62 list data-total=62 and renders <=20 — total=62 rendered=20
- [x] `interactions-1600x980` F04b filtered breadcrumb has 3 segments and no f37/b7 segment — 全部 › 未闭合 8 › F24:CG:C1:B03-D08-3835538
- [x] `interactions-1600x980` F05b status chip -> 8-row list, panel open — 8
- [x] `interactions-1600x980` F10a details opened
- [x] `interactions-1600x980` F10b Esc1 closes topmost fold, dossier remains — fold/dossier
- [x] `interactions-1600x980` F10c Esc2 closes dossier, keeps filter list — rows=8
- [x] `interactions-1600x980` F10d Esc3 clears filter and closes panel — filter/panel
- [x] `interactions-1600x980` F10f Esc3 returns focus to the filter trigger — Celestial Atlas
f37/b7 · 归档 86 · 1 批 · 只读 · 16h
8 未闭合
·
4 已闭合
·
74 当前不可判定
⟳
F24:CG:C1:B03-D08-3835538
sandbox:sanguo-demo:anchor-01
Sandbox:CosmologyDoc:anchor-02
S5:test:anchor-01
T16:4d:probe-homura-boundary-r2-20260905
F24:CG:C1:V04-a-3669199
F24:CG:C1:V04-a-6535524
S3a:Case8:anchor-01
开放 12
先看
占位 62
无背书 12
权威未定
○ 当前不可判定
◔ 未闭合
● 已闭合
◯ 证据 86/86
◎ 支撑 0
读图
适配
?
已清除筛选
- [x] `interactions-1600x980` F10e Esc4 is no-op
- [x] `interactions-1600x980` F09c one Tab leaves the star map — False
- [x] `interactions-1600x980` F11b hover does not announce — ''/''
- [x] `interactions-1600x980` F11c selection announces — 已选中 F24:CG:C1:B03-D08-3835538，未闭合，开放
- [x] `interactions-1600x980` D10 hollow star opens dossier and shows evidence_ref — ▸ 证据与出处　2 文件 · 1 哈希

b8_d1_step6.json

b8_d1_step6.json

内容=证据 · 85c0a7994e1b

文件存在 86/86 · 0 条核验为支撑

建议为派生文案，不是归档记录

打开源文件
file:// 无法解析
查看活锚点
无 active 锚点
- [x] `motion-1600x980` G05a land animation exists once (86 stars) — {'n': 86, 'maxD': 0.32, 'maxDelay': 0.132}
- [x] `motion-1600x980` G05b duration 320ms and stagger <=132ms; total <=452ms — {'n': 86, 'maxD': 0.32, 'maxDelay': 0.132}
- [x] `motion-1600x980` G05c resize does not replay landing — 0
- [x] `motion-1600x980` G02b rAF calls stay 0 while idle — 0->0
- [x] `motion-1600x980` G04a reduced-motion: no animations — {'anims': 0, 'raf': 0, 'trans': '0s', 'land': 0}
- [x] `motion-1600x980` G04b reduced-motion: no land animation / transition 0 — {'anims': 0, 'raf': 0, 'trans': '0s', 'land': 0}
- [x] `motion-1600x980` G04c reduced-motion: camera jumps (transition 0) — 0s
- [x] `800x490` G07a no horizontal scroll — {'font': 11, 'scrollW': 800, 'clientW': 800, 'before': 0, 'after': 156, 'sh': 602, 'ch': 446}
- [x] `800x490` G07b font >= 11px — 11
- [x] `800x490` G07c list can scroll to bottom — {'font': 11, 'scrollW': 800, 'clientW': 800, 'before': 0, 'after': 156, 'sh': 602, 'ch': 446}
- [x] `self` protected surface hash unchanged — 91e3846dafd8->91e3846dafd8

