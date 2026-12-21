| # | id | 通道 | 映射路径 | 路径执行态 | 审计状态 | 归因 |
|---:|---|---|---|---|---|---|
| 1 | `CS-01` | A+B | B01-G02, B01-G06, B05-E09 | B01-G02:partial, B01-G06:unexecuted, B05-E09:unexecuted | execution_covered_partial | partial path evidence only |
| 2 | `CS-02` | A+B | B01-G03, B01-G04 | B01-G03:partial, B01-G04:unexecuted | execution_covered_partial | partial path evidence only |
| 3 | `CS-03` | A+B | B01-G01 | B01-G01:equivalent | execution_covered | full path evidence |
| 4 | `CS-04` | A+B | B02-V01 | B02-V01:executed | execution_covered | full path evidence |
| 5 | `CS-05` | A+B | B02-V02 | B02-V02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 6 | `CS-06` | A+B | B02-V03, B02-V05 | B02-V03:unexecuted, B02-V05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 7 | `CS-07` | A+B | B02-V04 | B02-V04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 8 | `CS-08` | A+B | B02-V04, B02-V05 | B02-V04:unexecuted, B02-V05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 9 | `CS-09` | A+B | B02-V06 | B02-V06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 10 | `CS-10` | A+B | B02-V07 | B02-V07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 11 | `CS-11` | A+B | B02-V08 | B02-V08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 12 | `CS-12` | A+B | B03-D01 | B03-D01:executed | execution_covered | full path evidence |
| 13 | `CS-13` | A+B | B03-D06, B05-E05 | B03-D06:unexecuted, B05-E05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 14 | `CS-14` | A+B | B03-D04 | B03-D04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 15 | `CS-15` | A+B | B03-D05 | B03-D05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 16 | `CS-16` | A+B | B03-D05, B03-D10 | B03-D05:unexecuted, B03-D10:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 17 | `CS-17` | A+B | B01-G07, B01-G08 | B01-G07:unexecuted, B01-G08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 18 | `CS-18` | A+B | B04-F07, B04-F08 | B04-F07:unexecuted, B04-F08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 19 | `CS-19-a` | A+B | B03-D07, B04-F02 | B03-D07:unexecuted, B04-F02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 20 | `CS-19-b` | A+B | B01-G08, B05-E07 | B01-G08:unexecuted, B05-E07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 21 | `CS-19-c` | A+B | B01-G05 | B01-G05:partial | execution_covered_partial | partial path evidence only |
| 22 | `D-3` | A+B | B04-F02, B04-F05 | B04-F02:unexecuted, B04-F05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 23 | `D-3a'` | A+B | B04-F02 | B04-F02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 24 | `D-B4-A` | A+B | B02-V04, B02-V08 | B02-V04:unexecuted, B02-V08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 25 | `D-B4-B` | A+B | B02-V03, B02-V05, B02-V09 | B02-V03:unexecuted, B02-V05:unexecuted, B02-V09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 26 | `D-B5-1` | A+B | B03-D02, B03-D03, B03-D07 | B03-D02:unexecuted, B03-D03:unexecuted, B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 27 | `D-B5-2` | A+B | B03-D05, B03-D07 | B03-D05:unexecuted, B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 28 | `D-B6-A` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 29 | `D-B6-B` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 30 | `D-B6-C` | A+B | B04-F06, B01-G03 | B04-F06:unexecuted, B01-G03:partial | execution_covered_partial | partial path evidence only |
| 31 | `D-B6-D` | B | B02-V02, B04-F07 | B02-V02:unexecuted, B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 32 | `D-B6-E` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 33 | `D-B6-F` | A+B | B04-F07, B04-F09 | B04-F07:unexecuted, B04-F09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 34 | `D-B6-G` | B | B04-F07, B04-F08 | B04-F07:unexecuted, B04-F08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 35 | `D-B7-A` | A+B | B04-F08, B04-F10 | B04-F08:unexecuted, B04-F10:restricted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 36 | `D-T9-1` | A+B | B04-F08, B04-F09 | B04-F08:unexecuted, B04-F09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 37 | `OB-3` | B | B04-F08, B04-F09 | B04-F08:unexecuted, B04-F09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 38 | `OB-6` | B | B04-F02, B05-E09 | B04-F02:unexecuted, B05-E09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 39 | `OB-7` | B | B02-V06 | B02-V06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 40 | `OB-8` | B | B05-E11 | B05-E11:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 41 | `OB-9` | B | B02-V02, B03-D03 | B02-V02:unexecuted, B03-D03:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 42 | `OB-11` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 43 | `OB-12` | B | B04-F11 | B04-F11:restricted | undecidable_restricted | shared kernel/bridge restricted (§4.15) |
| 44 | `OB-16` | B | B02-V07, B02-V08 | B02-V07:unexecuted, B02-V08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 45 | `OB-17` | A+B | B04-F06 | B04-F06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 46 | `OB-18` | B | B03-D01, B03-D02 | B03-D01:executed, B03-D02:unexecuted | execution_covered | full path evidence |
| 47 | `D-T9B-2` | A+B | B03-D01 | B03-D01:executed | execution_covered | full path evidence |
| 48 | `OB-19` | B | B01-G05 | B01-G05:partial | execution_covered_partial | partial path evidence only |
| 49 | `OB-20` | B | B04-F06, B04-F08 | B04-F06:unexecuted, B04-F08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 50 | `D-T9C-1` | A+B | B03-D01, B03-D02 | B03-D01:executed, B03-D02:unexecuted | execution_covered | full path evidence |
| 51 | `D-T9C-2` | A+B | B03-D03, B03-D07 | B03-D03:unexecuted, B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 52 | `D-T9B-1` | A+B | B04-F10, B04-F11 | B04-F10:restricted, B04-F11:restricted | undecidable_restricted | shared kernel/bridge restricted (§4.15) |
| 53 | `D-T9D-1` | A+B | B01-G05, B01-G08 | B01-G05:partial, B01-G08:unexecuted | execution_covered_partial | partial path evidence only |
| 54 | `D-T9D-2` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 55 | `OB-25` | A+B | B03-D03, B03-D07 | B03-D03:unexecuted, B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 56 | `OB-26` | A+B | B04-F08, B04-F10 | B04-F08:unexecuted, B04-F10:restricted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 57 | `D-T9H-1` | A+B | B04-F10 | B04-F10:restricted | undecidable_restricted | shared kernel/bridge restricted (§4.15) |
| 58 | `OB-28` | A+B | B05-E06, B04-F07 | B05-E06:unexecuted, B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 59 | `OB-29` | B | B03-D01, B01-G08 | B03-D01:executed, B01-G08:unexecuted | execution_covered | full path evidence |
| 60 | `OB-30` | B | B01-G02, B05-E09 | B01-G02:partial, B05-E09:unexecuted | execution_covered_partial | partial path evidence only |
| 61 | `OB-31` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 62 | `OB-32` | B | B02-V03, B02-V05 | B02-V03:unexecuted, B02-V05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 63 | `OB-33` | B | B02-V09, B02-V04 | B02-V09:unexecuted, B02-V04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 64 | `OB-34` | B | B02-V06, B03-D01 | B02-V06:unexecuted, B03-D01:executed | execution_covered | full path evidence |
| 65 | `OB-35` | B | B01-G07, B05-E06, B04-F14 | B01-G07:unexecuted, B05-E06:unexecuted, B04-F14:executed | execution_covered | full path evidence |
| 66 | `T17-1` | B | B02-V01, B02-V02, B02-V03, B02-V05, B02-V06, B02-V07, B02-V08, B02-V09 | B02-V01:executed, B02-V02:unexecuted, B02-V03:unexecuted, B02-V05:unexecuted, B02-V06:unexecuted, B02-V07:unexecuted, B02-V08:unexecuted, B02-V09:unexecuted | execution_covered | full path evidence |
| 67 | `T17-2` | B | B01-G08, B03-D07, B04-F07 | B01-G08:unexecuted, B03-D07:unexecuted, B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 68 | `T17-3` | B | B04-F07, B02-V02 | B04-F07:unexecuted, B02-V02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 69 | `T17-4` | B | B04-F07, B03-D07, B02-V02 | B04-F07:unexecuted, B03-D07:unexecuted, B02-V02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 70 | `case1` | B | B01-G01 | B01-G01:equivalent | execution_covered | full path evidence |
| 71 | `case2` | B | B01-G02 | B01-G02:partial | execution_covered_partial | partial path evidence only |
| 72 | `case3` | B | B01-G03 | B01-G03:partial | execution_covered_partial | partial path evidence only |
| 73 | `case4` | B | B01-G03 | B01-G03:partial | execution_covered_partial | partial path evidence only |
| 74 | `case5` | B | B02-V07 | B02-V07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 75 | `case6` | B | B04-F02, B03-D07 | B04-F02:unexecuted, B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 76 | `case7` | B | B01-G05 | B01-G05:partial | execution_covered_partial | partial path evidence only |
| 77 | `case8` | B | B01-G07 | B01-G07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 78 | `case9` | B | B01-G06 | B01-G06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 79 | `case10` | B | B05-E09 | B05-E09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 80 | `case11` | B | B01-G04 | B01-G04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 81 | `case12` | B | B01-G04 | B01-G04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 82 | `case13` | B | B01-G04 | B01-G04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 83 | `case14` | B | B01-G03 | B01-G03:partial | execution_covered_partial | partial path evidence only |
| 84 | `case15` | B | B02-V01 | B02-V01:executed | execution_covered | full path evidence |
| 85 | `case16` | B | B02-V01 | B02-V01:executed | execution_covered | full path evidence |
| 86 | `case17` | B | B02-V01 | B02-V01:executed | execution_covered | full path evidence |
| 87 | `case18` | B | B02-V02 | B02-V02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 88 | `case19` | B | B02-V03, B02-V05 | B02-V03:unexecuted, B02-V05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 89 | `case20` | B | B02-V04 | B02-V04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 90 | `case21` | B | B02-V05 | B02-V05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 91 | `case22` | B | B02-V06 | B02-V06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 92 | `case23` | B | B02-V07 | B02-V07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 93 | `case24` | B | B02-V08 | B02-V08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 94 | `case25` | B | B03-D01 | B03-D01:executed | execution_covered | full path evidence |
| 95 | `case26` | B | B03-D02 | B03-D02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 96 | `case27` | B | B03-D03 | B03-D03:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 97 | `case28` | B | B03-D03 | B03-D03:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 98 | `case29` | B | B03-D03, B03-D06 | B03-D03:unexecuted, B03-D06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 99 | `case30` | B | B03-D10 | B03-D10:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 100 | `case31` | B | B01-G02, B04-F02 | B01-G02:partial, B04-F02:unexecuted | execution_covered_partial | partial path evidence only |
| 101 | `case32` | B | B03-D07 | B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 102 | `case33` | B | B03-D04 | B03-D04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 103 | `case34` | B | B03-D04 | B03-D04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 104 | `case35` | B | B03-D05 | B03-D05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 105 | `case36` | B | B03-D05 | B03-D05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 106 | `case37` | B | B03-D05 | B03-D05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 107 | `case38` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 108 | `case39` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 109 | `case40` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 110 | `case41` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 111 | `case42` | B | B04-F07, B02-V02 | B04-F07:unexecuted, B02-V02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 112 | `case43` | B | B04-F07, B02-V04 | B04-F07:unexecuted, B02-V04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 113 | `case44` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 114 | `case45` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 115 | `case46` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 116 | `case47` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 117 | `case48` | B | B04-F07, B05-E12 | B04-F07:unexecuted, B05-E12:new_missing | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 118 | `case49` | B | B04-F07, B05-E15 | B04-F07:unexecuted, B05-E15:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 119 | `case50` | B | B04-F11 | B04-F11:restricted | undecidable_restricted | shared kernel/bridge restricted (§4.15) |
| 120 | `case51` | A+B | B04-F10 | B04-F10:restricted | undecidable_restricted | shared kernel/bridge restricted (§4.15) |
| 121 | `case52` | B | B04-F02 | B04-F02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 122 | `case53` | B | B04-F04 | B04-F04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 123 | `case54` | B | B04-F07, B04-F10 | B04-F07:unexecuted, B04-F10:restricted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 124 | `case55` | B | B03-D05 | B03-D05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 125 | `case56` | B | B05-E01 | B05-E01:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 126 | `case57` | B | B05-E02 | B05-E02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 127 | `case58` | B | B05-E02 | B05-E02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 128 | `case59` | B | B05-E03 | B05-E03:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 129 | `case60` | B | B05-E03 | B05-E03:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 130 | `case61` | B | B05-E04 | B05-E04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 131 | `case62` | B | B05-E04 | B05-E04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 132 | `case63` | B | B05-E04 | B05-E04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 133 | `case64` | B | B05-E05, B03-D06 | B05-E05:unexecuted, B03-D06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 134 | `case65` | B | B05-E09 | B05-E09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 135 | `case66` | B | B05-E11 | B05-E11:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 136 | `case67` | B | B05-E13 | B05-E13:new_missing | uncovered_new_path | new path not produced (P-N3/P-N4) |
