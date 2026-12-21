# F17-U1 归因分析摘要（2026-10-06T02:40:30）

- 判定：collapse_rounds=[1] attribution=['renderer-batching'] selfcheck_pass=True

| 轮 | sub | arrTx | arrTh | gesGen | gesThink | envTx | envTh | updDisp | mut | frames | 最大burst(n/帧/span) | app聚合 | 分类 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | False | 68 | 0 | 68 | 0 | 68 | None | 2 | 14 | 232 | 68/3/423.4 | throttle-bound(disp<=7.5/s≈1/150ms) | renderer-batching(throttle-bounded dispatch; arrival-fine@renderer) |
| 2 | False | 74 | 0 | 74 | 0 | 74 | None | 44 | 145 | 481 | 74/163/5150.5 | throttle-bound(disp<=7.5/s≈1/150ms) | no-collapse |
| 3 | False | 69 | 0 | 69 | 0 | 69 | None | 32 | 119 | 284 | 69/71/4991.6 | throttle-bound(disp<=7.5/s≈1/150ms) | no-collapse |
| 4 | False | 75 | 0 | 75 | 0 | 75 | None | 34 | 132 | 667 | 75/463/5222.0 | throttle-bound(disp<=7.5/s≈1/150ms) | no-collapse |
| 5 | False | 89 | 0 | 89 | 0 | 89 | None | 43 | 147 | 933 | 89/718/6556.3 | throttle-bound(disp<=7.5/s≈1/150ms) | no-collapse |
| 6 | False | 73 | 0 | 73 | 0 | 73 | None | 35 | 135 | 754 | 73/537/5338.2 | throttle-bound(disp<=7.5/s≈1/150ms) | no-collapse |

饱和窗：[[158218.5, 161718.5, 240], [182218.5, 188218.5, 240], [209218.5, 213718.5, 240]]
动画驱动候选（饱和窗内样本数 top）：
- samples=42 name=react-spinners-BeatLoader-beat dur=874.9999999999999 iter=None hint=div.sc-emMPjM.bcuLcn>span>span txt=
- samples=8 name=None dur=120 iter=1 hint=span>span>span txt=
- samples=2 name=None dur=300 iter=1 hint=div.sc-fbUgXY.iDjBBL.message>div.sc-hwkwBN.kmGefd.sc-chKHoF>div.block-wrapper txt=这段的

器械自检：{"S1_hooks": true, "S2_record_selftest": true, "S3_arrival_nonzero": true, "S4_dispatch_update_nonzero": true, "S5_mutation_nonzero": true, "S6_sat_anim_samples": true, "S6_note": "饱和窗 3 段 / 窗内动画样本 14", "arrival_env_ratios": [[1, 68, 68, 1.0], [2, 74, 74, 1.0], [3, 69, 69, 1.0], [4, 75, 75, 1.0], [5, 89, 89, 1.0], [6, 73, 73, 1.0]], "sse_vs_ges": [[1, 68, 68, 0, 0], [2, 74, 74, 0, 0], [3, 69, 69, 0, 0], [4, 75, 75, 0, 0], [5, 89, 89, 0, 0], [6, 73, 73, 0, 0]], "S7_sse_le_ges": true, "S7_text_exact_n": 6, "S7_two_source_ok": true, "S7_n": 12}