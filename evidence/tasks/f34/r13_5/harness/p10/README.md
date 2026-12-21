# P10 证据索引 · B-new / B-new-nplus / A1 / A2（R13.5，2026-11-13）

> 人类裁 A：只跑 single-tier；不跑 7 tier；不进 R14 优化；不改 N++ 默认。
> 本叶只写 `test_reports/f34/r13_5/**`；未改产品 / `public/` / cherry / U0 / `r12_equiv3` / F701 freeze。

## 1. 运行命令与墙

| 步骤 | 命令 | wall |
|---|---|---:|
| B-new smoke（字面门） | `python harness/run_p10.py --arm b_new --smoke-only` | 153.1 s |
| B-new 正式（7 case × 3 请求） | `python harness/run_p10.py --arm b_new --skip-smoke` | 759.5 s |
| A1（B-new 栈，2 case 确认） | `python harness/run_p10.py --arm a1_frame_only --skip-smoke --cases 2` | 253.8 s |
| A2（B-new 栈） | `python harness/run_p10.py --arm a2_quiescent --skip-smoke --cases 2` | 53.8 / 95.9 s（两次均 BLOCKED） |
| A2 补充（旧核栈，明确标注） | `python harness/run_p10_supp.py --arm a2 --cases 7 --samples 3` | 48.0 s（全部 `resource_avail_low`） |
| 诊断（只读） | `python harness/run_p10.py --arm b_new --diag-only` | 51.0 s |
| 分析 | `python analyze_arms.py --p10` | <1 s |

每 case 经 F40 `test_reports/_harness/test_entry_adapter.py`：case 120s / whole 120s / step 30s / stall 30s；外层 135s。全部无窗启动。

## 1.5 实例与顺序（独立起栈，不同实例切核/切 N++）

执行顺序：`B-new smoke` → `B-new formal` → `A1(B-new)` → `A2(B-new)` → `A2 supp(old kernel)` → `B-new-nplus condition check`（未起栈）。
每个 `run_p10.py` / `run_p10_supp.py` 调用都**独立起栈、跑完即清理**；B-new-nplus 若条件成立也会是独立实例（本次条件不成立 ⇒ 未启动）。**不存在同实例 OFF→ON 切臂**。
A1/A2 的实例 = `dev-51`（vite 5224 / cdp 9384 / api 23384）；B-new 内核面 = bridge 8771 → prokaryon 23336；补充臂 = 旧桥 8770 → 旧核 4096。

## 2. 结果

| arm | 状态 | n | 证据 |
|---|---|---:|---|
| B-new（F34 A_main） | **UNDECIDABLE**（F34 面缺失） | 7 attempts / 0 valid | `raw/b_new_p10/**`、`f40/p10_b_new_p10_*` |
| B-new smoke（字面门） | **PASS**：truth child + nonce + terminal | 1 | `f40/p10_b_new_p10_smoke_check/smoke_child_check.json` |
| B-new-nplus | **SKIPPED(condition)** | 0 | `analysis/arms.json` |
| A1-frame-only（B-new） | **UNDECIDABLE**（无 UI 目标） | 2 / 0 | `raw/a1_frame_only_p10/**` |
| A2-quiescent（B-new） | **BLOCKED**（无 UI 目标 + resource） | 0 | `f40/p10_a2_quiescent_p10_*/summary.json` |
| A0-static | PASS（复用 P9 n=100） | 100 | `harness/p9_final_summary.json` |

## 3. 根因（P8 之后的新缺口）

1. smoke 在 prokaryon truth DB 按 nonce 找到 child：`child_created_in_truth=true`、`nonce_in_child_text=true`、`child_terminal_present=true`（`reason=interrupted`）；红先证（伪造 child / nonce ⇒ AssertionError）两跑 PASS。
2. 但 `GET /session/status` 只有 **1** 条（router `_meta` 不含 shard 内 task 创建的 child）；`child_in_router_status=false`；`child_in_cherry_sessions=null`（`agents.db` 0 行）。⇒ probe 无 `child_cherry`、无 DOM 锚点、无终止帧 ⇒ F34 `A_main` 不可测。
3. 这是 **登记/可见性缺口**，不是 P8 回退：bridge 合成器要求 `session.created.info.parentID` + title 签名 `(@<agent> subagent)`；prokaryon `session.created` 两者皆无。
4. n=21 不可达：blocked 样本每例吃掉 55s stall 窗口，108s case deadline 只容 1 样本（7/7 `TIMEOUT_PARTIAL`）。记录为 **7 attempts**，不把 blocked 写成产品红/绿。

## 4. 红线 / 自检

- **红先证（P10）**：smoke `child_exists` / `nonce_text` 均 RED=AssertionError、GREEN=pass、non-tautological=true。
- **器械自检**：CDP 9384；旧核 404（新 sid）；child nonce 命中；child terminal；帧/记录配对沿用 P6 未放宽断言。
- **未归属**：B-old max abs err 0.0 ms（n=21）；B-new null（非 0）。
- **慢阈值**：95.73 ms（65.73 + 30）；A2 并列 p99 337.1 ms（P9 n=3，含慢簇，不改判据）。

## 5. 清理

- 只按本实例 PID 树：dev 5224/9384/23384、bridge 8771、prokaryon 23336 全部 FREE。
- 共享 4096（pid 29028）/ 8770（pid 17960）/ 23333（pid 32184）owner 不变。
- 各 run `cleanup.verdict=PASS`（`harness/p10/run_*.json`）。

## 6. 偏差与安全登记（显式）

1. **A1/A2 补充臂**：B-new 栈无法承载 UI 可终止 child；A1/A2 是渲染侧臂，故尝试在旧核 dev-51 栈（P9 同设备）扩到 n≥21，但被 `resource_avail_low`（avail 6117MB < 6144MB）拦下；**未获新数据**，不冒充指令臂。
2. **P5 证据密钥**：`provider_fix/e2e/e2e_result.json` 旧字段 `_key` 含明文 provider key（该文件为 P5/P6 遗留）。P10 已将其替换为 `_key_redacted`（保留说明，未保留原值）。**该 key 已暴露于本仓工作区，建议轮换。**
3. key 在 P10 只读注入子进程 env；未打印、未落盘、未进 argv。
4. **verdict 校正**：`run_p10.py` / `run_p10_supp.py` 最初把“cases 跑完”记为 PASS；已按四值口径修正为 `n_valid=0 ⇒ UNDECIDABLE`（b_new/a1）或 `BLOCKED`（a2/supp_a2），并保留 `verdict_before_correction`。底层 F40 `result.json` 未改。
