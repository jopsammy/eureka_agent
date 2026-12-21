# R17-A · W2 harness — `test_reports/r17/_harness`

> 角色：R17-A 叶 W2（真实代表树 + 器械）。
> 来源：`test_reports/r16_6/_harness/**` 的 **copy-modify**（原件未改），端口/tag 重定向见 §1。
> 探针内部与指标口径仍以 R16.6 README（`test_reports/r16_6/_harness/README.md`）§3–§9 为准；
> 本文件只登记 **R17 差异**、**回放配方** 与 **实测产品约束**。
> 纪律：G0 → popper-sword → popper-sword-coding（先布探针后判定 / 红归因锚 / 红先证 / 四值）。
> M4/TSL：单线执行 → 跨线协同 **不适用**（未碰他支线/共享面）。

---

## 1. 冻结重定向（R17 / offset 70 / dev-70）

| 项 | R16.6 | **R17（本目录）** |
|---|---|---|
| offset / tag | 69 / dev-69 | **70 / dev-70** |
| vite / cdp / api | 5242 / 9402 / 23402 | **5243 / 9403 / 23403**（api+1 = 23404） |
| 专用桥 | 8780 | **8781** |
| 隔离核 | 23341 | **23342** |
| 证据根 | r16_6/arms | **r17/arms** |
| 共享面 | 23336 / 8770 / 23333 / 4096 | 不变：**只读 attach，永不重启** |

文件重命名：`run_r17.py`、`probe_r17.py`、`build_tree_r17.py`、`build_and_sample_r17.py`、
`c3_metrics_r17.py`、`r17_analysis.py`、`redfirst_r17.py`、`selftest_r17.py`、
`f02deep_common_r17.py`、`kernel_launcher_r17.py`、`launch_dev70_r17.py`、
`provision_arm_r17.py`、`trace_sidecar_r17.py`、`shared_infra_r17.py`、`r11_defaults_r17.json`。

> fixture 臂（rep/micro）**R17 不使用**（人类 R17-1 否决 fixture 投影）；只用 `--arm clean`（0 sessions 起）。

---

## 2. 新增文件（R17）

| 文件 | 作用 |
|---|---|
| `build_tree_r17.py` | 新 root + 现场多级子代理（提示词注入）建树；双侧校验（agents.db 子树 × kernel `/session`）；树门 `node_count≥10 ∧ label_count>1`；红先证；四值；代码级时间墙 |
| `build_and_sample_r17.py` | 建树→**立即**以 existing-root 采样（最小间隔，避免回合切换）；仍全部经 F40 适配器 |
| `probe_r17.py`（差异） | existing-root 分支在注入后新增 **`[data-scene-btn="current"]` 真实点击**，强制渲染新回合，再做 anchor |

---

## 3. 建树的硬约束（实测，务必遵守）

| # | 约束 | 后果 |
|---|---|---|
| C-1 | 嵌套深度上限 **2**（root→child→grandchild） | 第 3 层 child 立即 `terminal: failed` |
| C-2 | 每会话 `task` 工具轮次上限 **≈3** | 第 4 次 `task` → `TOOL_ROUND_LIMIT` |
| C-3 | 单轮 assistant 只执行 **1 个** tool call | 必须「一次一个，等返回再发下一个」 |
| C-4 | 由 C-1+C-2，单回合树上限 = **1+3+6 = 10** | 无余量；模型少发 1 个 child 就 <10 |
| C-5 | `agents.db` 登记**批 flush 滞后 ~60s** | 观察需等满墙（95–105s），不可按 8s plateau 早退 |
| C-6 | 集群树按**回合**渲染；对既有 root 注入 = 新回合 | 建树回合会被新回合替换（gate 需在注入前读） |
| C-7 | 既有 root 已达 C-2 上限 → 无法再委派测量用 busy child | **`t_ui` 样本 BLOCKED**（详见 `../tree/W2_REPORT.md` §4） |

提示词要点（`build_tree_r17.tree_prompt`）：root 顺序 3×`task(general)`；每个 child 顺序 2×`task(general)`；
叶子 `ping -n 1 127.0.0.1`；每步显式列 description/prompt，**禁止**「并行」措辞（会被单轮限制吞掉）。

---

## 4. 回放配方（W3 直接可用）

```powershell
# 0) 领用（append 一行，勿改他人行）+ provision + start
python test_reports\r17\_harness\run_r17.py --claim
python test_reports\r17\_harness\run_r17.py --arm clean --provision
python test_reports\r17\_harness\run_r17.py --arm clean --start
# → readiness 8/8、ownership ok、preflight PASS

# 1) 建树（F40 唯一入口；单案 115s / 整轮 120s）
python test_reports\_harness\test_entry_adapter.py --script test_reports\r17\_harness\build_tree_r17.py `
  --script-arg --arm --script-arg clean --script-arg --case-id --script-arg w3-tree `
  --script-arg --out-dir --script-arg test_reports/r17/tree/w3-tree `
  --case-timeout-s 115 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/r17/tree/f40_w3-tree `
  --json-out test_reports/r17/tree/f40_w3-tree/summary.json

# 2) 读 test_reports/r17/tree/w3-tree/tree_result.json：
#    verdict=PASS / layout.node_count≥10 / label_count>1 / dual_side.consistent=true / selfcheck.ok=true

# 3) 采样（现有约束下预期 BLOCKED；若产品放宽 C-1/C-2 或改 KPI 语义，可直接用）
$env:F34_KERNEL_BACKEND='prokaryon'; $env:F34_KERNEL_BASE='http://127.0.0.1:23342'
$env:F34_KERNEL_DB='D:\eureka_agent\test_reports\r17\arms\clean\kernel-data\truth_eureka.db'
$env:R155F_AGENTS_DB='D:\eureka_agent\test_reports\r17\arms\clean\userData\Data\agents.db'
$env:R9_CDP_PORT='9403'; $env:R9_VITE_PORT='5243'
python test_reports\_harness\test_entry_adapter.py --script test_reports\r17\_harness\probe_r17.py `
  --script-arg --terminal-channel --script-arg off --script-arg --facts-store --script-arg off `
  --script-arg --skip-terminal-probe --script-arg off --script-arg --stable-nodes --script-arg off `
  --script-arg --mirror-wake --script-arg on --script-arg --tier --script-arg single `
  --script-arg --samples --script-arg 1 --script-arg --out-subdir --script-arg w3-sample `
  --script-arg --root-mode --script-arg existing --script-arg --root-session-id --script-arg <root cherry> `
  --script-arg --cluster-fullscreen --script-arg on --script-arg --anchor-budget-s --script-arg 12 `
  --script-arg --observer --script-arg off `
  --case-timeout-s 118 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/r17/tree/f40_w3-sample --json-out test_reports/r17/tree/f40_w3-sample/summary.json

# 4) 清理（按自起 PID 树；禁按名/端口）
python test_reports\r17\_harness\run_r17.py --arm clean --stop
```

一步式（建树+立即采样）：`python test_reports\r17\_harness\build_and_sample_r17.py --arm clean --tag w3 --attempts 2`
（每个 attempt 使用独立 case 号；不 retry 同号）。

---

## 5. 时间墙 / 资源 / 清理

- 单案 ≤120s、单批 ≤300s、step ≤30s、stall ≤30s（适配器 + 脚本内双层）。
- `build_tree_r17` 内墙 105s（adapter case 115）；`TOTAL_WALL_S` 见文件头。
- 资源门：avail ≥6144MB、探针 RSS <1GB；不满足 `BLOCKED(resource)` 且仍清场。
- 清理只按自起 PID/PID 树 `taskkill /PID <pid> /T /F`；共享面只读、owner 前后比对。

## 6. 失效条件

端口/tag 变更；产品 `data-cluster-*` / `[data-scene-btn]` 语义变更；C-1/C-2 上限变更（会改变可建树规模）；
`agents.db` schema/登记路径变更；共享核/桥 owner 漂移（→ `BLOCKED`，不当产品红/绿）。

---

## 7. W7 增补（器械：A_main/B_render + 窗口 env）

| 文件 | 作用 |
|---|---|
| `term_timing_r17.py` | 页内只读采集（IPC terminal record/frame + `eureka:cluster-terminal` + click）；`select_t_main` / `decompose` / 红先证 |
| `timing_decomp_r17.py` | 复用 `stop_pilot.run` 的活测 case：输出 `t_click/t_main/t_ui`、`A_main/B_render/D_total` 与逐样本恒等式（≤2ms） |
| `window_readback_r17.py` | 隔离 kernel 窗口 env 的**运行中**进程 readback（server + shard 子进程） |
| `kernel_launcher_r17.py` | 仅隔离 kernel 注入 `EUREKA_LEASE_TTL_MS=180000 / EUREKA_TASK_MAX_DEPTH=3 / EUREKA_MAX_TOOL_ROUNDS=6 / EUREKA_MAX_MODEL_CALLS=12` |

- **无产品/核/桥源码改动**；`EUREKA_LEASE_TTL_MS` 目前不达 inline `WriteGateway` LeaseStore（默认 30000）→ root-stop ≥10 gate 仍 `lease_expired`（W7_REPORT §4/§9 门包）。
- 命令级配方：`test_reports/r17/arms/instrument/W8_RECIPE.md`；证据：`test_reports/r17/arms/instrument/W7_REPORT.md`。
