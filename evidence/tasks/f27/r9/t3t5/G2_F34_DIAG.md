# G2-F 只读诊断：f34_t3「depth 3 丢失」逐层定位

> **⚠ 已被 G2_FIX.md §六 取代（GN-004 r7 P1-1 更正）**：本文件所述「丢失点 = SUBAGENT_MANIFESTED 只认 root」仅为**消费侧谓词**；r7 证据（app.2026-10-28.1.log + DB join）证明孙辈帧在**投递层**即被丢弃（只 publish 到父（子会话）频道；root 视图只订阅 root 频道；总线 listenerCount=0 丢帧）。最终因果与修复（核镜像登记边沿 onSessionsListChanged）见 G2_FIX.md §六与 §二。本文件保留为过程记录，**不得据此再次归因**。


- 生成：2026-10-28（W1-β R9 / G2-FIX / 子叶 G2-F）
- 范围：只读诊断 f34_t3；**未修改 f34 探针与核**；产品侧仅改 `useChildSessions`（见 leaf_G2F.md）
- 结论一句话：丢失发生在**第 1 层（ID 来源的刷新时机）**——`SUBAGENT_MANIFESTED` 只认 root
  精确匹配，孙辈注册事件被丢弃；**不是**层级上限、不是装配、不是当前回合过滤、不是渲染。

---

## 一、时间线对账（三次 f34_t3 尝试）

时间基准：`generated_at` = case 起始；`case_elapsed_s` = 结束时点。DB 时间已换算为本地（UTC+8）。

| 尝试 | case 起止 | 观察窗 | DB 链（创建于 case +N 秒） | after_snapshot DOM |
|---|---|---|---|---|
| 1 `030644` | 03:05:53 → +51.7s | 45s | A 03:06:03(+10) → 两个孙辈 03:06:14(+21) | **depth 0/1/2 三层**（root+A+2 个孙辈） |
| 2 `030952` | 03:08:55 → +56.7s | 45s | A 03:09:07(+12) → B 03:09:19(+24) → **C 03:09:31(+36)** | depth 0/1/2（root+A+B），**C 缺** |
| 3 `032311` | 03:21:49 → +81.6s | 45s | A 03:22:00(+11) → B 03:22:12(+23) → **C 03:22:27(+38)** | **depth 0/1 仅 root+A**，B/C 均缺 |
| 事后 03:28 采样 | `llive_findings_20261028_032826.json` | — | 同一四层链仍在核/DB | maxDepth=1（root succeeded + A succeeded） |

三次尝试的核/DB 链均建立成功（第三次 A/B/C 的 `parent_session_id` 链正确），即 **f34 的
`nested3` 提示词与委派语义没有问题**；缺的是 DOM 侧的「出生后刷新」。

---

## 二、逐层定位

### 第 1 层：ID 来源与刷新时机 —— **丢失点**

数据源：`useChildSessions` 的 BFS（`cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts:55`）
按 `parent_session_id` 全量子树收集，**无深度上限**（仅 `MAX_SUBTREE_NODES=64`，见 `:30`）。
BFS 本身正确：只要 DB 行在**某次 reload 发生时**存在，就会被收进来。

问题在「何时 reload」。修复前三条刷新路径：

| 路径 | 位置 | 触发条件 | 对孙辈是否有效 |
|---|---|---|---|
| `SUBAGENT_MANIFESTED` | `useChildSessions.ts:174-184`（修复前 `:155-164`） | `manifestParentId === parentSessionId`（**仅 root**） | ❌ B 的 parent=A、C 的 parent=B ⇒ 事件被 `return` 丢弃 |
| `DELEGATION_SUBTREE_REFRESH` | `useChildSessions.ts:196-205` | 发射方根会话匹配 + ≥15s 节流 + 卫生反查仍在跑 | ⚠️ 条件性；根回合结算（03:22:30）后停发 |
| focus / visibilitychange | `useChildSessions.ts:213-224` | 用户回到窗口 | ⚠️ 机器活测窗口内不发生 |

**直接证据（尝试 2）**：A(+12s) 与 B(+24s) 之间发生过一次成功 reload ⇒ B 进树；C(+36s)
之后直到窗口结束（+45s）没有任何被接受的刷新 ⇒ C 缺席。**尝试 3 更彻底**：B/C 都出生在
A 触发的那次 reload 之后，root 回合又在 C 完成后约 3s 结算，`DELEGATION_SUBTREE_REFRESH`
停摆 ⇒ 03:28（+6min）仍只有 A。两次尝试的「丢失世代」恰好都是 **parent ≠ root** 的那一代，
指向同一条判据。

### 第 2 层：装配（`buildHostClusterTree` / `buildClusterTree`）—— 无丢失

- `ClusterTreeTrigger.tsx:606-633`：`parentId = entry.child?.parent_session_id ?? rootSessionId`，
  父键直接取 DB 行；`modules/模块12_集群树可视化/src/domain/clusterTree.ts:219` 经
  `SubagentForest.register` 派生 depth/children，**无深度上限**（`forest.ts` 只有自环/成环校验）。
- 若 `delegatedSessions` 里已有 B/C，装配必然产出 depth 2/3 节点；尝试 1 已实证 depth 2 装配成功。

### 第 3 层：current-turn 过滤 —— 无丢失（本例）

`ClusterTreeTrigger.tsx:970-995`：`planTurnTimeline` 把子会话按 `created_at` 归入「最后一条
非续接 user 消息」开启的当前回合，`currentTreeChildIdSet` 只留当前回合 id，再滤
`scopedDelegatedSessions`（`:987`）。

本例不触发丢失：注入的 user 消息 ≈03:21:50 是最后一条边界；A/B/C 的 `created_at`
（+11/+23/+38s）都晚于它 ⇒ 若在 `delegatedSessions` 中，必然落 `currentChildIds`（`:221`）。
03:28 采样时根会话无更新的 user 消息，A 仍在树上也反证当前回合窗口覆盖 03:22:00 之后。
`currentWindowKnown=false` 时会直接跳过过滤（诚实回退），同样不会删节点。

### 第 4 层：view 渲染 —— 无丢失、无层级上限

- `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:401-403` 遍历 `vm.order` 全量渲染，
  每个节点带 `data-cluster-depth`（`:217`）；`ClusterTreeIso.tsx` 只按 `excludeIds` 做治理族
  分区，不做深度裁剪；domain 里 `maxDepth` 只用于布局宽度 / HUD 文案
  （`clusterTree.ts:544-559`、`ClusterTreeHudMeta.ts:23-31`），不是渲染闸门。
- **反证：不是层级上限**——尝试 1 的 after_snapshot 已渲染 **depth 0/1/2 三层**
  （`v4_f34_t3_20261028_030644.json`：root + A + 两个 depth 2 孙辈），说明 DOM/布局对 3 层
  完全正常；缺的是第 4 层所需的输入从未到达 view。
- 治理族排除分支也不适用：A/B/C 的核标题均为 `@general subagent`，DB `agent_type='code-agent'`、
  `source='delegation'`，不属 Geass/Homura/GN-004 分区集合。

---

## 三、定性

### 3.1 f34_t3 的 `undecidable` 由两部分叠加

| 成分 | 归属 | 说明 |
|---|---|---|
| ① 孙辈注册不触发 root 子树刷新 | **f27 既有单点缺口（已修）** | 第 1 层判据 `parent===root`；修复见 leaf_G2F.md（子树内 parent 也 reload） |
| ② 探针窗口 / target 选择 | **f34 器械侧** | 四层链需 ~36-40s 才在 DB 成形；`DEFAULT_WINDOW["f34_t3"]=45s` 只剩 ~5-9s 让 DOM 刷新，且 `_pick` 要求「depth≥2 且 running 且 DOM 有后代」，即必须凑出 4 层 DOM。三次尝试里链本身都建成了，失败均在 DOM 可见性/窗口 |
| ③ 探针未区分「DB 有 / DOM 无」 | **仪器判据口径** | 前置失败只报 `undecidable`，未把「DB 已 4 层而 DOM 未刷新」标注为产品可见性信号，导致缺口被归到语义未达成 |

### 3.2 「f34 残余」vs「f27 小 bug」

- **不是 f34 语义缺陷**：三次尝试都未进入终止步骤（`target=null`），f34 要验证的「终止父节点
  不惊动父会话 / 不产生根续接提示」**从未被执行**，因此不能记产品红或产品绿——f34_t3 保持
  「未评估 / undecidable」。
- **是 f27 的可见性小 bug**：注册事件已被 renderer 接收（事件链本身在工作，A 的即时出现即证），
  但判据把 parent≠root 的事件全部丢弃，导致「root 回合结算后出生的孙辈」永久不可见。
  属单点、可修、已修。

---

## 四、f34_t3 live 复现所需最小改动建议（**未实施**，交 C-CLOSE）

1. **窗口**：`test_reports/f27/r9/t3t5/probes/v4_probe.py` `DEFAULT_WINDOW["f34_t3"]`
   45s → **70s**（`DEFAULT_DEADLINE["f34_t3"]=110s` 仍留余量，单次 <5min 纪律满足）。
   依据：链成形在 +36~40s，旧窗口仅余 5-9s。
2. **前置口径**：`_pick`（`:1526-1577`）的 `depth >= 2` 要求把「父终止 + 后代」硬抬成 4 层 DOM。
   若该 case 的真实语义只是「终止一个有下级的父节点」，建议放宽为
   `depth >= 1 且 DOM 后代中存在 depth ≥ 2 的节点`（仍是嵌套父，3 层 DOM 即可）。若必须保留
   `depth>=2`，则应同步把窗口按第 1 条放大。
3. **仪器自检补一条**：前置失败时区分「DB 无链」与「DB 有链、DOM 未刷新」——后者作为
   instrument 侧信号单独登记（例如断言 `kernel_descendants>0 && dom_descendants==0` ⇒
   `product_visibility_gap` 提示），避免把产品可见性缺口误报为「语义未达成」。
4. **实施后复核**：若 G2-F 修复生效，B 注册时应立即触发 reload（parent=A 在子树内），
   C 同理；届时 +38s 出生的 C 在 70s 窗口内应可被 `_pick` 命中。**需在 live 复测确认**
   renderer 是否真的收到孙辈的 `SUBAGENT_MANIFESTED`（见残余）。

---

## 五、已修 / 未修边界

- **已修（f27 单点）**：`SUBAGENT_MANIFESTED` 命中口径扩为「root 或当前已收集子树内节点」，
  未知外部 parent 仍不 reload；`DELEGATION_SUBTREE_REFRESH` 语义零改动；无定时器/无界循环。
- **未修（本轮显式不覆盖）**：
  - 若某一代孙辈在 renderer 侧**根本没有** `SUBAGENT_MANIFESTED`（历史已登记的「块未到场 ⇒
    事件不发」形态），本次修复无效，仍需依赖 `DELEGATION_SUBTREE_REFRESH`（15s 节流、块结算即停）
    或 focus 补偿——该路径的「结算后停发」是否要延长，属 f27 后续议题，不在本叶决定。
  - f34_t3 探针窗口 / 前置 / 自检口径（第四节 1-3 条）未实施。
- **未宣称**：f34_t3 闭合、R9 / W1-β 闭合。

---

## 六、证据索引

- `test_reports/f27/r9/live/v4/v4_f34_t3_20261028_030644.json`（attempt 1：DOM 三层）
- `test_reports/f27/r9/live/v4/v4_f34_t3_20261028_030952.json`（attempt 2：C 缺）
- `test_reports/f27/r9/live/v4/v4_f34_t3_20261028_032311.json`（attempt 3：B/C 缺，elapsed 81.6s）
- `test_reports/f27/r9/live/llive_findings_20261028_032826.json`（03:28 maxDepth=1）
- `test_reports/instances/dev-14/userData/Data/agents.db`（sessions 表 parent 链 + created_at，只读查询）
- `cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts`（第 1 层）
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:606/622/970-995/1086`（第 2/3 层）
- `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:401-403`、`src/domain/clusterTree.ts:219`（第 4 层）
