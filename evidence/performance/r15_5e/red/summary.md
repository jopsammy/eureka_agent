# R15.5e · M1 叶 · A_clean 干净红测（pre-F3 基线）

> 角色：M1 叶（干净红测执行者）。**不自闭合**；判定归上层。
> 纪律：G0（Zero/lelouch）→ popper-sword → popper-sword-coding；探针先于判定；不做探测候选→结论的越级。
> 入口：`test_reports/_harness/test_entry_adapter.py`（经 `run_r155c.py` 内嵌调用）；无直跑探针产出闭合证据。
> 冻结环境：offset 65 / `dev-65`；5239 / 9398 / 23398 / 8775 / 23335；模型 `deepseek:deepseek-flash`。
> 数据：`arms/clean/aggregate.json` + `arms/clean/cases/cNN/case.json`。

## 0. 结论级事实（不含判定）

- `n_valid = 6 / n_attempted = 10`。
- `D_DOM` 六值：**190.4 / 169.2 / 162.1 / 239.5 / 137.7 / 130.1** ⇒ **p50 165.65，p95 227.22**（min 130.1 / max 239.5）。
- `D_commit` p50 **134.0** / p95 189.97；`D_total` p50 **422.65** / p95 617.48。
- `post_idle` 6/6 **null**，`null_reason=f02r9b_instrument_off`（clean 臂设计缺失，**未伪造 0**）。
- CONTRACT §4 的 red 断言（`D_DOM p50 > 100`）：**165.65 > 100 ⇒ 断言成立**（事实陈述）。
- harness 自带 verdict 字符串 = `UNDECIDABLE_AMBIGUOUS_BAND`（其 r15_5c 遗留 clean-band 分类器）；与 CONTRACT §4 的 red 断言**不是同一判据**，并列记录，不互相替代。

## 1. time_wall

| 步骤 | 实际 | 墙 | 证据 |
|---|---:|---|---|
| 1 `--provision` | 1.6s | — | `_step1_provision.log` |
| 2 `--start` | 156.0s（readiness 155.5s @ 8/8 true） | 单次 ≤5min | `_step2_start.log` |
| 3 `--preflight-only` | 2.1s | — | `_step3_preflight.log` |
| 4 `--cases 3 --case-start 1` | 215.2s（批内 213.1s） | 批 ≤215s ✅ | `_step4_cases1-3.log` |
| 5 `--cases 3 --case-start 4` | 145.5s（批内 142.9s） | ✅ | `_step5_cases4-6.log` |
| 6a `--stop`（换实例） | 16.4s | — | `_step6a_stop_restart.log` |
| 6b `--start`（重启） | 66.5s（readiness 66.2s） | — | `_step6b_start_restart.log` |
| 6c `--preflight-only` | 未单独计时（同命令，≈2s） | — | `_step6c_preflight_restart.log` |
| 6d `--cases 2 --case-start 7` | 145.4s（批内 143.5s） | ✅ | `_step6d_cases7-8.log` |
| 6e `--cases 2 --case-start 9` | 90.1s（批内 87.5s） | ✅ | `_step6e_cases9-10.log` |
| 7 `--aggregate` | 0.3s | — | `_step7_aggregate.log` |
| 8 `--stop` | 17.1s | — | `_step8_stop_final.log` |

- 单案最大 wall **76.2s**（≤120s）；**无同号 retry**；**无超墙**。
- 6b 的 `EXIT=-1` 是**操作侧**：我用 `Select-Object -First` 截断输出导致 python stdout EPIPE 提前终止；实例健康性由 6c `PREFLIGHT_OK` 独立复核（非产品行为，登记为操作缺陷）。

## 2. 逐样本四值（缺失一律 null + null_reason，未读成 0）

| case | valid | D_DOM | D_total | D_commit | post_idle | null_reason / 备注 |
|---|---|---:|---:|---:|---|---|
| c01 | ✅ | 190.4 | 446.4 | 148.8 | null | `f02r9b_instrument_off` |
| c02 | ❌ | null | null | null | null | `sample_not_ok:UNDECIDABLE:ui_anchor_zero_no_render_defect_claim`（dom_hits=0） |
| c03 | ✅ | 169.2 | 434.6 | 125.7 | null | `f02r9b_instrument_off` |
| c04 | ✅ | 162.1 | 410.7 | 124.2 | null | `f02r9b_instrument_off` |
| c05 | ✅ | 239.5 | 674.5 | 203.7 | null | `f02r9b_instrument_off` |
| c06 | ❌ | null | null | null | null | `not_measured:f40_BLOCKED:resource_avail_low`（avail_min 5992.7） |
| c07 | ✅ | 137.7 | 410.4 | 142.3 | null | `f02r9b_instrument_off` |
| c08 | ❌ | null | null | null | null | `sample_not_ok:UNDECIDABLE:ui_anchor_zero_no_render_defect_claim`（dom_hits=0） |
| c09 | ✅ | 130.1 | 346.8 | 109.2 | null | `f02r9b_instrument_off` |
| c10 | ❌ | null | null | null | null | `not_measured:f40_BLOCKED:resource_avail_low`（avail_min 6086.7） |

## 3. p50 / p95（n=6 valid；linear-interpolation，同 harness）

| 指标 | p50 | p95 |
|---|---:|---:|
| D_DOM | **165.65** | 227.22 |
| D_commit | **134.0** | 189.97 |
| D_total | **422.65** | 617.48 |
| post_idle | null（n=0） | null |

## 4. 器械自检 4 项（逐案，仅 valid 6 案）

| case | DOM 命中 | needle_found | 端口 owner ∈ 自起树 | raw / stages |
|---|---|---|---|---|
| c01 | 1 ✅ | 2 ✅ | ✅ | 279208B / stages 0，五分量齐 ✅ |
| c03 | 1 ✅ | 2 ✅ | ✅ | 486498B / 0，五分量齐 ✅ |
| c04 | 1 ✅ | 2 ✅ | ✅ | 598333B / 0，五分量齐 ✅ |
| c05 | 1 ✅ | 2 ✅ | ✅ | 866433B / 0，五分量齐 ✅ |
| c07 | 1 ✅ | 2 ✅ | ✅（重启后树 2588/35132） | 282608B / 0，五分量齐 ✅ |
| c09 | 1 ✅ | 2 ✅ | ✅ | 537910B / 0，五分量齐 ✅ |

`stages_n=0` 是 clean 臂 `EUREKA_F02R9B_INSTRUMENT=0` 的设计缺失；按 README §5(1)-6 的 valid 规则以「五分量齐」替代，自检不因此判假。

## 5. 资源

| 项 | 值 |
|---|---|
| preflight#1 avail | 7467 MB（target 8192 未达，hard 6144 通过） |
| preflight#2（重启）avail | 6610 MB |
| valid 6 案 `avail_mb_min` | 6245.6 – 7072.5 MB |
| BLOCKED 案 `avail_mb_min` | c06 5992.7 / c10 6086.7（< 6144，故 BLOCKED，不计入 valid） |
| 本进程 RSS 峰值 | 47.2 MB（≪1GB） |

## 6. 清场

| 项 | 值 |
|---|---|
| verdict | **PASS** |
| 五口 free | 5239 / 9398 / 23398 / 8775 / 23335 全 free |
| 共享面 owner 前 | 8770[28480] / 23336[9712] / 23333[19856] / 4096[] |
| 共享面 owner 后 | **完全相同（未重启、未触碰）** |
| residue | `[]` |
| 清场范围 | 仅自起 PID 树 `taskkill /PID <pid> /T /F`；桥/核走 `--stop` |

## 7. 无效案逐条原因

| case | 归因 | 处置 |
|---|---|---|
| c02 | `UNDECIDABLE(ui_anchor_zero_no_render_defect_claim)` — dom_hits=0，按纪律**不判渲染缺陷** | 记 UNDECIDABLE，不 retry 同号 |
| c06 | `BLOCKED(resource_avail_low)` — 案内 avail 最低 5992.7 < 6144 | 不混算 |
| c08 | 同 c02（重启后实例复现同形） | 记 UNDECIDABLE |
| c10 | `BLOCKED(resource_avail_low)` — 案内 avail 最低 6086.7 | 不混算 |

## 8. 实例分段（每实例 ≤6 例纪律）

- 实例 A：c01–c06（6 例，达上限）→ `--stop`（PASS，五口 free）。
- 实例 B：c07–c10（4 例）；同一 arm / 同一 userData junction，**未重新 provision**（不重置 arm 状态）。

## 9. 证据路径

- 臂根：`test_reports/r15_5e/arms/clean/`
- 聚合：`arms/clean/aggregate.json`（含逐案 rows + instrument）
- 前置/清场：`arms/clean/preflight.json`、`arms/clean/cleanup.json`
- 逐案：`arms/clean/cases/cNN/{case.json,instrument.json,truth.json,timeline.json}`
- F40 九件：`arms/clean/f40/cNN/01_probe_r155c.py/{result,time_wall,preflight,cmd,resources,orphans}.json + stdout/stderr/progress`
- 步骤日志：`test_reports/r15_5e/_step*.log`
- 本汇总：`test_reports/r15_5e/red/summary.json`（机器可读，含逐样本 null_reason 与 time_wall）

## 10. 候选观察（**不作结论**）

1. 渲染层在 dev 下消费 **src**（`cherry-studio-v1.9/electron.vite.config.ts:157` alias → `modules/模块12_集群树可视化/src/index.ts`），`dist/index.js`（mtime 2026-11-16 21:38，sha256 `D76B5B25…ADD28`）**不是**本轮被测路径；因此 dist 未重建**不构成**本轮测量污染——仅登记为观察。
2. 与历史同码样本方向一致（r15_5c clean p50 415.5 n=6；r15_5d green 199.7 n=6；本轮 165.65 n=6），但**绝对电平不可与不同环境余量的轮次直接相减**（r15_5d GN-004 已登记同类混淆）。
3. `dom_hits=0` 两例在实例 A/B 均各出现 1 次，形态稳定，非单实例偶发——归因待 D1/上层处理，本轮不判缺陷。
