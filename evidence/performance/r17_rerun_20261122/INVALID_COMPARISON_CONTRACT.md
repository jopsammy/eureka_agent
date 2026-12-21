# R17-RERUN 差异比对契约（COMPARISON CONTRACT）

> **冻结声明**：本文件在任何 live 采样动作**之前**写定并冻结。冻结时间 = `2026-11-22T04:5x+08:00`（以本文件写入 mtime 为准）。
> 冻结后不得在采样中途增删判据；确需变更 → 追加 §11「冻结后变更」段并说明原因、影响臂、是否重采样，**不得静默改判**。
>
> 角色：R17-RERUN 新中层（group lead）——持有组级契约、调度 A/B/C 叶、整合与残差；不越级宣称 F701-a/全局闭合。
> 纪律：G0（Zero/lelouch）→ popper-sword / popper-sword-coding（先布探针后判定、红归因锚三件套、探测候选≠结论）→ mdlt-machinery（F40 唯一入口、`--mdlt-gate hard`、四值、run-scoped）。
> 写面：仅 `test_reports/r17_rerun_20261122/**`、`test_reports/r17/**`（测试域）、R17 自有实例目录（`test_reports/r17/arms/clean/{userData-70,kernel-data-70,logs,gate}`）。
> **禁写**：产品代码、`public/**`、`.trae/specs/**`、`current-note.md`、dev-77、dev-59、共享核 23336 / 桥 8770 / HSG 8779 / 人类 Cherry 23333。

---

## 0. 只读代码基线（采样前核对事实，不作产品结论）

| 事实 | 只读证据 | 对本轮的意义 |
|---|---|---|
| R-PANEL legacy 信封 `{sessions,next_cursor}` + 行键 `session_id` 已被解析器接受 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:9706-9765`（`parseKernelSessionListPayload`；`R17-FIX R-PANEL` 注释） | 历史 root-stop gate 的 R-PANEL 使能因素在最终代码上**已声明修复**；live 是否生效仍以本轮 gate 命中为判据，不可由源码直接判绿 |
| 隔离测试核不注入工具轮次/模型调用/委派深度硬上限 | `test_reports/r17/_harness/kernel_launcher_r17.py:95-102`（`WINDOW_ENV` 仅 `EUREKA_LEASE_TTL_MS=180000`；显式注释 F701-a 无固定 caps） | 旧 README 的 C-1/C-2（深度 2 / 轮次≈3）**是旧核约束，不作当前产品约束**；树规模以 live gate 为准 |
| 建树提示词源可执行（`stop_pilot` 5 个 prompt 构建器为显式 stub） | `stop_pilot_r17.py:169-184`（`SOURCE-RESTORED-STUB`）；`w16_v2_prompt.py` 完好；`timing_decomp_r17.py:71-73` 在 `R17_V2=1` 时 patch `tree_prompt_longwindow` | 叶 A 以 `R17_TREE_PROMPT=longwindow` + `R17_V2=1` 走**完好** v2 提示词；**不得**触发 stub，亦不得把 stub 异常样本计入分母 |
| 实例与端口 | offset 70：vite 5243 / cdp 9403 / api 23403(+1 23404) / bridge 8781 / kernel 23342；claim 前实测全部 FREE | R17 用自有栈；共享面与 dev-77 只读避让 |
| dev-77（P5 栈）在场 | 5250(17304) / 9410(34184) / 23410 / kernel 23349(37760) / bridge 8788(29824) | **只读**；叶 B 不重跑 dev-77，只以 canonical 样本复算 |

> 上述为采样前（本文件冻结时）的只读观察。若采样期间事实变化（例如 R-PANEL 日志仍出现 `payload shape invalid`），按 §11 追加登记，不回头改判据。

---

## 1. 两个臂的定义（不可混算）

| 维度 | **P5（canonical）** | **R17（历史主臂）** |
|---|---|---|
| 停止语义 | **child-stop** | **root-stop** |
| 操作路径 | 集群节点选中 → `[data-cluster-action="terminate"]` → terminate modal → `confirm` | 输入栏 **composer pause**（`svg.lucide-circle-pause` → `abortAgentSession`，stop-all） |
| target | 某个仍 busy 的**子节点**（`child_stop_target` / `target`） | **root**（root == 主会话，集群 root 无 terminate 动作） |
| `t_click` | `confirm` 点击时刻（`t_decide`） | 暂停控件点击时刻（`t_stop`） |
| oracle | target child 的**核 terminal**（`target_terminal_count==1`）+ target child **DOM terminal flip** | root 的**核 terminal**（`terminal.count==1`）+ **root DOM terminal flip** |
| 指针路径 | real pointer（`Input.dispatchMouseEvent`；`basis=real_pointer`） | 页内 `b.click()`（历史主臂口径；器械记录 `pause.t_stop`） |
| KPI 定义 | `D_total = t_ui − t_click`，`valid_n≥21` 且 p50/p95 < 300ms | 同式，但 **root-stop 是 R17 主 KPI**；P5 语境下 root-stop **不入 P5 分母** |
| 历史状态 | **PASS**（n=21；D p50 207.3 / p95 258.6；identity 21/21） | **BLOCKED(R-PANEL_DOM)**；有效仅 757.0 / 638.4 / 1076.3ms（n<21；W16 受 HB-1 污染） |

**红线**：P5 与 R17 的 `target / t_click / oracle` 三者皆不同 ⇒ **不可直接等值比较**。任何跨臂差值只能作 scope 对照（§3-C），不得写成任一方 KPI 回归或改善。

---

## 2. 比较单元（A / B / C / D）

### A. R17 root-stop（本轮）vs 历史 R17 root-stop —— **同 target / click / oracle**

- 目的：在最终代码上重跑，回答「代码/性能是否变化、历史 gate 阻断是否解除」。
- 可比值：`D_total`、`A_main`、`B_render`、`D_commit`、`D_DOM`、gate（node/label/busy/pause）、`terminal_count`、root DOM flip、R-PANEL 侧证据（`payload shape invalid` 计数）。
- 统计口径：本轮若 `valid_n≥21` → 给 p50/p95/min/max；历史有效 n=1（C2），**不构成分布比较**，只作**点值对照**并显式标注「n 不可比」。
- 判定：本轮 `valid_n≥21` 且 `D p50<300 ∧ p95<300` ⇒ arm A **PASS(KPI)**；`n<21` ⇒ **BLOCKED(n_gate)**（不判产品 PASS/FAIL）。

### B. P5 canonical（dev-77）vs **P5 same-stack control（dev-70，同 child-stop）** —— 实例/环境差异

- 目的：区分「P5 数字」与「实例/环境」；验证同一 child-stop 流程换栈是否稳定复现。
- 同 target / click / oracle / 脚本（`r17add_case_child_stop.py`，`--pointer-mode real`）、同 gate（node≥10、label≥2、busy≥1）——**唯一变量 = 实例栈（dev-77 → dev-70）**。
- 可比值：`D_total`、`A_main`、`B_render`、identity、valid 率。
- 容差：**±50ms 或 ±20%（取更宽者）**，按 **p50** 判；超出 ⇒ `DIFF_INVESTIGATE`（先查分层/器械/样本，不直接判产品回归）。
- 判定：dev-70 侧 `valid_n≥21` 才给分布结论；否则 **BLOCKED(n_gate)**，并把已得样本作诊断。

### C. R17 root-stop vs P5 child-stop —— **仅 scope 对照**

- 目的：让读者理解两个 KPI 的 scope 差异；**不是等值 KPI 比较**。
- 预注册预期：root-stop 的 `D_total` 应显著大于 child-stop（root 需收敛整棵树 + 其自身 summary；child 仅收敛一个子节点）。
- 判读规则：
  - `ratio = D_root_p50 / D_child_p50`；`ratio > 2×` ⇒ **预期 scope 差异**（登记，不判回归）；
  - `ratio < 1.2×` ⇒ **反而要查** scope 是否被混淆（target 误取 root/child、oracle 串用、器械错配）；未查清前该比值 = `UNDECIDABLE`；
  - 任何跨臂差值**不得**写成 P5 回归、也不得写成 R17 改善。
- **禁止**：用跨臂 diff 替代任何一臂的 n≥21 判据。

### D. 公共分解（仅同 target 可比）

- `A_main = t_main − t_click`；`B_render = t_ui − t_main`；`D_total = t_ui − t_click`。
- 恒等式：`|D_total − (A_main + B_render)| ≤ 2ms`（每样本必检；违反 ⇒ 该样本 invalid，不入分母）。
- `D_commit`（store→commit）/`D_DOM`（commit→DOM）：
  - 仅当样本实际携带该字段才比较；缺失 ⇒ `N/A(absent)`，不得用另一臂补值；
  - **同一 target 内部**比较；跨 target 只登记，不判回归。
- `D_commit`/`D_DOM` 的跨节点配对限制（历史 OBS-7）继续有效：若 `commit_mark.target_id` 与 `t_ui` 的 target 不同，标注 `cross_node_pairing=1`，该分量不参与跨臂判定。

---

## 3. 预声明的「巨大差异」处置

1. **同 target / 同 flow** 的 `D_total` 差异 > **50ms 或 >20%**（取更宽）⇒ 先按 §2-D 分层复查 `A_main` / `B_render` / `D_commit` / `D_DOM`，再查器械（capture 是否安装、`t_main_source`、identity、observer hits、gate 窗口、样本 wall），**不得直接判产品回归**。
2. 若分层显示差异集中在 `A_main`（主进程）⇒ 归「主进程段」并登记 G-* 闸门候选；集中在 `B_render` ⇒ 归「渲染段」；器械自检不成立 ⇒ `UNDECIDABLE`。
3. **跨 target（root vs child）**差异：只登记 scope（§2-C），**不判回归**。
4. 任一层出现「分数无法闭合」⇒ `DIFF_INVESTIGATE`，不得以均值/中位数粉饰。

---

## 4. 有效性与分母（所有臂统一）

1. **n≥21 valid** 才算该臂分布结论成立；`n<21` ⇒ `BLOCKED(n_gate)` / `UNDECIDABLE`，**不得降门、不得凑样本、不得把 invalid 或诊断样本补入**。
2. **F40 唯一入口**：`test_reports/_harness/test_entry_adapter.py`；`--mdlt-gate hard`；直跑脚本不构成证据。
3. **identity**：`|D_total−(A_main+B_render)|≤2ms` 必检；缺 `t_main` ⇒ 样本 invalid（除非该臂定义允许 d_total_only，且须显式分列）。
4. **root-stop 不入 P5**：P5 分母只含 child-stop（`target != root`，`stop_kind=child_stop`）；root-stop 样本即使出现在同一实例，也只能进 R17 臂。
5. **无效样本按原因分列**（`root_idle_before_gate` / `gate_not_reached_while_busy` / `tree_gate_not_reached` / `resource` / `cdp` / `stub`），不得只报总数。
6. **四值冻结**：`PASS / FAIL / BLOCKED / UNDECIDABLE`；过程返回码、`needle>0`、空值、DOM 臂成功都**不是** PASS。
7. **时间/资源**：单案 ≤120s、单批 ≤300s、每批 `avail≥6144MB`、探针 RSS <1GB；超墙未获批 = 不作合规证据。

---

## 5. 实例与共享面（冻结）

| 项 | 值 |
|---|---|
| R17 栈 | offset **70** / `dev-70` / userData-70 / kernel-data-70 |
| 端口 | vite **5243** / cdp **9403** / api **23403**（+1 23404）/ bridge **8781** / kernel **23342** |
| 共享面（只读，永不重启） | kernel 23336 / bridge 8770 / HSG 8779 / 人类 Cherry 23333 |
| 他支线（只读避让） | dev-77（5250/9410/23410/23349/8788）、dev-59（5232/9392/23392） |
| 清理 | 只按自起 PID 树；禁按名/端口模糊杀 |

> 若 offset 70 端口被占（非本实例）⇒ 换空 offset 并按 §4.15 登记，**不杀他人**；换 offset 须在 §11 登记并保持除端口外的一切判据不变。

---

## 6. 证据落点（run-scoped）

```
test_reports/r17_rerun_20261122/
  COMPARISON_CONTRACT.md      # 本文件（冻结）
  REPORT.md                   # 收口报告（四值 + 矩阵 + 残差）
  MATRIX.json                 # A/B/C/D 比较矩阵（机器可读）
  samples/
    r17_root_stop.jsonl       # 叶 A 追加流（raw samples）
    p5_same_stack.jsonl       # 叶 B 追加流（raw samples）
    p5_canonical_ref.jsonl    # 叶 B 引用 P5 canonical（只读复制/指针）
  runs/<leaf>/<case-id>/      # 每 case 的 F40 evidence dir（result.json 等）
```

- 每 run 一个唯一目录；禁固定文件名跨 run 覆盖。
- 叶 A/B 只写各自 `samples/*.jsonl` 与 `runs/A|B/**`；叶 C 只读并把复算写到 `runs/C/**`。

---

## 7. 结论判定（分臂 + 总）

| 对象 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---|---|---|---|
| 叶 A（R17 root-stop KPI） | `valid_n≥21` ∧ identity 成立 ∧ `D p50<300 ∧ p95<300` | 同前但 p50/p95 ≥300（有 n） | 前置/资源/实例/`n<21`（gate 不达） | 器械自检不成立 / 观测未发生 |
| 叶 B（P5 same-stack） | `valid_n≥21` ∧ identity ∧ 与 canonical 在 §2-B 容差内（或超差已归因） | `n≥21` 且判据不满足 | `n<21` / 实例不可用 | 器械自检不成立 |
| 叶 C（比对） | 复算与 A/B 原始 samples 一致且判定链闭合 | 复算与申报不一致（红） | 输入缺失（A/B 未产出） | 口径冲突/不可复算 |
| **总（F701-a 子问题）** | 仅当 A/B/C 各自成立且 cross-scope 未被误用 | — | 任一臂 BLOCKED | — |

**总闭合权限**：中层只给「组级交付」，**不**给 F701-a / 全局 / S5 闭合；产品 KPI 结论归人类裁决。

---

## 8. 预注册预期与可反驳点（popper）

| # | 预期 | 若被反驳（红先证靶点） |
|---|---|---|
| E1 | 最终代码上 R17 root-stop gate（node≥10、label≥2、root busy、pause present）命中率显著高于历史 14% | 命中率仍 ≤14% ⇒ 登记「R-PANEL 修复未转化为 gate 命中」，归因分层（DOM 投影/注册/暂停窗口），不直接判产品回归 |
| E2 | R17 `D_total` 仍 > 300ms，且 `B_render` 段为主 | 若 p50<300 ⇒ 需先复核 oracle/器械是否串用（cross-scope 假绿） |
| E3 | 同栈（dev-70）child-stop 与 canonical P5 在 ±50ms/±20% 内 | 超差 ⇒ `DIFF_INVESTIGATE`；差异集中在 A 或 B 需分层报告 |
| E4 | cross-scope root/child ratio >2× | ratio<1.2× ⇒ 先查 target/oracle 混淆，结论暂 `UNDECIDABLE` |

---

## 9. 叶间依赖与调度（组级）

- 叶 A 与叶 B **共享同一 dev-70 栈/CDP**，必须**串行**，不得并发驱动同一页面。
- 叶 C 在 A/B 采样后执行，独立读取原始 samples 复算；**不得**由 A/B 自审。
- 失败接管：叶 A/B 失败 → 组级按契约回到「栈就绪」检查点；同因失败两次 → 第三次前换手。
- 采样批次 ≤300s；每批后回读资源与残留；不碰共享面。

---

## 10. 残差登记（初始）

| # | 残差 | 归属 |
|---|---|---|
| CR-1 | R17 历史有效样本 n=1，分布不可比；本轮若 n<21 则 arm A 仍无分布 | 测量预算 |
| CR-2 | P5 canonical 与 same-stack 的实例差异可能来自 kernel/bridge/版本/负载，非单一变量 | 环境 |
| CR-3 | R17 root-stop 用页内 `b.click()`，P5 用 real pointer；**仅跨臂 scope 对照受影响**，不进入 A/B 同臂比较 | 器械口径 |
| CR-4 | `D_commit`/`D_DOM` 在 P5 canonical 样本流中未必携带 ⇒ 跨臂该分量 `N/A` | 数据可用性 |

---

## 11. 冻结后变更（append-only）

（采样开始前为空。）

### 11.1 采样前器械修复（bringup 兼容，非判据变更；2026-11-22T11:06+08:00）

- **现象**：offset-70 bringup 首跑 `dev_not_ready:NOT_READY`；`start_dev` 报
  `prokaryon 核口 23342 … 身份校验失败：cmdline 不是「…session/server.py --port 23342 --db …/kernel-data-70/truth_eureka.db」`
- **根因（只读核对）**：`test_reports/r17/_harness/kernel_launcher_r17.py` 于 2026-11-22 00:01 改为
  `server.py --port 23342 --config <cfg>`，而 `start_dev.py:_kernel_identity_ok`（:1615-1686）要求
  cmdline 同时含 `--port <port>` **与** `--db <truth_db>` → 隔离核被误判为「未知核」fail-loud。
- **修复（仅测试域）**：`kernel_launcher_r17.py:262-263` spawn 参数追加 `--db str(DB)`。
  `server.py` 同时支持 `--config` 与 `--db`（`:127-141`：先载 config，再以 `--db` 覆盖 `db_path`），
  故 lease/窗口仍走 `--config`，身份校验得到匹配的 `--db`。**未改产品/核/桥/public/current-note。**
- **判据影响 = 无**：本修复只恢复 bringup 可启动性；不改 target/click/oracle/identity/n 门/容差。
- **bringup 结果（修复后）**：kernel `8564`@23342 / bridge `38800`@8781（guard `26660`）/ dev electron
  `27888`@9403,23403 / vite `10712`@5243；`--readiness` = 8/8 ok、ownership ok、`preflight===PASS`。
- **登记**：`test_reports/instances/OFFSET_REGISTRY.md` 追加本 run 的 IN USE 行（append-only）。
