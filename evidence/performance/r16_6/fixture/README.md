# R16.6 · A3 代表树 fixture（N-fixture 交付）

> 角色：R16.6 叶（N-fixture，代表树数据叶）。本目录只交付**数据**，不宣称任何 B1a/B1b/B1e 通过。
> 权威：`.trae/documents/20261119_模块0_R16_6_Dtotal攻坚与D_DOM根因补刀指导.md` §0 / §4.3 / §5.1 / §12 H-T；
> 四锚：`.trae/specs/r16_6-dtotal-ddom-causal/`（topology §2 A3、checklist C5）。

## 0. 结论速览

| 项 | rep_tree（代表树） | micro_2node（对照） |
|---|---|---|
| root_session_id | `session_1793630831973_zltz278vw` | `session_1795045083239_mgzi3qkc4` |
| 直接子会话 | **6**（全部有标题） | 1 |
| DB 推导子树节点数 | **12** | **2** |
| max_depth | 3 | 1 |
| 全节点有标题 | 12/12 | 2/2 |
| mirror 行 | 0 | 0 |
| `label_count` 下界 | 6（根的直接子 = depth1 分支根） | 1 |
| `node_count` 期望 | 12 | 2 |
| 来源 DB | `test_reports/instances/dev-24/userData/Data/agents.db` | `test_reports/r16_5/arms/clean/userData/Data/agents.db` |
| 源 DB sha256 | `be0d1557419f09daa21cc8c1deb6dea2fcce24f153d24e8a06abaf9f63d486e1` | `cab5d131f0a3fd0fa396250eb62fde20d8c251a090bc1cefec98e8ad74ef589a` |

`rep_tree` 满足 C5 门槛：`node_count=12 ≥ 10`；`label_count>1` 在**全屏**下成立（6 个分支根，≤8 帽）。

## 1. 目录内容

```
fixture/
  rep_tree/userData/Data/agents.db        # 代表树（源 DB 逐字节拷贝）
  rep_tree/userData/config.json           # 最小 settings（clientId 等）
  rep_tree/userData/api-server-config-cache.json
  micro_2node/userData/Data/agents.db     # 2-node 对照（逐字节拷贝）
  micro_2node/userData/config.json
  micro_2node/userData/api-server-config-cache.json
  manifest.json    # 指纹：root / children / subtree_ids / expected_node_count / branch 下界 / sha256
  verify.json      # 只读校验：实际 SQL + 事实 + 断言（全绿）
  selfcheck.json   # 红先证（反事实红）+ 器械自检（只读生效 / 观测已发生）
  recon.json       # 先布探针：schema 实测 + 扫描口径 + 候选表 + 取舍理由
  recon_scan_summary.json  # 82 个 DB 的扫描摘要（原始 scan2.json 可由 _probe/scan2.py 再生）
  _build_log.json  # 拷贝来源与 sha 对账
  verify.py        # 可复跑的校验器（只读）
  _probe/          # 探查脚本与原始扫描输出（证据，不是产品代码）
```

## 2. 合规声明（H-T）

- **代表树 = 产品实际树**：`rep_tree` 取自 dev-24 的真实运行（2026-11-02 嵌套委派，`source=user` + `delegation`），**未合成任何行**；拷贝为**逐字节 verbatim copy**（`_build_log.json: byte_identical=true`，源库与副本 sha256 相同）。
- 未修改任何源 DB（开库一律 `mode=ro` 或对副本读写）。
- 已排除的合成/非常规数据：`dev-57 seed_ses_*`（显式 seed）、`dev-58` 118 节点 ping storm 池、`dev-120/140` 20 节点但 `mirror=1`（侧栏排除、且属旧 kernel-mirror 形态）。
- `micro_2node` 仅作**对照**，不是代表树。

## 3. 渲染面事实（为什么这个树能给出 label_count>1 / node_count≥10）

数据通路（已读源码确认，非推测）：

1. `ClusterTreeTrigger.buildHostClusterTree` 把 **DB 直读的子会话** 组装成 `ClusterTreeVM`
   （`cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:662-687`）。
2. `listChildSessions(parent)` 按 `sessions.parent_session_id` 查询，**不按 workspace/source/mirror 过滤**
   （`cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts:980-1024`）；
   `useChildSessions` 用有界 BFS 收集整棵子树（上限 256 节点 / 2s 预算，本项目 12 节点远低于上限）。
3. `node_count` = DOM `[data-cluster-node]` + `[data-cluster-render-node]`；>160 节点才走 archive fallback
   （本 fixture 不走）⇒ 期望 12。
4. `label_count` = `[data-label]`。**标签规则（关键）**：
   - **全屏**：强制标签 = `depth===1` 的分支根 + 异常，硬帽 `LABEL_MAX_FULLSCREEN=8`
     （`modules/模块12_集群树可视化/src/view/LabelLayer.tsx:707-718`、`domain/labelSolver.ts:28`）；
   - **非全屏**：0 常驻，仅 hover/选中链 ≤4（`LabelLayer.tsx:721-728`）。
   ⇒ `rep_tree` 有 6 个 depth-1 子 ⇒ **全屏下 label_count=6**（6 条分支根；若运行时另有
   failed/blocked/cancelled 异常节点会补标签，受硬帽 8 约束，故实测应落在 **6–8**）；非全屏默认 0。
   探针必须把集群树面板置于**全屏**再判 `label_count>1`，否则会把 `0` 误判成缺陷。

## 4. 接入 arm（provision）

> 目标：让 `arms/<arm>/` 使用 fixture 的 DB，但**不**碰 dev-58 / dev-59 的实例目录。

1. **准备 arm 目录**（沿用 R16.5 的 per-arm 隔离法）：
   `test_reports/r16_6/arms/<arm>/userData/Data/`、`arms/<arm>/kernel-data/`（kernel-data 由 lead 提供，**不从本 fixture 取**）。
2. **覆盖 DB（整库，不要 merge）**：
   ```powershell
   $dst = 'D:\eureka_agent\test_reports\r16_6\arms\<arm>\userData\Data'
   New-Item -ItemType Directory -Force -Path $dst | Out-Null
   Copy-Item -LiteralPath 'D:\eureka_agent\test_reports\r16_6\fixture\rep_tree\userData\Data\agents.db' -Destination $dst -Force
   # 关键：清掉目标侧可能残留的 WAL/SHM，避免与旧 DB 混写
   Remove-Item -LiteralPath "$dst\agents.db-wal","$dst\agents.db-shm" -Force -ErrorAction SilentlyContinue
   Copy-Item -LiteralPath 'D:\eureka_agent\test_reports\r16_6\fixture\rep_tree\userData\config.json' -Destination 'D:\eureka_agent\test_reports\r16_6\arms\<arm>\userData' -Force
   ```
   `micro_2node` 同理（换成 `fixture\micro_2node\userData\...`）。
3. **`agents` 表必须随 fixture DB 一起进来（不要用别的 DB 的 agents 行覆盖）**：
   `listSessions(agentId)` 会按 `sessions.agent_id` 过滤；rep_tree 的 agent 行 =
   `agent_1793630831952_84kk7ysyb`（eureka），micro_2node = `agent_1794986028231_amw2hzyyj`（eureka）。
   若沿用 R16.5「clean」provisioner（它保留 dev-64 的 agents 表、只清 sessions），
   **必须在 provision 之后再覆盖 fixture DB**，否则 agent_id 不匹配、根会话不会出现在侧栏。
   （两个 fixture 的 agent 行 `model` 为空，与 R16.5 clean 臂基线一致——不引入新变量；
   模型由 kernel/config 侧决定，不在 cherry `agents` 行。）
4. **kernel-data**：不复制、不替换成 fixture 的（本 fixture 不含 kernel DB）。
   fixture 中各节点的 `agent_session_id`（`ses_...`）只是**真值关联记录**（见 manifest `subtree_session_ids` 对应行的 kernel sid）；
   新 kernel 里没有这些会话 ⇒ 聊天历史为空是**预期**，集群树仍按 DB 渲染。
5. **首次打开会跑 migration `10008 → 10009`**（新增 `idx_sessions_parent_session_id`）——只写 arm 副本，属预期；
   不要因为 sha 变化误判「fixture 被改」（改的是 arm copy，fixture 原件保持 sha）。
6. **端口与并发**：R16.6 用 offset 69（vite 5242 / cdp 9402 / api 23402+23403）。
   不要 junction 到 `instances/dev-58` / `dev-59`；不要重启共享核/桥（23336 / 8770 只读 attach）。

## 5. 打开方式 / 机判口径

- 打开会话：`root_session_id`（见 manifest）。若接口按 id `getSession` ⇒ 本地行带 `agent_session_id` 可直接打开，不依赖侧栏。
- 边界树渲染后判：
  - `layout.node_count` 期望 **12**（rep）/ **2**（micro）；`[data-cluster-node]` 计数；
  - `layout.label_count` 期望 **6**（rep，全屏）/ **1**（micro）；
  - `layout.layout_hash` 本次实测记录（manifest 不含，必须由 probe 采）。
- **DB 只能给下界**：`expected_branch_count` 是 `label_count` 的下界；`label_count` 是渲染期属性，
  受全屏/悬停/选中影响，DB 无法证明。`node_count` 亦可能与 DOM ±（运行时过滤），**以 probe 的 `layout` 为准**。

## 6. 已知限制

- `session_messages` 在这些 DB 中为 0 行（聊天内容在 kernel DB，未随 userData 保存）。
  因此「真实运行」的证据 = `parent_session_id` 关系 + 每节点 `agent_session_id` + 标题 + `created_at` + 来源实例；
  不是本地 message 行。
- rep_tree 源 DB 留在迁移 10008（缺 parent 索引）；3870 sessions 中仅 18 条属 `d:/eureka_agent`
  （其余 `workspace_key` 为 NULL，不参与 workspace 目录回填），目录回填量与侧栏噪声都小。
- 2-node 对照刻意保留 R16.5 的 `label_count=1 / node_count=2` 形态，**不得**用它外推 `label_count>1`。

## 7. 复跑校验

```powershell
python "D:\eureka_agent\test_reports\r16_6\fixture\verify.py"        # 只读校验 → verify.json
python "D:\eureka_agent\test_reports\r16_6\fixture\_probe\selfcheck.py"  # 红先证 + 器械自检 → selfcheck.json
```

`selfcheck.json` 记录：3 组反事实 RED（不存在 root / 不可能阈值 / 2-node 套代表树阈值）均须失败，
2 组 GREEN 通过；只读打开写操作必须被拒；观测计数必须 >0。任一不成立 ⇒ 本 fixture 的校验结论不可用。

## 8. 交给 lead 的未闭合项

- `label_count` / `layout_hash` 必须在真实 dev 实例上实测（本叶不 spawn dev、不跑 live）。
- `node_count` 需在 DOM 实测确认与 DB 推导（12/2）一致；差异按 probe `layout` 记录并归因。
- 若 lead 的 provisioner 只接受 R16.5 的 clean/storm 两种形态，需新增第三种
  `fixture` 形态（步骤 4 的覆盖顺序），**不要**把 fixture DB 塞进 clean 的「清空 sessions」流程。
