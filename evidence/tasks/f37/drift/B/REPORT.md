# f37 漂移修复（规划期）· 叶 B 只读取证报告：接口 / 消费者面测绘

- 角色：只读接口/消费者扫描叶 B（由组级 lead GL-DR 拉起）
- 时间：2026-11-11
- 写面：`D:\eureka_agent\test_reports\f37\drift\B\`（本目录）
- 方法：只读 grep / Read / Select-String；未跑 dev/live；未触碰共享核 4096 / 桥 8770；无可见窗
- 复跑命令：见同目录 `commands.md`；结构化数据：`interface_map.json`

---

## 1. 生产者 / 消费者矩阵

### 1.1 写 `anchor/v1` 文档块的生产者

| 动作 | 生产者 | 块写入位置 | 文件:行 |
|---|---|---|---|
| 文档模板（人读，不被代码读取） | H-04 模板 | 模板说明「置于文档末尾」 | `modules/模块13_Homura-s-gun锚点契约/templates/anchor_doc_template.md:31`（fence 36–77） |
| legacy-86 终稿生成 | build_new_standard | 正文之后追加 → 文档尾部 | `test_reports/f37/hsg/new_standard/tools/build_new_standard.py:134`（正文 118–132，写盘 137） |
| 86 份单锚点文档生成 | build_documents_v2 | `## 元信息` 之后、`## 使用说明` 之前 → **文档中部** | `test_reports/f37/hsg/new_standard/tools/build_documents_v2.py:158`（render_document）、`:204`（append "```anchor"）、`:215`（下一节） |
| 红先证文档变异 | red_first_documents | 原位替换块 | `.../tools/red_first_documents.py:57`（compose）、`105-147` |
| H-14c 逐 task 文档生成 | gen_documents | 正文后拼接 → 文档尾部 | `test_reports/f37/hsg/h14/c/tools/gen_documents.py:230`（节标题）、`:288-290`（body + fence） |
| 草稿块原位改写（red 用例） | live_snapshot | 原位 splice | `modules/模块13_Homura-s-gun锚点契约/ui/live_snapshot.py:966`（`_write_mutated_draft`，regex 968，splice 974–978；另 1052–1077） |

> 事实差异：模板与 h14/new_standard 尾部生成器要求「文档末尾」，而 `build_documents_v2.py` 实际把块放在中部（`:204` 前后节为 `:181` / `:215`）。此处只陈述现状，不作裁决。

### 1.2 读块 / 重算 body_hash 的消费者

| 动作 | 消费者 | 文件:行 |
|---|---|---|
| fence 扫描（全文档逐行，无头部窗口） | `extract_blocks` | `modules/模块13_Homura-s-gun锚点契约/extractors/l0_declared.py:59`（FENCE 正则 13–14） |
| 单块解析（恰好 1 块，任意位置） | `parse_block` | `.../extractors/l0_declared.py:104`（多块报错 111–114；span 89–90；schema 122） |
| 文件入口 | `extract_l0` | `.../extractors/l0_declared.py:162` |
| 文本入口 | `extract_l0_text` | `.../extractors/l0_declared.py:167` |
| 计数 | `count_anchor_blocks` | `.../extractors/l0_declared.py:84` |
| **模块外唯一调用点** | `extract_l0` | `modules/模块13_Homura-s-gun锚点契约/ui/live_snapshot.py:271`（import 70） |
| 校验器自有 fence 扫描（索引副本，非 extractors） | `extract_blocks` | `modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py:185`、调用 `:731` |
| body_hash 重算 | `body_hash_of` | `.../validators/anchor_validate.py:208`（调用 759；比对 879–891） |
| 多块判定（DOC-UNIQUE） | anchor_validate | `.../validators/anchor_validate.py:738-757`；`block = blocks[0]` 在 `:744`（**不看位置**） |

body_hash 其余重算点：`build_new_standard.py:71`、`build_documents_v2.py:100`、`verify_documents_v2.py:78`、`h14/c/tools/merge_audit.py:64`。`h14_snapshot.py:175` 不是重算，是对 claim.body_hash 求 root。

### 1.3 fold / notary 的输入来源

| 对象 | 事实 | 文件:行 |
|---|---|---|
| fold 输入 | 纯 `AnchorLeaf` 对象，无文件 IO | `core/fold.py:187`（select_leaves）、`:510`（fold_constellation）、`:686`（build_card） |
| leaf 来源 A（md 块） | `AnchorLeaf(...)` 由 L0 块 claims + `.anchors` 文件 digest 组装 | `ui/live_snapshot.py:412-434`（extract_l0 在 271；.anchors 校验 269-306） |
| leaf 来源 B（JSON 投影） | `_leaf_from_dict(raw)` 从 snapshot JSON 映射构造 | `core/snapshot.py:105`（`AnchorLeaf` 130-147） |
| notary | **仓内无 notary 实现**；只有「拒收 notary 派生字段」 | `adapters/anchor_v1.py:12`（NOTARY_FIELDS，拒收 98-103/125-126）；注释 `core/commitment.py:9`、`core/fold.py:3`、`validators/anchor_validate.py:1092` |

### 1.4 「文档头部声明」捕获层结论

**不存在。** 证据：

- 提取器全文档逐行扫描，块可在任意行（`extractors/l0_declared.py:59-81`），仅约束「恰好 1 块」（`:104-114`）。
- 校验器取 `blocks[0]`，与行号无关（`validators/anchor_validate.py:744`），无任何位置类 violation code（`738-757` 只有 DOC-UNIQUE 计数）。
- 适配器输入种类没有 header/front-matter 类型：`markdown_anchor_block / table / json / checklist / schema / regex_pattern / llm_text`（`public/schema/anchor/anchor_adapter.interface.json:36-43`）。
- 契约只规定「at most one fenced ```anchor block」，并明说 `enforced by tooling, not expressible here`（`public/schema/anchor/anchor.schema.json:5`）。
- 词面命中数 = 0：`anchor-header`=0、`anchor_header`=0、`frontmatter`=0、`front matter`=0（范围：`modules/模块13_Homura-s-gun锚点契约`、`modules/模块0_核适配层`、`test_reports/f37`、`.opencode/agents/Homura`）。
- 唯一「位置」表述是非强制的模板散文：`templates/anchor_doc_template.md:31`「声明块（全文唯一，置于文档末尾）」——无代码读取该模板。

---

## 2. push / pull 关键签名与文本格式

### 2.1 push

| 项 | 值 | 文件:行 |
|---|---|---|
| 默认预算 | `DEFAULT_PUSH_BUDGET = 8` | `signal_api/push.py:48` |
| 行期望 | `LINE_EXPECTATION = 10` | `signal_api/push.py:49` |
| 主入口 | `push(boundary, leaves=None, *, constellation=None, card=None, delta=(), budget=8, at=None, log=None) -> PushCard` | `signal_api/push.py:274-284` |
| 行格式 | `[{severity}] {key} \| anchors={members} \| I=.. V=.. C=.. S=..[ \| authority=insufficient] \| meaning: .. \| action: ..` | `signal_api/push.py:214-221` |
| OK 行 | `OK \| boundary={b} \| status={s} \| clusters={n} leaves={n} \| I=.. V=.. C=.. S=..` | `signal_api/push.py:315-319` |
| `还有 K 个`（push） | fold 产生 `note = f"还有 {omitted} 个簇未展开"`，push 在第 306-310 行作为末行附加 | `core/fold.py:724`；`signal_api/push.py:304-310` |
| 失败关闭校验 | `validate_push_card(...)` | `signal_api/push.py:224-271` |

### 2.2 pull

| 项 | 值 | 文件:行 |
|---|---|---|
| 入口 | `anchor_view(kind, scope, depth, *, leaves, constellation=None, budget=10, registry=None, hot_keys=(), expired_claims=(), rollback_epochs=()) -> ViewGraph` | `signal_api/pull.py:47-59` |
| kind / depth 取值 | `constellation/task/evidence/time/responsibility`；`0/1/2` | `views/common.py:27-28` |
| 行格式 | `{view}/d{depth} \| {kind} \| {node_id} \| I= V= C= S= \| ... \| claim=.. \| evidence=.. \| root=..` | `views/model.py:125-155` |
| `还有 K 个`（pull） | `还有 {omitted} 个对象未展开` | `views/model.py:154` |
| 服务门面 | `SignalService.push_boundary(...)` / `.pull(...)` | `signal_api/service.py:68-76` / `95-104` |

### 2.3 push/pull 是否携带「文档头」内容

**否。** push 的行只含 boundary/status/clusters/leaves/I V C S/meaning/action（`push.py:214-221,315-319`）；pull 的行只含 view/depth/kind/node_id/state/claim/evidence/root（`views/model.py:125-155`）。公共信号 schema 字段为 `boundary/view/items/lines/legend`，无 header/document 字段（`public/schema/anchor/signal.schema.json:22,59,176,183,258`）。

---

## 3. 模块0 注入链路（四边界 / 格式 / 预算 / 三问）

### 3.1 四边界与关键函数

| 项 | 文件:行 |
|---|---|
| `BOUNDARIES = ("session_start","session_resume","pre_closure","pre_high_risk")` | `modules/模块0_核适配层/u0_hsg_signal.py:39`（同值 `views/common.py:29`） |
| `HIGH_RISK_ACTIONS` | `u0_hsg_signal.py:40-42` |
| `_STATE` 去重集合：`created`(60) / `prompted`(61) / `started_pushed`(62)；`pending`(63) / `latest`(64) | `u0_hsg_signal.py:55-67` |
| `push_boundary(boundary, session_id='', *, leaves=None, at=None)` | `u0_hsg_signal.py:161-219` |
| `note_session_created(session_id, *, agent='', parent_id='', title='')` | `u0_hsg_signal.py:232-250` |
| `prepare_prompt(session_id, text) -> (text, injected)` | `u0_hsg_signal.py:286-320` |
| `_format_injection(cards)` | `u0_hsg_signal.py:269-283` |
| `_injectable(card)`（只注入非 OK 卡） | `u0_hsg_signal.py:139-145` |
| `on_governance_submit(payload, session_id='')` | `u0_hsg_signal.py:322-339` |
| `observe_kernel_event(event)` | `u0_hsg_signal.py:342-370` |
| leaf 提供者默认 `lambda: ()` | `u0_hsg_signal.py:122-126` |

**注入格式与预算**（`_format_injection`，269-283）：

```
[HSG 信号卡 · 模块0 自动注入]
boundary={b} status={s} ok={ok}
<card.lines，最多 12 行>
meaning: ...
action: ...
[/HSG 信号卡]
```

- 卡数上限：`cards[:4]`（271 行）。
- 每卡行上限：`list(card.get("lines") or [])[:12]`（276 行）。
- 队列上限：每会话 pending 最多 8 张、会话表最多 256（`_queue_for_prompt` 148-158）。
- 仅 `_injectable`（非 OK、有 lines、无 error）进入注入/排队（139-145、313-317）。

### 3.2 桥接线点

| 动作 | 文件:行 |
|---|---|
| 导入 | `modules/模块0_核适配层/u0_http_bridge.py:107` |
| 内核事件消费循环 | `u0_http_bridge.py:583`（`observe_kernel_event(event)`） |
| 会话创建 → session_start | `u0_http_bridge.py:3360-3363`（`note_session_created`） |
| prompt 下发 → 注入替换实际 prompt | `u0_http_bridge.py:3410`（`prepare_prompt`）、`:3413`（`send_prompt(session_id, prompt_text, ...)`）、`:3422`（回写 `hsg_signal_injected` 计数） |
| 治理上交 → pre_closure / pre_high_risk | `u0_http_bridge.py:4134`、`:4138-4139`、`:4190-4191` |
| 只读端点 | `u0_http_bridge.py:3098-3099`（路由）、`:4405-4421`（handler） |
| 启动配置 | `u0_http_bridge.py:5774-5779`（只设 `enabled` + `publisher`） |

### 3.3 三问回答

1. **谁捕获**：模块0 在四个边界捕获「卡」（`push_boundary` → 模块13 `push`，输入是 fold 后的 leaf 集合）。**不捕获文档头**。且 `leaf_provider` 仅在测试中被配置（`test_u0_hsg_signal.py:75/192/233`），桥启动只配 `enabled`/`publisher`（`u0_http_bridge.py:5774-5777`），故运行期 leaf 为默认空集 `()`（`u0_hsg_signal.py:122-126`）→ push 得 0 簇 → OK 卡 → `_injectable=False`。
2. **拼给谁**：拼给触发边界的**同一 session_id** 的下一次 prompt；`pending` 在该 session 的 `prepare_prompt` 中弹出并前置（`u0_hsg_signal.py:294-320`）。
3. **注入时机**：四个边界（`u0_hsg_signal.py:39`）——`session_start`（`session.created` 或桥 create_session）、`session_resume`（本进程未创建会话的首个 prompt）、`pre_closure`（GN-004 上交，或 anchor 上交 `handover_status=已闭合`）、`pre_high_risk`（contract 上交，或核 permission ask 命中 `HIGH_RISK_ACTIONS`）。**不是每次 prompt**：仅当 `prepare_prompt` 找到非 OK 的 resume/pending 卡时注入（`318-320`）。

---

## 4. Homura 机械头规范现状

- 小节起止：`modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md` **153–205**；「11 条硬规则（原文）」**182**；条文 **184–194**。
- 11 条原文（保真，行号标注）：

```
184 1. 每次写锚点必须同时写：文档级 `scope` + claim 必填 14 项 `id / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance`（`provenance=declared`）；`basis_key/content_hash/created_at/updated_at/closed_at` 为 notary 派生，不写。
185 2. 禁止占位锚点、批量生成、无见证写“已闭合”。
186 3. 无 `scope` 拒写；无 `evidence` 只能 `unbacked`，不能 `supported`。
187 4. `系统自动` 永不确认闭合；闭合类至少 GN-004/人类。
188 5. 禁止把 `状态_标注` 当证据；禁止把自身注记写进它读取的账本。
189 6. 修正必须新 `generation` + `supersedes`，禁止无声覆盖。
190 7. `valid_until` 必须写（seq/时间/依赖哈希）；闭合类不得永久有效。
191 8. 写锚点与证据事件同事务；失败即拒绝，不得 log-and-continue。
192 9. legacy 锚点只做一次性分类/隔离，不得重新声明成新状态。
193 10. 声明块必须对信号 API 可见，不得有隐藏状态。
194 11. 写后必须调用 `anchor_validate` 工具/CLI；不合法即回滚/隔离并报错。
```

- **位置规则缺失证据**：184–194 全文无「头部 / 末尾 / 位置 / 前置 / first / last」类要求；第 10 条（193）只规定「对信号 API 可见」=可见性，不是位置。小节头（153）与并列关系段（196–205）亦无位置规定。
- `.opencode/agents/Homura/prompt.md`：与上述文件**逐字节同文**——SHA256 均为 `50617F1A4D6AABA814BDE87DA814EA0109D43B4F20E8AF57BFAD6048A4004A23`，字节数均 14440；关键行号一致（153/182/193/194）。无差异。

---

## 5. cherry 侧 Homura prompt 注入

| 项 | 文件:行 |
|---|---|
| 治理族名表 | `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts:174`（`['Homura','GN-004','Geass']`） |
| Homura agent 配置块 | `OpenCodeKernelManager.ts:449-472` |
| **prompt 注入（文件引用）** | `OpenCodeKernelManager.ts:455`：`prompt: '{file:D:/eureka_agent/modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md}'` |
| 旧配置清理后重建 | `OpenCodeKernelManager.ts:373-376` |
| 「头 / 块位置」相关内容 | **无**（对该文件检索 `头部|末尾|位置|header|block|文档级|声明`，命中均为端口/路径/权限注释，见 `commands.md`） |

---

## 6. public 契约「无位置概念」证据

| 项 | 值 | 文件:行 |
|---|---|---|
| `$id` | `urn:eureka:anchor:v1` | `public/schema/anchor/anchor.schema.json:3` |
| `$comment` 原文（含 at most one fenced block） | 「…One markdown document carries at most one fenced ```anchor block (enforced by tooling, not expressible here)…」 | `anchor.schema.json:5` |
| 根 `additionalProperties: false` | — | `anchor.schema.json:7` |
| 根 `required` | `[schema, scope, claims]` | `anchor.schema.json:8-12` |
| claim `additionalProperties: false` | — | `anchor.schema.json:190` |
| claim `required` 14 项 | `id, subject, claim_type, asserted_status, asserted_by, asserted_at, generation, supersedes, status, body_hash, evidence, authority, valid_until, provenance` | `anchor.schema.json:191-206` |
| body_hash 语义注释 | 剔除整块、LF、UTF-8 | `anchor.schema.json:275-278` |

**契约里没有「位置 / 头部」概念**：对 `public/schema/anchor/` 检索 `position|header|头部|末尾|first line|top of file|placement|before|after the` = **0 命中**；契约只约束结构（字段/枚举/额外字段），块位置不在契约表达范围内。

`public/schema/anchor/` 其余文件（$id / @version 行）：

```
signal.schema.json            :3  $id urn:eureka:signal:v1            | :5 @version 1.0.0 (CH-HSG-2)
inconsistency.schema.json     :3  $id urn:eureka:inconsistency:v1     | :5 @version 1.0.0 (CH-HSG-2)
anchor_scope.schema.json      :3  $id urn:eureka:scope:v1             | :5 @version 1.0.0 (CH-HSG-2)
anchor_evidence.schema.json   :3  $id urn:eureka:anchor-evidence:v1   | :5 @version 1.0.0 (CH-HSG-2)
anchor_adapter.interface.json :3  $id urn:eureka:anchor-adapter:v1    | :5 @version 1.0.0 (CH-HSG-2)
```

---

## 7. 写面自证与 BLOCKED

**写过的绝对路径**（仅本目录，无其它写入）：

```
D:\eureka_agent\test_reports\f37\drift\B\interface_map.json
D:\eureka_agent\test_reports\f37\drift\B\REPORT.md
D:\eureka_agent\test_reports\f37\drift\B\commands.md
```

未写：`modules/**`、`public/**`、`.anchors/**`、`.eureka/**`、`cherry-studio-v1.9/**`、`.trae/**`、根 `AGENTS.md`、`current-note.md`；未执行 git；未跑 dev/live；未重启核/桥；无可见窗。

**BLOCKED**：无。（说明：`public/**` 与 `.anchors/**` 的 bash 调用被运行期权限规则拒绝，改用只读 `Read`/`Grep`/`Glob` 工具完成取证，结论不受影响。）
