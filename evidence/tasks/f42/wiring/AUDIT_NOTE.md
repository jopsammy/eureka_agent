# f42 7A · 审计交接（AUDIT_NOTE）

> 三段交接（工程过程 / 交接状态 / 最终结果）+ 四锚读取记录 + 委派台账 + 7B 工作分解 + 未判定项。
> 角色：f42 支线 7A **审计中层（group lead）**。不越级宣称整体闭合；7B 接线与 7C 测试未执行。

---

## 〇、四锚与 note 读取记录（重入闸门）

- **已读原文（产品侧）**：`.eureka/specs/f42-tui-surface/{spec.md,topology.md,tasks.md,checklist.md,note.md}`（2026-11-27，本节点）。
- **四锚已读: spec.md / topology.md / tasks.md / checklist.md**（路径如上）。
- 与本次 7A 的相关约束：
  - **J1**：业务一律走桥，不建第二桥/第二真相 → 否决「TUI 直连核」。
  - **J4**：TUI 只认 `bridge_url` → 同上。
  - **J5**：f42 **不写 F702 面**，明确包含 `u0_http_bridge.py` → 桥改动归 U0/F702，7B 不得写桥。
  - **J11**：证据域 `test_reports/f42/**` 可写 → 本审计落点合规。
  - 四锚未列 7A/7B 子波；7A/7B 来自主线程本次派发（F702 面 E 推进后的接线追加批）。**本节点以派发 prompt 为 7A 任务契约，以四锚为父任务约束**。

---

## 一、工程过程（已完成哪些动作，按顺序）

1. **加载元纪律**：`G0-zero-mask-meta-discipline-ritual`（中层 ref）。
2. **主线程已核事实复核**：
   - 桥 `_ROUTES` 42 + `_BP2_NATIVE_ROUTES` 11（`u0_http_bridge.py:5986-6127`）。
   - 桥无 `GET /api/session`；核 `GET /session` 存在（`http_api.py:690-707`）。
   - 核 permission/question reply 501（`http_api.py:584-591,838-848`）。
3. **派两叶并行**（文件级隔离：各写自己的 `_leafA_*` / `_leafB_*`）：
   - 叶A（桥/核能力面）：枚举路由 + 只读 GET 探针 + permission/question 链路 + governance 替代。
   - 叶B（TUI 消费面 + MDLT 需求面）：功能→端点/事件真值表 + 8 BLOCKED/1 UNDECIDABLE + 17 P0 映射 + 通道 A 清单。
4. **中层交叉复核（独立于叶）**：
   - 实测 `GET /healthz` 200（kernelBaseUrl=23336）。
   - 实测桥 `GET /api/session` 404、`/session` 404；核 `GET /session` 200（字段含 title/parentID/created_at_ms）。
   - 实测桥 `/api/session/{sid}/message` 200（legacy 数组）、`?after_seq&limit` 200（native）、`/children` 200、`/state` 200、`/active` 200。
   - 源码核对 `_handle_fetch_session_messages`（`u0_http_bridge.py:7126`，`after_seq|limit` → `_handle_native_session_messages` `:7313`）。
   - 核对 U6 `question_card` 契约（`u6_human_signal_gateway.py:121-139`）与桥注入（`u0_http_bridge.py:3402-3406`）。
   - 核对 `governance/submit`→question_card→`submission/reply` 真实链路（`u0_http_bridge.py:6007,7418,7507`；`u0_governance_consumer.py:1431,1540-1565`）。
   - 核对 MDLT harness 桥选择：`harness/runner.py:36` `REAL_BRIDGE=8770`；`_spawn` 若有 `replay:` 则起假桥，否则 `resolve_bridge`（`runner.py:80-89,167-171`）。**结论：套件是 real/replay 混合，不是「真桥未验证」；但 permission/question 类确由假帧/缺席驱动。**
5. **整合产出**：`matrix.json`（65 行）+ `CAPABILITY_MATRIX.md` + `WIRING_GAPS.md` + 本文件。

---

## 二、交接状态（三值）

| 项 | 三值 | 说明 |
|---|---|---|
| 7A 审计交付物（矩阵/缺口/机读/交接） | **已闭合** | 四文件齐；证据 file:line + 探针状态码；规模与判定值已冻 |
| 7B 接线 | **未闭合** | 未开始；本节点只给矩阵与分解 |
| 7C 通道 A/B 重跑 | **未闭合** | 未开始 |
| 父任务 f42-tui-surface | **未闭合** | 四锚 note 明示未闭合；Phase 2 原 gated（本次人类指令推进到面 E） |
| permission producer 是否存在 | **未闭合（核缺）** | 代码级确认核无 producer；运行期 UI 注入未做 |
| `u6_signal` 的 TUI 消费 | **未闭合（代码级缺）** | 源码无匹配分支；真实 UI 注入未做 |
| 核 `/api/event` 直连采样 | **当前不可判定** | 6s `OSError`；桥同源流 OK |
| models/agents/provider 真实可用清单 | **当前不可判定** | 仅 provider 契约文件（`model_runner.py:249`）；需部署配置 |
| `pr.ime_platform` | **当前不可判定（平台）** | ConPTY 无法驱动系统 IME |

**结论：7A 审计面闭合；整体任务不得宣称闭合。**

---

## 三、最终结果（验证结论 / 产出物 / 接续入口）

### 3.1 验证结论
- 矩阵规模 **65 行 = OK 25 / MISSING 11 / 501 2 / PARTIAL 1 / UNPROBED 26**。
- 桥 53 路由 + 核 25 分支已逐条定性（`CAPABILITY_MATRIX.md` / `matrix.json`）。
- 关键缺口定性：Q1 列表（桥缺 proxy）、Q2 水合（TUI 缺接线，后端足够）、Q3 producer（核缺；question_card 可产品化替代）、Q4 目录（全无端点）、Q5 8 BLOCKED 均需「实现+改判据」、Q6 22+6 条测试清单。

### 3.2 产出物（仅此四文件 + 两叶底稿）
- `test_reports/f42/wiring/CAPABILITY_MATRIX.md`
- `test_reports/f42/wiring/WIRING_GAPS.md`
- `test_reports/f42/wiring/matrix.json`（65 行，JSON 校验通过）
- `test_reports/f42/wiring/AUDIT_NOTE.md`（本文件）
- 叶底稿（可追溯，不替代上四件）：`_leafA_bridge_capability.md` / `_leafA_rows.json` / `_leafB_tui_mdlt.md` / `_leafB_rows.json`

### 3.3 7B 建议工作分解（按文件/写面隔离；app.rs 单写者）

> 原则：S1 属 U0/F702（f42 J5 禁写桥）；S2/S3 为 TUI 两写面；S4 为 MDLT 证据域；S5 测试随文件 owner 串行。**app.rs 只允许一个写者（S2）**；`ui/layout.rs` 只允许一个写者（S3）。

| 面 | 写面（文件） | owner | 交付 | 依赖 | 可并行 |
|---|---|---|---|---|---|
| **S1 桥（U0/F702）** | `modules/模块0_核适配层/u0_http_bridge.py`（仅 `_BP2_NATIVE_ROUTES` add-only） | **U0/F702 支线**（7B 不得写） | `GET /api/session` 代理核 `/session`；（可选）`/api/models`、`/api/agents`、`/api/providers` 只读目录（脱敏） | 人类 HD4 授权 + TSL 协同 | 与 S2 并行（异仓/异文件） |
| **S2 TUI 数据/传输** | `src/bridge/client.rs`、`src/bridge/event_adapter.rs`、**`src/app.rs`（单写者）** | 7B 写者 B1 | `fetch_messages` + 水合合并/去重/滚底；`u6_signal.v2.published`→PendingDecision；`submission/{sid}/reply`；`interrupt`（可选） | S1 仅列表项；水合/u6 可先做 | 与 S1 并行；同面内 `app.rs` 不被他人改 |
| **S3 TUI UI** | `src/ui/layout.rs`（**单写者**）、`src/ui/modal.rs`、`src/ui/command.rs`、`src/ui/transcript.rs` | 7B 写者 B2 | permission/question 有序列表 + footer 计数；`/models` `/variants` `/agents` `/connect` 对话框；`@` 补全弹窗；（可选）edit diff | S2 的视图模型 | 与 S2 部分并行；`layout.rs` 单写 |
| **S4 MDLT harness/recipes** | `test_reports/f42/mdlt/harness/runner.py`、`test_reports/f42/mdlt/recipes/*.yaml` | 7C | 真实 `governance/submit` 驱动；改写 8 BLOCKED 的 `expected/assertions`；新增 real-bridge 用例（不带 `replay:`） | S1/S2/S3 | 串行（依赖前三面） |
| **S5 通道 A 测试** | 随 S2/S3 各文件内 `#[cfg(test)]`（不新建冲突文件） | 各文件 owner | A1–A7 / B1–B8 / C1–C7 + D1–D6；红先证两跑 | 与对应面同步 | 随文件串行 |

**关键冲突纪律**
- `src/app.rs` 单写者（S2）；`src/ui/layout.rs` 单写者（S3）；`src/bridge/client.rs` 接口先冻结再挂 UI。
- `Cargo.toml` / `src/main.rs` 为 P1.0 冻结件（四锚 topology §六）：接线默认**不改**；确需改 → 单写令牌 + 串行。
- S1 与 S2 可并行，但 S2 的「会话列表」验收依赖 S1；S2 可先落水合/u6 卡映射。
- 所有 MDLT 正式执行经 `test_entry_adapter.py`；单案 ≤120s、整轮 ≤300s、RSS/avail 门。

### 3.4 接续入口
- 7B 从 `WIRING_GAPS.md` 的 Q1/Q2/Q3 开始；**先落不需要 U0 的面**（S2 水合 + u6 卡映射），同时发起 HD4 跨支线协同拿 S1。
- 7C 从 `WIRING_GAPS.md §Q6` 的 D1–D6 + 叶B 的 A/B/C 清单建测试。
- 主线程收 closeout 时更新 `current-note` 七字段（G2，主线程专属）。

---

## 四、委派台账（真实 task_id）

| 节点 | 角色 | subagent_type | task_id | 产物 | 状态 |
|---|---|---|---|---|---|
| 叶A | 桥/核能力面 | `general` | `ses_de4d46b34ffeP7DaAvVjRAqNot` | `_leafA_bridge_capability.md` / `_leafA_rows.json` | 已完成 |
| 叶B | TUI/MDLT 需求面 | `general` | `ses_de4d442f3ffeucp0V9g3Cxha5B` | `_leafB_tui_mdlt.md` / `_leafB_rows.json` | 已完成 |

> task_id 均取自 task 工具返回结果，逐字抄录；未采用的空壳层未创建。

---

## 五、未闭合 / 当前不可判定（显式）

1. **permission / question producer**：核侧缺失；question_card 替代仅覆盖 `governance_submission` 分形。真实 UI 注入未做（取证：真实 `governance/submit` 后观察 TUI）。
2. **`u6_signal.v2.published` 消费**：代码级缺；未运行期验证。
3. **核 `/api/event` 直连**：`OSError`（PARTIAL）。
4. **写方法端点**：未实打，仅代码核对。
5. **models/providers 实际可用清单**：仅契约文件，需部署配置。
6. **`pr.ime_platform`**：ConPTY 平台不可判。
7. **桥侧 `_BP2_NATIVE_ROUTES` 测试断言**（`test_u0_gb2_endpoints.py:371` BP2==8 vs 11）：旁证，owner 修，不在本审计闭合范围。
8. **8 BLOCKED 的「实现 + 改判据」**：需人类 HD1/HD3/HD5 裁决；未裁前不得改断言冒充通过。

---

## 六、与规则的一致性声明

- 只读审计：未重启桥/核、未 POST/PATCH/DELETE（叶A 仅 GET；中层仅 GET）。
- 只写 `test_reports/f42/wiring/**`；未写 `modules/**`、`public/**`、`.eureka/**`、cherry、`current-note.md`、`.trae/**`。
- 未打印/落盘密钥或 `opencode.json`。
- 单条命令 ≤5min；失败即记录，未重复同一种做法。
- 不越级宣称闭合；整体任务三值 = **未闭合**。
