# LAND-G2 · f37-anchor-discovery [V] 收口（2026-11-16）

## 1. 人类 [V]

- 2026-11-16：人类接受 f37 落地包（带残差）；范围 = WP-01..09 + LAND 文档 + LAND-GN004 R2。
- 依据：LAND-GN004 R2 = **CAUTION-PASS**；BLK-8 当前 `15EA17B3` **PASS**；P0 当前码 **20/0/1**；C-AD-14 `during=产品 I/O`（人类 2026-11-16 确认）。

## 2. 接受残差

- C-AD-14 CPU-spin **2.06–2.64**（另 3.84）>2.0；冻结「四项同时成立」与 I/O 口径的替代关系按 [V] 接受。
- A-B07 **UNDECIDABLE**（桥断连/回放面；无 dev/live）。
- WP-08：C-AD-16 **4/8**、G-7 `stale=null`、GC keep-roots、R4。
- WP-09：1e4 **5/5**、0.40ms 余量、1e5 **61.28**、1/6>50。
- 通道 B 全 UI 后置；1e6/1e8 边界；WP-05/07/08/09 `can_close=false`。
- `deepseek-v4-flash` 豁免**仅本轮**；v47 标准 `deepseek-flash`。

## 3. G2

- **LAND-G2 = done**；`current-note.md` 已同步 f37 七字段与活跃支线路由。
- **不宣称全包 / S5 全局闭合**；F701-a/F34/f37-homura-s-gun 等未闭合。

## 4. 证据

- LAND-GN004 R2：`test_reports/f37/drift/anchor-discovery/gn004/LAND_R2/LAND_GN004_R2_REVIEW.md`
- BLK-8：`landing/GL_B/WP04/{ledger.json,WIRE_RESULTS_BLK8.md,GL_B_WP04_WIRE_CLOSEOUT.md}`
- P0：`scenarios/evidence/{RUNNER_ROLLUP.json,CURRENT_FINGERPRINT.json}` + `scenarios/RUN_REPORT.md`
- 四锚：`.trae/specs/f37-anchor-discovery/{spec,topology,tasks,checklist,note}.md`
