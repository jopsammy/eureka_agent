# f38 undo-turn 投影 · B3-V1 续接复验（R2）报告

> 复验叶：B3-V1（续接）。工作区 `D:\eureka_agent`。
> G0 元纪律已显式召回（叶角色）；全部执行经 `test_reports/_harness/test_entry_adapter.py`。
> 代码级墙：case≤120s / whole≤300s / step≤30s / stall≤30s（`--approved-overrun`,
> approval-ref `f38 B3-V1-r2 independent verify case120/whole300`）。
> **不采信实现叶自述**：以下判定均由本叶自写探针 / 自跑 HTTP / 自算 oracle 得出。

---

## 1. 六值总表（V-1..V-8 + P-1/P-2/T-1/T-2）

| # | 判定 | 归因（一句） |
|---|---|---|
| **V-1** 代码审阅/反投机 | **PASS** | `W2_diff_v1_to_v2.patch`（v1 修复版→v2）仅 4 处：`start_seq=prev+1`、change 全量投影+首窗 `turn_id=None`、三类 notes、docstring；无测试名分支/写死路径/伪造 receipt；spec↔code 静态对齐（`V1-spec-code-consistency` PASS） |
| **V-2** 投影不变量 a–h | **PASS** | a 跨会话/B 分支零混入；c leg=artifact 全字段；d 两 cp×全部 reverse 帧 × spec §3.2 **全字段零差异**；e 真实 symlink 空窗不产 turn + note；f covered 自算一致；g `start_seq=prev+1`/`checkpoint_seq=prev`/`turn_id=cp:<seq>:<root12>`/确定性/trigger 前向兼容；h 首窗 `no_predecessor_window`、空窗 `turn_skipped_empty_window`、读失败 `reverse_read_failed`+`turn_skipped_unreadable_window`、205→`truncated` 均有 notes |
| **V-3** 空计划 applied | **PASS（turn/UI 路径）** | 2cp、3cp 同路径、3cp 跨路径、仅 add、partial coverage 全部无 `applied==[]`；**另发现既有 checkpoint scope 空窗可触发空 applied（E-1，v1/v2 行为一致，非本次引入，非 UI 路径）** |
| **V-4** 红先证 R1/R2/R3 | **PASS** | R1 空 DAG→no_previous_turn；R2 三夹具：2cp→target cp1、3cp 同路径→target cp2、**3cp 跨路径→target cp2 / applied=[c.txt] / 上一窗 a、b 不变**；R3 跨会话/假 ref/**首窗口 ref**→拒绝；RED 全部 AssertionError |
| **V-5** 真实 HTTP e2e | **PASS** | 私有桥双场景：A（2cp 同 path）target=1/applied=[note.txt]/complete/文件 v2→v1；**B（3cp 跨 path）target=2/applied=[other.txt]/complete/note 保持 v2、other 被撤**；端口 owner==桥 pid、清理闭合 |
| **V-6** 证据对账 | **PASS（采信：自洽）** | manifest 12 件 sha256/bytes + modified_sources 全一致；时间序 e2e ≤ {adapter, red_first} ≤ manifest；red_first 16 条新形态正确（`assertion` 字段 + rule 说明 + 无旧误导文案）；e2e 两场景逐项自洽 + 3cp 独立 oracle 通过 |
| **V-7** 写面/引擎零改动 | **PASS** | 模块3/模块14-cui 122 个 `.py` sha256 全部一致、零新增；保护面 4064 文件 mtime 窗口仅 `.eureka/sessions.index.db-wal`（运行时自管），`violations=[]` |
| **V-8** 回归（F40） | **PASS** | `test_u0_undo_turn_projection.py` PASS（9 tests）、`test_u0_gb2_endpoints.py` PASS；六值 2P/0F/0B/0U/0S/0T |
| **P-1 复核** | **已修（PASS）** | 见 §2 独立收据 |
| **P-2 复核** | **已修（PASS）** | 首窗 change 保留且 `turn_id=None`；`no_predecessor_window` note 实测存在；不进入任何 turn 选区（3diff applied 只含 c） |
| **T-1 复核** | **已修（PASS）** | 3cp 双夹具 + 反事实「target==首 checkpoint 必须失败」均实现且本叶独立复现 |
| **T-2 复核** | **已修（PASS）** | `red.raised` 误导文案已移除，改为 `assertion="AssertionError raised as expected"` + `rule` 显式说明 |

**总裁定：PASS（本片范围）。** 附 E-1 既有边界需 lead 定性（见 §3/§6）。

---

## 2. P-1 是否已修（本叶独立收据）

### 2.1 三 checkpoint 跨路径（关键回归）

夹具：cp1 改 `a.txt`(a0→a1) → cp2 新增 `b.txt`(b1) → cp3 新增 `c.txt`(c1)。

| 项 | 本叶实测 | 期望 |
|---|---|---|
| `status` / `verdict` / `coverage` | applied / complete / complete | 同 |
| `target.seq` | **2**（cp2） | 紧邻前一 checkpoint |
| `applied` | **`["c.txt"]`** | 仅本窗 path |
| `a.txt` | `a1\n`（未变） | 上一窗不得被撤 |
| `b.txt` | `b1\n`（未变） | 更前一窗不得被撤 |
| `c.txt` | 删除（回到 cp2 状态） | 本窗被撤 |

真实 HTTP（私有桥）：`target.seq=2`、`applied=["other.txt"]`、`verdict=complete`、
`note.txt` 保持 `v2`、`other.txt` 被撤。**与单元收据一致。**

### 2.2 三 checkpoint 同路径

cp1 v1 → cp2 v2 → cp3 v3 → 实测 `target.seq=2`、`applied=["note.txt"]`、内容 `v2`
（只撤最后一窗，不再回 v1）。

### 2.3 反事实

- `target.seq == 首 checkpoint` → 判据不成立（AssertionError）✓
- `applied == []` → 判据不成立（AssertionError）✓
- 跨会话 / 假 ref / 首窗口 ref → `blocked/no_previous_turn` ✓

---

## 3. 新发现（分级）

### E-1【产品 · 既有边界，非本次修复引入】checkpoint scope 空窗口仍产出 `status=applied, applied=[]`

- **触发**：`scope.kind="checkpoint"` 且目标 = head（窗口空），或显式 `paths` 全不命中窗口。
- **实测**：`{"v":"eureka.undo.receipt/1","status":"applied","verdict":"complete","applied":[]}`。
- **归因证据（同场景 v1/v2 对比）**：用 R1 的 v1 投影文件（sha 复算
  `3d1dfa…a293e2f` 一致）与当前 v2 投影分别构造 view，走同一 router/executor：
  `v1_empty_applied=True` 与 `v2_empty_applied=True` 完全一致（`machine_preexisting_e1.json`）。
  → **与本次 `start_seq`/首窗改动无关**。
- **根因位置**（引擎，本片零改动）：`compiler.py:359-394`（checkpoint 选区）+ 
  `compiler.py:540-566`（空选区返回 `()`）+ `cui/api.py:1293-1301,1369-1377`（空计划仍 `applied`）。
- **影响范围**：非 UI 路径（渲染层只发 `scope.kind="turn"`，spec §3.4）；turn 路径实测 0 例。
- **处置建议**：① 本片口径维持「C6 = turn scope」并将 E-1 登记后续片；或 
  ② 若 C6 按全局绝对约束，则需授权改 `cui/api.py`（空计划返回 `noop`/`blocked`，不可在本片零改引擎约束下完成）。

### O-1【观察 · 行为变化】action scope 仅命中首窗变更 → reason 由 `no_action_target` 变 `no_safe_checkpoint`

首窗 change 现进入 `changes`，`action` 目标可解析到它但无更早可恢复点 → fail-closed `no_safe_checkpoint`
（v1 因首窗不投影为 `no_action_target`）。两者均 blocked、无 applied；非 UI 路径，登记不判红。

### O-2【观察】`notes` 命名与语义

`no_predecessor_window` / `turn_skipped_empty_window` / `turn_skipped_unreadable_window` /
`reverse_read_failed` / `truncated` 实测齐全；首窗为空时不写 `no_predecessor_window`（无 change 可记），合理。

### 无新增测试缺陷

实现叶 T-1/T-2 的夹具与文案问题均已修正；其 e2e 现覆盖 2cp 同 path + 3cp 跨 path，
且 `red_first` 含「target==首 checkpoint 必须失败」的反事实——本叶独立复现一致。

---

## 4. 本叶 e2e 关键字段（自建私有桥）

| 字段 | A：2 checkpoint 同 path | B：3 checkpoint 跨 path |
|---|---|---|
| 端口 / pid / LISTEN owner | 11308 / 27876 / 27876 | 1947 / 39812 / 39812 |
| `v` | `eureka.undo.receipt/1` | 同 |
| `status` / `verdict` / `coverage` | applied / complete / complete | 同 |
| `applied` | `["note.txt"]` | `["other.txt"]` |
| `target.seq` | 1（cp1，正确） | **2（cp2，正确）** |
| request_id / session_id 回显 | ✓ | ✓ |
| 文件结果 | note v2→v1 | note 保持 v2；other 删除 |
| 器械/清理 | owner==pid、port_closed=true、bridge_pid_alive_after=false | 同 |

前置：共享桥 8770 仅观测（未连接/未重启）；人类 Cherry 23333 未起；`EUREKA_*` 全隔离到 tmp；
自起端口 11308/1947 已闭合。

---

## 5. 对实现叶新证据的对账结论

| 证据 | 复算 | 结论 |
|---|---|---|
| `manifest.json` 12 件 evidence sha256/bytes | 全部一致 | 自洽 |
| `modified_sources` | 与磁盘一致 | 自洽 |
| 时间序 | e2e ≤ {adapter, red_first} ≤ manifest | 自洽 |
| `red_first.json` 16 条 | GREEN PASS / RED AssertionError；`assertion` 字段 + rule 说明 | 自洽（T-2 已修） |
| `e2e_receipt.json` 两场景 | 请求/响应/文件/器械/清理 12 项×2 全对齐；3cp applied==最后一步 path、target==中间 cp | 自洽 |

**采信等级：采信（作为自洽证据）。** 其功能结论与本叶独立复现一致：
2cp 正确、3cp 跨路径 `target=2 / applied=[c.txt]`。覆盖不足问题（T-1）已由新增 3cp 夹具补齐。

---

## 6. 残余未闭合项

1. **E-1（既有 checkpoint-scope 空计划 applied）**：需 lead 定性「C6 是否只约束 turn scope」；
   若要求全局，必须另批（改 `cui/api.py`，超出本片零引擎改动约束）。
2. **dev UI 层 e2e**：继承 `BLOCKED(shared_bridge_old_code)`，未做；不得写成产品红/绿。
3. **L-1（R1 登记）**：`effect=unknown` 合成视图 → 空 applied；当前 CUI reverse 只产 write/unlink，不可达。
4. **L-2（R1 登记）**：撤销后二次 undo 命中幂等账本返回 `noop`（语义未定义）。
5. **O-1**：action 仅首窗路径时 reason 变化（blocked，无 applied）。
6. **生产端 `trigger="turn:*"` 埋点**未做（仅前向兼容读取，已验）。

---

## 7. 本叶证据清单（全部在 `verify/**`）

```
verify/
├─ VERIFY_REPORT_R2.md                 （本报告）
├─ W2_diff_v1_to_v2.patch              （v1 修复版 → v2 全量 diff）
├─ _old_fixed_v1.py                    （由 orig + R1 diff 重建，sha=3d1dfa…e2f 已校验）
├─ verify_projection_r2.py             （V-1/V-2/V-3/V-4 + scope 风险扫描）→ machine_projection_r2.json（47 PASS）
├─ verify_e2e_r2.py                    （V-5）→ machine_e2e_r2.json（7 PASS）
├─ verify_evidence_recon_r2.py         （V-6）→ machine_recon_r2.json（8 PASS）
├─ verify_audit.py                     （V-7）→ machine_audit.json（2 PASS）
├─ verify_preexisting_e1.py            （E-1 归因）→ machine_preexisting_e1.json（3 PASS）
├─ adapter_unit_r2/ adapter_e2e_r2/ adapter_recon_r2/ adapter_audit_r2(_final)/ adapter_e1_r2/
│    adapter_regress_r2/                （F40 每案 result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）
└─ rerun_impl_test_evidence_r2/         （回归复跑时重定向，避免覆写实现叶证据）
```

器械自检：全部 adapter `orphans.json` 为空；自起端口已闭合；未触碰共享桥/共享核/人类 Cherry。

---

## 8. 越界写入数

**0。** 本叶写面仅 `test_reports/f24gb/gb2_20261116/wave4/undo_turn/verify/**`。
未写：被测源码、实现叶证据目录、`public/**`、`.eureka/**`、rules、AGENTS、current-note、cherry
（V-7 引擎 sha256 全一致 + 保护面 mtime `violations=[]`）。
