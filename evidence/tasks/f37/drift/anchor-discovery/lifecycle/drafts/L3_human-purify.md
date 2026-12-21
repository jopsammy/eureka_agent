# L3 · 人工/迁移锚点协议 + 锚点净化协调 + 生命周期边界（设计草案）

- 日期：2026-11-13
- 角色：**L3 叶**（人工/迁移锚点 + 锚点净化协调 + 生命周期边界），独立闭合，**只做设计，不写产品代码**
- 组级契约：`test_reports/f37/drift/anchor-discovery/lifecycle/GL_LIFE_GROUP_CONTRACT.md`（下称 GL 契约）
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md,decision.md,gap-plan.md}`、`test_reports/f37/drift/anchor-discovery/gap/GAP_REPORT.md`
- 锚点本体规则（只读）：`modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md`、`.trae/specs/f37-homura-s-gun/spec.md`
- 净化技能（只读）：`.opencode/skills/anchor-purification/SKILL.md`、`.eureka/.anchors/README.md`
- CUI 只读：`modules/模块14_崔判官系统/cui/{root/tree.py,core/runtime.py,migration.py,root/normalize.py,constants.py,clock.py,api.py,lock.py,core/rollback.py,adapters/git/scope.py}`
- 写面：**仅本文件**（见 §6 写面自证）

---

## 0. 基线与口径

### 0.1 冻结基线引用（不复制、不改口径）

| 项 | 来源 | 本草案用法 |
|---|---|---|
| 角色边界 | GL 契约 §1.1 | CUI = 内容/版本/回滚 + D1/D3 + 四值；HTM1 = D2/anchor 索引/注入；桥 = `ChangeRecord` + `(path, content_oid)` + 水位 |
| 四值 | GL 契约 §1.3 + gap-plan §1.4 | `FRESH / STALE(rebaseline_required) / DEGRADED / UNKNOWN`；**不得静默 FRESH** |
| 锚点生命周期 | `f37-homura-s-gun/spec.md:190` | `declared → active → closed → reopened / superseded / archived / quarantined`；非法迁移见 `:193` |
| 11 条硬规则 + AH-POS | `Homura_prompt.md:184-224`（同 `spec.md:306-318`） | 本草案的写侧硬约束 |
| 发现边界 | GL 契约 §1.4-5；`u0_hsg_signal.py:1-6` | **发现层任何路径都不得直接写 `.anchors/**`** |
| 治理通道 | `Homura_prompt.md:18` | Homura 只经 `governance_submit`（anchor 型）+ 人类裁决派发；**不得经 `task` 直拉** |

### 0.2 现状事实 vs 设计建议（分离纪律）

- 本文所有 `现状事实` 均给 `file:line`；带 `[设计建议]` 的段落是提案，不是现状，也不是已裁决契约。
- 凡本叶无法机测或不会实测的结论，标 `BLOCKED(reason)` / `UNDECIDABLE(reason)`，不写成绿。

### 0.3 任务级四锚缺项声明（诚实前置）

`f37-anchor-discovery` 当前只有 `spec.md / decision.md / gap-plan.md / exp3-*`，**无 `topology.md` / `tasks.md` / `checklist.md`**（spec 首行自称「设计草案，待人类裁决」）。按 rules-5 重入闸门，本叶**不进入产品执行**；本草案仅以 GL 组契约 + 上述设计件为基线，交付 GL-LIFE 整合。此缺项不阻塞设计，但阻塞后续执行批。

### 0.4 G0 过门与不转中层理由

- 本回合多来源、多文件、自建结论 → 已加载 `G0-zero-mask-meta-discipline-ritual`，按 **叶** 角色执行（用户已点名 L3 叶）。
- **不转中层理由**：单一交付物、单一写面、无组级共享产物；拆叶只会造成同文件写冲突（净收益为负）。
- **独立核对**：本草案为自建设计结论，**未经独立核验**；按 GL 契约 §2，独立核验归 L7（P2）。本叶不宣称闭合。

---

## 1. A. 人工 / 迁移锚点协议

### 1.0 术语与状态（先钉死，避免跨场景漂移）

- **锚点状态**（声明侧，归 Homura）：`declared / active / closed / reopened / superseded / archived / quarantined`。
- **索引侧 tombstone**（投影侧，归 L3 索引，可弃）：某 path 曾存在、现不在；保留 `path + last content_oid + last seq + reason`，**不等于**锚点状态。
- **四值**（新鲜度）：`FRESH / STALE / DEGRADED / UNKNOWN`；四值描述**发现结果可信度**，不描述锚点语义状态。
- **两条铁律**：① 发现只提案，Homura 正式化；② 只有 `declared + 合法 authority + witness + valid_until + validator 通过` 才可影响闭合（`f37-homura-s-gun/spec.md:256-257,280-286`）。

### 1.1 场景总表（A1–A8）

> 每个场景均给七字段：**状态 / 触发 / 机制 / 用户可见 / 恢复 / 验收 / 回退**，并单列 `现状事实` 与 `[设计建议]`。

#### A1 人类手工在任意路径写锚点（含非标准目录 / 非 `.md`）

- **现状事实**
  - 发现只收 `.md`：`u0_hsg_signal.py:423-424`。
  - 只在 registry 绑定的 scope 前缀内 `os.walk`；未绑定 scope 返回空：`u0_hsg_signal.py:401-406`。
  - 上限 64 文件 / 深度 6 / 跳过点目录：`u0_hsg_signal.py:280-282,415-421,430-431`。
  - 产品侧 header 捕获要求 UTF-8 且 ≤4MB：`modules/模块13_Homura-s-gun锚点契约/extractors/header_declared.py:45,353-361`。
  - discovery 全程只读、不写 `.anchors`：`u0_hsg_signal.py:1-6`。
- **状态**：`UNKNOWN`（该路径未被任何 scope 覆盖）或 `FRESH`（已覆盖且已解析）；不得把「未扫描」写成「不存在」。
- **触发**：文件创建/修改事件（RDCW/USN）、周期对账、或显式 `documents=[...]` 输入（`u0_hsg_signal.py:455-456`）。
- **机制** `[设计建议]`：D1 文档级候选**不按后缀 + 不按固定目录**；用「头部字节探针」而非 `endswith('.md')`；非 registry 路径进入 `unbound` 候选池并标 `scope=UNKNOWN`，交 Homura/人类绑 scope 后才正式化。
- **用户可见**：信号卡/清单出现「已发现未正式化候选 + 未覆盖盲区计数」；非 `.md` 载体显示「候选（未注册载体）」。
- **恢复**：无需恢复；写入非法时给出可行动拒绝原因（validator `fix` 字段，`f37-homura-s-gun/spec.md:296`）。
- **验收**：在非标准目录放一份合法 `anchor-header`、非 `.md` 后缀 → 出现候选；删掉 header → 候选消失（RED 先证：无 header 时不得出现）。`[BLOCKED]` 现产品不满足（`.md` 过滤），本项为设计目标。
- **回退**：关闭 `probe-any` → 回 `.md`-only，并把盲区显式标 `DEGRADED`。

#### A2 从其他项目迁移 / 复制

- **现状事实**
  - `migration.py` 只读；`apply=True` 直接 `CUI-E-400`：`migration.py:192-199,241,291`。
  - 迁移报告 `coverage ∈ {complete, partial, undecidable}`：`migration.py:279`（flat manifest 有冲突即 `undecidable`）。
  - legacy `anchor/v1` 对活跃文档退役：`Homura_prompt.md:186,200`；legacy 只做一次性分类/隔离、不得重声明：`Homura_prompt.md:194`（11 条规则 9）。
- **状态**：导入即 `quarantined(imported)`（推荐）或 `archived(imported)`，**绝不直接 `active`**。
- **触发**：人类复制目录、迁移脚本、或 `migrate_flat_manifest / migrate_tree_v1`（只读报告，`migration.py:238-322`）。
- **机制** `[设计建议]`：
  1. **来源分级**：`origin=imported`；保留 `origin_scope`、`origin_project`、`imported_at`、`import_report`。
  2. **scope 冲突**：不继承来源 `scope`。导入 claim 的 `scope` 置空 → 触发 L-02（`f37-homura-s-gun/spec.md:280`），必须由 Homura 按本仓注册表重绑；旧 scope 只作 `origin_scope` 展示。
  3. **证据重绑**：`evidence.hash` 按**目标仓**重算（`f37-homura-s-gun/spec.md:246`）；原项目绝对路径不可直接引用；指向 `.anchors/` 的历史 ref 仅 legacy 归档豁免适用（`:286,288-292`）。
  4. **重新声明**：需新 `generation` + `supersedes=null`（新身份）或显式继承链；`provenance` 仍写 `declared` 表示「本次声明由本仓执行」，`origin=imported` 承载来源 —— **不把 imported 塞进 provenance 枚举**（见 §1.2）。
- **用户可见**：迁移报告（导入数 / 冲突数 / coverage / 未重绑 scope 清单）；导入 claim 显示「待重新声明」。
- **恢复**：丢弃导入 → tombstone；或重新声明 → 新 generation。
- **验收**：`apply=True` 必拒（RED）；导入 1 份 `anchor/v1` → 不进活跃集；重新声明后仅新代活跃（GREEN）。
- **回退**：仅保留只读报告，不动任何锚点与索引。

#### A3 rename / move / delete（跨目录 / 跨卷 / 大小写）

- **现状事实**
  - `tree.apply` 只接受 `add / change / unlink / symlink`，无 `rename`：`cui/root/tree.py:788-824`。
  - `diff` 逐路径产出 `add / delete / modify`：`tree.py:1001-1025`；`_pair_renames` 事后配对，**仅当 `content_oid` 与 size 都相同**才出 `rename_hint`，且 `identity=False`：`tree.py:1043-1044,1047-1058`。
  - GAP-D8 记录「rename 无 CUI/HTM1 一等语义」：`GAP_REPORT.md:186`；rename 专项 4/5 未测：`GAP_REPORT.md:182`。
  - 路径规范化拒绝 UNC / 绝对盘符 / ADS / 尾斜杠：`normalize.py:83-97`；NFC：`:99-102`；大小写碰撞检测：`:149-166,172-180`。
- **状态**：`FRESH`（rename 已配对）或 `DEGRADED(unpaired_rename)`（未配对，保留 delete+add）。
- **触发**：变更事件 `op=rename`；或对账发现「旧路径消失 + 新路径出现 + content_oid 相等」。
- **机制** `[设计建议]`：见 §1.5（rename 一等语义）；锚点 `path` 是元数据、`anchor_id` 是身份，迁移不改 `generation`。
- **用户可见**：同卷 rename 显示「迁移」而非「删除 + 新增」；跨卷显示「跨卷迁移（非原子）」；仅大小写变化显示「case-rename」。
- **恢复**：配对失败 → 保持 delete+add 并标 `unpaired`，**不猜测**；目标已存在 → `BLOCKED(rename_target_exists)`。
- **验收**：同卷 rename → 1 条 rename、anchor_id/generation 不变、注入段路径随迁；内容同时改 → rename+modify 或 `UNDECIDABLE`；case-only → 1 条 case-rename；跨卷 → rename + 标记非原子。RED：删除后断言「旧路径仍活跃」必须失败。
- **回退**：关闭配对 → 回 delete+add（显式 `rename: unsupported`），不静默。

#### A4 无 header 的自由文本（如何发现 / 如何不误判）

- **现状事实**
  - 仅 `doc.has_header and doc.claims` 才纳入：`u0_hsg_signal.py:492-497`。
  - L2 正则 / L3 LLM 提取只提案、不能影响闭合：`f37-homura-s-gun/spec.md:252-257`。
  - 载体判定按 AH-POS（顶部唯一 `anchor-header`）：`Homura_prompt.md:217-224`。
- **状态**：默认「无声明」→ 不产生候选（不是「无锚点」）；开启 L2/L3 后才出低置信候选。
- **触发**：仅当显式开启 `proposal_mode`（默认关）；或人类/agent 显式索取「候选扫描」。
- **机制** `[设计建议]`：三档：① 显式 header（L0/L1，可影响闭合）→ ② 结构化块（L1，可影响闭合）→ ③ 自由文本（L2/L3，**只提案**，带 span + 置信度 + 提取器版本）。默认**不做语义猜测**；代码围栏里的 `anchor-header` 字样不得当载体（AH-POS/scan_blocks 拦截，`header_declared.py:167-236`）。
- **用户可见**：默认零候选；开启后候选明确标「低置信 / 只提案 / 不影响闭合」。
- **恢复**：关闭提案 → 候选消失，无索引残留。
- **验收**：自由文本默认 0 候选；开启后候选数 >0 且闭合不受影响；把 header 放进正文代码块 → 不识别（RED/GREEN 两跑）。
- **回退**：feature flag 关闭。

#### A5 未知 scope / 多 scope 冲突

- **现状事实**
  - 无 `scope` 拒写：`Homura_prompt.md:188`（11 条规则 3）；L-02 检查 scope 缺失/不在注册表：`f37-homura-s-gun/spec.md:280`。
  - scope 为文档级唯一（每文档一个 header）：`Homura_prompt.md:186,204`；scope 为 `{project, line, phase, environment, owner}`：`spec.md:140`。
  - 发现侧未绑定 scope → 空集：`u0_hsg_signal.py:401-406`。
- **状态**：`quarantined(unknown_scope)` 或 `quarantined(multi_scope)`。
- **触发**：header 的 `scope` 不在注册表；或同一文档出现多个互斥 scope；或 header scope 与 registry 绑定不一致。
- **机制** `[设计建议]`：scope **不默认归并**、不落默认 scope；未知 → 隔离 + 可行动修复（注册 scope / 改 scope 需新 generation）；多 scope → AH/validator 冲突码 → 隔离。scope 优先关系用注册表偏序（不是字符串前缀猜测）；跨 scope 同 `anchor_id` 按 §1.4-6 处理。
- **用户可见**：「scope 未注册：<值>」+ 注册入口 / 建议值；不静默并入任一 scope。
- **恢复**：注册 scope → 重新声明；或显式移出。
- **验收**：未知 scope 不进活跃集（RED）；注册 + 新 generation 后进入（GREEN）。
- **回退**：保持隔离，索引 tombstone 记原因。

#### A6 重复 id / id 冲突

- **现状事实**
  - I6：同 `(scope, subject, claim_type)` 至多一个活跃 claim：`f37-homura-s-gun/spec.md:84`。
  - 同 `(anchor_id, generation)` 不可变：`spec.md:141`；L-06 检查 `generation` 单调 / `supersedes` 有效：`spec.md:284`。
  - 活动集唯一性折叠：`core/state_vector.py:278-...`（`apply_uniqueness`）。
- **状态**：`conflict(k)`（可见、非 OK），或经完整 `supersedes` 链收敛为单活跃。
- **触发**：同 id 多声明；同 `(scope, subject, claim_type)` 多活跃；导入/复制引入同名 id。
- **机制** `[设计建议]`：见 §1.4 确定性裁决顺序。
- **用户可见**：冲突清单（两条来源 + 差异字段 + 建议动作）；**绝不静默择一**。
- **恢复**：按 §1.4 机械可裁者自动收敛（记 `supersedes`）；不可裁者隔离 + 升级人类。
- **验收**：同代异内容 → 双方 quarantined（RED 断言「自动择一」必须失败）；完整链 → 链头活跃、旧代 archived（GREEN）。
- **回退**：索引回退到上一 FRESH 根；锚点保留双方历史。

#### A7 generation / supersedes（修正 vs 覆盖 vs 迁移）

- **现状事实**
  - 修正必须新 `generation` + `supersedes`，禁止无声覆盖：`Homura_prompt.md:191,213`（同 `spec.md:235,313`）。
  - 回滚必须新 generation 且 `supersedes` 指向被回滚者：`spec.md:171`。
  - 载体迁移只重定位块、`generation` 与 `body_hash` 不变：`Homura_prompt.md:214`。
  - `archived→active` 必须 `reopened` 事件：`spec.md:193`。
- **状态**：合法链 = `active(gen n) → superseded(gen n+1)`；非法 = 原地覆盖（拒绝）。
- **触发**：claim 内容/证据/权威/scope 变化；载体位置变化；回滚；reopen。
- **机制** `[设计建议]`：四种语义严格区分：

| 语义 | `anchor_id` | `generation` | `supersedes` | `path` / `body_hash` | 触发 |
|---|---|---|---|---|---|
| **修正 correct** | 不变 | +1 | 指向旧代 | 可变；正文变则 `body_hash` 变 | claim 字段/证据/权威变化 |
| **覆盖 overwrite** | — | — | — | — | **禁止**；等价改写为 correct |
| **迁移 relocate** | 不变 | **不变** | 不变 | `path` 变；`body_hash` 不变（仅重定位块） | 文件移动/重命名 |
| **重开 reopen** | 不变 | +1 | 指向 archived 代 | 可变 | archived→active，须 `reopened` 事件 |

  补充：`body_hash` 与 `content_hash` 域不同（`spec.md:240-248`）——压制正文格式变化只改 `body_hash`，不必然升代；claim 字段变化才升代。`valid_until` 必须随代更新（闭合类不得永久有效，11 条规则 7）。
- **用户可见**：历史链可读（gen1→gen2），任何时刻同键至多一个活跃。
- **恢复**：误覆盖无法恢复 → 只能从归档/快照回滚并产生新代（`spec.md:171`）。
- **验收**：覆盖尝试被 L-06/validator 拒（RED）；正确修正后旧代 archived、新代 active（GREEN）；relocate 后 generation 不变。
- **回退**：旧代保留只读，禁止删除历史。

#### A8 隔离区 `QUARANTINED` 的进入 / 退出

- **现状事实**
  - I8：无效/无证据锚点只能进 `UNVERIFIED / QUARANTINED`，不得静默当 OK：`f37-homura-s-gun/spec.md:86`。
  - 隔离 claim 不产生 `valid`/`settled`，不参与 I6 活跃集：`core/state_vector.py:197-219,239-275`。
  - UI/信号有 quarantined 语义：`signal_api/templates.py:59-60`；折叠计数：`core/fold.py:83,193,355-356`。
- **状态**：`quarantined`；退出只能是「新代 + 通过校验」，不允许原地改状态。
- **触发（进入，确定性）** `[设计建议]`：validator `block` 级（L-01..L-08，除显式归档豁免）/ 未知 scope / id 冲突 / 证据哈希不匹配 / 闭合缺 authority / imported 未重声明 / 时钟越界 / 净化期间半成品 / 目标路径被外部改写（TOCTOU）。
- **机制** `[设计建议]`：进入 = 写 `status=quarantined` + `quarantine_reason` + `fix`（可行动）；索引侧保留记录并标 `inactive`，**不删除**；注入段排除并显式计数（不得静默消失）。
- **退出（确定性）** `[设计建议]`：修复 → `anchor_validate` 通过 → 闭合类需 GN-004/人类权威 → **新 `generation` + `supersedes`** → 记 `quarantine.exit` 事件 → 才可 `active`。退出动作仍归 Homura；发现/索引不得自行解除。
- **用户可见**：隔离清单（原因 / 影响 / fix / 所属 scope）；信号卡显示 `quarantined=N` 与「不参与闭合」。
- **恢复**：修复证据/scope/权威；无法修复 → archived（人类裁决）。
- **验收**：隔离项不出现在注入段（RED 断言「仍注入」失败）；退出后以新代出现且旧代 archived（GREEN）。
- **回退**：保持隔离；索引 tombstone 保留原因与时间。

### 1.2 `provenance` 分级与对闭合的影响

**现行冻结枚举**：`provenance ∈ {declared, structured, heuristic, llm}`，后两者只能提案（`f37-homura-s-gun/spec.md:237`）；每次 Homura 写入固定 `provenance=declared`（11 条规则 1）。

**本协议语义分级（映射，不建议直接扩枚举）**：

| 协议级别 | 现行枚举映射 | 能否影响闭合 | 必要条件 | 备注 |
|---|---|---|---|---|
| **declared**（本仓显式声明） | `declared` | **能** | `authority ∈ {human, gn004}`（闭合类）+ witness + `valid_until` + validator 通过 | 唯一可进 `active→closed` 的来源 |
| **imported**（外部项目导入/复制） | `structured`（**建议另加 `origin=imported` 字段**） | **不能**（重声明前） | 必须重绑 scope + 证据重算 + 本仓新代 | 直接扩 `provenance` 枚举需 s0601；本草案不擅自扩 |
| **inferred**（文件名/结构/正则/LLM 推断） | `heuristic` / `llm` | **不能** | 仅提案；须人/Homura 确认 | L2/L3 提取（`spec.md:252-257`） |
| **legacy**（旧载体/归档/86 桶） | `structured` + `status=archived` | **不能** | 只分类/隔离，不得重声明 | 11 条规则 9；归档豁免只影响 L-04/L-08（`spec.md:288-292`） |
| **unknown**（无来源、冲突） | 无（不写） | **不能** | 隔离 | `quarantined(no_provenance)` |

**关键纪律**：
- `provenance` 是**声明字段**，不得被索引/发现静默改写（11 条规则 6/9）。
- 来源分级与「能否闭合」是**两条正交轴**：`imported` 即使 `provenance=declared`（本仓重声明）也要先过 witness/authority；`legacy` 即使证据齐全也**永久**不得进活跃集。
- 建议把「来源」放独立 `origin` 字段，避免 `provenance` 枚举扩容触发 validator L-01 与 s0601 连锁（开放问题 Q1）。

### 1.3 「发现只提案 / Homura 正式化」边界（硬表）

| 动作 | 发现层（D1/D2/D3） | 索引层（L3） | Homura | 人类 |
|---|---|---|---|---|
| 产候选 / claim 抽取 | **是**（只读，`u0_hsg_signal.py:1-6`） | 是（可弃投影） | 可读 | 可读 |
| 写 `.anchors/**` | **禁止** | **禁止** | **唯一写者**（`Homura_prompt.md:22-25`） | — |
| 改 `status` / `generation` / `supersedes` | 禁止 | 禁止 | 是（需支撑） | 裁决 |
| 声明闭合 | 禁止 | 禁止 | 写前判定；闭合需 human/gn004（T1/T2） | 关键级裁决 |
| 隔离/解除隔离 | 可建议 | 可标 inactive | **是**（新代） | 闭合类退出须裁决 |
| 影响闭合 | **否** | **否** | 正式化后才可 | 最终 |

- 发现层「候选→正式化」经 `governance_submit`（anchor 型）→ 人类裁决 → Homura 派发；**不得 task 直拉 Homura**（`Homura_prompt.md:18`）。
- 索引不是真相源：删索引可重建（GL 契约 §1.1；`spec.md:43`）。

### 1.4 id 冲突的确定性裁决顺序（建议 + 理由）

> 输入：同一 `anchor_id` 的全部声明 + 同 `(scope, subject, claim_type)` 的活跃集。按序求值，**先命中先定**；任何一步不能确定即停，不得跳步猜。

1. **身份聚合**：按 `anchor_id` 聚合，**不按 path**。`anchor_id` 是稳定身份，`path` 是元数据（`spec.md:136`）。
2. **幂等重复**：同 `(anchor_id, generation)` 且 `content_hash` 相等 → 重复声明，保留一份，另一份记 `alias`；**不是冲突**（理由：内容身份相同，属重放）。
3. **世代前进**：同 id、generation 不同，且高代 `supersedes` 链**可达**低代 → 高代生效，低代 `archived`（理由：修正语义，于 `spec.md:235`）。
4. **活动唯一性（I6）**：同 `(scope, subject, claim_type)` 多活跃时——存在**完整** `supersedes` 链 → 链头生效；链断裂 → 全部 `quarantined(conflict)`（理由：I6 是硬不变量，`spec.md:84`）。
5. **同代异内容**：同 `(anchor_id, generation)` 但 `content_hash` 不同 → **冲突，不可机械裁决** → 双方隔离 + 升级人类。
6. **跨 scope / 跨项目 id 复用**：同 id 但 `scope.project` 不同 → 视为不同命名空间（建议 id 约束为 scope 内唯一或带命名空间前缀）；若契约要求全局唯一 → 冲突升级。
7. **权威/来源只用于「等价内容」的来源标注**，**不得**用于覆盖更高代（理由：`human > gn004 > rule_engine > system_auto` 是权威格，不是「谁更真」的证明，`spec.md:169`）。
8. **确定性兜底**：以上仍不定 → `quarantined(conflict)`；展示层可用 `(path, body_hash, asserted_at)` 稳定排序，**排序不作为裁决**。

**必须升级人类的场景（不得自动）**：
- 同代异内容；
- 活跃集唯一性冲突且无完整 `supersedes`；
- 跨项目/跨 scope 的同 id 同时声明 active；
- 隔离区退出涉及闭合类 claim（需 GN-004/人类）；
- imported 首次重声明；
- 同一证据被两方以不同哈希引用；
- 时钟漂移导致时间型 `valid_until` 不可判定。

**理由（为什么不能简化成「最新时间戳赢」）**：时间戳来自墙钟、可被回拨/漂移（§3.4），且「后写」不等于「更真」；用时间择优会把 I1（L0 唯一事实）与 I6（同键唯一活跃）降级成「谁最后写谁赢」，破坏无知之幕。

### 1.5 rename 一等语义

**`ChangeRecord`（建议扩展，承 gap-plan §1 的 `op` 枚举）**：

```text
rename {
  op: "rename",
  from: "<canonical path>",
  to: "<canonical path>",
  content_oid_before: "<oid>",
  content_oid_after: "<oid> | null",   // 纯移动时省略或相等
  before_hash: "<sha256> | null",
  cross_volume: true | false,
  version: 1
}
```

**判定规则**：

| 情形 | 判定 | 语义 |
|---|---|---|
| `content_oid_after == content_oid_before`（或省略 after） | **纯 rename** | 内容未变；`anchor_id` / `generation` / `body_hash` 全不变；仅 `path_index` 与 anchor 的 `path` 元数据迁移 |
| `content_oid_after != content_oid_before` | **rename + modify** | 内容变；claim 字段变才升代；正文变按 `body_hash` 语义（不必然升代） |
| size 相同但 oid 不同 | **内容变** | 不得用 size/mtime 判「未变」 |
| 目标路径已存在 | `BLOCKED(rename_target_exists)` | 不静默覆盖；显式 overwrite 需人类/规则支撑 |
| 跨卷 | `rename(cross_volume=true)` | FS 表现为 delete+add；仍按 `content_oid` 配对；**非原子**，需两阶段 manifest |
| 仅大小写变化 | `rename(case_only=true)` | canonical 的 casefold 相同；Windows 事件可能不触发 → 由对账按 `(casefold, content_oid)` 发现 |
| 目录 rename | 展开 N 条 rename | 单 manifest / 单事务批；anchor 按前缀迁移 |
| 读时被改写（TOCTOU） | `UNDECIDABLE(concurrent_write)` | `content_oid` 前后不一致；回退 delete+add，不配 rename |

**索引与锚点动作** `[设计建议]`：`path_index` 原子改（`from` tombstone + `to` 新键，同一事务）；anchor 按 `anchor_id` 迁移 `path`；`rename` 事件先于注入生效；旧路径 tombstone 保留 `reason=rename` 且 `to` 反查。**不得**通过 delete+add 的中间态对外可见（注入使用批次提交前/后快照）。

### 1.6 隔离区与其它状态的边界（一页速查）

| 场景 | 目标状态 | 谁写 | 是否进注入 | 退出条件 |
|---|---|---|---|---|
| 证据缺失 / 哈希不匹配 | `quarantined` | Homura | 否 | 补证据 + validator 通过 + 新代 |
| 未知 scope | `quarantined` | Homura | 否 | 注册 scope + 新代 |
| id 冲突（不可裁） | `quarantined`（双方） | Homura | 否 | 人类裁决 + 新代 |
| imported 未重声明 | `quarantined(imported)` | Homura | 否 | 重声明（新代） |
| 净化批内半成品 | 索引侧 `REBUILDING`（锚点状态不变） | 索引 worker | 否（用 last-good） | 批 manifest complete + 二次校验 |
| 已归档 legacy | `archived` | Homura | 否 | 只能 reopen（新代，`spec.md:193`） |

---

## 2. B. 锚点净化协调协议

> 定位：净化（归档/移动/合并/删除/改 scope/压缩/重建）是**文档与锚点体系的治理动作**，不是「改索引」。索引是 L3 可弃投影（GL 契约 §1.1），必须跟随、不得反向定义真相。

### 2.1 净化动作 × 索引跟随（逐动作）

| 净化动作 | 索引侧跟随 | 锚点状态动作 | 谁执行 | 验收 |
|---|---|---|---|---|
| **归档**（移入 archive） | re-path（新路径）+ tombstone（旧路径，`reason=archived`）+ 保留 `content_oid` | `status=archived`（Homura，需支撑） | 净化执行者起草；Homura 正式化 | 旧路径零活跃；归档路径可查；内容哈希不变 |
| **移动**（非归档） | re-path（§1.5 rename） | 锚点不变（`path` 元数据迁移） | 净化执行者 | 1 条 rename；`anchor_id/generation` 不变 |
| **合并**（多文 → 一） | re-link（`part_of`/`supersedes`）+ re-path；被合并路径 tombstone | 被合并 claim `archived`；保留 claim 去重后新代 | 净化执行者 + Homura | 活跃 claim 数守恒或减少可解释；无 I6 违例 |
| **删除** | tombstone（`path + last oid + last seq + reason=deleted`）；**不硬删历史** | 活跃集退出（`archived` 或 `quarantined`，不得静默消失） | 净化执行者起草；Homura 正式化 | 查询不再返回；历史可回放；注入段计数显式减少 |
| **改 scope** | re-link：旧 scope 索引项标 inactive + 新 scope 新键 | **新 `generation` + `supersedes`**（不得原地改字段） | Homura | 旧代 archived；新代 active；I6 唯一 |
| **压缩 / 改写正文** | body 变 → `body_hash` 新值、`content_oid` 新值；claim `content_hash` 不变则**不升代** | 若 evidence 含文件哈希 → 重算；否则不动 | 净化执行者 | `body_hash` 已更新；claim `content_hash` 同值；evidence 校验通过 |
| **重建索引** | 新 index generation；旧索引整体 tombstone（可弃） | **不写锚点** | 索引 worker | 新根哈希 == L2 投影；计数一致；抽样查询一致 |

**统一规则**：
- 任何 tombstone 都保留 `last content_oid + last seq + reason + 时间`，供回放与对账；**tombstone 不是删除**。
- re-link 只改「关系边」（`supersedes/part_of/evidence`），不改 claim 身份；关系变化须留 `decision_basis`。
- 改 scope / 升代 / 状态跃迁只能由 Homura 写；净化执行者**只起草**（`.eureka/.anchors/README.md:11-15`）。

### 2.2 与 `anchor-purification` skill 的交接

| 环节 | 责任方 | 依据/落点 |
|---|---|---|
| **发起** | 任意线程（人类/agent）发现沉重信号；Homura 可**提醒但不阻断** | `Homura_prompt.md:41-45`；skill §3.0 盘查 + 量测 |
| **执行** | 被指派的净化执行者加载 `anchor-purification`（点名词） | skill §六 Action Flow；`Homura_prompt.md:46` |
| **写前快照** | 净化执行者，**强制**（无 VCS 时是唯一回滚依据） | skill §七 红线 1；§六 step 6 |
| **归档路由登记** | 净化执行者：先归档后删源 + 归档必登唯一索引 | skill §四 处理原则 1-3；§六 step 7/9 |
| **索引冻结** | 索引 worker 按 `path` 集取 **purification lease**；批内**不重建**，只增量 | 本草案 §2.3/§2.4 |
| **索引重扫** | 仅在批完成 + 二次校验通过后增量提交；失败才 rebaseline（限受影响 shard） | 本草案 §2.4 |
| **状态正式化** | Homura（anchor 型 `governance_submit` + 人类裁决） | `Homura_prompt.md:18,79-104` |
| **结果回填** | 净化执行者：方案文档补结果 + note 新断面 + 清理临时夹 | skill §六 step 12 |

**命名漂移（现状事实）**：`Homura_prompt.md:38,46` 写 `X1-anchor-purification`，实际加载面为 `.opencode/skills/anchor-purification/SKILL.md`（canonical 名 `anchor-purification`）。本草案按实际 skill 执行；该漂移登记为开放问题 Q10。

**边界**：净化 skill 的「写」是文档/归档写；`.anchors/state` 仍 Homura 唯一写域；`specs/` 固定归 Homura（`.eureka/.anchors/README.md:11,20`）。净化不得借「整理」顺手改 `public/**`（skill §八 Guardrail）。

### 2.3 净化期间的发现 / 注入行为

| 阶段 | 发现（D1/D2/D3） | 注入 | 对外状态 | 反半成品措施 |
|---|---|---|---|---|
| **未开始** | 正常 | 正常 | `FRESH`（满足条件时） | — |
| **批进行中（lease 持有）** | **只读**；lease 内 path 不进候选（或标 `rebuilding`） | **继续服务，但只用 last-good generation** | `REBUILDING(scope)` | 校验 `content_oid/body_hash` 与 last-good 一致；不一致则跳过并计 `stale_skipped` |
| **批提交后校验中** | 只读 | last-good | `REBUILDING(scope)` | 不切新代 |
| **校验通过** | 恢复 | 新代 | `FRESH(scope)` | manifest complete 才切 |
| **校验失败** | 只读 + 告警 | last-good 或停该 scope | `STALE(rebaseline_required)` | 不写半成品；等恢复/重建 |
| **无 last-good（首建/无基线）** | 只读 | **不注入** | `DEGRADED(rebuilding_no_base)` | 宁缺勿假 |

**硬规则**：
- 净化**不全局暂停**发现（否则一次整理让全仓失明）；按 **scope/path 集租约**局部隔离。
- 注入**不得**读「正在被改写」的文件：以 manifest 里记录的 `content_oid` / `body_hash` 为准；三者不一致 → 跳过并显式计数，**不猜**。
- 禁止把 `REBUILDING` 写成 `FRESH`；禁止把「跳过」写成「不存在」。

### 2.4 防「净化即索引灾难」

1. **原子性（文件级 + 索引级）**
   - 文件：写 `.tmp` → `fsync` → `os.replace`（同目录原子替换）；禁止原地截断写。
   - 索引：单批一个事务（≤500 条/事务，承 gap-plan §1.3）；manifest 原子发布（`.tmp` + rename）。
   - 不得用「行号索引拼接」批量改写（skill §七 红线 2）。
2. **批次上限（三重取先到）**
   - ≤500 文件/批；≤256MB/批；≤5min/批（AGENTS §4.16 单次测试硬上限）。
   - 超限必须拆分；拆分点必须落 manifest；禁止一批扫全仓。
3. **断点（manifest 状态机）**
   - `manifest { batch_id, base_root, base_generation, entries[{path, before_oid, after_oid, status}], status: pending|building|verifying|complete|failed }`。
   - 每个 entry 三值：`pending / verified / failed`；resume 跳过 `verified`，只重做 `pending/failed`。
   - manifest 未 `complete` → reader 只认上一代；`not_ready` 显式（承 gap-plan §1.5）。
4. **回滚（双保险）**
   - 批前：CUI checkpoint（可回滚内容；`runtime.rollback` 于 `runtime.py:1265-1295`，需 capability + `expected_post_image`，`core/rollback.py:3-4,160-169`）+ 净化 skill 强制改前快照。
   - 回滚前提：`expected_post_image` 必须匹配，否则 `BLOCKED(rollback_post_image_mismatch)`；无 VCS 时按快照文件级重建（skill §七 红线 3）。
   - 索引侧回滚：切回 `base_root` + `base_generation`；旧索引 tombstone，不做「反向重建」。
5. **二次校验（缺一不得 complete）**
   - **计数守恒**：`before_active + before_archived = after_active + after_archived + after_tombstoned`（差异必须逐条解释）。
   - **根哈希**：未改动 shard 的树根前后一致；改动 shard 的差异集合 == manifest 声明集合。
   - **抽样**：≥10 组关键信息串 Grep 在归档命中（无 VCS 时加字符数双证，skill §六 step 10）。
   - **路由**：`verify_routing.py` 真断链 = 0（skill §三 收尾）。
   - **注入 dry-run**：同一查询前后差异仅限预期 path 集；`stale_skipped` 计数为 0 或可解释。
6. **禁止清单**
   - 批内全量重建索引；
   - 批内静默改 scope / 批量升代；
   - 以「净化」为名改 `public/**`、`.trae/rules/**`（skill §八）；
   - 把 `BLOCKED/UNDECIDABLE` 改写成 PASS。

### 2.5 净化事件与索引更新时序

```mermaid
sequenceDiagram
  participant H as 人类/发起者
  participant P as 净化执行者(skill)
  participant X as 索引worker(L3/U2)
  participant C as CUI(内容/版本)
  participant Ho as Homura

  H->>P: 发起净化（批意图 + 范围）
  P->>P: 盘查/量测/四档闸门/收敛档位/方案文档
  P->>X: acquire lease(paths) + base_generation
  X-->>P: lease granted；注入切 READ_ONLY(last-good)
  P->>C: checkpoint(base)（可选，用于内容回滚）
  loop 每文件（≤500/批，≤256MB，≤5min）
    P->>P: 归档 → 改写（.tmp + os.replace）
    P->>X: ChangeRecord{op, path, content_oid, before_hash}
    X->>X: 索引增量更新（不重建）
  end
  P->>P: 二次校验（计数/根哈希/抽样/路由/dry-run）
  alt 校验通过
    P->>X: publish manifest(status=complete)
    X->>X: 解除 lease；generation++（scope）
    P->>Ho: governance_submit(anchor) 状态正式化
    Ho-->>P: 新 generation + supersedes 写入
    X->>X: 切新代；状态 FRESH(scope)
  else 校验失败
    P->>X: manifest(status=failed)；保持 READ_ONLY
    P->>C: rollback(base) 或快照恢复
    X->>X: 标 STALE(rebaseline_required)；只重扫受影响 shard
  end
```

**验收判据（可机判，红先证）**：

| # | 判据 | 机判方式 | RED 先证 |
|---|---|---|---|
| 1 | 零半成品注入 | 注入项 `body_hash/content_oid` ∈ manifest `verified` 集，命中率 = 100% | 故意跳过 manifest 校验 → 半成品被注入（必须失败） |
| 2 | 计数守恒 | 上述等式成立，差异逐条有账 | 故意改一条不改计数 → 断言失败 |
| 3 | 未改动 shard 根不变 | 前后 root hash 相等 | 故意重建未改 shard → 断言失败 |
| 4 | 断点续跑 | kill 后 resume，`verified` 不重复处理，final == expected | 去掉 resume 过滤 → 重复处理计数 >0（失败） |
| 5 | 失败可回滚 | 文件哈希回到 base；索引 `STALE` 且不 `FRESH` | 不回滚直接标 FRESH → 断言失败 |
| 6 | 路由零断链 | `verify_routing.py` 退出码 0（真断链 = 0） | 删归档文件 → 断链 >0（失败） |

---

## 3. C. 生命周期边界

> 每条按「现状事实 → 检测 → 行为 → 用户可见 → 恢复/回退 → 判定」给出；`[设计建议]` 与现状分离。无实测的一律标 `BLOCKED/UNDECIDABLE`，不报绿。

### 3.1 边界总表

| # | 边界 | 现状事实（file:line） | 检测方式 | 系统行为 `[设计建议]` | 用户可见 | 恢复 / 回退 | 判定 |
|---|---|---|---|---|---|---|---|
| C1 | **项目搬迁 / 复制** | `workspace_id = sha256(realpath)[:16]`（`cui/api.py:55-56`）；数据目录按该 hash（`:59-69`）；发现根在 import 时固定（`u0_hsg_signal.py:45`）；相对路径失败退化为绝对串（`:316-321`） | 启动时 realpath/workspace_id 与持久值比对；证据 ref 绝对路径检查 | 搬迁 → 新 workspace_id → 冷启动 re-baseline；锚点 repo-relative 保留；复制 → 两个 workspace 并存，需 `origin` 命名空间避免同 id 冲突 | 「workspace 已变更，索引重建中」；复制体标「来源=imported」 | 稳定 project_id（配置声明）+ `EUREKA_CUI_DATA_DIR` 绑定；重扫；复制体不串写 | 搬迁首启 = `UNDECIDABLE`（索引未就绪）；重扫后 `FRESH` |
| C2 | **分支合并** | checkpoint 支持 `parents / supersedes / branch_id`（`core/runtime.py:858-866`）；diff 为 add/delete + 事后 `rename_hint`（`root/tree.py:946-982,1027-1067`）；git 适配器只读（`adapters/git/scope.py:1-5`） | 合并后同内容 add+delete；同 `(scope,subject,claim_type)` 多活跃 | 不自动语义合并；按 §1.4 裁决；rename 仅内容全同才配 | 「合并冲突(k)」+ 两条来源；不静默择一 | 新代 + `supersedes` 收敛；或人类裁决；回退到合并前 checkpoint | 并发写未对账前 = `UNDECIDABLE` |
| C3 | **git 忽略** | 导出硬排除 `.git/** public/** .eureka/** ...`（`adapters/git/scope.py:24-33`）；CUI `HARD_EXCLUDES`（`constants.py:63-73`）；发现只跳点目录/`__pycache__`，不读 `.gitignore`（`u0_hsg_signal.py:415-421`） | FS 存在 vs git 可见；导出 `coverage`（`scope.py:34`）；loss reason（`:36-54`） | 锚点发现以 **FS 为真相**（忽略 ≠ 不存在）；git 仅可选源，缺失显式计 loss | 导出报告覆盖率 + loss reason | 周期对账兜底；关闭 git 源 | 非 git/忽略语义未核验部分 = `UNDECIDABLE`；不得当空 |
| C4 | **UNC 路径** | CUI 明确拒 UNC（`root/normalize.py:83-84`）、绝对盘符（`:85-88`）、rooted（`:89-90`）；FsPort realpath 包含检查（`api.py:240-241`）；发现 `_rel_path` 退化绝对串（`u0_hsg_signal.py:316-321`） | `path_normalize` 抛 `CUI-E-104`；workspace 根是否 `//` | CUI 索引 `BLOCKED(unc_unsupported)`；发现可运行但键不稳定 | 「UNC 不受支持」；盲区计数 | 映射本地盘 / 显式 UNC 支持（需契约） | CUI = `BLOCKED(unc_unsupported)`；发现侧 = `UNDECIDABLE`（键稳定性未验证） |
| C5 | **符号链接** | `tree.apply` 支持 `symlink`（`root/tree.py:793-800`）；中间段 symlink/junction 拒绝（`normalize.py:138-147`）；git export LOSS `junction`（`scope.py:45`）；`os.walk` 默认不跟随（`u0_hsg_signal.py:415`） | `realpath != canonical`；`(st_dev, st_ino)` 重复；深度超限 | 默认不跟随；显式跟随需 visited 集 + 深度上限；循环 → 该 path `BLOCKED`，不中断全局；同一 realpath 只索引一个 canonical，其余记 alias | 「alias/盲区」；循环路径明确报错 | 删除链接 / 改指向；重扫 | 循环/越界 = `BLOCKED(path)`；未跟随 = `DEGRADED(blind_spot)` |
| C6 | **NTFS ADS** | 路径含 `:` 的 segment 拒绝（`normalize.py:92-94`） | 路径含 `:`；可选流枚举 | 拒绝索引；发现不枚举 ADS → 当前 **静默不可见**（风险） | `[设计建议]` 显式「ADS 不在扫描面」 | 不支持；忽略 | ADS-only 内容 = `DEGRADED(unsupported_stream)`，不得报「确认不存在」 |
| C7 | **二进制 / 超大文件** | 只收 `.md`（`u0_hsg_signal.py:423-424`）；UTF-8 强制 + ≤4MB（`header_declared.py:45,356-361`）；捕获异常只计数不中断（`u0_hsg_signal.py:486-491`）；CUI 可存 bytes（`tree.py:805-822`） | 后缀/魔数/解码失败/大小 | 非声明载体不候选；超大/非 UTF-8 → skip + 计 `capture_errors`；**不得静默** | `[设计建议]` 统计上浮「跳过原因」；现状仅内部 stats | 调阈值 / 显式注册载体 | 当前实现：静默计数；设计判定 = `DEGRADED(skipped_oversize/undecodable)` |
| C8 | **>4KB header** | 实验探针 `PROBE=4096`，超窗只读探针、`body_hash` 仅探针（`exp3/adapters/htm1.py:49,116-134`）；盲区红先证 `probe_4kb_blindspot`（`:508-524`）；产品捕获全文读（`header_declared.py:353`）+ AH-POS 顶部约束（`Homura_prompt.md:217-224`）；GAP-D2（`GAP_REPORT.md:151`）所引 `htm1.py:206-207` 实为 `__init__`，**行号需校正到 116-134** | 探针未命中但全文命中；probe 与全文 `body_hash` 不一致；header 起始偏移 > 4096 | 三策略见 §3.2 | `DEGRADED(header_beyond_probe)` + 盲区清单 | 后台全文复核 → 升 `FRESH(scope)`；或写入侧禁止（§3.2） | 无法全文复核 = `UNDECIDABLE`；**不得报「无 header」** |
| C9 | **权限拒绝** | USN 完整读权限 `BLOCKED(WinError 5)`（`GAP_REPORT.md:98`）；捕获异常计数（`u0_hsg_signal.py:486-491`）；写锁后到者 `read_only`（`cui/lock.py:99,237`；`runtime.py:349`）；`ACCESS_DENIED` 不当 dead（`lock.py:52-53`） | `OSError/EACCES/WinError 5`；lease `read_only` | 不中断全局；该 path `BLOCKED(permission)`；索引仍可读；写显式拒绝 | 「N 个路径无权限」+ 清单 | 提权/改 ACL/缩范围；只读模式 | 不可读 = `UNDECIDABLE`（不是空）；USN 不可用 = 变更源 `DEGRADED` |
| C10 | **磁盘满** | `cui/**` 未检索到显式 `ENOSPC/no space` 分类；journal `append(sync=True)`（`runtime.py:817`）；reverse 持久化（`:1069-1097`）；sqlite WAL（`adapters/sqlite/storage.py:106-107`，承 GL 契约 §1.2） | `errno ENOSPC` / sqlite full | 立即停批、保留 partial、不 log-and-continue；标 `STALE/DEGRADED`；不 FRESH | 「索引写入失败：磁盘满」 | 释放空间 → resume；回退到最后提交根（只读） | 未提交事务 = `UNDECIDABLE`；已提交 = 可读；禁止报绿 |
| C11 | **时钟漂移** | 墙钟仅显示/审计，排序用 `seq`/`monotonic_ns`（`cui/clock.py:14-22`）；capability 过期用 `_now_epoch`（`runtime.py:51,1345-1348`）；`asserted_at` / `valid_until` 可含 time（`f37-homura-s-gun/spec.md:232-236`） | 墙钟回退/跳变；monotonic 差 vs 墙钟差 > 阈值 | `generation` 与时钟解耦；time 型 `valid_until` 标不可信；对账只用 seq/root | `DEGRADED(clock_skew)`；时间型闭合到期不确定 | 校时 + 新代重算 time 型 `valid_until`；优先 seq/dependency 型 | 漂移未实测 = 时间型 `UNDECIDABLE` |

### 3.2 特别回答一：>4KB header 的三种策略在本协议下如何落地

**先校正事实**：产品侧 `extract_declared` **全文读取**（上限 4MB），并不存在 4KB 探针（`header_declared.py:45,353-357`）；4KB 探针在实验适配器（`exp3/adapters/htm1.py:49,116-134`），超窗时 `raw = probe`、`body_hash` 仅对探针计算（`:132-134`），claim 丢失。AH-POS 已强制 header 在文档顶部（`header_declared.py:238-275`；`Homura_prompt.md:217-224`），因此 4KB 盲区**主要来自超大 front matter/H1、旧 `anchor` 文末块、或非 AH-POS 载体**，不是正常新标准文档。

**三种策略不是互斥，而是三层**：

| 层 | 策略 | 落地方式 | 代价 / 边界 | 适用 |
|---|---|---|---|---|
| **读取层：阈值** | `probe_window = 4KB` + 文档大小阈值 `T`（建议 64KB）：`size ≤ T` 全文读；`size > T` 先探针 | 超窗 → 不丢，转「探针未命中但候选」；`body_hash` 标记 `hash_kind=probe`，**不得**与全文 hash 混用 | 大文档多一次全文读（受预算限速） | 默认路径 |
| **运行层：降级** | `DEGRADED(header_beyond_probe)`：不注入该 claim，显式盲区 + 后台全文复核队列 | 复核成功 → 升 `FRESH(scope)`；复核失败/无预算 → 保持 `DEGRADED`/`UNDECIDABLE` | 覆盖率暂时下降；不得静默 | 大文档/超窗 |
| **写入层：契约禁止** | AH-POS 扩展：header 必须在「探针窗口可捕获」范围内（例如 header 起始偏移 < 4KB）；违反 → validator `warn`（现）/`block`（需裁决） | 写入侧直接拒绝或显式告警；要求把 front matter 缩短/把 header 上移 | 可能排除真实文档（OQ-R R3 风险） | 新标准文档 |

**落地顺序**：先落「读取层阈值 + 运行层降级」（不破坏现有文档、可观测、可恢复），再依 OQ-R 裁决是否把「写入层契约禁止」升为 `block`。**禁止**只做探针并把超窗当「无 header」——这正是 `probe_4kb_blindspot` 已红先证的缺陷（`:508-524`）。

### 3.3 特别回答二：符号链接循环如何防

- **默认不跟随**：`os.walk(..., followlinks=False)`（默认，`u0_hsg_signal.py:415`）；显式跟随必须 opt-in。
- **规范化**：先 `realpath`，再用 `(st_dev, st_ino)` 作为**物理身份**；`canonical` 只允许一个；重复 → `alias`，不重复索引。
- **拒绝中间段 symlink/junction**：CUI 已有 `CUI-E-103`（`normalize.py:138-147`）；`FsPort` realpath 包含性检查防逃逸（`api.py:240-241`）。
- **循环检测**：visited 集 + 最大深度（建议 ≤64 层，独立于发现深度 6）；命中 → 该 path `BLOCKED(symlink_cycle)`，**不中断全局**，不注入。
- **目录 junction**：计入 `LOSS/junction`（`adapters/git/scope.py:45`）或 `DEGRADED(blind_spot)`；不静默跳过。
- **验收**：构造 A→B→A 链接环 → 探针 30s 内返回 `BLOCKED`，进程无挂起（器械自检：访问计数 >0）；RED：去掉 visited → 超时/栈溢出（必须失败）。

### 3.4 特别回答三：时钟漂移如何影响 generation / valid_until / 对账

| 对象 | 现状 | 漂移影响 | 本协议 `[设计建议]` |
|---|---|---|---|
| **generation** | 修正代数，同 `(anchor_id, generation)` 不可变（`spec.md:141`） | **不应受时钟影响**；若实现用时间戳排序会错 | generation 只由 `anchor_id` 内单调计数驱动；与墙钟完全解耦 |
| **`valid_until`（time 型）** | 可写 seq/时间/依赖哈希（`spec.md:236`） | 墙钟回拨 → 已过期或永不过期；跳变 → 提前失效 | **优先 seq/dependency 型**；time 型必须带时钟源与 `max_skew`（建议 5min）；漂移超阈 → 所有 time 型标 `不可判定`，不得据此放行闭合 |
| **对账** | 四值 + watermark/root（gap-plan §1.4）；`clock.py:14-22` 明确排序用 seq/monotonic | 用墙钟比水位会误判 STALE/FRESH | 对账**只比 seq/root**；时间仅展示；漂移检测记录 `clock_skew` 证据 |
| **`asserted_at`** | ISO-8601 wall time（`spec.md:232`） | 仅审计参考，可能倒序 | 展示层标注「墙钟」；裁决不得以 `asserted_at` 先后定真伪（§1.4-7） |
| **capability 过期** | `_now_epoch`（`runtime.py:51,1345-1348`） | 回拨 → 过期/不过期错乱 | 过期判定用 monotonic + 持久 start；或显式接受时钟风险并记录 |

**验收**：注入受控时钟偏移（模拟）→ ① generation 不跳变；② time 型 `valid_until` 结果标 `UNDECIDABLE`；③ 对账结论不变（seq/root 相同仍 FRESH）；④ 漂移恢复后新代重算。**当前不可机测**（需受控时钟实验）→ `UNDECIDABLE`。

---

## 4. 开放问题（选择题 + 推荐）

| # | 问题 | 选项 | 推荐 | 理由 |
|---|---|---|---|---|
| Q1 | `provenance` 是否扩展 `imported` | A 扩枚举（s0601）；B 另加 `origin` 字段；C 不改，用 `structured` | **B** | 避免 L-01/契约连锁；来源与「声明可信度」正交 |
| Q2 | imported 默认落点 | A `quarantined(imported)` 待重声明；B `archived(imported)`；C 直接 active | **A** | 不允许外部来源直接影响闭合；又有可恢复路径 |
| Q3 | rename 配对判据 | A `content_oid` 全同（+size）；B 仅 `content_oid`；C 引入相似度 | **A**（C 需人类定阈值且默认关） | 现状 `tree.py:1043-1044` 已按 A；相似度会制造误配 |
| Q4 | 跨卷 rename | A 一对 rename + `cross_volume=true`；B delete+add；C 禁止 | **A** | 保留语义；非原子显式标注 |
| Q5 | 净化批上限 | A 500 文件 / 256MB / 5min；B 仅按 shard；C 不限 | **A** | 与 WAL 批提交/§4.16 对齐；可断点 |
| Q6 | 净化期间注入 | A 按 scope last-good 继续；B 全局暂停；C 全部降级不注入 | **A** | 避免一次整理导致全仓失明；半成品有校验兜底 |
| Q7 | >4KB header 默认 | A 阈值+降级（先落）；B 全量读；C 契约禁止 | **A 先落，C 待裁** | 不破坏现有文档；C 可能排除真实文档（OQ-R） |
| Q8 | 未知 scope 默认 | A `quarantined`；B 归默认 scope；C 丢弃 | **A** | 无 scope 拒写（规则 3）；默认归并制造假归属 |
| Q9 | 时钟漂移阈值 | A 5min；B 30s；C 不设 | **A** | 兼顾 NTP 抖动与误报；超阈显式 `DEGRADED` |
| Q10 | Homura 提示词的 `X1-anchor-purification` 与实际 `anchor-purification` 漂移 | A 同步为实际名；B 建别名；C 不改 | **A** | 点名 skill 必须可加载；别名会再制造第二入口 |

---

## 5. 未闭合 / 不可判定项

| 项 | 状态 | 说明 |
|---|---|---|
| 本草案全部行为正确性 | **未闭合** | 纯设计；未跑 dev/live；故障注入归 L5、独立核验归 L7（GL 契约 §2） |
| >4KB header 策略定稿 | `BLOCKED(OQ-R 未裁决)` | 阈值/降级/契约禁止的组合待人类裁决（decision.md §E） |
| `provenance` 枚举是否扩展 | `BLOCKED(需 s0601)` | 本草案建议不改枚举、加 `origin`；契约变更需正式流程 |
| USN 完整读权限 / 关机期变更覆盖 | `UNDECIDABLE(WinError 5)` | 非管理员不可验证（GAP_REPORT.md:98） |
| UNC workspace 下 CUI 可行性 | `BLOCKED(unc_unsupported)` | 当前明确拒绝；是否允许「只发现不索引」未裁决 |
| 符号链接循环/跨卷 rename/大小写专项 | `UNDECIDABLE(未实测)` | rename 4/5 未测（GAP_REPORT.md:182）；需 L5 注入 |
| 时钟漂移量化影响 | `UNDECIDABLE(无受控实验)` | 需受控时钟偏移 + 对账复算 |
| 净化批「计数守恒」在真实语料的误差带 | `UNDECIDABLE(未实测)` | 需合成/真实语料各一组 |
| 命名漂移 `X1-` vs `anchor-purification` | 未闭合（Q10） | 需同步提示词或建唯一映射 |
| 任务级四锚缺 topology/tasks/checklist | 未闭合（§0.3） | 阻塞后续执行批，不阻塞本设计 |

---

## 6. 写面自证

- **本批唯一写入**：`test_reports/f37/drift/anchor-discovery/lifecycle/drafts/L3_human-purify.md`。
- **未写**（逐项确认）：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`、其他叶的 `drafts/L1|L2|L4|L5*.md`、`evidence/**`、`verify/**`、`report_lifecycle/**`。
- **未执行**：未启动/重启 dev 实例；未触碰共享核/桥；未 pip 安装；未弹窗；未跑 live/MDLT；未写任何产品代码。
- **只读引用**：CUI 模块按 import 级只读核验（未实例化、未写数据目录）；Homura 提示词、skill、spec 均只读。
- **声明**：本文件为设计草案，**不宣称产品闭合**；结论由 GL-LIFE 整合、L7 独立核验、人类裁决后方可进入执行。
