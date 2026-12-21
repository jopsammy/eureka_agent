# F17-U1 归因分析摘要（2026-10-06T02:40:15）

- 判定：collapse_rounds=[] attribution=['no-live-collapse-round(见 offline U-1a)'] selfcheck_pass=True

| 轮 | sub | arrTx | arrTh | gesGen | gesThink | envTx | envTh | updDisp | mut | frames | 最大burst(n/帧/span) | app聚合 | 分类 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | False | 0 | 0 | 0 | 0 | 45 | 0 | 20 | 83 | 282 | None/None/None | None | no-burst |
| 2 | False | 0 | 0 | 0 | 0 | 122 | 100 | 35 | 138 | 553 | None/None/None | None | no-burst |
| 3 | True | 0 | 0 | 0 | 0 | 166 | 231 | 50 | 106 | 5586 | None/None/None | None | no-burst |
| 4 | True | 0 | 0 | 78 | 11 | 67 | 0 | 31 | 78 | 4841 | None/None/None | None | no-burst |
| 5 | True | 34 | 20 | 70 | 251 | 0 | 0 | 26 | 84 | 2791 | 34/313/2335.2 | throttle-bound(disp<=7.5/s≈1/150ms) | no-collapse |
| 6 | False | 183 | 14 | 184 | 129 | 0 | 0 | 98 | 313 | 3638 | 149/1345/11302.7 | throttle-bound(disp<=7.5/s≈1/150ms) | no-collapse |

饱和窗：[[160967.0, 201467.0, 240], [333467.0, 348467.0, 240], [396967.0, 416467.0, 240], [444467.0, 473467.0, 240]]
动画驱动候选（饱和窗内样本数 top）：
- samples=291 name=react-spinners-BeatLoader-beat dur=874.9999999999999 iter=None hint=div.sc-emMPjM.bcuLcn>span>span txt=
- samples=62 name=animation-rotate dur=750 iter=None hint=div.shrink-0>span.sc-gLivYR.wtfcQ>svg txt=
- samples=37 name=None dur=120 iter=1 hint=span>span>span txt=
- samples=16 name=antSpinMove dur=1000 iter=None hint=span.ant-spin-dot-holder>span.ant-spin-dot.ant-spin-dot-spin>i.ant-spin-dot-item txt=
- samples=14 name=None dur=300 iter=1 hint=div.sc-fbUgXY.iDjBBL.message>div.sc-hwkwBN.kmGefd.sc-chKHoF>div.block-wrapper txt=思考中（用时 0.1 秒）
- samples=9 name=None dur=1200 iter=None hint=div.sc-bsDpAt.PLAst>div.sc-clTrsv.klavLg>div txt=
- samples=4 name=bLzfYx dur=2400 iter=None hint=div.sc-edEsM.eDeOuU>div.sc-ezVCTl.jLzami>div.sc-jCfmij.dNUPi txt=explore 正在被委派：统计modules目录py文件数 (@explore
- samples=4 name=antRotate dur=1200 iter=None hint=div.ant-spin.ant-spin-sm.ant-spin-spinning>span.ant-spin-dot-holder>span.ant-spin-dot.ant- txt=
- samples=4 name=None dur=1400 iter=None hint=div.sc-ezVCTl.jLzami>div.sc-fgnnHK.iXTRle>div txt=
- samples=2 name=None dur=83.32999999998947 iter=1 hint=span>span>span txt=

器械自检：{"S1_hooks": true, "S2_record_selftest": true, "S3_arrival_nonzero": true, "S4_dispatch_update_nonzero": true, "S5_mutation_nonzero": true, "S6_sat_anim_samples": true, "S6_note": "饱和窗 4 段 / 窗内动画样本 99", "arrival_env_ratios": [[1, 0, 45, 0.0], [2, 0, 222, 0.0]], "sse_vs_ges": [[5, 34, 70, 20, 251], [6, 183, 184, 14, 129]], "S7_sse_le_ges": true, "S7_text_exact_n": 1, "S7_two_source_ok": true, "S7_n": 4}