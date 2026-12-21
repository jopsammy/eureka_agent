# f27 r8 live · 逐帧 / 逐 commit 表

> 生成：`tools/make_tables.py`；rAF 采样约 120Hz（dt≈8.3ms），MutationObserver 逐 commit。

## swap r4 · rAF 逐帧（ghost→replacement 窗口）

| idx | t(ms) | dt(ms) | ghost | real child | swapMark | panel/chip |
|---|---|---|---|---|---|---|
| 385 | 404243.4 |  | 0 | - | 0 | working/working |
| 386 | 404285.1 | 41.7 | 0 | - | 0 | working/working |
| 387 | 404451.8 | 166.7 | 1 | - | 0 | working/working |
| 388 | 404526.8 | 75.0 | 1 | - | 0 | working/working |
| 389 | 404551.8 | 25.0 | 1 | - | 0 | working/working |
| 390 | 404560.2 | 8.4 | 1 | - | 0 | working/working |
| 391 | 404568.5 | 8.3 | 1 | - | 0 | working/working |
| 392 | 404576.7 | 8.2 | 1 | - | 0 | working/working |
| 393 | 404585.2 | 8.5 | 1 | - | 0 | working/working |
| 394 | 404593.5 | 8.3 | 0 | session_1793675961105_hp27izrp9 | 1 | working/working |
| 395 | 404652 | 58.5 | 0 | session_1793675961105_hp27izrp9 | 1 | working/working |
| 396 | 404660.1 | 8.1 | 0 | session_1793675961105_hp27izrp9 | 1 | working/working |
| 397 | 404668.4 | 8.3 | 0 | session_1793675961105_hp27izrp9 | 1 | working/working |


## swap r4 · MutationObserver 逐 commit（同批增删 = 同帧）

| i | t(ms) | ghost | child | swapMark | +added | -removed | attrChg | panel/chip |
|---|---|---|---|---|---|---|---|---|
| 13 | 404243.1 | 0 | - | - | 6 | 6 | 0 | working/working |
| 14 | 404341.8 | 0 | - | - | 10 | 8 | 0 | working/working |
| 15 | 404369.6 | 1 | - | - | 2 | 0 | 0 | working/working |
| 16 | 404422.4 | 1 | - | - | 6 | 6 | 0 | working/working |
| 17 | 404442.9 | 1 | - | - | 0 | 1 | 0 | working/working |
| 18 | 404544.6 | 0 | session_1793675961105_hp27izrp9 | same-frame | 10 | 6 | 0 | working/working |
| 19 | 405211.3 | 0 | session_1793675961105_hp27izrp9 | - | 0 | 0 | 3 | working/working |
| 20 | 406001.6 | 0 | session_1793675961105_hp27izrp9 | - |  |  |  | working/working |


## swap r5 · rAF 逐帧（ghost→replacement 窗口）

| idx | t(ms) | dt(ms) | ghost | real child | swapMark | panel/chip |
|---|---|---|---|---|---|---|
| 373 | 417353.8 |  | 0 | - | 0 | working/working |
| 374 | 417395.4 | 41.6 | 0 | - | 0 | working/working |
| 375 | 417512.1 | 116.7 | 1 | - | 0 | working/working |
| 376 | 417595.5 | 83.4 | 1 | - | 0 | working/working |
| 377 | 417695.5 | 100.0 | 1 | - | 0 | working/working |
| 378 | 417828.8 | 133.3 | 1 | - | 0 | working/working |
| 379 | 417837.2 | 8.4 | 1 | - | 0 | working/working |
| 380 | 417845.4 | 8.2 | 0 | session_1793675974213_117q14exr | 1 | working/working |
| 381 | 417870.5 | 25.1 | 0 | session_1793675974213_117q14exr | 0 | working/working |
| 382 | 417920.5 | 50.0 | 0 | session_1793675974213_117q14exr | 0 | working/working |
| 383 | 417928.8 | 8.3 | 0 | session_1793675974213_117q14exr | 0 | working/working |


## swap r5 · MutationObserver 逐 commit（同批增删 = 同帧）

| i | t(ms) | ghost | child | swapMark | +added | -removed | attrChg | panel/chip |
|---|---|---|---|---|---|---|---|---|
| 12 | 416953.5 | 0 | - | - | 1 | 0 | 3 | working/working |
| 13 | 417403 | 0 | - | - | 11 | 9 | 0 | working/working |
| 14 | 417425.2 | 1 | - | - | 2 | 0 | 0 | working/working |
| 15 | 417485.9 | 1 | - | - | 7 | 7 | 0 | working/working |
| 16 | 417510.5 | 1 | - | - | 0 | 1 | 0 | working/working |
| 17 | 417588.1 | 1 | - | - | 7 | 7 | 0 | working/working |
| 18 | 417669.6 | 1 | - | - | 7 | 7 | 0 | working/working |
| 19 | 417769.9 | 0 | session_1793675974213_117q14exr | same-frame | 5 | 1 | 0 | working/working |
| 20 | 417818.4 | 0 | session_1793675974213_117q14exr | - | 6 | 6 | 3 | working/working |
| 21 | 418781 | 0 | session_1793675974213_117q14exr | - | 6 | 7 | 0 | working/working |
| 22 | 418832.5 | 0 | session_1793675974213_117q14exr | - | 7 | 6 | 0 | working/working |

