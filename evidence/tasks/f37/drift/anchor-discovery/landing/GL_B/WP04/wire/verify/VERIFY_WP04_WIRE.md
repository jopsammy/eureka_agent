# Leaf-2 · WP-04 桥接线独立核验报告（f37 / GL-B）

- 日期：2026-11-16
- 角色：叶（Leaf-2，独立核验；与 Leaf-1 无共享上下文；不采信 Leaf-1 自述）
- 对象：f37 WP-04 桥接线（D2 事件→claim 边界接入生产桥）
- 性质：独立核验报告；**不构成**整体闭合、不产生 GN-004 / 人类 `[V]` PASS。
- 核验基准（读后原文）：`GL_B_WP04_WIRE_CONTRACT.md §2/§3/§4/§5`、`GL_B_WP04_GROUP_CONTRACT.md §2/§3/§4`、产品三文件、Leaf-1 产物（仅对照）。
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（lelouch/Zero）并入 `references/leaf.md`；自建产物已外置独立复核（本报告即外置结果）。

> **四值总判：PASS（附 1 项测试判据须改正 + 1 项取证面 provenance 残留；产品无缺陷）**
> - Leaf-1 四案经 F40 独立复跑：PASS 4/4。
> - 独立复算 recall(1e4)=1.0 / recall(1e5)=1.0；delete/oversize/bridge-down/4 条消融全绿。
> - HSG 回归独立复跑：12 passed，无回归。
> - **残留①（测试质量）**：Leaf-1 判据 `shown+remainder==claims` 在首轮场景下**恒真**（应改正）。
> - **残留②（provenance）**：`u0_http_bridge.py` 当前 sha256/mtime 与 Leaf-1 报告不符（第三方在 Leaf-1 之后改过），须 GL-B 对账；WP-04 接线标记在当前版本完整。

---

## 0. 独立核验身份与装置

| 项 | 值 |
|---|---|
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`（F40） |
| 重活锁 | `test_reports/_harness/heavy_case_lock.py run --owner GL-B-WP04-VERIFY`（避开 Leaf-1 的 `GL-B-WP04`） |
| 我的证据根 | `.../WP04/wire/verify/evidence/**`、`.../verify/artifacts_independent/**` |
| 时间墙 | case ≤120s / whole ≤300s / step·stall 30s / RSS<1024MB / avail≥6144MB / finally 清理（适配器 + 脚本内墙双保险） |
| 未跑 | 1e6（grep 确认产品/探针无 `1e6|1000000`）、dev/live、pip、弹窗（`creationflags=134217728=0x08000000`） |

**我的独立运行 run_id（非 Leaf-1）**

| 用途 | run_id | 结果 | 证据根 |
|---|---|---|---|
| 复跑 Leaf-1 探针 4 案 | `20261116T064609Z_18956` | PASS 4 / 其余 0，whole 39.371s | `verify/evidence/probe_wire_run_leaf2/` |
| HSG 回归 | `20261116T064733Z_11188` | PASS 1（pytest 12 passed, 2.93s），4.654s | `verify/evidence/hsg_regression_run_leaf2/` |
| **我的独立复算脚本** | `20261116T065416Z_26884` | PASS，33.999s | `verify/evidence/verify_independent_run/` + `verify/artifacts_independent/result.json` |

四案九件套齐（cmd/orphans/preflight/progress/resources/result/stderr/stdout/time_wall），`orphans=[]`，四案 wall：9.334 / 1.049 / 0.535 / 28.407s。

---

## V1 接线真实性（file:line，基于**当前磁盘版本**）

> 当前版本指纹（见 §6 残留②）：`u0_http_bridge.py` sha256=`C056AE6177979A4BC5C6984256D1D565B80629B1896361E1DB615655AC47222F`，mtime=`2026-11-16 14:44:24`。以下行号以此版本为准。

**A. 桥消费与接线（`u0_http_bridge.py`）— PASS**

| 判据 | 证据 | 结论 |
|---|---|---|
| `_consume_governance_event` 真调 D2（非死代码） | `:596 def _consume_governance_event`；`:603 feed_kernel_event`；`:607 _hsg_signal.observe_kernel_event`；`:610-616 d2=_get_anchor_d2(); d2.observe_kernel_event(event)`（各自 try/except，互不阻断；D2 拒绝只 `_note_d2_error` 留痕） | ✅ |
| `_governance_consumer_loop` 改调它 | `:619-622` `event=q.get(); _consume_governance_event(event)`；消费线程由 `_ensure_governance_consumer`（`:557-566`）懒启，`_dispatch_governance_event`（`:635`）入队 | ✅ |
| 启动 `set_wired(True)` | `run_bridge`（`:5856`，`__main__:6117` 真调）内 `:5896-5903` 惰性导入后 `_anchor_d2_mod.set_wired(True)`，异常不阻断桥启动 | ✅ 非死代码 |
| healthz `anchorD2` add-only、异常不 5xx | `:4454-4470` `try: payload["anchorD2"]=d2.wire_status() except Exception: payload["anchorD2"]={failed block}`；随后 `:4471 _send_success(payload)`（恒 200） | ✅ |

- 标记计数自检：`_consume_governance_event` 出现 2 次（def + loop 调用）、`anchorD2` 3 次、`set_wired(True)` 1 次 —— 无重复定义/无冲突分支。
- 动态佐证：我的探针复跑与复算脚本均经 `bridge._consume_governance_event` 喂事件；`wire_status().events_seen/ingested` 精确等于 N（见 §3），证明该函数确在 D2 支路真实执行。

**B. 注入侧四档来源（`u0_hsg_signal.header_context`）与契约 §3.2 — PASS**

| 契约档 | 代码 | 结论 |
|---|---|---|
| D2 wired + rows 非空 → D2（不扫盘）`source=d2` | `:804-822` wire 通过 → `:810 rows=d2_module.candidate_rows()` → `:859-863` source=d2 | ✅ |
| wired + 0 行 + `events_seen==0` + 冷回退 → FS（`fs_cold_fallback`/`d2_cold`/degraded） | `:826-849`（条件含 `rows_provider is None and events_seen==0 and _cold_fallback_enabled()`） | ✅ |
| wired + 0 行 + 已消费事件 → `d2_empty`（不扫盘） | `:850-858` | ✅ |
| 未 wired/disabled/导入失败 → 空 + `d2_unavailable` + degraded（fail-closed） | `:790-808`；导入失败 `_anchor_d2_module() is None` 同一档 | ✅ |

- `records_from_candidate_rows`（`:644`）与 `header_records`（`:536`）**同形**：records dict 键均为 `{key,line,path,scope,claim_id,generation,asserted_status,authority,body_hash}`；`key=(path,body_hash,generation)`；行格式 `scope | anchor_id | status | authority | body_hash[0:12] | path`；`authority=origin(declared)`。**静态比对通过**，且我的复算用 `header_context` 走该记录面得到 `claims==N`、行内容正确（§3）。

**C. `u0_anchor_d2` 行为 — PASS**

| 判据 | 证据 |
|---|---|
| `change_from_kernel_event` 四形状 | `:1039`；显式 ChangeRecord `:1057-1070`；`file.written` `:1072`；`file.*` `:1088`；`session.next.tool.success`/`message.part.updated(completed)` `:1109-1132`；非文件事件返回 None `:1123-1124` |
| `observe_kernel_event` fail-closed | `:1141`；未 wired/disabled 返回 None `:1145-1147`；可识别非法 → `apply_change` 抛 `D2-E-*` → `failed+=1` 后 **re-raise** `:1158-1165` |
| `wire_status`/`set_wired` | `:948` / `:937`；`EUREKA_ANCHOR_D2∈{0,false,off,no}` → disabled `:921-923` |
| delete before 取索引旧行 | `apply_change` delete `:744-769`：`before_hash` 或 `before_hash_resolver(path)`；`:1135 _resolve_before_hash` = `default_engine().index.by_path(path)["body_hash"]`（不读盘） |
| >4KB 显式盲区 | `_extract` `:250-266`（`size>PROBE_BYTES` 未命中 → `oversize_blind` + DEGRADED）；`_record` `:672-680` 入 `_blind`、不 upsert；`is_confirmed_empty` `:882-888` blind>0 ⇒ False |
| 缺 path → `D2-E-PATH` | 识别态缺 path 显式抛出：tool 支 `:1012/1019/1024`、file 支 `:1075/1094/1100`、显式 ChangeRecord `:1068-1069`（**静态核对**；动态以消融 C 的 `D2-E-BEFORE` 佐证 fail-closed 家族） |

**D. 重点质疑：`feed_kernel_event` 打桩是否削弱“端到端”？ — 明确裁决见 §5。**

---

## V2 独立复跑（F40 唯一入口）— PASS

- 我自己跑（非引用 Leaf-1 run_id）：见 §0 三行 run_id。
- 四案计数：**PASS 4 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0**。
- `orphans=[]`（四案逐一核对）；九件套齐（§0）。
- 资源：recall `child_rss_max≈82MB`；scale `child_rss_max≈220MB`（<1024MB）；`avail_min≈10143MB`（≥6144MB）。
- HSG 回归：`pytest test_u0_hsg_signal.py` → **12 passed**, exit 0；**无回归**。

---

## V3 独立复算（不读 Leaf-1 结论字段；我自己驱动生产函数、自己算）

脚本：`verify/verify_wp04_wire.py`（自建 header 文档、直连 `u0_anchor_d2`/`u0_hsg_signal`/`u0_http_bridge._consume_governance_event`，**不复用探针逻辑**）。结果：`verify/artifacts_independent/result.json`（run_id `20261116T065416Z_26884`，status=PASS）。

| 项 | 我的实测 | 判据 |
|---|---|---|
| recall 1e4 | **10000 / 10000 = 1.0**；`rows=10000`；`events_seen=ingested=10000`；`failed=0` | ✅ |
| 注入覆盖 1e4 | `claims=10000`、`shown=3`、`remainder=9997`、`source=d2`、`degraded=false`、`blind=0`；shown 路径 ⊆ 期望集 | ✅（以 `claims==N` 为**非恒真**见证，见 §V4） |
| recall 1e5 | **100000 / 100000 = 1.0**；`rows=100000`；`events_seen=ingested=100000` | ✅（W-5 只要求 recall；1e5 注入 splice 为 O(N) 故不做，代码路径与 1e4 同） |
| delete 消失 | `before={gone.md,keep.md}` → `after={keep.md}`；`gone.md` 不在候选行、不在注入段；`ingested=4` | ✅ |
| >4KB 显式 | `blind_spots=[{path:os.md,reason:oversize_header_beyond_probe}]`；`blind_count=1`、`degraded=true`；`os.md` **不入候选行** | ✅ |
| bridge-down | `capture_declared_docs` 计数 **=0**（无静默扫盘）；`reason=d2_unavailable`、`degraded=true`、`segment=""`、`source=d2` | ✅ |
| disabled | `disabled=true`、`wired=false`、`reason=d2_unavailable`、`degraded=true`、空段 | ✅ |
| 墙 | elapsed 33.999s；`max_rss=180.3MB`；`min_avail=9757MB` | ✅ |

> 说明：`injection_shown_recall=0.0003`（3/10000）是**设计使然**（行预算只展示 3 行、其余计入 `remainder`），非丢失；真正的“无静默丢”见证是 `claims==N` 与 `rows==N`（均 1.0/10000），二者非恒真。

---

## V4 红先证 / 器械自检复核 — PASS（1 项判据须改正）

**器械自检（观测动作确实发生）：成立**
- recall：`events_seen=ingested=rows=claims=10000`、`shown=3>0`、`remainder=9997>0`、`segment_chars>0`（我的复跑同值）。
- delete/oversize：`rows 2→1`、`blind=1`、`segment` 非空。
- bridge-down：`capture_calls=0`（正是“没扫盘”的观测动作）。
- scale：`events_seen=ingested=rows=matched=100000`。

**红先证 non_tautological 复核：**
- 绝大部分判据成立（RED=反事实必 `AssertionError`，GREEN 通过）：`recall==0.9999` vs `==1.0`、`ingested==N-1` vs `==N`、`HEADER_OPEN not in text` vs `in text`、`gone in rows_after` vs `not in`、`blind_count==0` vs `>0`、`capture_calls>=1` vs `==0`、`reason=fs_cold_fallback` vs `d2_unavailable`、`segment!=""` vs `==""`、`degraded False` vs `True` 等均为真区分。
- ❌ **须改正：`no_silent_drop`（`shown + remainder == claims`）在首轮场景下恒真（D-T1 oracle 缺陷）**。
  - 机理：`_splice_records` 中 `remainder := len(records) - len(shown)`；首轮 `include_keys=fresh==全部 records` 时，`shown+remainder≡len(records)`，而 `claims:=len(records)`，故等式代数恒成立，**无法探测“某条记录被静默丢弃”**（真丢时 `len(records)` 自己就变小，等式仍成立）。
  - 其 RED 断言 `… == N-1` 会因 `N==N-1` 为假而抛 `AssertionError`，从而被记为 `non_tautological=true` —— 属“错误常数凑出的假非恒真”，不可作为该性质的证据。
  - **建议改正**：以非恒真见证替代：`claims==N` ∧ `rows==N` ∧ `recall==1.0`（我已独立采用，全绿）；`remainder` 断言应改成“`remainder == claims - shown` 且 `claims==期望`”，或注入一次真实丢弃做 RED。
  - 影响面：该判据**非载荷**（探针同时另有 `claims==RECALL_N`、`rows==len(expected)`、`recall==1.0` 三条非恒真判据），故不推翻 W-1 结论；但按纪律，此**单项判据不得放行**，须改正。

---

## V5 边界与禁止面 — PASS（附 provenance 残留）

- **我的写面**：仅 `wire/verify/**`（脚本 `verify_wp04_wire.py`、报告本文件、`verify/evidence/**`、`verify/artifacts_independent/**`）。
- 禁写面 mtime 核对（近 25min，我的会话 14:46–14:56）：
  - `public/**` 0 改动；`.anchors/**` 0 改动；`current-note.md` 0 改动；根 `AGENTS.md` 0 改动；`cui/**` 不存在。
  - `.trae/**` 有 2 个文件 14:48/14:53 改动、`.eureka/**` 有若干 14:36–14:51 改动 —— 均为**其他并行支线**（U39/U40 变更档、rules 双侧同步、F701-a 四锚），**非本叶写入**（我全程未写这些路径）。
- 产品三文件 mtime/sha256（核对 Leaf-1 写面自证）：
  - `u0_anchor_d2.py` = `58ED069B…36DAE`（mtime 14:34:27）＝ Leaf-1 自报值 ✅
  - `u0_hsg_signal.py` = `25AFFF4D…6E2589`（mtime 14:33:34）＝ Leaf-1 自报值 ✅
  - `u0_http_bridge.py` = `C056AE61…47222F`（mtime **14:44:24**）≠ Leaf-1 自报 `AB45C9CC…67D749`（14:33:49）⚠️ **残留②**
- 无 1e6：`grep "1e6|1_000_000|1000000"` 于产品三文件 + 探针 → **0 命中**。
- 无 dev/live/pip/弹窗：未启动 dev、未 pip、适配器 `no_window`（`creationflags=134217728`）。
- 代码级时间墙：适配器（Popen+watchdog+monotonic+六值+资源门+finally 清理）＋ 脚本内墙（deadline/step/RSS/avail/heartbeat/finally）双保险。

**附带写入（须披露）**：Leaf-1 探针的默认 `--artifacts-dir = wire/artifacts`，我的 F40 复跑**未覆盖该默认值**，故探针把 `wire/artifacts/<case>/result.json` 重写为我这次独立运行的同格式结果（原 Leaf-1 副本被覆盖）。这属探针内置行为副作用（非我刻意写 Leaf-1 产物、未写任何产品代码）；**权威证据以 `wire/verify/evidence/**` 为准**。建议后续运行探针时显式 `--artifacts-dir` 指向自身证据根。

---

## §5 对「`feed_kernel_event` 打桩是否削弱端到端」的明确裁决

**裁决：打桩成立，但仅限 U1 账本 I/O；不削弱 WP-04（D2/HSG）接线的端到端结论——但“端到端”须精确限定为“消费函数体级”，不含 SSE→队列→消费线程这一既有桥基础设施段。**

理由（证据）：
1. 探针 `probe_wp04_wire.py:263` 显式 `bridge.feed_kernel_event = _fake_feed`，`_fake_feed` 仅计数（`:255-257`）。我的复算脚本同样只桩 `feed_kernel_event`（U1 账本不在 WP-04 写面）。
2. `_consume_governance_event` 中 **D2 与 HSG 两支为真实生产调用**：`u0_hsg_signal.observe_kernel_event`（桥 `:607`）与 `d2.observe_kernel_event`（`:610-616`）未被打桩；实测 `wire_status().events_seen/ingested==N`、`candidate_rows` recall==1.0、`header_context` 全走真实 D2 面 —— 证明 D2 支真实执行。
3. `_governance_consumer_loop`（`:619-622`）在**静态读取**上确实调用 `_consume_governance_event`；但探针/复算均**直接调用**该函数体，**未**经 `q.put → 消费线程 → q.get` 的 SSE 队列闭环。故：
   - ✅ 已动态覆盖：事件 → `_consume_governance_event` → D2/HSG → 候选行/注入（消费函数体端到端）。
   - ⚠️ 未动态覆盖：SSE 读循环 → `_dispatch_governance_event` 入队 → `_governance_consumer_loop` 出队（既有桥基础设施，非 WP-04 新增代码；WP-04 仅抽取函数体并新增 D2 一路）。
4. 因 WP-04 的**新增面**是“消费函数体内新增 D2 一路 + 注入侧 D2 来源 + healthz 块”，这些面均被真实覆盖；未覆盖的队列/线程是 **WP-04 之前就存在的通路**，且其调用关系已由静态读取确证。故对 **WP-04 接线**给 **PASS**；对“整条 SSE 线程闭环”给“未动态覆盖”的**残差**（非缺陷）。

---

## §6 反事实 / 消融（我的独立复算，全 ok）

`verify/artifacts_independent/result.json → ablations.items`

| 消融 | 期望 | 实测 | 结论 |
|---|---|---|---|
| **A 去掉 D2 一路 → recall 应下降** | wired True→rows=500/recall=1.0；unwired→rows=0/recall=0.0 + d2_unavailable | wired_rows=500, recall=1.0；unwired_rows=0, recall=0.0, reason=d2_unavailable, degraded=true | ✅ D2 通路是载荷 |
| **B wired=True 但 disabled** | 即使有 100 行，仍 fail-closed | active_rows_before=100；disabled=true, wired=false, reason=d2_unavailable, degraded=true | ✅ |
| **C delete 不取 before** | 无 before/resolver → `D2-E-BEFORE`；有 resolver → 成功 | raise_code=`D2-E-BEFORE`；resolver_ok=true | ✅ fail-closed 家族 |
| **D >4KB ≠ no_header** | 显式盲区且不入候选行 | blind={os2.md: oversize_header_beyond_probe}；os2 不在 rows | ✅ |

（另：delete/oversize 与 bridge-down 段本身即反向对照——去掉 resolver 则 C 抛错；D2 不可用则空段且 `capture_calls=0`。）

---

## §7 缺陷 / 残留清单（不自行改产品代码）

| # | 类型 | 内容 | 最小复现 | 期望 / 实际 | 建议修复点 |
|---|---|---|---|---|---|
| R1 | 测试质量 D-T1 | `no_silent_drop`（`shown+remainder==claims`）恒真 | 首轮喂 N 事件后断言该式；断开 D2 亦…不可探测丢 | 期望该判据能探测丢记录 / 实际代数恒真 | 探针 `case_recall`：以 `claims==N ∧ rows==N` 替代；或注入真实丢弃做 RED |
| R2 | provenance | `u0_http_bridge.py` 当前 sha256=`C056AE61…` mtime=14:44:24 ≠ Leaf-1 报告 `AB45C9CC…` 14:33:49 | `Get-FileHash` 对比 | 期望叶子证据与磁盘一致 / 实际第三方在 14:41–14:46 间改过该文件 | **GL-B 对账**该改动来源；确认 WP-04 标记未受影响（当前 2×`_consume_governance_event`、3×`anchorD2`、1×`set_wired(True)` 齐全，我的复跑基于当前版本通过） |
| — | 产品缺陷 | **未发现**（D2/HSG/桥接线行为符合契约 §2–§4） | — | — | — |
| — | 未覆盖 | SSE→队列→消费线程闭环（见 §5 第 3 点）；`D2-E-PATH` 仅静态核对（动态以 C 佐证 fail-closed 家族） | — | — | 如需，补一条经真实 `_governance_consumer_loop`/队列的集成用例 |
| — | 我的脚本自误（已修正） | 初次复算把 oversize 事件误判非 ingested（期望 3），实为 4（oversize 正常返回、计 ingested） | 我的 `verify_wp04_wire.py` 首次运行 | 已改为 `ingested_4` 并复跑 PASS | 属核验器自身 bug，已留痕，不涉产品 |

---

## §8 写面自证

实际写过（仅此）：

| 路径 | 说明 |
|---|---|
| `.../WP04/wire/verify/verify_wp04_wire.py` | 我的独立复算+消融脚本 |
| `.../WP04/wire/verify/VERIFY_WP04_WIRE.md` | 本报告 |
| `.../WP04/wire/verify/artifacts_independent/result.json` | 复算结果 |
| `.../WP04/wire/verify/evidence/probe_wire_run_leaf2/**` | 复跑探针九件套 |
| `.../WP04/wire/verify/evidence/hsg_regression_run_leaf2/**` | 复跑回归九件套 |
| `.../WP04/wire/verify/evidence/verify_independent_run/**` | 复算脚本九件套 |

附带（探针默认 artifacts-dir 副作用，已披露）：`.../WP04/wire/artifacts/<case>/result.json` 被我的复跑重写为同格式独立结果；未写产品代码。

**未写**：产品三文件（`u0_anchor_d2.py`/`u0_hsg_signal.py`/`u0_http_bridge.py`）、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、`current-note.md`、根 `AGENTS.md`、`cui/**`（不存在）、Leaf-1 的 `wire/` 顶层脚本与报告（只读）。

---

## §9 结论

- **V1–V5 逐项**：V1 PASS（接线真实、四档来源一致、D2 行为符合；`feed_kernel_event` 桩裁决见 §5）、V2 PASS、V3 PASS、V4 PASS（1 判据须改正 R1）、V5 PASS（附 R2 provenance）。
- **四值总判**：**PASS** —— 产品三文件在当前版本下满足 WP-04 契约 §2–§5；独立复跑 4/4、独立复算 recall 1.0/1.0、四消融全绿、HSG 12 passed 无回归。
- **残留**：R1（探针恒真判据，须改正）、R2（bridge provenance 须对账）、SSE 线程闭环未动态覆盖、`D2-E-PATH` 仅静态核对。
- 本报告仅为 Leaf-2 独立核验输出，**不宣称整体闭合**；闭合归 GL-B 收口 + GN-004 观察 + 人类 `[V]`。

---

## §10 R1 复核（Leaf-2 续接，2026-11-16 15:0x）

- 触发：GL-B 续接，Leaf-1 就 R1 只改探针并重跑；本叶**独立复核 R1 是否真闭合**，不做全文重验。
- 对象：`wire/probe_wp04_wire.py`（mtime 15:01:36）新增 `_segment_record_counts`(`:222`) / `_assert_no_silent_drop`(`:250`) / `_drop_last_record_line`(`:268`) 及 recall 四条 RED(`:454-535`)。
- 我的独立装置：`verify/verify_r1_recheck.py`（自建事件、真实生产 `hsg.header_context` 出段、**自写解析器**，并单独调用被审成品 `probe_wp04_wire._assert_no_silent_drop`）。
- F40 运行：run_id `20261116T070622Z_1728` → `verify/evidence/r1_recheck_run/`（PASS，1.073s，`orphans=[]`）；结果 `verify/artifacts_independent/r1_recheck.json`。

### §10.1 新判据是否非恒真（逐条）

`_assert_no_silent_drop` 五条断言，逐条可区分（每条破坏都能红）：

| 断言 | 目标量 | 破坏方式 → 是否红 |
|---|---|---|
| `claims == expected` | 生产者 claims vs N | claims-1 → 红 ✅ |
| `rows == expected` | candidate_rows 数 vs N | rows-1 → 红 ✅ |
| `shown_lines > 0` | 渲染记录行>0 | （前置健全性） |
| `reported_shown == shown_lines` | 生产者 `ctx.shown` vs **渲染文本解析行数** | 丢行且 ctx.shown 不变 → 红（本叶另以 `reported_shown` 取 dropped 自身解析值复现主红于末条）✅ |
| `shown_lines + declared_remainder == claims` | 渲染行 + **渲染文本解析的 remainder** vs claims | 丢一行/remainder 少 1 → 红 ✅ |

**与旧判据的关键差异（为何旧恒真、新不恒真）**：旧 `ctx.shown + ctx.remainder == ctx.claims` 三项全取自生产者 dict，且 `remainder:=len(records)-shown`、`claims:=len(records)` ⇒ 代数恒等；新判据的 `shown_lines` 与 `declared_remainder` **从渲染文本重新解析**（不读 `ctx["shown"]`/`ctx["remainder"]`），与 `claims`（生产者）交叉核对，故“丢行/吞 remainder/claims 少”任一 bug 都能打破等式。四条 RED 分别命中 `claims` / `rows` / 末条核算（丢行、remainder 少 1 两路），**互不重合且可区分**（消息不同）。

> 说明：`_drop_last_record_line` 与 `remainder_underreported` 两条 RED 都落在末条核算断言，但扰动量不同（前者改 shown、后者改 remainder），消息分别为 `shown 2 + … 297` 与 `shown 3 + … 296`，可区分；此为可接受的覆盖，非恒真。

### §10.2 我自复现的 RED（命令 + 报错原文）

命令（F40 唯一入口 + 重活锁 owner `GL-B-WP04-VERIFY`）：
`python test_reports/_harness/heavy_case_lock.py run --owner GL-B-WP04-VERIFY --timeout 300 -- python test_reports/_harness/test_entry_adapter.py --script .../verify/verify_r1_recheck.py --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref GL-B-WP04-VERIFY --evidence-dir .../verify/evidence/r1_recheck_run`

真实段（N=300）：`claims=300, rows=300, shown=3, remainder=297, source=d2, degraded=false`；我的独立解析 `shown=3, remainder=297`。

| RED（我手工构造） | 断言对象 | 报错原文（AssertionError） |
|---|---|---|
| 删 1 条渲染记录行（自写解析器） | 我的 `_my_assert` 末条 | `rendered shown 2 + remainder 297 != claims 300` |
| 删 1 条渲染记录行（被审成品） | `probe._assert_no_silent_drop` 末条 | `rendered shown 2 + declared remainder 297 != claims 300` |
| claims-1（自写） | 我的 `_my_assert` 首条 | `claims 299 != expected 300` |
| claims-1（被审成品） | `probe._assert_no_silent_drop` 首条 | `claims 299 != expected 300` |
| rows-1（被审成品） | 第 2 条 | `rows 299 != expected 300` |
| remainder 少 1（被审成品） | 末条 | `rendered shown 3 + declared remainder 296 != claims 300` |

- 6 条全部 `raised_assertion=true`、消息命中预期子串；**未读到/未采信 Leaf-1 result.json 的 `red_ok`**，均系本叶自跑。

### §10.3 GREEN 数值

- `claims==300` ✅ ∧ `rows==300` ✅ ∧ `my_parsed(shown=3)+my_parsed(remainder=297)==300` ✅ ∧ `my_shown==ctx.shown(3)` ✅。
- 我的独立 `_my_assert`：无异常（GREEN 通过）；被审成品 `probe._assert_no_silent_drop`：无异常（GREEN 通过）。
- 结论：**GREEN 与 RED 同时成立 ⇒ 非恒真**（`non_tautological=true`）。

### §10.4 产品 sha256 / mtime 核对（本轮 Leaf-1 给的期望）

| 文件 | 期望（GL-B 本轮） | 实测（复跑前后一致） | 结果 |
|---|---|---|---|
| `u0_http_bridge.py` | `C056AE61…` / 14:44:24 | `C056AE6177979A4BC5C6984256D1D565B80629B1896361E1DB615655AC47222F` / 2026-11-16 14:44:24 | ✅ 一致，复跑期间未变 |
| `u0_hsg_signal.py` | `25AFFF4D…` | `25AFFF4DB1FF803A82E8F43E7E2DA351AD08CD50C3041B1B7E8069AEAE6E2589` / 14:33:34 | ✅ |
| `u0_anchor_d2.py` | `58ED069B…` | `58ED069BE520797FC2FE2ADAFB5010011BB049DCBD4E7EC4A4473B8FEA936DAE` / 14:34:27 | ✅ |

- 复跑前后两次取哈希**完全一致**，运行期间 product 未被外部改动。
- 探针本轮已改：`probe_wp04_wire.py` mtime 15:01:36；产品三文件哈希与上轮相同（**Leaf-1 只改探针，符合预期**）。
- ⚠️ **provenance 残留（延续 R2）**：`LEAF1_WIRE_REPORT.md`（mtime 14:42:32）§6 仍记录 bridge `AB45C9CC…` / `14:33:49` 与旧行号（`:602/:625/:579/:5907/:4465`），与磁盘当前 `C056…` / `14:44:24`（行号 `:596/:619-622/:573/:5899-5901/:4457`）**不符**。磁盘值满足本轮期望，但**报告文件本身未同步** → 建议 GL-B 更新报告写面表并对账 14:44 改动的来源（非本轮 Leaf-1、非本叶所写）。

### §10.5 R1 四值

**R1 = PASS** —— 新判据非恒真（GREEN 通过 + 6 条独立/被审成品 RED 全部如实 `AssertionError`，且可区分）；产品三文件本轮未变、符合期望。残留：`LEAF1_WIRE_REPORT.md` 写面表未同步（R2 provenance，须 GL-B 对账/更新）。

### §10.6 写面自证（本轮）

实际写过（仅 verify/）：`verify/verify_r1_recheck.py`、`verify/artifacts_independent/r1_recheck.json`、`verify/evidence/r1_recheck_run/**`、本报告 §10（追加）。
**未写**：产品三文件、`public/**`、`cui/**`（不存在）、`.trae/**`、`.anchors/**`、`.eureka/**`、`current-note.md`、根 `AGENTS.md`、Leaf-1 产物（探针/报告只读；本轮未复跑该探针、未触 `wire/artifacts`）。

---

## §11 BLK-8 复核（Leaf-2 续接，2026-11-16 18:1x）—— 新 bridge `15C12BD5` 的 WP-04 无回归

- 触发：GL-B 续接 **BLK-8**；`u0_http_bridge.py` 变为 `15C12BD5…AE1922`（17:43:24，327036B），需独立确认 WP-04 在当前版本无回归。不采信实现叶（`20261116T101350Z_31400`）自述。
- 写面：仅 `verify/**`；新证据根 `verify/evidence/blk8_*/`，新 artifacts `verify/artifacts_blk8_leaf2/`（**未触**实现叶 `blk8_probe_run`/`artifacts_blk8` 与 `wire/artifacts`）。

### §11.1 三文件指纹（开工前 / 收工后）

| 文件 | BEFORE | AFTER | 结论 |
|---|---|---|---|
| `u0_http_bridge.py` | `15C12BD50F4006F31DF871A247254CAA016DEF372480F34BB52D724920AE1922` / 17:43:24 / 327036B | 同左 | ✅ 与 BLK-8 声明一致；复跑期间**未变** |
| `u0_hsg_signal.py` | `25AFFF4DB1FF803A82E8F43E7E2DA351AD08CD50C3041B1B7E8069AEAE6E2589` / 14:33:34 | 同左 | ✅ 未变 |
| `u0_anchor_d2.py` | `58ED069BE520797FC2FE2ADAFB5010011BB049DCBD4E7EC4A4473B8FEA936DAE` / 14:34:27 | 同左 | ✅ 未变 |

### §11.2 独立复跑 4 案（F40，owner `GL-B-WP04-VERIFY`）

- 包装：`verify/run_probe_blk8_leaf2.py`（强制 `--artifacts-dir=verify/artifacts_blk8_leaf2`，**不写** `artifacts_blk8`/`wire/artifacts`）。
- run_id `20261116T101658Z_26516`；证据根 `verify/evidence/blk8_probe_run_leaf2/`；artifacts `verify/artifacts_blk8_leaf2/{recall,delete_oversize,bridge_down,scale_1e5}`。
- 计数：**PASS 4 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0**；四案 wall 10.504 / 1.065 / 1.073 / 34.641s（whole 47.342s < 300s）；四案 `orphans=[]`；九件套齐。
- 探针内部结果（**我的 artifacts**，非实现叶）：recall `10000/10000=1.0`、`claims=10000/shown=3/rem=9997`、`segment_witness` rendered 3 + declared 9997、`error=""`、checks 全 true；delete `{gone,keep}→{keep}`、`blind=os.md`、`blind_count=1/degraded=true`；bridge-down 双态 `d2_unavailable/degraded=true/空段`、`no_fs_fallback=true`；scale `100000/100000=1.0`、33.445s。

### §11.3 我的独立复算（自写脚本直连生产函数，不复用实现叶结论）

- `verify/verify_wp04_wire.py` → `verify/artifacts_blk8_leaf2/recompute.json`；adapter run_id `20261116T101826Z_29840`（PASS，41.331s）。
- 复算值：**recall 1e4 = 10000/10000 = 1.0**；**1e5 = 100000/100000 = 1.0**；delete `{gone,keep}→{keep}`（gone 不在候选行/注入段）；>4KB `blind={os.md}` 且 `os_not_row`；桥 down `capture_calls=0 / reason=d2_unavailable / degraded=true / segment=""`；消融 A/B/C/D 全 ok；墙 `elapsed 40.168s / max_rss 179.8MB / min_avail 7104.4MB`。

### §11.4 红先证抽检（自复现 RED 再 GREEN）

- `verify/verify_r1_recheck.py` → `verify/artifacts_blk8_leaf2/r1_recheck.json`；adapter run_id `20261116T101931Z_32300`（PASS，1.063s）。
- GREEN（真实段 N=300）：`claims=300 ∧ rows=300 ∧ my_parse(shown=3)+my_parse(rem=297)=300`；自写校验与成品 `probe._assert_no_silent_drop` 均无异常。
- 自复现 RED（均 `AssertionError`，非恒真）：
  - 删 1 行（自写）：`rendered shown 2 + remainder 297 != claims 300`
  - 删 1 行（成品）：`rendered shown 2 + declared remainder 297 != claims 300`
  - claims-1（自写/成品）：`claims 299 != expected 300`
  - rows-1（成品）：`rows 299 != expected 300`
  - remainder-1（成品）：`rendered shown 3 + declared remainder 296 != claims 300`

### §11.5 HSG 回归（独立）

- adapter run_id `20261116T101947Z_35480`，证据根 `verify/evidence/blk8_hsg_run/`；`pytest test_u0_hsg_signal.py` → **12 passed in 2.60s**，exit 0，无回归。

### §11.6 与旧验收（`C056AE61`）差异核对

- **行为一致（无回归）**：当前 `15C12BD5` 的 recall/delete/>4KB/bridge-down/消融数值与 `C056` 基线（§3 记录）**逐项一致**；HSG 仍 12 passed。
- **仅行号位移，非行为变化**：WP-04 消费区行号与 `C056` **完全一致**——`_ensure_governance_consumer:557`、`_get_anchor_d2:573`、`_consume_governance_event:596`、`_governance_consumer_loop:619`、`_dispatch_governance_event:625`（569–643 正文逐字一致）；healthz `anchorD2` 块由 4457→**4915-4931**、启动 `set_wired(True)` 由 5901→**6547**（仍在 `run_bridge`，`run_bridge` 于 `__main__:6763` 真调）。新增 ~463 行落在 643 与 healthz 之间（WP-04 区之外）。
- 结论：**未发现当前版本 WP-04 行为变化**；无红。

### §11.7 BLK-8 四值

**BLK-8 = PASS** —— 当前 `15C12BD5…AE1922`（17:43:24）下：独立复跑 4/4 PASS、独立复算 recall 1.0/1.0 + delete/>4KB/down/消融全绿、红先证抽检 6/6 非恒真、HSG 12 passed；产品三文件复跑前后指纹不变。残留：无新增；沿用历史 R2（旧报告写面表可能滞后，非行为问题）。

### §11.8 写面自证（本轮）

实际写过（仅 verify/）：`verify/run_probe_blk8_leaf2.py`、`verify/artifacts_blk8_leaf2/{recompute,r1_recheck}.json` + 探针四案 artifacts、`verify/evidence/{blk8_probe_run_leaf2,blk8_recompute_run,blk8_r1_run,blk8_hsg_run}/**`、本报告 §11（追加）。
**未写**：产品三文件、`public/**`、`cui/**`（不存在）、`.trae/**`、`.anchors/**`、`.eureka/**`、`current-note.md`、根 `AGENTS.md`、实现叶产物（`artifacts_blk8`/`evidence/blk8_probe_run`/`evidence/blk8_hsg_regression`/`blk8_provenance_*`/`BLK8_RERUN_REPORT.md` 只读，其 mtime 18:13:39–18:15:28 早于我 18:16:58 首跑）。`wire/artifacts` 未被本轮触碰（mtime 14:46:18）。

---

## §12 GN-004 · BLK-8 新漂移复核（bridge `15EA17B3`，2026-11-16 19:2x-19:3x）

- 触发：bridge 现为 `15EA17B3…16D0CC`（18:58:14，345769B），中间另有 `68ED78E2`（18:53）；此前验收仅覆盖 `C056AE61`/`15C12BD5`。不采信实现叶（`20261116T112657Z_28476`）自述。
- 写面：仅 `verify/**`；新证据根 `verify/evidence/gn004_*`，新 artifacts `verify/artifacts_gn004_leaf2/`（**未触**实现叶 `gn004_*` 与 `wire/artifacts`）。

### §12.1 三文件指纹（开工前 / 收工后）+ WP-04 区 hash

| 文件 | BEFORE | AFTER | 结论 |
|---|---|---|---|
| `u0_http_bridge.py` | `15EA17B38C9E8361CAF149BC281A22B72E3470F520A96CA5257FD3ED4F16D0CC` / 18:58:14 / 345769B | **同左** | ✅ 与声明一致；运行期**未变** |
| `u0_hsg_signal.py` | `25AFFF4D…6E2589` / 14:33:34 | 同左 | ✅ |
| `u0_anchor_d2.py` | `58ED069B…36DAE` / 14:34:27 | 同左 | ✅ |

**WP-04 区 hash（`_get_anchor_d2` 起 → `_dispatch_governance_event` 前，UTF-8 原文切片）**
- BEFORE/AFTER 一致：**len=1872 chars；sha256=`ab7ab0b6fb7ff5e8858d23710c6a36a2e2a7c03f576cd74a59421853a3bf07e0`**
- **与 GL-B 报告值逐字一致** ✅（切片含 `_get_anchor_d2`/`_note_d2_error`/`_consume_governance_event`/`_governance_consumer_loop`；首 `def _get_anchor_d2() -> Any:`，尾 `..._consume_governance_event(event)\n\n\n`）。运行期区 hash 未变。
- 区外 wiring 仍在：healthz `anchorD2` 块 `:5261-5267`、启动 `set_wired(True)` `:6937`（在 `run_bridge` `:6892` 内，`run_bridge` 于 `__main__:7153` 真调）、`_ensure_governance_consumer:557`。

### §12.2 独立复跑 4 案（F40，owner `GL-B-WP04-VERIFY`）

- 包装：`verify/run_probe_gn004_leaf2.py`（强制 `--artifacts-dir=verify/artifacts_gn004_leaf2`，**不写**实现叶 `gn004_*`/`wire/artifacts`）。
- run_id `20261116T112912Z_30312`；证据根 `verify/evidence/gn004_probe_run_leaf2/`；artifacts `verify/artifacts_gn004_leaf2/{recall,delete_oversize,bridge_down,scale_1e5}`。
- 计数：**PASS 4 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0**；四案 wall 7.293 / 1.052 / 1.052 / 21.388s（whole 30.830s < 300s）；四案 `orphans=[]`；九件套齐。
- 探针内部（我的 artifacts）：recall `10000/10000=1.0`、`claims=10000/shown=3/rem=9997`、`segment_witness` rendered 3 + declared 9997、`error=""`、checks 全 true；delete `{gone,keep}→{keep}`、`blind=os.md`/`blind_count=1/degraded=true`；bridge-down 双态 `d2_unavailable/degraded=true/空段`、`no_fs_fallback=true`；scale `100000/100000=1.0`、20.654s。

### §12.3 我的独立复算（自写脚本直连生产函数）

- `verify/verify_wp04_wire.py` → `verify/artifacts_gn004_leaf2/recompute.json`；adapter run_id `20261116T113000Z_12072`（PASS，27.063s）。
- recall **1e4=10000/10000=1.0**、**1e5=100000/100000=1.0**；delete `{gone,keep}→{keep}`（不在候选行/注入段）；>4KB `blind={os.md}` 且不入行；桥 down `capture_calls=0 / d2_unavailable / degraded=true / segment=""`；消融 A/B/C/D 全 ok；墙 elapsed 26.501s / max_rss 180.2MB / min_avail 9885.7MB。

### §12.4 红先证抽检（自复现 RED 再 GREEN）

- `verify/verify_r1_recheck.py` → `verify/artifacts_gn004_leaf2/r1_recheck.json`；adapter run_id `20261116T113040Z_31132`（PASS，1.062s）。
- GREEN（真实段 N=300）：`claims=300 ∧ rows=300 ∧ my_parse(3)+my_parse(297)=300`，自写与成品 `probe._assert_no_silent_drop` 均无异常。
- 自复现 RED（均 `AssertionError`，非恒真）：删 1 行（自写）`rendered shown 2 + remainder 297 != claims 300`；删 1 行（成品）`rendered shown 2 + declared remainder 297 != claims 300`；claims-1 `claims 299 != expected 300`；rows-1 `rows 299 != expected 300`；remainder-1 `rendered shown 3 + declared remainder 296 != claims 300`。

### §12.5 HSG 回归（独立）

- adapter run_id `20261116T113051Z_34876`，证据根 `verify/evidence/gn004_hsg_run/`；`pytest test_u0_hsg_signal.py` → **12 passed in 2.07s**，exit 0，无回归。

### §12.6 跨版本行为核对（`C056AE61` / `15C12BD5` / `15EA17B3`）

- 三版本 WP-04 判据结果**逐项一致**：recall 1.0（1e4=10000/10000，1e5=100000/100000）、delete `{gone,keep}→{keep}`、>4KB `blind=1` 且不入行、桥 down `d2_unavailable/degraded=true/空段/capture=0`、消融 A/B/C/D 全 ok、HSG 12 passed。
- **WP-04 区 hash 不变**：本轮 `ab7ab0b6…3bf07e0`/1872 与 GL-B 报告一致；与我此前在两版读到的同一 4-函数区正文一致 ⇒ 区未改义（healthz / set_wired 仅行号位移：5261 / 6937）。
- 结论：**未发现任何行为变化（非行号/墙值波动）**；无红。未单独验证中间瞬态 `68ED78E2`（非当前版本；当前版本区 hash 已与期望命中）。

### §12.7 四值

**BLK-8（15EA17B3）= PASS** —— 独立复跑 4/4 PASS、独立复算 recall 1.0/1.0 且 delete/>4KB/down/消融全绿、红先证抽检 6/6 非恒真、HSG 12 passed；三文件与 WP-04 区 hash 前后不变且命中 GL-B 期望。残留：无新增（中间版本 `68ED78E2` 未单独验；沿用历史 R2 旧报告写面表滞后，非行为问题）。

### §12.8 写面自证（本轮）

实际写过（仅 verify/）：`verify/run_probe_gn004_leaf2.py`、`verify/artifacts_gn004_leaf2/{recompute,r1_recheck}.json` + 探针四案 artifacts、`verify/evidence/{gn004_probe_run_leaf2,gn004_recompute_run,gn004_r1_run,gn004_hsg_run}/**`、本报告 §12（追加）。
**未写**：产品三文件、`public/**`、`cui/**`（不存在）、`.trae/**`、`.anchors/**`、`.eureka/**`、`current-note.md`、根 `AGENTS.md`、实现叶产物（`artifacts_gn004`/`evidence/gn004_probe_run`/`evidence/gn004_hsg_regression`/`gn004_provenance_*`/`GN004_RERUN_REPORT.md` 只读，其 mtime 19:26:51–19:28:03 早于我 19:29:12 首跑）。`wire/artifacts` 未触（14:46:18）。
