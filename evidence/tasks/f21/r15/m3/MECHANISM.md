# MDLT-RC：主会话/子会话渲染正确性机测机制（v1.0 · 正本）

> F21 R15 批 lane m3 交付 · 2026-10-11 · 落点 `test_reports/f21/r15/m3/`
> 定位：**逻辑完备、可直接固定**的机械活测（MDLT）机制——以核真值为标准尺，对「主会话视图 / 子会话下钻视图」的渲染正确性做机判、可复跑、红先证的对账。
> 姊妹正本：本文件为机制**唯一正本**；`REPORT.md` 同文包含（如需修改，以本文件为准）。

---

## 〇、总览

**三层证据链**（每层都有确定的提取口径）：

| 层 | 载体 | 角色 |
|---|---|---|
| L0 核真值 | `~/.local/share/opencode/opencode-dev.db`（session/message/part 表） | 唯一真值源——「应该渲染成什么」 |
| L1 store | `window.store.getState().messages / messageBlocks`（页内只读） | 中间层——差分归因用（「数据到没到渲染器手里」） |
| L2 DOM | 会话区 `#messages` → 消息包裹 → `.block-wrapper` 两级 | 呈现面终态——「人到底看见了什么」 |

**六断言族**（详见 §四）：A1 完整性 / A2 顺序 / A3 正确性 / A4 无重复 / A5 二重渲染 / A6 尾部阶段。
每族含：机判判据 + 器械自检 + **红先证构造**（受控变量变换下必须能从绿转红，证明非恒真）。

**运行闭环**：导航（可信点击）→ 稳定性窗口（settle）→ 三层提取 → 六族判定 → 差分归因（核无/store 无/DOM 无）→ 输出 JSON。

---

## 一、L0 真值源与提取

**来源**：核 sqlite（只读），`message` / `part` 两表。

```
message: id, session_id, time_created, time_updated, data(JSON: role/time.completed/finish)
part:    id, message_id, session_id, time_created, time_updated, data(JSON: type/…)
```

**排序口径**：一律 `ORDER BY rowid`（= 物理落库序，代表真实产出次序）；message/part 均为该序。
**完成态判定**：message `data.time.completed` 存在且 `data.finish` ∈ {stop, length, tool-calls, content-filter} ⇒ 终态；否则流式进行中。
**part 类型 → 呈现类别映射（外显白名单）**：

| 核 part type | 呈现类别 | 说明 |
|---|---|---|
| `text` | main_text | 正文段 |
| `reasoning` | thinking | 思考块 |
| `tool`（非 task） | tool | 工具调用块 |
| `tool`（tool=="task"） | subagent | 委派卡（+ 结果回声，见 §三 W1） |
| `step-start` / `step-finish` / `snapshot` / `patch` | 不渲染 | 显式排除表 |
| 表外类型 | `UNACCOUNTED` | 报告项（不得沉默忽略） |

**回合切分（turn 单元）**：以 user 消息分界，两条 user 之间的**连续 assistant 消息合并为一个「显示回合」**——与渲染层 `kernelMessagesToPersisted` / `turnCoalesce` 的回合合并语义同构（历史样例 C-B3 佐证）。每单元携带：首消息 id（= store `round_<首消息id>` 的命名锚）、有序可见部件表、文本部件全文。

**会话族**：主会话取 kernel `sid`；子会话经 cherry `agents.db.sessions.agent_session_id` 反查，`parent_id` 校验亲子链。

---

## 二、被测面与提取（L1 / L2）

### 2.1 L1 store 提取（页内 JS，只读）

- 消息键形式（两制并存，机制内归一）：主会话 = 裸核 `ses_…`；子会话 = `agent-session:<cherry session id>`。
- 逐会话取 `messages.entities[*]`：`{id, role, status, blocks:[blockId…]}`；块取 `messageBlocks.entities[blockId]`：`{type, content, childSessionId, status, toolName}`（content 上限 60000 字符截断护栏）。
- 消息顺序：`createdAt` 升序 + 全局 `messages.ids` 参照。
- 块类型（实测枚举）：`main_text / thinking / tool / subagent / unknown`。

### 2.2 L2 DOM 提取（两级口径，主/子会话统一）

- **作用域**：`#messages`（会话滚动容器；回退 `.messages-container`）。
- **消息包裹**：`[id^="message-"]:not([id^="message-group-"])`。
  ⚠️ 陷阱（本轮实证）：`MessageGroup` 的组容器 id 为 `message-group-<askId>`，**同样以 "message-" 开头**；不过滤会把它当成第二条消息（组容器包裹单条消息，rect 与内层完全相同 → 会被误读成「整消息双渲染」）。**此过滤是机制硬要求。**
- **块级**：`<wrapper> .message-content-container > .block-wrapper`（直属子元素 = 顶层块），逐项分类：
  - `text`：内含 `.markdown` → 取该元素 `textContent`（原文，判定时归一）；
  - `group`：内含 `.ant-collapse` → 解析表头：`N 个工具调用` / `M 次思考` / `已深度思考` / `工具(已完成|调用中|发生错误)`；`委派 (N · M 运行中)` 为委派组（N = 委派数）；
  - `subagent`：文本含 `在委派区查看` / `治理锚点已写入` / `task_ses_` → 委派卡；`childKernelId` 由 `task_(ses_\w+)` 提取；
  - `other`：其余（记录 `outerHTML` 头部，供空块/未知形态取证）。
- **已知渲染事实（口径固定）**：ant-collapse **懒渲染**——折叠组内部块不在 DOM（相对顺序只能在展开态核验；本机制默认以「组头计数 + store 块序」承载顺序判据，组内展开列为可选面）；消息列表**虚拟化 + 分页窗**——未渲染单元按 `NOT_RENDERED` 记（见 §四 A3）。

---

## 三、归一与白名单（显式、可复算）

### 3.1 文本归一化管线（两侧同管线）

1. 代码围栏行（``` / ~~~）删除、围栏内容保留；2. 标题 `#{1,6}` 前缀剥离、其余保留（DOM 标题保留序号文本）；3. 引用符与列表前缀（`>` / `-*+` / `1.` `1)`）剥离；4. 图片/链接 → 可视文本；反引号剥离；5. 强调符 `** __ * _ ~~` 剥离；表格竖线 → 空格、分隔行删除；6. HTML 标签剥离；全部空白剔除。
两端应用同一管线后，本机制的四个判别量：**头窗（head）/ 尾窗（tail）/ 滑窗（windows）/ 长度比（ratio）/ 相似度（sim）**。

### 3.2 白名单（已标定，附实证；破坏性差异不属白名单）

| # | 规则 | 内容 | 实证 |
|---|---|---|---|
| W1 | **task 展开** | 核 `tool:task` 部件 → store 出现 `subagent` 委派卡块，另可出现一个「结果回声」`tool` 块（内容含 `</task_result>`，或空内容且紧邻 subagent 块）；回声块位置不定（随完成事件时刻落位） | 主会话 turn-2（`blk_tool_call_00_v61NB2wOqiUqB15XyTd30567` 内容含 `</task_result>`）、turn-3（2149 字符回声 + 空回声）实证 |
| W2 | **治理子会话** | 非 task 来源的 `subagent` 块（childSessionId ∈ 核子会话集）允许存在，计数报告不判红 | 主会话 turn-3 三张委派卡 vs 2 个 task 部件（governor 会话无 task 部件） |
| W3 | **空残留制品** | `unknown` 且内容为空的块 / 全空 carrier 消息 = 制品：**排除出序列比对**、计数报告（`empty_block_render` WARN 观测其在 DOM 的可见性） | R13C 残余登记（重放产生空 carrier）的机制化承接 |

**非白名单**（判红类差异）：任何 main_text/thinking/tool 块的有无、文本段缺失或截断、块类别序列错位、跨消息重复、尾段缺失。

---

## 四、六断言族（判据 · 证据 · 红先证构造）

**配置常量**（`CFG`，改值须重新标定）：`tail_k=60` / `head_h=12` / `win_chars=48 × win_count=5` / `ratio∈[0.80,1.30]` / `sim≥0.985` / `dup_min_len=8` / `double_min_len=80`。
标定依据：本批实测（子会话对照 ratio=1.0025、sim=1.0；主会话截断实例 ratio=0.41、sim=0.58，两簇相距远，阈值取中间安全带）；**红证边界**：截 120 字符即触发（R1）。

### A1 完整性（store_block_completeness）
- **判据**：逐回合，store 核心块类别序列（去 subagent/回声/制品后）与真值部件序列 ①difflib 对齐无「真值有侧无」（delete）与净删除型 replace；②每个真值文本部件的内容头探针（前 20 归一字符）能在某个 store main_text 块命中。
- **归因**：缺失 → `缺失层=store（核已有该部件 → 上游 ingest/store 缺口）`。
- **红证**：从 store 单元中删 1 个 main_text 块 → 必 FAIL（R3 实测）。

### A2 顺序（两判据）
- **A2-store（store_order）**：同回合 store 核心序列与真值序列 difflib 等序（白名单归一后）。
- **A2-dom（dom_text_order）**：**配对式单调映射**——DOM 文本项与真值文本部件按内容头（24 字符包含 / 相似度≥0.6）从游标起前向配对；任一真值文本无配（missing）或 DOM 文本项无配（unmatched）即 FAIL。
- **红证**：store 交换相邻异类块 → A2-store FAIL（R4）；受控半拆分变体交换 DOM 文本顺序 → A2-dom FAIL、对照 PASS（R6a/R6b）。

### A3 正确性（text_correctness · 配对式）
- **判据**：对每个「真值文本部件 ↔ 其配对 DOM 文本」逐对核验：`head` ∈ DOM 前段 ∧ `tail` 子串存在 ∧ 5 个均匀滑窗按序命中 ∧ `ratio=len(dom)/len(truth)∈[0.80,1.30]` ∧ `sim≥0.985`。
- **缺失分类**：已渲染单元内无配 → FAIL（差分归因）；单元未渲染（分页/窗口外）→ `NOT_RENDERED`（**不计缺陷**，覆盖度另行报告）。
- **归因三分 + store 截断诊断**：store 块命中且归一长度 ≥90% 真值 → `缺失层=DOM`；store 块命中但 <90% → `缺失层=store（store 文本块截断 x/y；DOM 忠实渲染截断内容）`；store 无块 → `缺失层=store（核有/store 无）`。
- **红证**：末消息文本砍 120 字符 → FAIL（R1）；真实实例见 §八-D2。

### A4 无重复（no_dup_in_message + empty_block_render）
- **判据**：①单 DOM 消息内同一文本签名（归一全文 sha1，长度≥8）出现 >1 次判红；②store 单元内同一 blockId 重复引用判红；③空块观测（WARN 级）：kind=other 且空文本项计数（对照 store 空 carrier 制品）。
- **红证**：同消息复制同文本项 → FAIL（R2 实测）。

### A5 二重渲染（no_double_render + subagent_card_linkage）
- **判据**：①同 `childSessionId` 的 subagent 块出现在 >1 条 store 消息（R13C 主形态）；②同一长文本（≥80 归一字符）出现于 >1 条 DOM 消息；③同一 blockId 跨消息引用；④委派卡链接：DOM 委派卡 `childKernelId` ∈ 核子会话集，卡数（含委派组 N 计数）与 task 部件数/核子会话数并列报告。
- **红证**：跨消息复制长文本 → FAIL（R5 实测）。

### A6 尾部阶段（tail_completeness）
- **判据**：最后 assistant 回合的**最后文本部件**尾窗 60 字符必须存在于该回合 DOM 文本；并附终态证据（核 completed ∧ store status=success ∧ DOM 无 spinner/pause）。
- **窗口化两档**：核未终态（流式进行中）→ `UNDECIDABLE`（窗口化标注，不判红）；最后单元未渲染 → `UNDECIDABLE`（分页）；只有「终态 ∧ 已渲染 ∧ 尾窗缺失」才判 FAIL。
- **归因**：同 A3 的 store 截断诊断。
- **红证**：末消息截 120 → FAIL（R1）；**端到端活体红证**：对真实 DOM 瞬态截断 120 字符（2689→2569）→ 抓取 → 立即还原（→2689）→ 判定链在抓取快照上 FAIL（`live_dom_red`，已执行且已还原）。

---

## 五、器械自检与窗口化

**自检项（I7 观测动作发生性，任一不成立 → 该轮结论不得报红绿）**：
1. DOM 作用域命中包裹数 >0（探针确实读到会话区）；
2. store `getState()` 可达（`ids` 非 null）；
3. **锚点重叠**：DOM 消息 id ∩ store 消息 id > 0（两侧指向同一会话）；
4. 目标会话识别成功（DOM∩store → sid → 核真值存在）；
5. 判据前置：尾部判据要求真值尾窗非空。

**稳定性窗口（settle）**：连接后执行双采样（1.5s 间隔，≤12s）：消息数 + 末消息全部文本长度连续两次一致 → `settled`；未稳定则按现状判定并在报告中标注（防动画/流式中途抓拍造成假红；实测主会话样例 1.5~2.8s 收敛）。

**窗口化两档**：
- **终态档**：核 completed ∧ finish 合法 → 全量六族；
- **流式档**：核未终态 → A6 转 `UNDECIDABLE`、末单元文本按 settle 稳定性取舍，其余单元照常判。

---

## 六、差分归因（失败自动落「缺失层」三分）

对每个失败项自动输出：

| 归因 | 条件 | 含义 |
|---|---|---|
| `缺失层=核（无此内容）` | 真值本身无该部件 | 非渲染缺陷（上上游行为），仅登记 |
| `缺失层=store` | 核有 ∧ store 无/截断（含截断百分比与 blockId） | 上游 ingest/store 侧缺口（DOM 无 = 下游连坐） |
| `缺失层=DOM` | 核有 ∧ store 有（完整）∧ DOM 无/缺 | 渲染层缺口（消息→块挂载/渲染丢失） |
| `NOT_RENDERED` | 单元不在 DOM 窗口（分页/虚拟化） | 合法未渲染（覆盖度报告，不计缺陷） |

---

## 七、实现与复跑（原型 CLI）

| 文件 | 职责 |
|---|---|
| `m3_lib.py` | 核心库：真值提取 / store+DOM 提取 JS / 归一化 / 六族判定 / 归因 / settle |
| `m3_run.py` | 运行器：导航（可信点击 + 虚拟列表定位 + subview 退出）→ settle → 提取 → 判定 → `out/check_<tag>.json(_full.json)` |
| `m3_view.py` | 视图控制：主视图（左列会话项，虚拟列表自动滚顶）、子会话下钻（`[data-delegation-key]` 条目）、状态查询 |
| `m3_redproof.py` | 红先证：C0 对照 + R1~R6 受控变换 + `--live-dom-red` 真 DOM 瞬态截断 |

**复跑命令**（dev 5173 / CDP 9333；共享实例下自动取 `cdp_run.lock`，被切换自动重导航 ≤3 轮）：

```powershell
# 主会话
python -X utf8 test_reports/f21/r15/m3/m3_run.py --tag main `
  --enter-cherry session_1791704410072_9cgynmdvl --expect-kernel ses_ed617ed47ffeHvgj2hkqOjYW7w
# 子会话（下钻）
python -X utf8 test_reports/f21/r15/m3/m3_run.py --tag child `
  --enter-child session_1791704857183_osnmstqll --enter-parent session_1791704410072_9cgynmdvl `
  --expect-kernel ses_ed611860effehgRbFtxi2eIzOv
# 红先证
python -X utf8 test_reports/f21/r15/m3/m3_redproof.py [--live-dom-red]
```

**约束**：只读（不动 store / 不改产品码 / 不重启 dev）；无窗；单跑 ≤240s（§4.16）；退出即删锁。

---

## 八、已知边界与失效条件（如实登记）

1. **折叠组内序盲区**：ant-collapse 懒渲染——折叠态组内块不在 DOM；组内相对顺序默认以 store 块序承载（受 A2-store 判定），「DOM 组内序」需展开态（列为可选面，未默认执行）。
2. **分页窗**：DOM 只含最近窗口（本批实测主会话 5/8 回合、子会话 2/2）；未渲染单元判 `NOT_RENDERED`（不计红）——机制不宣称「全历史渲染正确」，只宣称「窗内渲染与真值一致」。
3. **共享实例并发**：并行 lane 会切换视图/写入新回合；机制以 `--expect-kernel` + 自动重导航 + settle 自证「本轮观测对齐」，不对抗性保证（他路写入发生在提取中途时，以最近一轮为准并留时间戳）。
4. **store 懒加载**：store 仅持有已加载消息；分页未加载单元不在 store（当前表现为显式缺失或整体不在场——A1 `NOT_LOADED`），不得与「真缺失」混淆。
5. **失效条件**：①消息包裹 id 命名规则变化（`message-*` / `message-group-*` 约定失效）；②块容器类名 `.block-wrapper` / `.markdown` 变更；③组头文案模板（`N 个工具调用` 等）改版；④核表结构（message/part/data 字段）迁移。上述任一发生须同步修订提取口径并重跑红先证。
6. **会话 id 两制**（裸 `ses_…` / `agent-session:<cherry>`）为现状事实；cherry 映射表缺失时子会话不可对账（报 `当前不可判定`）。

---

## 九、固定化接口（供入册/入 kit 引用）

- **通道 B 判据位**：本机制即「主/子会话渲染正确性」的机械活测实现 → 供 spec checklist 的渲染类验收条目引用（触发点：渲染修复后复验 / 人类反馈渲染问题立案 / 合并收口回归）。
- **craft 候选条目**：「MDLT-RC 渲染正确性对账机制（三层证据 + 六族断言 + 白名单 + 归因三分）」——入册须走 craft 通道（候选报告 → GN-004 → 人类 H4 批准 → 追加族实例手册 §B）。
- **探针资产登记位**：族实例手册 §二「既有探针资产清单」登记 `test_reports/f21/r15/m3/`（m3_lib/m3_run/m3_view/m3_redproof）。
- **红先证基线**：`out/redproof.json`（C0/R1~R6/live_dom_red）为判据区分力的可复算基线。
