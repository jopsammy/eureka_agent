# BP-1 · 字段级自检断言清单（可复算；**不是证明**）

> **对象**：`test_reports/f701a/bp/mapping/mapping_table.json`（v1.0.0，draft-v1）+ `golden/**` + `redfirst/**`。
> **说明**：本文件即 `mapping_table` 的**字段级自检摘要**。表本身由生成器产出（`build_mapping_table.py`），**不手改**——避免覆盖生成物与既有 F40 证据（证据只追加）；摘要外置于此。
> **版本—证据对应**：`BP1-GOLDEN` / `BP1-REDFIRST` 的 F40 证据对应 **mapping_table v1.0.0 现状**（含 I-6/I-7 的已知偏差）。**任何 PATCH 后必须重跑这两案**，否则证据与表不对应。
> **口径**：本文件列的是**表级/样例级静态断言**，每条附**可复算命令**。
> **禁止误读**：本文件**不主张**"字段不丢已证明"、"兼容不破已证明"。产品级结论仍 `未证明`（见 §五）。
> **状态基线**：V2 = `awaiting_human`（**public 未落盘 ⇒ 契约未冻结**）；独立复核未回。

## 一、计数（来自 `mapping_table.json`，非手抄）

| 面 | 字段行 | 处置分布 |
|---|---:|---|
| **consumer** | **103** | `preserve 65` / `alias 7` / `derive 13` / `rename 2` / `additive 2` / `drop-with-null+reason 1` / `unsupported 13` / `reject 0`；**UNCLASSIFIED 0** |
| **internal** | **38** | `drop-with-null+reason 38`（`TerminationRequest` 12 + `TerminalTransaction` 26；**不投影**，非丢字段） |
| 视图可见性（consumer） | — | native 有目标 **92** / compat 有目标 **89** / compat 置 null+reason **14** / nullable **49** |

**复算**：
```powershell
python -c "import json;d=json.load(open('test_reports/f701a/bp/mapping/mapping_table.json',encoding='utf-8'));print(json.dumps(d['counts'],ensure_ascii=False))"
```

## 二、断言清单（A-1..A-9）

| id | 断言 | 判据 | 复算命令 | 状态 |
|---|---|---|---|---|
| **A-1** | 无 `UNCLASSIFIED` | `counts.unclassified == 0` 且所有 `disposition` ∈ 七值+`additive` | `python -c "import json;d=json.load(open('test_reports/f701a/bp/mapping/mapping_table.json',encoding='utf-8'));print(d['counts']['unclassified'], sorted({r['disposition'] for r in d['fields']}))"` | **静态已满足** |
| **A-2** | compat 无目标必带 reason（无静默丢） | `compat_target` 空 ⇒ `compat_null_reason` 非空；反例数 0 | `python -c "import json;d=json.load(open('test_reports/f701a/bp/mapping/mapping_table.json',encoding='utf-8'));print([r['id'] for r in d['fields'] if r['surface']=='consumer' and not r['compat_target'] and not r['compat_null_reason']])"` → `[]` | **静态已满足** |
| **A-3** | TX 三对象字段全覆盖 | `TerminalEvent 27` / `TerminalView 22` / `SessionStateView 18`，`missing=[]` | 见下方「A-3 命令」 | **静态已满足** |
| **A-4** | `idle` 不蕴含 terminal | `INV-2` 在表；`golden/compat/compat_legacy_no_terminal.json` 无 `terminal`/`terminal_confirmed` 键 | 见下方「A-4 命令」 | **样例级已满足**；运行期 `未证明` |
| **A-5** | `accepted ≠ confirmed` | `INV-3`；golden confirmed 样例 `confirmed_at != accepted_at` 且 `confirmed_at == TX.confirmed_at` | 见下方「A-5 命令」 | **样例级已满足**；运行期 `未证明` |
| **A-6** | C-1：`idle_confirm` 不作 native confirmed | `INV-4`；红先证 `RF-4`（RED 实际抛断言） | 红先证证据见 §四 | **已红先证（参考投影器）**；产品 `未证明` |
| **A-7** | `terminal_confirmed == terminal.confirmed` | `INV-7`；golden confirmed=`true/true`，pending=`false/false` | 见下方「A-7 命令」 | **样例级已满足** |
| **A-8** | 单一真相（无第二写/第二库） | `flags.second_write_path=false`、`flags.second_db_or_truth=false`、`INV-5` | `python -c "import json;d=json.load(open('test_reports/f701a/bp/mapping/mapping_table.json',encoding='utf-8'));print(json.dumps(d['flags'],ensure_ascii=False))"` | **声明级**（代码静态扫描属 BP-8；当前 `未证明`） |
| **A-9** | 默认 compat / native opt-in | `flags.default_semantics=="compat"`、`flags.native_opt_in_flag=="EUREKA_BRIDGE_SEMANTICS"`、`INV-9` | 同上 | **静态已满足**；**开关本身不存在（B-7）** |

### A-3 命令
```powershell
python -c "import json;d=json.load(open('test_reports/f701a/bp/mapping/mapping_table.json',encoding='utf-8'));F=d['fields'];S={k:json.load(open('test_reports/f701a/tx/contract/schema/%s.schema.json'%f,encoding='utf-8'))['required'] for k,f in [('TerminalEvent','terminal_event'),('TerminalView','terminal_view'),('SessionStateView','session_state_view')]};[print(k,len(v),'missing=',sorted(set(v)-{r['source_field'] for r in F if r['object']==k})) for k,v in S.items()]"
```
实测输出：`TerminalEvent 27 missing= []` / `TerminalView 22 missing= []` / `SessionStateView 18 missing= []`

### A-4 命令
```powershell
python -c "import json;c=json.load(open('test_reports/f701a/bp/mapping/golden/compat/compat_legacy_no_terminal.json',encoding='utf-8'));print(sorted(c['data']), 'terminal' in c['data'], 'terminal_confirmed' in c['data'])"
```
实测：`['sessionID','status'] False False`

### A-5 命令
```powershell
python -c "import json;e=json.load(open('test_reports/f701a/bp/mapping/golden/native/native_terminal_confirmed.event.json',encoding='utf-8'));c=json.load(open('test_reports/f701a/bp/mapping/golden/compat/compat_terminal_confirmed.json',encoding='utf-8'));print(e['accepted_at'],e['confirmed_at'],c['data']['confirmed_at'],c['data']['confirmed_at']==e['confirmed_at']!=e['accepted_at'])"
```
实测：`...010Z ...520Z ...520Z True`

### A-7 命令
```powershell
python -c "import json;f=lambda p:json.load(open(p,encoding='utf-8'));a=f('test_reports/f701a/bp/mapping/golden/native/native_terminal_confirmed.state.json');b=f('test_reports/f701a/bp/mapping/golden/native/native_terminal_pending.state.json');print(a['terminal_confirmed'],a['terminal']['confirmed'],b['terminal_confirmed'],b['terminal']['confirmed'])"
```
实测：`True True False False`

## 三、`null+reason` 清单（14 项，逐项 reason）

| # | 行 | 字段 | reason |
|---|---|---|---|
| 1 | TE-27 | `TerminalEvent.payload` | `payload_not_projected_to_compat` |
| 2 | SS-U1 | `SessionStateView.active_message_id` | `not_in_v2_contract` |
| 3 | SS-U2 | `SessionStateView.title` | `not_in_v2_contract` |
| 4 | SS-U3 | `SessionStateView.parentID` | `not_in_v2_contract` |
| 5–14 | MS-01..MS-10 | `message.{message_id,role,seq,created_at_ms,parts[].part_id,parts[].seq,parts[].type,parts[].data,unmapped_parts,next_cursor}` | `no_message_contract_in_v2` |

> `message` 10 项记 `unsupported`（**有处置**），不是 `UNCLASSIFIED`；但**能力仍缺**（B-3）。不得把"有处置"读成"可投影"。

## 四、红先证实际值（**按实际报**）

| 项 | 实际值 |
|---|---|
| `BP1-GOLDEN`（F40） | `PASS`，rc=0，0.54s；内部 **20/20** checks（`mapping/golden_validation.json`） |
| `BP1-REDFIRST`（F40） | `PASS`，rc=0，0.56s；内部 **13/13**（**GREEN 6 + RED 7**） |
| RED（非恒真） | `RF-1/2/3/4/7/8` 各有一条反事实断言**实际抛 `AssertionError`** |
| RED（产品缺陷） | `RF-5_PRODUCT_TERMINAL_LOSS` **实际红**：当前 `u0_kernel_adapter._map_v1_event` 对 `session.terminal` 走默认 `return [event]`（`u0_kernel_adapter.py:2389`），无 `session.idle`/`terminal` 投影 |
| GREEN 范围 | **仅参考投影器**（表驱动 oracle）——**不代表产品已修复**；产品 GREEN 须 BP-3 实现后另跑 |

## 五、本清单**不能**推出的结论（红线）

1. ❌ "字段不丢已证明"——表级覆盖 ≠ 运行期不丢；产品 red 仍在，产品 green 不存在。
2. ❌ "兼容不破已证明"——需 BP-7 旧消费者回归（通道 A+B）。
3. ❌ "契约已冻结"——`public/schema/terminal/**` 未落盘。
4. ❌ "BP-1 已闭合"——独立复核未回 + 1a 未冻结。
5. ❌ "无双真相已验证"——A-8 只是声明；静态扫描属 BP-8。

## 六、三值

| 层 | 三值 |
|---|---|
| 表级静态断言（A-1/A-2/A-3/A-9 + A-4/A-5/A-7 样例） | `已证明（静态）`，但**受 I-1..I-5 与独立复核约束** |
| 产品字段不丢 | **`未证明`**（产品 RED 存在；实现未开始） |
| 兼容不破 | **`未证明`** |
| 运行期 replay/after_seq/active set | **`当前不可判定`**（未实测；共享栈虽恢复，BP 未实现） |

> **边界句**：**BP 未实现、未闭合；public 零写入；F701-a 未闭合；R14 未跑。**

---

## 七、独立复核 2 后记（2026-11-15，append-only）

- **独立复核 2 = `PASS（形状层）`**（PL 指派；其 3 条红经判定为器械/stale 假红，不计映射红；其 3 处可空性 + K4 WARN 已在 PATCH 采纳）。
- 因此本文件的**表级静态断言**状态更新为：`已证明（形状层，限定）`——**限定**：不含"运行期不丢字段"、"兼容不破"、"桥真的产出这些形状"。
- 产品级结论**不变**：`未证明`（产品 RED 仍在；BP-2 未实现）。
