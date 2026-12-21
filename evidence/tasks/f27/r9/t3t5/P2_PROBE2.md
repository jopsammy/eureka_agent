---
timestamp: "2026-10-28 04:45:00"
issue_id: "模块0-20261028-R9-P2R2"
status: "二轮静态硬化完成；live 未执行；不宣称 R9 闭合"
related_files:
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/p2_common.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/prelive_identity.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v2a_probe.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v2a_batch.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v2b_probe.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v2b_restored_probe.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v3_probe.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v4_probe.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/v4_depth_probe.py"
  - "d:/eureka_agent/test_reports/f27/r9/t3t5/probes/P2_REDFIRST.md"
affected_modules: ["模块0", "模块12"]
---

# R9 W1-β · P-PROBE 二轮硬化（L2-LIVE 交付）

> **一句话**：把开窗身份改为**源码 SHA256 + vite 服务端模块 SHA256** 权威（resource timing 仅辅助）；新增 V2a 批量标定、V2b 受控 reload restored、V3 late task_id/usage 等待、V4 f34_t3 depth-3 观测。**未跑 live、未启 dev/核/桥、未改产品/锚点**；所有 payload `product_verdict=not_evaluated`。**不宣称 live 通过 / R9 闭合。**
>
> L-LIVE 第一轮已证明：V1、V2a（n=1）、V2b 5/6、V4 e2/e4/f34_t2/gov 可观察；**restored、V3、f34_t3 仍为当前不可判定或产品候选缺口**。

---

## 〇、二轮产物与指纹

| 文件 | 行数 | bytes | MD5 |
|---|---:|---:|---|
| `probes/p2_common.py` | 1838 | 77357 | `06BC824C558F284078F0F1B5AA5834C5` |
| `probes/prelive_identity.py` | 252 | 9835 | `A6484F004CD1CEF79EA4A42FF878B649` |
| `probes/v2a_probe.py` | 1032 | 44049 | `0865280E5990E9C14C7FE13DE75D832D` |
| `probes/v2a_batch.py` | 741 | 31773 | `9409A8356F6C916F53E4333AABD0E00E` |
| `probes/v2b_probe.py` | 1163 | 50694 | `8733FCECC20BB1D304E910C14D99CAE2` |
| `probes/v2b_restored_probe.py` | 1067 | 43924 | `76C0DE1AD2B7200AC8D98EC383458A99` |
| `probes/v3_probe.py` | 1876 | 80471 | `6495C8BE1141F21B36C1ABCC78AC2167` |
| `probes/v4_probe.py` | 2682 | 113331 | `E8EABFF00C0BAFF2E3DEF52CFFC5E624` |
| `probes/v4_depth_probe.py` | 1356 | 53330 | `3CAE32374C893222C72FFC2E4CF17666` |

- 写面仅 `test_reports/f27/r9/t3t5/**`；未改产品 / `public/` / rules / AGENTS / current-note / domain / 既有 live 证据。
- 所有探针默认 CDP **9347**，**9333 硬拒**；单次 `--deadline`/`--total-deadline` 上限 **295s**，外层 `wait_for(300)`。

---

## 一、prelive 身份（权威 = 源码 + 服务端模块）

### 1.1 L-LIVE 缺陷与修正

L-LIVE 实测：`performance.getEntriesByType('resource')` 受浏览器 resource timing buffer（≈250）限制，`prelive_gate` 又截断 200；reload 后 entry 集合变化（22 个 `store/*.ts` 移出/22 个 deps/i18n 移入），但**同项 encoded/decoded 全 0、`document.scripts` 全等、hmrUrls 全等**，四个冻结源码 SHA256 全等。⇒ **resource 指纹抖动是器械限制，不是代码变化或 HMR。**

**修正后的权威身份**（`p2_common.py`）：

```
identity = sha256(canonical({
  source_sha256: 9 个冻结源文件,
  served_sha256: 5 个 vite 服务端模块（各取两次、逐字节比较）
}))
```

- 源文件：`AgentSessionMessages.tsx` / `ClusterTreeTrigger.tsx` / `EurekaAgentService.ts` / `useClusterIntentBridge.ts` / `useClusterUsageInstances.ts` / `useClusterRootTurnActive.ts` / `module12 intentGhosts.ts` / `module12 usageInstances.ts` / `module12 dist/index.js`。
- 服务端模块：`/src/pages/agents/components/AgentSessionMessages.tsx`、`/ClusterTreeTrigger.tsx`、`/hooks/useClusterIntentBridge.ts`、`/hooks/useClusterUsageInstances.ts`、`/hooks/useClusterRootTurnActive.ts`。
- **resource timing 只作为 `resource_gate_aux` / `resource_aux` 记录，永不参与 required 判定。**

### 1.2 判定语义

| 情况 | verdict |
|---|---|
| 源文件全可读 + 服务端两次取全等 + 窗口前后 identity 相等 | `observed`（器械） |
| 源文件缺失/不可读、服务端取失败、两次取不等 | `undecidable`（`identity_incomplete` / `served_modules_unstable`） |
| 窗口前后 identity 不等 | `undecidable`（`identity_changed_in_window`） |
| `R9_EXPECT_IDENTITY` 不匹配 | `undecidable`（`identity_expect_mismatch`） |
| resource timing 抖动 | **不影响 verdict**，仅辅助记录 |

### 1.3 命令与可复算

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
$env:R9_CDP_PORT="9347"; $env:R9_VITE_PORT="5187"

# 1) 权威身份基线（双取 + 3s 复读）
python prelive_identity.py --observe 3 --out out\identity_baseline.json
# 输出含 IDENTITY <sha256>；把它写入环境变量，后续探针自动比对
$env:R9_EXPECT_IDENTITY="<上一步输出的 identity>"

# 2) 只看源码（dev 未起时也可做基线；served 失败 => undecidable，不判红）
python prelive_identity.py --observe 0 --out out\identity_source_only.json

# 3) 复算源文件 SHA（与 L-LIVE code_identity 对照）
python -c "import p2_common as P,json;d=P.source_hashes();print(json.dumps({k:v.get('sha256') for k,v in d['files'].items()},ensure_ascii=False,indent=1))"
```

`prelive_identity.py` 的 `--resource-snapshot <prelive_gate.json>` 仅把旧 resource 指纹记为 auxiliary；不参与 `verdict`。

> **注意**：既有 `test_reports/f27/r9/probes/prelive_gate.py` 的 resource 指纹仍可作为辅助门（HMR/窗口静默），但**不得作为开窗身份权威**。L2-LIVE 的权威身份 = `prelive_identity.py` 输出的 `identity`；两者冲突时以 identity 为准，resource 抖动不判红/绿。

---

## 二、V2a 批量标定（2 组 × 8–10 轮）

### 2.1 设计

- 复用 `v2a_probe.run()` 逐轮：真实 prompt、新回合 nonce、idle/composer_ready、注入前 baseline、`pre_injection_clean`、采样、回读、身份 gate。
- **串行**；每轮新回合；`--mode open` 数真实节点。
- 每轮 required 自检：`cdp_connected / anchor_hit / session_selected / composer_ready / injection_readback / time_origin_stable / bundle_stable(identity) / panel_open`；且 `real_node_applicability=applicable`、`new_real_ids` 非空。
- 原始样本：
  - `intent→start` = `timings.items[]` 的 `startAt - intentAt`（仅 new 帧）。
  - `start→DOM` = `timings.pairing[].delta_ms`。
- 聚合：对**原始样本**用 `C.distribution` 求 P50/P95/n；**禁止每轮 P50 再平均**；n<2 ⇒ `null + insufficient_samples`，不判绿。
- **seam**：`start_hold.injected=true` 的轮次单列 `seam_rounds`，排除出产品时延；`ghost_reveal_delay` 单列但不影响这两项。
- `--reveal-delay-ms 0` 为默认；自然 ghost 窗口不可稳定观测时再开注入并标 `injected`。

### 2.2 L2-LIVE 命令（两组分开跑，保证每组 ≤5min）

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
$env:R9_CDP_PORT="9347"; $env:R9_VITE_PORT="5187"
$env:R9_EXPECT_IDENTITY="<prelive_identity 的 identity>"

# 组 A（8 轮；每轮 25s 上限；组上限 280s；总上限 295s）
python v2a_batch.py --groups 1 --group-size 8 --label A `
  --round-deadline 25 --group-deadline 280 --total-deadline 295 `
  --interval 0.075 --mode open --reveal-delay-ms 0

# 组 B（同窗口，紧接组 A；同一 dev 窗口，不 reload）
python v2a_batch.py --groups 1 --group-size 8 --label B `
  --round-deadline 25 --group-deadline 280 --total-deadline 295 `
  --interval 0.075 --mode open --reveal-delay-ms 0
```

> 不要首次就 `--groups 2` 单命令跑满 16 轮：总 295s 会按组公平切分，可能饿死组 B。两组命令共享同一窗口即可。

### 2.3 读取字段

`out/v2a_batch_A_group1_<ts>.json` / `..._summary_<ts>.json`：

- `n_eligible`、`intent_to_start{p50,p95,n,reason}`、`start_to_dom{...}`；
- `seam_rounds`、`reveal_delay_rounds`、`excluded_rounds`；
- `rounds[].self_checks` / `real_node_applicability` / `new_real_ids` / `identity`。

`observed` 仅器械级；`insufficient_eligible_rounds` 不是产品红。

---

## 三、V2b restored：受控 reload 尝试真实 `restored=true`

### 3.1 设计

1. 打开面板 → idle → `identity_before` → baseline/ring 快照；
2. 注入 **start-hold seam**（`__R9_GHOST_START_HOLD_MS__=2500`，回读并标 `injected=true`）→ 注入委派 prompt；
3. 轮询 ring：本回合新 `intent` 出现且 `startAt===null`；
4. 立即 `Page.reload(ignoreCache=true)`；
5. 等待新文档（`timeOrigin` 必须变化；`navType=reload` 可选）→ 重开面板 → 重新安装 watchers；
6. 轮询 ring 最多 `--observe-wait`，寻找**真实** `restored=true` 且 `startAt` 存在的 start；
7. 断言 ghost=0 / pending=0 / 目标 child 真实节点=1。

**关键诚实边界**：若 start 在 reload 前已被消费 → 本 attempt 记为 `start_consumed_before_reload`；两次 attempt 都失败 → `undecidable` + `feasibility=structurally_unavailable`，原因从实际观测选：

`start_consumed_before_reload` / `ring_not_persisted_across_reload` / `restored_flag_never_emitted` / `store_rehydrate_missing` / `reload_not_observed` / `hold_seam_ignored`。**每条附 ring/timeOrigin/ghost/real/seam 证据；不造假、不判产品红。**

### 3.2 L2-LIVE 命令

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
$env:R9_CDP_PORT="9347"; $env:R9_VITE_PORT="5187"
$env:R9_EXPECT_IDENTITY="<identity>"

python v2b_restored_probe.py --deadline 200 --attempts 2 --hold-ms 2500 `
  --reload-wait 20 --observe-wait 20 --out out\v2b_restored_r2_<stamp>.json
```

**可行性**：若 2 次仍无真实 restored → 保持 `undecidable`，输出结构性原因；不要用普通 `v2b_probe --case restored` 的“无 restored”结果冒充失败/产品红。

**替代判据（仅当无法产生真实 restored）**：
- 用受控 reload 后 `timeOrigin` 变化 + ring 丢失/恢复证据 + ghost=0/real=1 单独记录为 `reload_recovery_observed`（support，不替代 `restored_start_observed`）；
- 不得把 `reload_recovery_observed` 写成 `restored` 通过。

---

## 四、V3 late task_id fill / usage（G2-FIX 后口径）

### 4.1 G2-FIX 语义（CP-V S6 裁决）

G2-FIX（`G2_FIX.md`）已修复 V3 usage 源头：真实 `ToolMessageBlock` 只把参数写在
`metadata.rawMcpToolResponse.arguments`，现已纳入 `arguments → input → metadata` 回退链；
metadata 路径的 task_id 还可能 late fill（初始 0，随后补齐）。**不得在 block 参数补齐前判 0。**

CP-V S6 裁决（唯一分叉已裁，不改 H3/HD3）：

- **旧回合（创建 origin）**：保留真实 child 节点；创建 origin 实例
  `instanceId = childSessionId`（originInputId = 创建回合 origin），位于旧回合。
- **新回合（每次使用）**：`instanceId = reuse:<本次使用回合 origin>:<childSessionId>`；
  `data-r9-usage-origin` = **本次使用回合 origin**。
- **两次 resume 的 reuse 前缀允许不同**（旧探针“两次前缀必须相同”是错误假设，已删除）。
- `instanceId != sessionId`；origin 实例仍可解析到真实 session。
- 若 ring-reused child 由**其他 parent** 创建、当前 root archive 无该旧回合行 ⇒
  `creation_origin_scope_mismatch`，该判据 `undecidable`（不是产品红）。

新增 G2-FIX 锚点（add-only）：

| 锚点 | 含义 |
|---|---|
| `data-r9-usage-instance` | usage 实例 id（`reuse:<usageTurnOrigin>:<child>` 或 origin 实例 = child） |
| `data-r9-usage-origin` | 本次使用回合 origin / 创建 origin |
| `data-r9-usage-reuse` | 该节点有 usage 注记 |
| `data-r9-usage-badge` | 徽标 count |
| `data-r9-usage-unassigned` | 无法解析 origin 的显式 unassigned 数（面板根，默认 0） |

### 4.2 V3 判据（逐项）

| 判据 | required | 说明 |
|---|:--:|---|
| `two_real_task_id_resumes` | ✅ | 两次真实 resume；late task_id fill 后 `occ` 增长且 child 核消息增长 |
| `creation_origin_instance_kept` | ✅ | 旧回合 archive 保留创建 origin 行 + 真实 `childSessionId` 节点（origin 实例 id = childSessionId，非 reuse） |
| `usage_origin_per_turn` | ✅ | B/C 各自 `reuse:<该回合 origin>:<child>`；`data-r9-usage-origin` == 该回合 origin；前缀**不要求相等** |
| `instance_id_distinct` | ✅ | 每轮 `instanceId != childSessionId` |
| `usage_total_gt_0` | ✅ | late fill 后 `[data-r9-usage-total] >= 1` |
| `usage_badge_present` | support | `data-r9-usage-badge` 或 `data-r9-usage-count` ≥ 1 |
| `usage_unassigned_zero` | support | `data-r9-usage-unassigned == 0` |
| `jump_real_session` | ✅ | 跳转落在真实 child session（redux-persist 精确 id 优先） |
| `archive_no_throw` | ✅ | archive scene + 0 alert + 无新 error/rejection |
| `hud_work_usage_or_null` | ✅ | HUD 工时 = usage 区间或 null；不得为旧 `created_at` span |

采样/等待：`--task-fill-wait`（默认 20s，≤30）等待 parent `task_occurrences` 增长且 child 核消息增长；**每个 resume 回合结束后**（仍是当前回合）用 `--usage-wait`（默认 20s，≤30）等待 `usageTotal>=1` 且 child 节点/usage row；B 的等待必须在注入 C 之前完成（只有当前回合被注记）。自检不全 ⇒ `undecidable`。

### 4.3 L2-LIVE 命令

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
$env:R9_CDP_PORT="9347"; $env:R9_VITE_PORT="5187"
$env:R9_EXPECT_IDENTITY="<identity>"
$env:R9_CHERRY_DB="D:\eureka_agent\test_reports\instances\dev-14\userData\Data\agents.db"

python v3_probe.py --deadline 280 --interval 0.075 --task-fill-wait 20 --usage-wait 20
```

判定顺序：先看 `self_check_report.failed`（7 项强自检）；只有全 true 且
`two_real_task_id_resumes.ok=true` 后，才看 usage/origin/jump/archive/HUD。
`creation_origin_instance_kept` 或 `usage_origin_per_turn` 不可判 ⇒ `undecidable`；
可判但不匹配 ⇒ `observed_partial`（**非通过**，不判产品红）。

---

## 五、V4 f34_t3 depth-3 观测

### 5.1 设计

- 优先复用已有内核 3 层链；无则注入 3 层委派 prompt（root→A→B→C）。
- 面板打开；尝试**全屏 / 清空状态过滤 / current 场景 / zoom in/out/fit / wheel / drag**；每步记录 DOM 深度与是否改变。
- 不把「DOM 只到 depth 2」直接判产品红；区分：
  - `depth3_visible`：DOM depth≥3 且 id 映射到内核链 → `observed`；
  - `probe_obscured`：过滤非空 / 非 current / 非全屏且视口外 / alert/error；
  - `product_tree_depth_gap_candidate`：过滤空 + current + 祖先在 DOM + 无 alert/error；
  - `id_space_unresolved`：kernel `ses_*` ↔ cherry `session_*` 无法映射，或父/祖父不在 DOM；
  - `no_chain`：内核无 depth≥3 链 → undecidable。
- 证据字段：`kernel_chain`、`dom_depths`、`depth_truncation`（`kernel_max_depth/dom_max_depth/clipped_below_kernel/missing_chain_depths/hud_max_depth/iso_total/iso_omitted`）、`chain_presence`、`filter_state`、`scene`、`fullscreen`、`viewport`、`viewport_attempts`、`alerts`、`errors`、`classify`。

### 5.2 L2-LIVE 命令

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
$env:R9_CDP_PORT="9347"; $env:R9_VITE_PORT="5187"
$env:R9_CHERRY_DB="D:\eureka_agent\test_reports\instances\dev-14\userData\Data\agents.db"
$env:R9_EXPECT_IDENTITY="<identity>"

python v4_depth_probe.py --deadline 120 --window 60 --out out\v4_depth_r2_<stamp>.json
```

### 5.3 判定与替代

- `observed` **仅**当 `depth3_visible` 且身份/自检全绿；否则 `undecidable`。
- `product_tree_depth_gap_candidate` 是**证据候选**，不是产品红；f34 不并入 R9 闭合。
- 若 `R9_CHERRY_DB` 未设/join 失败：落 `id_space_unresolved`，属器械，不得当产品红。
- 替代辅助信号（标注不可判）：内核 depth≥3 + `data-cluster-max-depth < 3` + `iso.total ≥4` 而 DOM 直方图缺 depth 3 → 记为 `probe_obscured`/`id_space_unresolved`，只作“树装配覆盖不足”的辅助，不单独判产品。

---

## 六、红先证（第二轮 + G2-FIX 追加，全绿）

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
python prelive_identity.py --selftest-judge --out out\_r2_prelive_identity.json
python v2a_probe.py --selftest-judge --out out\_r2_v2a.json
python v2a_batch.py --selftest-judge --out out\_r2_v2a_batch.json
python v2b_probe.py --selftest-judge --out-dir out
python v2b_restored_probe.py --selftest-judge --out out\_r2_v2b_restored.json
python v3_probe.py --selftest-judge --out out\_g2fix_v3.json
python v4_probe.py --selftest-judge --out out\_r2_v4.json
python v4_depth_probe.py --selftest-judge --out out\_r2_v4_depth.json
```

| 资产 | own | common | total | ok | 失败 |
|---|---:|---:|---:|---|---|
| `prelive_identity` | 2 | 17 | 19 | true | — |
| `v2a_probe` | 7 | 17 | 24 | true | — |
| `v2a_batch` | 5 | 17 | 22 | true | — |
| `v2b_probe` | 7 | 17 | 24 | true | — |
| `v2b_restored_probe` | 6 | 17 | 23 | true | — |
| `v3_probe` | 15 | 17 | 32 | true | — |
| `v4_probe` | 28 | 17 | 45 | true | — |
| `v4_depth_probe` | 7 | 17 | 24 | true | — |

**共 94 条唯一判据定义**（common 17 + 各资产自有）。RED = 反事实断言必须抛 `AssertionError`；GREEN = 正例通过；证据在 `probes/out/_r2_*.json`。

新增关键 RED：
- identity：`authoritative_source` / `resource_aux_only`；
- batch：`exclude_start_hold_rounds` / `raw_sample_percentiles_not_average` / `insufficient_samples_not_green`；
- restored：`reload_window_intent_without_start` / `time_origin_must_change` / `restored_requires_real_flag` / `structural_reason_not_fake_green`；
- V3：`creation_origin_instance_kept` / `usage_origin_per_turn` / `parse_reuse_instance` / `late_task_fill_waits` / `late_usage_waits` / `late_fill_does_not_fake_zero`；
- depth：`absent_current_no_filter_is_product_candidate` / `id_space_unresolved_not_product` / `no_chain_undecidable` / `attempts_bounded`。

---

## 七、L2-LIVE 总执行顺序与门槛

> **前置硬门**
> 1. dev-14 就绪：vite 5187 / CDP 9347 / API 23347；共享核 4096 / 桥 8770 不重启；baseline 5173/9333/23333 FREE。
> 2. G-T2b r5 已覆盖当前 bundle（含 00:32–00:35 外部产品写入）；否则先复审，不跑 live。
> 3. 受控 reload → `prelive_gate --observe 10` 绿 → **再跑 `prelive_identity.py`** 取权威 identity → 设 `R9_EXPECT_IDENTITY`。
> 4. 同一时刻只跑一个 conductor；每命令 ≤295s；live 窗口内不改产品/前端；HMR/`timeOrigin` 变化 ⇒ 本轮作废。
> 5. `observed` 仅器械级；`product_verdict` 恒 `not_evaluated`。

```powershell
cd D:\eureka_agent\test_reports\f27\r9\t3t5\probes
$env:R9_CDP_PORT="9347"; $env:R9_VITE_PORT="5187"
$env:R9_CHERRY_DB="D:\eureka_agent\test_reports\instances\dev-14\userData\Data\agents.db"

# 0) 离线准入
python prelive_identity.py --selftest-judge --out out\_r2_prelive_identity.json
python v2a_batch.py --selftest-judge --out out\_r2_v2a_batch.json
python v2b_restored_probe.py --selftest-judge --out out\_r2_v2b_restored.json
python v3_probe.py --selftest-judge --out out\_g2fix_v3.json
python v4_depth_probe.py --selftest-judge --out out\_r2_v4_depth.json

# 1) 身份基线（先受控 reload + prelive_gate）
python ..\..\probes\prelive_gate.py --observe 10
python prelive_identity.py --observe 3 --out out\identity_baseline.json
$env:R9_EXPECT_IDENTITY="<identity>"

# 2) V2a 批量（A/B 分开，各 ≤5min）
python v2a_batch.py --groups 1 --group-size 8 --label A --round-deadline 25 --group-deadline 280 --total-deadline 295 --interval 0.075 --mode open --reveal-delay-ms 0
python v2a_batch.py --groups 1 --group-size 8 --label B --round-deadline 25 --group-deadline 280 --total-deadline 295 --interval 0.075 --mode open --reveal-delay-ms 0

# 3) V2b restored（受控 reload；两次尝试）
python v2b_restored_probe.py --deadline 200 --attempts 2 --hold-ms 2500 --reload-wait 20 --observe-wait 20 --out out\v2b_restored_r2.json

# 4) V3（G2-FIX 已完成；live 未跑）
python v3_probe.py --deadline 280 --interval 0.075 --task-fill-wait 20 --usage-wait 20

# 5) f34_t3 depth 观测
python v4_depth_probe.py --deadline 120 --window 60 --out out\v4_depth_r2.json
```

**失败归因速查**：

| 现象 | 归因 |
|---|---|
| identity `undecidable / identity_incomplete` | dev/vite 模块不可取或源文件缺失；先修环境，不判产品 |
| identity `identity_changed_in_window` | 窗口内源码/服务端模块变化或 HMR；停轮重来 |
| V2a batch `insufficient_eligible_rounds` | 轮次被 seam/自检/真实节点门排除；补轮，不判产品 |
| V2b restored `structurally_unavailable` | 见 `structural_reasons`；restored 当前不可判定，不造假 |
| V3 自检 `usage_anchor_present/child_node_present` false（G2-FIX 后） | 先看 `late_fill`/`late_usage` 证据；仍 false ⇒ 宿主装配/环境候选，undecidable |
| V4 depth `product_tree_depth_gap_candidate` | 仅候选证据；f34 不并入 R9 闭合 |
| V4 depth `id_space_unresolved` | `R9_CHERRY_DB`/join 失败；器械，不判产品 |

---

## 八、三值残余

| 项 | 三值 | 说明 |
|---|---|---|
| prelive 身份权威化 | **探针级已闭合（离线绿）** | live 身份取值未执行 |
| V2a 批量标定 | **探针级已闭合（离线绿）** | 真实 8–10 轮样本未采集 ⇒ 当前不可判定 |
| V2b restored 受控 reload | **探针级已闭合（离线绿）** | 真实 restored 是否可产生 ⇒ 当前不可判定 |
| V3 late fill/usage（G2-FIX 后） | **探针级已闭合（离线绿）** | 代码已修复；live 未跑 ⇒ 当前不可判定 |
| V4 f34_t3 depth | **探针级已闭合（离线绿）** | depth-3 可见性 ⇒ 当前不可判定 |
| 任何产品判定 | **`not_evaluated`** | 闭合权 = V-A / GN-004 / 人类 |

---

## 九、task_id（逐字）

| 叶 | 写面 | task_id |
|---|---|---|
| P-V23 | `v2a_batch.py` / `v2b_restored_probe.py` / `v3_probe.py` / v2a/v2b identity wiring | `ses_e811aa7acffeOXeK99ZUFNz0b9` |
| P-V4 | `v4_depth_probe.py` / `v4_probe.py` identity wiring | `ses_e811aa2f2ffeE2Do6MsNq256IQ` |

Lead 复核：两叶文件 `py_compile` + 全部 8 个 `--selftest-judge` 复跑，均 `ok:true`；并修正 V3 两个 `while True` 为有界 `for`、V4 depth `classify_gap` 原因列表扁平化、V2a batch `--label` 输出命名。

---

## 十、声明

- **未跑 live**；未启停 dev / 核 / 桥；未 build；未连 9333；未改产品 / `public/` / rules / AGENTS / current-note / domain / 既有 live 证据。
- **不宣称 live 通过、不宣称 R9 / W1-β 闭合。**
- 所有 payload `product_verdict = not_evaluated`；`observed` 仅器械级。
- 外部产品写入（00:32–00:35）非本叶产生；L2-LIVE 前必须重跑 G-T2b r5 / 权威 identity 门。
