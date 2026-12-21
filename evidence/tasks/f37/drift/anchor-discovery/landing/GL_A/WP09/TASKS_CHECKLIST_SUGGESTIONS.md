# 主线程建议：tasks.md §3.2 WP-09 行 + checklist WP-09 行

> 本文件只是建议文本；**本叶未写 `.trae/specs/**`**（硬边界）。主线程确认后再改锚点。
> 数据源：`ledger.json`、`gn004/WP09_R3/**`、`rerun_20261116/run2/**`、`CLOSEOUT_FINAL_20261115.md`。

## 1. `tasks.md §3.2` WP-09 行（建议替换 `待回填（启动后）` / `未开始`）

```markdown
| WP-09 | W3 | general | Δ100 tree/checkpoint 优化（pack on 产品路径；O(1) pack-depth） | L1 `ses_e297c783dffe4cORmnwN9ofk9E`；L2_followup `ses_e2080c289ffekfVKMJkSleYlDM`；L3 `ses_e297c23cdffeLgU3c0bPKfpbux`；L4_V3 `ses_e21475b0affeft6P2Q0VSasZ2w`；L4_PACK `ses_e21298e31ffeP8g9gC9gDU0Hp4`；L4_PACK_FINAL `ses_e2061a777ffeKjXEjpEQ7hy4E8`；L4_PREV `ses_e22f3f736ffeqBVZJAd7wZ3dh4`；R3_RERUN `ses_e1dc08d58ffeTAa1LZ7JuZ4Xtw`；GN-004 R3 `ses_e1dd72b0bffeBvx25z14llRZth`；R3 Leaf-F `ses_e1df865f7ffeF32jO4NU1wAxCo`；Leaf-M `ses_e1defa22bffeLzYfXZYCyqTC3u`；Leaf-V2 `ses_e1deada79ffe51OWz7GSLLP3Ov`；Leaf-V2b `ses_e1ddfc17dffe8gZ1aCh0q4LKFB` | `landing/GL_A/WP09/**` | GL-A | 回 WP-02 检查点 | **未闭合（待 GN-004 汇总/人类 [V]）**：1e4 pack 5/5 median ≤50（38.9494–49.6005；rerun 47.5483）；V3 56.9–71.1 非产品门；f38 103/37；crash 1000/1000；`can_close=false` |
```

## 2. `checklist.md` WP-09 行（建议新增；当前 checklist 无 WP-09 行）

建议位置：C-AD-14 行之后（或 WP-08 相关行之后），作为 WP-09 专用闭合信号：

```markdown
| **WP-09** | 1e4 Δ100（100 change + 1 checkpoint）×6 轮 **median ≤50ms**（pack on 产品路径；V3 pack-off 不纳入产品门）；f38/crash 回归无损 | `gn004/WP09_R3/**`、`landing/GL_A/WP09/rerun_20261116/run2/**`、`ledger.json` | 6 轮 median 复算；f38 103/37；crash 1000/1000/seq1/integrity ok | **PASS（判据）**：R3 5/5 38.9494/43.6423/43.5048/41.4107/49.6005；rerun 47.5483；**V3 57.4467 非产品门（scope 残差）**；**WP-09 未闭合**（GN-004 汇总+人类 [V]；`can_close=false`） |
```

## 3. 同步口径

- `samples_over_50_run_A` = **3/6 (59.9064, 52.8073, 50.3669)**（旧 2/6 作废）。
- `numbers_provenance` 指向 **O(1) 后代码 + R3 5/5 + rerun run_id `20261116T024855Z_31324`**，不是 pre-O(1) FINAL_PACK。
- retention/compaction、sqlite GC blob hash 由 **WP-08 已交付**；V3 56.9–71.1 >50 为 **scope 残差，不是产品门红**。
- `can_close_wp09` 仍由 **GN-004 汇总 + 人类 [V]** 决定，本文件不自行闭合。
