# f29 W2 · 通道 B 执行报告（2026-11-02）

> 设备：dev-21（offset 21） · CDP 9354 · 共享核 4096（仅临时目录实例） · 单次批 ≤5min。

## 一、WP5 · 24 格矩阵（16 可运行 + 8 N/A）

| 格 | 判定 | 生效 source | migration | mask | token | context 数 | masked | projection |
|---|---|---|---|---|---|---|---|---|
| 01 | PASS | project | migrated | mask | 224 | 6 | 12 | 0 |
| 02 | PASS | project | migrated | dual_projection | 227 | 6 | 0 | 12 |
| 03 | PASS | project | migrated | compat | 735 | 18 | 0 | 0 |
| 04 | PASS | global | migrated | mask | 85 | 6 | 12 | 0 |
| 05 | PASS | global | migrated | dual_projection | 85 | 6 | 0 | 12 |
| 06 | PASS | global | migrated | compat | 595 | 18 | 0 | 0 |
| 07 | PASS | project | compat | compat | 709 | 18 | 0 | 0 |
| 08 | PASS | global | compat | compat | 595 | 18 | 0 | 0 |
| 09 | PASS | project | compat | compat | 510 | 12 | 0 | 0 |
| 10 | PASS | project | compat | compat | 510 | 12 | 0 | 0 |
| 11 | PASS | project | compat | compat | 510 | 12 | 0 | 0 |
| 12 | PASS | project | compat | compat | 510 | 12 | 0 | 0 |
| 13 | PASS | project | migrated | mask | 224 | 6 | 12 | 0 |
| 14 | PASS | project | migrated | dual_projection | 227 | 6 | 0 | 12 |
| 15 | PASS | project | migrated | compat | 735 | 18 | 0 | 0 |
| 16 | PASS | global | migrated | mask | 85 | 6 | 12 | 0 |
| 17 | PASS | global | migrated | dual_projection | 85 | 6 | 0 | 12 |
| 18 | PASS | global | migrated | compat | 595 | 18 | 0 | 0 |
| 19 | PASS | project | compat | compat | 709 | 18 | 0 | 0 |
| 20 | PASS | global | compat | compat | 595 | 18 | 0 | 0 |
| 21 | PASS | project | compat | compat | 510 | 12 | 0 | 0 |
| 22 | PASS | project | compat | compat | 510 | 12 | 0 | 0 |
| 23 | PASS | project | compat | compat | 510 | 12 | 0 | 0 |
| 24 | PASS | project | compat | compat | 510 | 12 | 0 | 0 |

**汇总**：24/24 PASS；器械自检 = PASS；红先证 = PASS（17 条，RED 全 AssertionError / GREEN 全 PASS）。

**诚实边界**：13–20 的迁移产物为夹具预置；加载清单 = E6 决策投影（WP4 核侧 mask 未实现）；token 为 4 字符/token 估算，仅作方向性比较。

## 二、WP2 · 迁移选择面

| 检查 | 结果 |
|---|---|
| dialog_opened | True |
| six_pairs_rendered | True |
| readonly_hint | True |
| uncheck_took_effect | True |
| summary_shows_4_of_6 | True |
| confirm_enabled | True |
| written_anchor | True |
| file_exists | True |
| json_parsed | True |
| mode_pending | True |
| source_policy_readonly | True |
| sources_both | True |
| pairs_equal_selection | True |
| pairs_nonempty | True |
| source_fingerprint_unchanged | True |
| source_dirs_all_present | True |
| no_target_copy | True |

红先证 = PASS（8 条）；**迁移转换执行 = 当前不可判定**（eureka-migration skill 的真实模型回合未在本轮执行（无 agent 回合窗口/成本）；本脚本只验证选择面 + selection 落盘 + 源只读对账。）。

## 三、WP6 · 双档 reload

| 档 | 检查 | 结果 |
|---|---|---|
| FC6a | initial_v1 | True |
| FC6a | instance_cache_holds_v1_until_reload | True |
| FC6a | reload_returns_v2 | True |
| FC6a | readback_v2 | True |
| FC6a | instance_not_disposed | True |
| FC6b | skill_visible_before | True |
| FC6b | light_keeps_old_cache | True |
| FC6b | heavy_disposed | True |
| FC6b | heavy_rebuilds_skill_v2 | True |

- FC6a = **PASS**；FC6b = **PASS**；红先证 = **PASS**（6 条）。
- 共享核 4096 owner：[34132] → [34132]；桥 8770：[12320] → [12320]；工程目录零 dispose。

## 四、三值

| 项 | 三值 |
|---|---|
| WP5 / FC5 | **未闭合**（通道 B 已绿；剩余 = WP4 核侧 mask） |
| WP2 / FC2 | **未闭合**（选择面绿；转换执行 当前不可判定） |
| WP6 / FC6a / FC6b | **已闭合（通道 A+B）** |
| f29 支线 | **未闭合** |
