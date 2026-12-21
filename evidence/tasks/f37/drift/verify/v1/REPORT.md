# f37 漂移修复 · WP7 独立核验（叶 V1）

> **角色**：独立核验叶 V1。**不采信实现叶自述**；下列数字均由原始文件/产品 CLI 重新计算。
> **快照**：2026-11-12（核验窗口内 `snapshot_mid.json` 146 个目标文件在核验期间 **0 变化**，见 §一）。
> **写面**：仅 `test_reports/f37/drift/verify/v1/**`。未写产品面 / `public/` / `.eureka/` / `.anchors/` / `.trae/` / cherry；未跑 dev/live。
> **通道 B**：**BLOCKED（未获 dev 窗口 / 前置门未跑）**——不以通道 A 冒充。

**规划三问结论：Q1=否｜Q2=是｜Q3=是｜定档=L2**

---

## 一、核验快照与可复算基线

| 项 | 值 | 证据 |
|---|---|---|
| 快照文件数 | 146（public 7 + F701 5 + ns 86 + h14 44 + h05 1 + 其他） | `snapshot_mid.json` |
| 核验期漂移 | **0 变化** | `snapshot_mid.json` vs 复算 |
| 最终按位 | 见 `verdict.json` + 各 `*.json` | 本目录 |

关键源文件 sha256（`source_hashes.json`）：

- `header_declared.py` `0f1733ec…28f2`
- `anchor_validate.py` `d2884009…1236`
- `retired_carriers.py` `e576d622…4226`
- `u0_hsg_signal.py` `080f6196…b82b`
- `u0_http_bridge.py` `d657fbf4…ebb8`
- `templates/anchor_doc_template.md` `0957382f…9b37`
- `Homura_prompt.md`（两侧同）`e3c2e12f…492c`
- `public/schema/anchor/anchor_header.schema.json` `70303af2…f293`

---

## 二、逐项结论（四值，不合并）

### 1. 载体守恒 — **PASS**

| 断言 | 独立复算 | 结果 |
|---|---|---|
| header 载体 = 86 + 44 + 5 = **135** | ns 86、h14 44、F701 5，逐个含且仅含 1 个 `anchor-header` | ✅ |
| archive = **87** 文件 | 86 带旧 `anchor` + `index.md`（无载体） | ✅ |
| 双载体 = **0** | 全 222 载体 `carrier` 无 `dual`；135 份 header 文档 `anchor_blocks=0` | ✅ |
| `FIXATION.md` 不存在 | `.eureka/.anchors/specs/F701_eureka-prokaryon/` 仅 5 份 md | ✅ |
| `@v2` 不存在 | `F701_eureka-prokaryon@v2/` 不存在；`@v3` 亦不存在 | ✅ |
| `FIXED.json` 不存在 | F701 目录无；`.eureka/.anchors/specs/**` 递归 `FIXED.json` = 0 | ✅ |

证据：`recompute.json`（`summary.header_docs=135`、`archive_files=87`、`dual_docs=0`）、`deep.json`（`existence`）。

> ⚠️ 附注：`core/retired_carriers.py` **仍保留 1 条**指向已删除 `F701@v2`、后继指向永不存在的 `@v3` 的条目。行为上 `AH-RETIRED-MANIFEST` 命中数 = **0**（不产生误判），但与 spec 2026-11-12 校正「`RETIRED_CARRIERS` = 空清单」**不一致**（见 §四）。

### 2. 位置 / 校验 — **PASS（限定 AH-* 域）**

独立 AH-POS 复算（不导入产品代码，按 spec §2.1 逐字实现）：

- 135 份 header：`position_ok=true` **135/135**；`header_blocks=1` **135/135**；位置失败 **0**（`recompute.json.summary.position_bad=[]`）。

产品 CLI（`EUROKA_HSG_HEADER=enforce`，`--carrier header --hash-scope all --max-files 240 --max-claims 512`）：

| 集合 | files | claims | **AH 主码** | 非 AH 残留 | 结论 |
|---|---:|---:|---|---|---|
| header 135 | 135 | 135 | **0**（`ah_primary={}`） | `L-03=21`（ns 8 + h14 13） | ✅ AH 域 0 block |
| archive 87 载体（排除 index） | 87 | 172 | **0**（`ah_primary={}`；`legacy_carrier=87` info） | `L-03=16`（legacy 8 + h05 8）、`L-06=86` | ✅ AH 域 0 block |
| 全 222 载体（含 index 作对照） | 223 | 307 | `AH-MISSING=1`（仅 `index.md`，非载体） | `L-03=37`、`L-06=86` | index 应排除 |

- **retired**：`AH-RETIRED-MANIFEST` 命中 **0**（`ah_info` 仅 `legacy_carrier`）。
- 证据：`validate_header135.json`、`validate_archive87_carriers_only.json`、`validate_all222.json`、`run_*.json`。
- **口径说明**：任务问「0 violations」按字面 **不成立**（header 21 条 `L-03`）；但按 spec §5.2/I-MIG-4 的「**AH-\* 域 0 block + L-03 已接受残留**」口径成立，且 21 = 已登记 37 的 ns/h14 子集，F701 5 份 0 违规。**未把 21 写成 0。**

### 3. body_hash / 世代 / 证据 — **FAIL**

| 子项 | 独立复算 | 结果 |
|---|---|---|
| 135 份 header `body_hash` 与 claim 一致 | 独立剔除全部声明块后复算，`claim_body_hash_mismatch=[]` **135/135** | ✅ |
| F701 5 份 | schema/scope/1 claim、`generation=1`、`supersedes=null`、`provenance=declared`、body_hash 5/5 匹配 | ✅ |
| prose 例外记录 | `prose_consistency.json` 覆盖 **130/130**（ns 86 + h14 44） | ✅ |
| generation / supersedes | 130/130 = `1→2` + `supersedes=自身 id`，无意外块字段变更 | ✅ 结构合法 |
| **L-06 重复基线** | 实测 **86**（legacy 86 + h05 86，同 86 个 `(id,generation=1)` 各 2 次）；spec/checklist 写 **172（86×3−86）** | ❌ **数值不一致** |
| **supersedes 链可判性** | header-only 批次中 130 条 supersedes 落入 **`not judged`**（h14 无 generation=1 活件；ns 需含 archive 才可解析） | ❌ 未真正判定 |
| **evidence hash** | 280 条：**259 匹配 / 21 不匹配**；F701 10/10 匹配；21 = ns `S2_步1..8`(8) + h14 13（f25/f26/f27/f28/f29/f31/f34×2/f35/f37-b7/f37-homura×2/s5） | ❌ 字面非「全部匹配」（属已知 L-03 残留） |
| I-MIG-1/2/6「纯重定位」 | **130/130 全部走了 option(a)**：body_hash 130/130 变化；h14 44 份行数 +4/+5（新增迁移 evidence 条目）；`pure_relocation_docs=0` | ⚠️ 与 checklist 字面不符（已记录为 V-DRIFT-5=A） |

证据：`deep.json`、`migration_deltas.json`、`evidence.json`、`validate_header135.json`（`notes.L-06=130`）。

> 说明：21 条 evidence 漂移**不是本次迁移引入**，与修复前 `L-03=37` 口径吻合（ns 8 + legacy 8 + h14 13 + h05 8）；但 `L-06=86` 是迁移改代后**新基线**，spec 的停止条件仍写 172，属**验收口径未同步**。

### 4. Homura / 模板 — **PASS**

- 11 条编号 **1–11 齐全**（`Homura_prompt.md:186-196`）；rule 1 含「文档顶部唯一 `anchor-header` 块」；rule 10 含「AH-POS / 头部捕获层」。
- 小节头版本行存在（`:182`「v2（2026-11-11）…」）。
- 两处 prompt **逐字节同文**：`modules/模块2…/Homura_prompt.md` 与 `.opencode/agents/Homura/prompt.md` 均 `16923 B / sha256 e3c2e12f…492c`（独立 `Get-FileHash` 复核）。
- 模板：H1 后即 `anchor-header`（顶部）；独立检索 `末尾|文末` **0 命中**；无旧 `anchor` 块。
- 证据：`source_hashes.json`；`wp3/verify_result.json` 与本叶复核一致。

### 5. 注入 — **FAIL（纯函数 PASS / 生产链路 FAIL）**

**纯函数层（显式传入已迁移语料）**：PASS

- `format_header_context` 段非空；每行 6 列，含 `scope | claim id | asserted_status | authority | body_hash[0:12] | path`（实例：`f37/b7 | legacy.b8_d1_step6 | 当前不可判定 | none | a221f06cd7ea | …`）。
- 段序 `header(0) < card(240) < user(343)`；预算 6 行 ≤20 且含「还有 1 个声明未展开」；`off` 返回空段（`policy_off`）；段内无 `meaning:`/`action:`；`prepare_prompt` 期间 `fold_constellation` 调用 **0** 次、root 前后相等。
- 证据：`injection.json`。

**生产链路**：FAIL（阻断 WP8）

1. `u0_http_bridge.py:3412` 调用 `prepare_prompt(session_id, text)` **不传 scope**；唯一 `configure()`（`:5795`）**不传 `header_scope`**。⇒ 无 `EUREKA_HSG_SCOPE` 时 `session_scope()=''` → 候选集空 → **prompt 原文不变**（实测 `prompt_equals_text=True`）。E9「空转」在**生产默认路径仍空转**（数据源由 `leaf_provider` 改为文件，但无人绑 scope）。
2. 即便设 `EUREKA_HSG_SCOPE=f37/homura-s-gun`：`enumerate_scope_documents` **遍历进 `node_modules`**（64 候选中 16 个为 `modules/模块12…/node_modules/**.md`），且 64 上限在到达 `test_reports/f37/hsg/h14`、`new_standard` 之前耗尽 ⇒ 捕获到的 header 文档 **只有模板** `modules/…/templates/anchor_doc_template.md`，其 claim 全为占位符（`<stable-claim-id>` 等）→ **已迁移 130 份声明 0 份进入 prompt**（实测 `header_docs=1`，路径=模板）。
3. 去重/预算交互缺陷：首批 3 文档展开、余 1 条后，第二轮因 `kept_paths` 固定前 3 文档，剩余键永远 `shown=0`（`reason=budget`）→ 该声明被**饥饿**，不再注入。
4. WP5 自己的 REPORT §四-2/3 已诚实登记「会话 spec 侧 scope 绑定未实现」「生产语料尚无 header 文档」；但 WP7 实测表明迁移完成后该缺口**仍导致迁移语料不可见**，且新增模板占位符注入。

### 6. public 契约 — **PASS**

| 检查 | 结果 |
|---|---|
| `anchor_header.schema.json` 存在 | ✅ `10740 B / sha256 70303af2…f293`（validator 记录 `source=public`） |
| 合法 header | ✅ 0 error |
| 非法双拒绝（缺 `asserted_at` / notary `content_hash` / `schema=anchor/v1` / 顶层多余键 / body_hash 格式） | ✅ 5/5 精确拒绝 |
| 与 WP1 草案结构深度相等（忽略 `$id/$comment`） | ✅ `true` |
| adapter `input_kind` 新枚举 | ✅ `markdown_anchor_header_block` 已加，旧 7 值保留 |
| `anchor.schema.json` | ✅ 与 pre 快照**结构完全一致**（`strip_comments` 相等）；仅 `$comment` 追加 `@deprecated` |

证据：`public_contract.json`、`wp6/pre_snapshot.json`（Geass 执行 + 人类批准声明）。

### 7. 边界 — **FAIL / 部分 UNDECIDABLE**

| 面 | 事实 | 判定 |
|---|---|---|
| `public/` | 仅 WP6/Geass 写入；`pre_snapshot.json` 记「Geass 执行 + 人类 [V]-1 批准」 | ✅ |
| `.eureka/.anchors/` | M3 由 **Homura** 执行（就地加头 + 删 `FIXATION.md` + 删 `@v2`）；`homura_apply/cleanup` 留痕 | ✅ |
| `.eureka/specs/F701…` | M3 草稿同步（spec/tasks/topology）；`draft_cleanup.json` 明确 `not_written` | ✅（M3 裁决授权） |
| `.trae/rules/**` / 根 `AGENTS.md` | mtime 2026-10-15 / 2026-11-10，**窗口内未变** | ✅ |
| `current-note.md` | mtime **2026-11-12 00:03:29**（窗口内变动）；内容无 `f37-drift/WP5/WP7/anchor-header` 命中 | ⚠️ **UNDECIDABLE**（无 VCS 基线，无法归因是否本支线） |
| `.opencode/agents/Homura/prompt.md` | WP3 **实际改写**（`50617F1A…` → `E3C2E12F…`）；spec §3.4/P2-14 要求「`.opencode/agents/**` 须显式人类授权」；drift 文档与 wp3 证据中**未见该授权记录** | ❌ **未验证授权**（若他处有授权需补证） |

### 8. 红先证 / 器械自检 — **FAIL**

- 已存在 RED/GREEN 两跑：WP1（4 对）、WP2（10 对）、WP2b（2 对）、WP5（6 对 `RED_CONFIRMED`）、WP3（rule1 删除 + 1-byte flip）、迁移（block mutation / body sensitivity）、M3（RED-A/B + GREEN-A/B）、WP6（`wp6_red_first.json`）。F40 适配器最终跑：WP1 3/3、WP2 3/3、WP2b 5/5、WP3 1/1、WP5 2/2、WP6 1/1、迁移 verify/full_validate 1/1 均 PASS。
- **缺陷 1（恒真/反向判据）**：`wp5/selfcheck.json` 中 `bridge_prompt_callsite`：`expected="call site present"`、`observed="missing"`，却 `ok=true`。该判据**不能区分生产调用点是否接通**，与 §五-1 的实测缺口直接相关。
- **缺陷 2（证据语义）**：`wp0/adapter_h05`、`adapter_legacy_S2`、`adapter_ns_S2` 的适配器结果为 **FAIL/exit 1**（用于证明 L-03 残留，不是 PASS 证据）；不得当作闭合证据引用。
- **缺陷 3（覆盖缺口）**：通道 A 未覆盖「生产 `prepare_prompt` 无 scope」「候选集 node_modules 污染 / 64 上限饥饿」「模板占位符注入」三条路径；因此 §五 的生产缺口未被红先证捕获。

---

## 三、通道 B（MDLT）

**BLOCKED（未获 dev 窗口 / 前置门未跑）**。前置门（实例归属、三源端口、agent API 200、`madokaEnabled=true`、`#/agents`、`deepseek-flash`、输入口、资源）均未执行；B-D1/B-D2 无证据。**不以通道 A 结果冒充。**

---

## 四、与实现叶自述的差异（重点数字）

| 实现叶/spec 自述 | V1 独立复算 | 差异性质 |
|---|---|---|
| header = 135 = 86+44+5 | **135** | 一致 |
| archive = 87、dual = 0 | **87、0** | 一致 |
| 135 份 enforce 下「0 violations」 | AH 主码 **0**；总 violations **21（L-03 已知残留）** | 口径差异（非 0 字面） |
| `RETIRED_CARRIERS` 空 / retired=0 | 行为命中 **0**；**清单仍有 1 条**（`@v2`→`@v3` 悬空） | **实现与 spec 校正不一致** |
| L-06 重复基线 = 172 | **86**（ns 已升代，三重基线不成立） | **验收值不一致** |
| I-MIG-6 块 JSON 深度相等 / 行数不变 | 130/130 改代；44 份行数 +4/+5；`pure_relocation_docs=0` | **checklist 字面未成立**（option a 已记录） |
| evidence hash 全匹配 | 259/280；21 条已知 L-03；F701 10/10 | **字面不成立**（残留已登记） |
| conservation 目标 135/222/retired 0 | `conservation.json` 仍为 **130 / 131 / 219 / retired 1**；`target_manifest.json` **不存在** | **最终证据未更新** |
| WP5「E9 空转已修」 | 纯函数已修；**生产默认路径仍空转**（无 scope）；设 scope 后只注入模板占位符 | **生产闭环未达成**（WP5 REPORT 已部分登记） |
| WP5 selfcheck 全 PASS | 含 `expected≠observed` 且 `ok=true` 的判据 | **恒真/反向判据** |

---

## 五、是否可进入 WP8（enforce 切换）

**否。** 阻断项（按优先级）：

1. **BLK-1（item 5）生产注入不可达**：桥不绑 scope；设 scope 后候选枚举被 `node_modules` 与 64 上限污染，迁移语料 0 份进入 prompt，反而注入模板占位符；第 4 条声明被去重饥饿。E9 空转未在生产路径闭环。
2. **BLK-2（item 3）L-06 基线 86 ≠ spec 172**：命中 spec §八停止条件 #4；且 130 条 supersedes 链 `not judged`（未真判）。
3. **BLK-3（item 1/2/3）退场清单未归零**：`retired_carriers.py` 仍登记已删除的 `@v2`（后继 `@v3` 不存在），与 2026-11-12 人类裁决「`RETIRED_CARRIERS` 空」不符。
4. **BLK-4（item 3）最终守恒证据缺失/过期**：无 `target_manifest.json`；`conservation.json` 仍是 M3 前口径（130/131/219/retired 1），未产出 135+87+0=222 的逐文件分类。
5. **BLK-5（item 3）验收措辞需重定**：M1/M2 全部走 V-DRIFT-5=A（改代 + 散文改写 + 44 份加迁移 evidence），I-MIG-1/2/6 与 A-D9-07「块 JSON 深度相等 / 行数不变」字面不成立；需把「允许 delta 集」写进 checklist 并由人类确认。
6. **BLK-6（item 7）`.opencode/agents/Homura/prompt.md` 写面授权未留证**：spec P2-14 要求显式人类授权；现有证据未见。
7. **BLK-7（item 8）WP5 自检含恒真判据**：需修正 `bridge_prompt_callsite` 断言并补生产路径红先证。
8. **BLK-8（通道 B）BLOCKED**：MDLT 未跑，前置门未过；按双通道闸门不得进 WP8。

**结论：WP8 前置未满足；当前只能保持 `warn`（不得切 `enforce`）。**

---

## 六、复算命令（原始入口）

```powershell
# 1) 独立载体/位置/body_hash 复算（不导入产品代码）
python test_reports\f37\drift\verify\v1\v1_recompute.py

# 2) 迁移 delta / F701 / 快照
python test_reports\f37\drift\verify\v1\v1_deep.py

# 3) 证据 hash / 注入纯函数
python test_reports\f37\drift\verify\v1\v1_evidence_injection.py

# 4) public 契约双通过/双拒绝
python test_reports\f37\drift\verify\v1\v1_public_contract.py

# 5) 产品 CLI（enforce；135 / archive 87 / all222）
python test_reports\f37\drift\verify\v1\run_validate.py
```

> 时间墙：以上脚本均为单次只读，实测最长 < 3s；`run_validate.py` 三组 CLI 合计 < 2s（组件内部 deadline 2s/240 files）。
> 本叶未执行 F40 适配器正式跑（只读复算不产生产品行为证据；WP8 前的修复合规仍须经适配器复跑）。
