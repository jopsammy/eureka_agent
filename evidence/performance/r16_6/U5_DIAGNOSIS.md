# R16.6 · U5 诊断（H-U5 = A）

> 只读插桩 + anchor 预算；**未改产品 / 主进程 / 桥 / 核**。
> 结论：U5 由两个叠加因素构成——①器械侧 child id 解析缺陷（已修复，只读）；②**隔离核在首次注入时重建 fixture root 的 kernel 会话**，使 kernel 只知 2 个会话、集群树渲染集从 12–13 收敛到 2（rendered），而 header 仍按 agents.db 报 13/10。该因素要求改核数据面或产品渲染面 ⇒ 按纪律停手，返回闸门包。

## 1. 证据链

| # | 事实 | 证据 |
|---|---|---|
| E1 | 代表树 fixture 已注册成功：`c954`/`c955` 均在 agents.db 生成新子会话行（`parent_session_id = session_1793630831973_zltz278vw`） | `arms/rep/userData/Data/agents.db`：14 行（12 fixture + c954 child `session_1795075518872_heh4dehu9` + c955 child `session_1795076863724_cj0pbovbb`） |
| E2 | 代表树 H-T 门在注入前可 PASS | `c953/c954`：`node_count=12`、`label_count=6`（全屏） |
| E3 | boot 后、注入前，集群树可渲染 **13** 个节点（含上一轮 c954 child） | 16:12 DOM：ids = 12 fixture + `session_1795075518872_heh4dehu9` |
| E4 | **隔离 kernel 只知 2 个会话**：`GET :23341/session` → count=2（重建的 root `ses_5pgi4v2fphzdhu5xzk5fl6o4` + 最新 child） | kernel `/session` live 查询 |
| E5 | fixture root 的 kernel 会话被**重建**：DB `agent_session_id` 从 `ses_e6335def1ffevarkogfBtiYDBu` → `ses_5pgi4v2fphzdhu5xzk5fl6o4`（updated_at 2026-11-19T08:28:13Z） | agents.db root 行 |
| E6 | 注入后集群树渲染收敛到 **2**（root + 最新 child），header 仍报 `当前会话 13 个委派节点` | c955 gate 后 DOM：`[root, session_1795076863724_cj0pbovbb]`；header 13 |
| E7 | 切到 `归案` 场景渲染 **0** 节点（不是可用的共渲染面） | `[data-scene-btn="archive"]` 点击后 DOM nodes=0 |
| E8 | 页面 reload 后仍为 2 节点（header 报 10） | reload + 打开面板后 DOM=2 |
| E9 | 器械缺陷：probe 把**重建的 root kernel id** 当作 child，锚定 provision 化 cherry id → 永远 0 命中 | `c955` `child_kernel=ses_5pgi...`（= root）、`child_cherry=session_1795076862112_newdzdgp6`（provisional）；真实注册行 = `session_1795076863724_cj0pbovbb` |
| E10 | 修复后（只读，从 agents.db 的 `parent_session_id` 行解析 child）锚定对象正确 | 探针新增 `registered_child_row()`；existing 模式覆盖 `child/cherry_child`，记 `child_id_source=agents_db_parent_row` |
| E11 | 修复后仍无法过 H-T 门：`c956` → `BLOCKED(representative_tree_gate:node_count=2,label_count=1)` | `arms/rep/cases/c0off_c956/timeline.json` |

## 2. 断点定位

```
点击/注入（existing root）
  → kernel child 创建 ✔
  → agents.db 子会话登记 ✔（parent=root）
  → kernel 真值库：root 会话被**重建**（原 ses_e6335... 不存在）✘
  → 集群树渲染集 = kernel 已知会话 ∩ agents.db → 收敛为 2 ✘
  → anchor（注册 child）✔（修复后）
  → H-T 门 node_count≥10 ✘（渲染 2）
```

**不是**：未登记（E1 否证）、纯渲染延迟（45s 预算仍 2，E8 否证）、侧栏持久化（已改为集群 root 见证，不参与此断点）。
**是**：核会话收敛（E4/E5）→ 渲染集收缩（E6）；叠加器械 id 解析缺陷（E9，已修）。

## 3. 为何无法在「不改产品/核」内闭合

- 归档场景不共渲染（E7）；reload 不恢复（E8）；45s 预算无效（E6/c955）。
- 让 kernel 认识 fixture 树，需要向隔离 kernel 真值库植入 12 个会话的 kernel 事件；而 fixture 来源 `instances/dev-24` **没有 kernel-data/truth DB**，只能**合成**——与 H-T「不得合成」冲突。
- 让渲染不依赖 kernel 会话收敛，属于产品渲染面变更。

## 4. 闸门包（待人类裁决）

| 选项 | 内容 | 代价/边界 |
|---|---|---|
| **G1（推荐）** | 授权 **fixture 数据工程**：为隔离 kernel 生成/导入代表树的 kernel 会话记录（最小：12 个 session.created/updated 事件），并在 GATE 标注「kernel 数据为 fixture 投影、非原始真值」 | 不碰 kernel 代码；但 kernel 真值由合成事件构成，需人类接受此数据面口径 |
| **G2** | 产品侧提供「全会话场景」或让集群树渲染以 agents.db 为准（不随 kernel 会话收敛） | 产品变更；需走 §4.11/s0601 类流程；R16.6 不自行实施 |
| **G3** | 改用现场生成代表树（H-U5 B） | 已被人类否决，仅列作对照 |

## 5. 本轮未越界声明

- 只改 `test_reports/r16_6/_harness/**`（新增 `--anchor-budget-s`、`registered_child_row()`、既有 root 激活见证、全屏读回）。
- 未改 cherry 产品代码、主进程、桥、核；未写 public/current-note。
- 未重跑 `c08` 或任何同号；c956 为新号。
