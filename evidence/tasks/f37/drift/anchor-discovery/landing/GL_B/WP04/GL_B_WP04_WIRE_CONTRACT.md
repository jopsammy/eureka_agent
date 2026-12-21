# GL-B · WP-04 桥接线（W2.5）组级契约 v2

- 日期：2026-11-16
- 角色：GL-B 组级 lead（D2 与索引注入）
- 人类裁决：**WP-04 桥接线必须做，端到端才算闭合**。本波次 = 把 `u0_anchor_d2.py` 的 D2 事件→claim 边界接入生产桥。
- 上游冻结：`GL_B_WP04_GROUP_CONTRACT.md`（§2 事件边界 / §3 >4KB / §4 候选行）、`GL_B_WP03_*`（`InjectionSegment` 口径）。
- 前波残差：**R-WP04-V6（桥接线未做）** = 本波次本体。
- 性质：组级契约 / 冻结基线；**不是**整体闭合声明，不产生 GN-004 / 人类 `[V]` PASS。

---

## 1. 写面（本波次，硬边界）

| 允许写 | 禁止写 |
|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | `public/**` |
| `modules/模块0_核适配层/u0_hsg_signal.py` | `cui/**`（模块14 CUI 内容/版本） |
| `modules/模块0_核适配层/u0_anchor_d2.py` | `.trae/**`（**含 `.trae/specs/**` 与 `.trae/rules/**`**） |
| `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP04/**` | `current-note.md` |
| 变更档（落 `landing/GL_B/WP04/`；`.trae/documents/` 镜像由主线程并） | 根 `AGENTS.md`、`.anchors/**`、`.eureka/**` |

- **不跑 1e6 / dev / live**；不重启共享核/桥；不 pip；不弹窗；代码级时间墙；F40 唯一入口；**>30s 重活持锁**（`test_reports/_harness/heavy_case_lock.py run --owner GL-B-WP04 --timeout 300 -- ...`）。
- 叶只写 `landing/GL_B/WP04/wire/**`（实现/证据/复核），不得写产品三文件以外的路径；产品三文件只由 Leaf-1 写。

**变更档落位说明（L3 冲突的保守解）**：任务给的「变更档」路径为 `20261116_模块0_WP04_桥接线.md`，但硬边界同时禁写 `.trae/**`。本波次写 `landing/GL_B/WP04/20261116_模块0_WP04_桥接线.md`（符合命名规范、组级包内），`.trae/documents/` 正式镜像由主线程并；不得自行越界写 `.trae/**`。

---

## 2. 冻结接口 A：D2 事件→claim 消费（`u0_anchor_d2.py`）

新增（**不得**另造第二套 header 解析；抽取真相源仍是模块13 `parse_declared_text`）：

```python
def change_from_kernel_event(event: Any) -> dict | None
def observe_kernel_event(event: Any) -> dict | None
def set_wired(wired: bool, *, reason: str = "") -> None
def wire_status() -> dict
```

### 2.1 事件形状（识别面）

| 形状 | 判据 | op 映射 |
|---|---|---|
| 显式 ChangeRecord | `type in {"eureka.change","anchor.change","change.record"}` 且 `data` 为契约记录 | 原样（校验 `op ∈ {add,modify,delete,rename}`） |
| 核工具成功（归一化） | `type == "session.next.tool.success"`，`data.tool` ∈ 写面工具集 | 见下 |
| 核原始 part | `type == "message.part.updated"` ∧ `data.part.type=="tool"` ∧ `state.status=="completed"` | 见下 |
| 文件事件 | `type in {"file.written","file.edited","file.deleted","file.renamed"}` | add/modify/delete/rename |

写面工具集与映射：

| tool | op | bytes |
|---|---|---|
| `write` | 有旧行 → `modify`，无旧行 → `add` | `input.content`（UTF-8）优先 |
| `edit` / `multiedit` / `patch` / `apply_patch` | `modify` | 无全文 bytes → 磁盘重读兜底（`source_state=DEGRADED`） |
| `delete` / `unlink` / `remove` | `delete` | 不读盘；`before_hash` 取自身索引旧行 `body_hash`（**delete before**） |
| `rename` / `move` | `rename` | `input.oldPath`/`from` |

**不变量（冻结）**：
1. `path` 缺失 → `D2-E-PATH`（显式；不静默跳过）。
2. `delete` 无旧行且无 `before_hash` → `D2-E-BEFORE`（显式；**不得**默认删除成功）。
3. `>4KB` → 既有 `oversize_blind` + `blind_spots()`（显式降级，**不得**当 `no_header`）。
4. 事件带 `anchor_id`/`content_oid` → 透传；`anchor_id` 与重抽不一致 → `D2-E-ANCHOR-MISMATCH`。
5. 非文件写事件（text/reasoning/step/permission/...) → 返回 `None`（不是错误，不计数为失败）。
6. **热路径零重读**：`write`/显式 ChangeRecord 带 bytes 时 `counters["disk_reads"]` 不增。

### 2.2 失败关闭（fail-closed）

- `observe_kernel_event` 对**可识别但非法**的事件抛 `D2Error`（`D2-E-*`），由桥捕获并 `note_error`；**不得**吞掉后当成功。
- `wire_status()` 返回 `{wired, disabled, events_seen, ingested, failed, rows, blind, last_error}`。
- `set_wired(False, reason=...)` 后 `wire_status()["wired"]=False`；下游注入必须 fail-closed（§3.3）。
- `EUREKA_ANCHOR_D2=0` → `disabled=True`。

### 2.3 root 解析

`AnchorD2._disk_path` 在 `root is None` 时以项目根（`_PROJECT_ROOT`）解析相对路径（磁盘兜底只在 bytes 缺失时发生，显式 `DEGRADED`）。

---

## 3. 冻结接口 B：注入侧消费 D2 候选行（`u0_hsg_signal.py`）

新增/改造：

```python
def records_from_candidate_rows(rows: Iterable[dict]) -> tuple[dict, ...]
def build_header_segment_from_records(records, *, max_lines=..., include_keys=None) -> dict
def header_context(..., rows_provider: Callable[[], Iterable[dict]] | None = None, ...)
```

### 3.1 行→记录映射（与 `header_records` 同形）

`candidate_rows()` 每行 → 一条记录，字段与既有 `header_records` 对齐：
`key=(path, body_hash, generation)`，`line="scope | anchor_id | status | authority | body_hash[0:12] | path"`。
`authority` 取 `origin`（`declared`）；`generation` 取行内 `generation`。**不得**改写既有 `header_records` 语义。

### 3.2 来源优先级

| 条件 | 来源 | `source` |
|---|---|---|
| D2 wired 且 `candidate_rows()` 非空 | D2（**不扫盘**） | `d2` |
| D2 wired、0 行、`events_seen==0`、`EUREKA_ANCHOR_D2_COLD_FALLBACK!=0` | 既有 FS capture（**显式标注**） | `fs_cold_fallback`（`reason=d2_cold`, `degraded=true`） |
| D2 wired、0 行、已消费过事件 | 空（不扫盘） | `d2`（`reason=d2_empty`, `degraded=true`, `is_confirmed_empty` 语义） |
| D2 未 wired / disabled / 导入失败 | 空，**fail-closed** | `reason=d2_unavailable`, `degraded=true` |

### 3.3 失败关闭

- D2 不可用（wired=False / disabled / 导入异常）时，**不得**静默回退到 FS 并当作正常空集：必须 `degraded=true` + `reason=d2_unavailable`，且 `segment=""`。
- `blind_count>0` → 结果带 `blind_count` 且 `degraded=true`（`>4KB` 显式，不得当"没有锚点"）。
- dedup / 行预算 / remainder 语义沿用既有（不得静默截断：`remainder` 计数保留）。

---

## 4. 冻结接口 C：桥接线（`u0_http_bridge.py`）

1. 惰性导入 `_anchor_d2 = u0_anchor_d2`（失败 → `_anchor_d2=None`，并 `set_wired` 不可用 → 注入 fail-closed）。
2. 把治理消费循环体抽成可测函数：

```python
def _consume_governance_event(event: dict) -> None:
    # feed_kernel_event(event) + _hsg_signal.observe_kernel_event(event)
    # + _anchor_d2.observe_kernel_event(event)   （各自 try/except，不互相阻断）
```

`_governance_consumer_loop` 改为调用 `_consume_governance_event(event)`（行为不变，新增 D2 一路）。
3. 启动时 `_anchor_d2.set_wired(True)`（`EUREKA_ANCHOR_D2=0` → disabled）。
4. `/healthz` **add-only** 增 `anchorD2` 块（`wire_status()`）；观测异常不得使 healthz 变 5xx。

---

## 5. 验收（组级，可机判）

| # | 判据 | 机判 |
|---|---|---|
| **W-1 变更→注入 recall 1.0** | 喂 N 条写事件（bytes 优先）→ `candidate_rows()` ⊇ 期望 anchor 集；`prepare_prompt` 注入段覆盖（shown+remainder == 记录数，无静默丢） | `recall == 1.0`；`processed == Δ` |
| **W-2 delete 消失** | delete 事件后该 path 不在 `candidate_rows()`/注入段 | 集合差为空 |
| **W-3 >4KB 显式** | oversize 事件 → `blind_spots()>0` 且 `header_context` 结果 `degraded=true`/`blind_count>0` | 布尔 |
| **W-4 桥 down 显式失败** | 模拟 D2 不可用（`set_wired(False)` / disabled）→ `header_context` `reason=d2_unavailable` + `degraded=true` + 空段 | 布尔；**不得**静默 FS 正常 |
| **W-5 1e4/1e5** | 计数 1e4 与 1e5 事件，`recall==1.0`，单 case ≤120s | 实测墙值 |
| **W-6 F40** | 全部经 `test_entry_adapter.py`；九件套；`orphans=[]` | 证据 |
| **W-7 红先证** | 每条新增判据 RED（反事实 `AssertionError`）+ GREEN；`non_tautological=true` | 记录 |
| **W-8 器械自检** | 事件数 / 行数 / 注入段数 / 盲区数 >0 且与独立期望一致；否则 `UNDECIDABLE` | 自检块 |
| **W-9 独立核验** | 独立叶复跑 + 复算 + file:line 核对（不采信自述） | 独立报告 |

- **1e6 不跑**（明确）；1e4/1e5 均走事件 bytes 优先，不落盘大量文件。
- 时间墙：case ≤120s / whole ≤300s / step·stall 30s / RSS<1GB / avail≥6144MB；finally 精确清理。
- 通道 B：`BLOCKED(no_dev_live_boundary)`（不得写 PASS）。

---

## 6. 叶契约（`rules-7-a §八`）

### 6.1 Leaf-1（实现 + 通道 A 探针）

```yaml
委派契约:
  角色: "叶（general）；中层=GL-B"
  边界: "写 u0_anchor_d2.py 新增接口 + u0_hsg_signal.py 注入来源 + u0_http_bridge.py 消费/healthz；探针与证据只写 landing/GL_B/WP04/wire/**；禁止改 public/cui/.trae/anchors"
  交付物: "§2/§3/§4 接口实现 + 探针（W-1..W-5）+ F40 证据 + 变更档 + 叶报告"
  消费者: "GL-B 整合；Leaf-2 独立核验；主线程"
  验收: "§5 W-1..W-8 全绿；不动既有 hsg 单测行为（test_u0_hsg_signal.py 不回归）"
  失败回退: "回滚三文件最小改动；保留 partial 证据；不得放宽断言凑绿"
  拓扑依赖: "依赖前波 D2/候选行冻结口径"
  成本窗口: "case ≤120s / whole ≤300s / stall 30s；重活持锁"
```

### 6.2 Leaf-2（独立核验）

```yaml
委派契约:
  角色: "叶（general，独立核验）；不采信 Leaf-1 自述"
  边界: "只写 landing/GL_B/WP04/wire/verify/**；只读产品代码与 Leaf-1 证据"
  交付物: "VERIFY_WP04_WIRE.md（四值 + file:line + 独立复跑 + 红先证复核 + 反事实/消融）"
  消费者: "GL-B 收口；GN-004"
  验收: "独立复跑 W-1..W-5；复算 recall/delete/blind/bridge-down；核对无静默 FS；无 1e6"
  失败回退: "报红 → Leaf-1 同 task_id 续接修复；不得自行改产品代码"
  拓扑依赖: "依赖 Leaf-1 产物"
  成本窗口: "同上"
```

---

## 7. 拓扑复核（`rules-7-b §三`）

| # | 自问 | 回答 |
|---|---|---|
| 1 | 组级语义层是否该建？ | **该建**：D2/注入/桥三面共享同一「事件→候选行→注入」契约；本契约即组级共享产物 |
| 2 | 串并行/深度/宽度/通道最优？ | **是**：Leaf-1→Leaf-2 串行（独立核验必须后置、不共享上下文）；深度 2 层；无并行写面冲突 |
| 3 | 现状/裁决变化是否需调四锚？ | **否**：本波次只落 R-WP04-V6；不改 spec/契约字段 |
| 4 | 资源充足是否最大化进度？ | **是**：1e4/1e5 事件 bytes 优先，单 case <120s；不跑 1e6 |
| 5 | 中层可再分拆？ | **本波次不拆**：实现与探针强耦合（探针即实现自证）；独立核验已外置 Leaf-2 |

---

## 8. 残差（不得写成整体闭合）

| ID | 残差 | 去向 |
|---|---|---|
| R-WP04-V6 | **本波次闭合候选**（桥接线） | 闭合需 Leaf-2 + GL-B 收口 |
| GAP-D1/D2 | CUI 词表映射 / 内容层 reverse 真值 | WP-02/WP-08 |
| GAP-S1 | RDCW 溢出静默丢 | WP-05 |
| F8-G1 | >4KB 无逐条 visibility 字段 | WP-01 s0601 |
| 通道 B | 无 dev live boundary | `BLOCKED(no_dev_live_boundary)` |
| 整体闭合 | GN-004 / 人类 `[V]` 未执行 | 主线程 |
