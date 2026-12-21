---
timestamp: "2026-11-18 15:20:00"
issue_id: "模块0-20261118-09"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/r15/_harness/e5/trace_sidecar.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5/test_r15_sidecar_whitelist.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
affected_modules: ["模块0", "测试器械（test_reports/r15，非产品代码）"]
---

# R15 W1-E8 · 采集器 terminal 白名单修复（D-T1 器械缺陷）

> 叶：`R15 W1-E8`（R15 中层派发）。**这是观测缺陷（D-T1），不是产品根因**。
> 写面：仅 `test_reports/r15/_harness/e5/trace_sidecar.py`（E5 副本）+ 新增单测 + 本档 + `test_reports/r15/w1/e8/**`。
> **未改** `test_reports/f34/**`、`public/**`、产品代码、`modules/**`、`.trae/specs/**`、`current-note.md`；未起 dev、未跑 live、未重启共享面、未 kill 进程。

---

## 第一章：问题分析

### 1.1 问题现象

E5b 取证（`20261118_模块0_terminal投递缺口取证.md` §1.4）已登记：`trace_sidecar.py` 的 SSE 采集器只落盘白名单 `type` 或带 `data.status ∈ {busy,idle,retry}` 的帧。桥的 compat 回合终态帧形状是 `session.idle` + `source_type="session.terminal"` + additive `terminal`（`u0_http_bridge.py:3581-3612 _bp3_compat_idle_frame`），**该帧没有 `data.status`**：

- 不进 `typ == "session.status" or status in (...)` 分支（`status` 为 `None`）；
- 也不在 `elif typ in ("server.connected", "session.created", "session.terminal")` 白名单（`type` 是 `session.idle`）；
- ⇒ **被静默丢弃**，`sse.jsonl` 里「terminal-bearing idle = 0」不可作为产品结论。

后果：用 `sse.jsonl` 判「桥是否送达 terminal」会得到恒 0 的假空（`D-T1` 判据盲区 / `D-T2` 器械缺观测面），后续复验无法区分「桥丢了」与「采集器没记」。

### 1.2 影响范围

- 只影响测试器械的 SSE 证据面：`sse.jsonl` / `meta.sse_status_frames` / 下游 `analyze_e5.py`（其 `idle_terminal` 行）。
- 不影响产品链路、不影响 dev/kernel/bridge 运行、不改 `sse.jsonl` 既有行口径（只新增 terminal 行的 additive 字段）。

### 1.3 根因分析

`test_reports/r15/_harness/e5/trace_sidecar.py:150-161`（修复前原文）：

```python
frames += 1
typ = d.get("type")
inner = d.get("data") if isinstance(d.get("data"), dict) else {}
sid = inner.get("sessionID") or inner.get("session_id") or inner.get("id")
status = inner.get("status")
if typ == "session.status" or status in ("busy", "idle", "retry"):
    status_frames += 1
    w.w({"t": now_ms(), "kind": "sse", "type": typ,
         "sid": sid, "status": status})
elif typ in ("server.connected", "session.created", "session.terminal"):
    w.w({"t": now_ms(), "kind": "sse", "type": typ, "sid": sid,
         "status": status})
```

- 必落（按 type）：`server.connected` / `session.created` / `session.terminal`。
- 必落（按 status）：`type == "session.status"`，或 `data.status ∈ {busy,idle,retry}`（任意 type）。
- 取值口径：`type` 取**顶层**；`status` / `sid` 只取 **`data`**（`inner`），不回退顶层。
- **作者意图推断（不判为产品缺陷）**：这是独立第二证据源，只关心 busy/idle 状态旁路与连接/创建/原生终态锚点；其余帧（`message.part.*`、`session.updated` 等）在 120s 窗口内体量巨大，全量落盘会污染证据并放大盘/内存压力。**窄白名单是防落盘膨胀的有意设计**，缺陷仅在于漏了 `session.terminal` 被映射成 compat `session.idle` 后这一形态。
- 权威语义参照（不改产品代码，仅对齐判据）：`u0_http_bridge.py:3651-3670 _bp3_is_terminal_bearing` 的 terminal-bearing 判定 = `type=="session.terminal"` 或 `type=="session.idle"` 且（`source_type=="session.terminal"` 或 帧级 `terminal` dict 或 `data.terminal` dict）。

---

## 第二章：修复方案

### 2.1 方案描述（选中 A）

- **A（选中）**：在白名单判定中**只加 terminal-bearing 分支**，判据对齐桥的 `_bp3_is_terminal_bearing`：满足任一即落盘——`source_type=="session.terminal"` / 帧级或 `data` 的 `terminal` 非空 dict / `terminal_reason`、`terminal_event_id`、`terminal_seq` 任一存在于顶层或 `data`；其余行为（按 type / 按 status 两条既有分支、`sid` 取值、计数、有界性）**逐字不变**。
- 为可测性做**行为保持提取**：`sse_frame_decision(frame)`（纯判定 + 记录构造）与 `handle_sse_payload(payload, w, counters)`（解析 + 判定 + 写盘 + 计数）。`sse_reader` 只改调用点，抓取/重连/超时/截止/stall/资源断言不变。

### 2.2 替代方案与否决理由

- **B 全量落盘**：否决。窗口内 `message.part.*` 体量足以破坏有界性（§C 验收），且违背作者意图。
- **C 只放宽到 `type == "session.idle"` 全收**：否决。等价于把「无载荷 idle」也收进来，无法区分 terminal-bearing 与普通 idle，验收 B 不成立。
- **D 只加 `source_type=="session.terminal"`**：不足。核 compat envelope（`{id,type,properties}`）与部分生产者不带 `source_type`，仅靠 terminal 字段亦可识别（验收 A 明列），故按 A 的多判据实现。

### 2.3 风险评估

- 落盘量：terminal 每 run 至多 1 帧（exactly-once），增量可忽略；`terminal` 对象为定长字段集（`_BP3_COMPAT_TERMINAL_REQUIRED` + 少数可选），不引入无界缓冲。
- 证据兼容：既有行字段（`t/kind/type/sid/status`）不变；terminal 行仅 additive 增补 `source_type` / `terminal_reason` / `terminal_event_id` / `terminal_seq` / `terminal`（裁剪为关键字段）。`analyze_e5.py` 只读 `type/sid/status`，不受影响。
- 误收风险：`terminal_reason=None` 不计「存在」（避免桥兼容层显式置空的普通 idle 被误收）。

---

## 第三章：实现步骤

- [x] S1 行为保持提取：新增 `_sse_status_values` / `sse_terminal_payload` / `sse_frame_decision` / `handle_sse_payload`，`sse_reader` 改为调用（此时**不加** terminal 判据）。
- [x] S2 RED：经 F40 适配器跑新增单测，terminal-bearing idle 三例 `AssertionError`（被丢），对照组（白名单 / 普通 idle / 无扩张）全绿 ⇒ 判据非恒真、红来自目标缺陷。
- [x] S3 修复：`sse_frame_decision` 在既有两条分支之后加 terminal-bearing 分支（对齐 `_bp3_is_terminal_bearing`）。
- [x] S4 GREEN：同一 fixture 复跑全绿（含 A/B/C/D 四组断言 + 器械自检）。
- [x] S5 回归：E5 采集口径其它单测（若有）同跑；本仓无既有 sidecar 单测（见 §4.3）。

---

## 第四章：预期效果与验证

### 4.1 验证方式

- 通道 A：`test_reports/r15/_harness/e5/test_r15_sidecar_whitelist.py`，经 `test_reports/_harness/test_entry_adapter.py` 运行（唯一入口）。
- 判据：A 保留 terminal-bearing idle（5 种载体逐项）；B 既有白名单逐项照旧、普通 idle / 空 `terminal` 仍丢、非白名单 type 不扩张；C `sse_reader` 有界参数未改（代码对照）；D 红先证两跑 + 对照；器械自检：过滤函数调用计数 == fixture 帧数且 >0。
- 通道 B（MDLT）：本叶**不做**（禁起 dev / 禁 live）。下次 E5 live 重跑时，`sse.jsonl` 应出现 `type=session.idle` 且带 `terminal_*` 的行。

### 4.2 回滚方案

删除 `sse_frame_decision` 中 terminal-bearing 分支（纯加法，回退到 S1 行为保持态）；或整文件还原 `trace_sidecar.py` 旧版（E5 副本，无产品依赖）。

### 4.3 实施结果

- **结论：已闭合（通道 A）**。RED/GREEN 两跑（同一最终 fixture）+ 消融（修复分支为唯一变因）+ 器械自检齐备。

**改动行段（修复后，file:line）**

- `trace_sidecar.py:41-43`：`SSE_ALWAYS_TYPES` / `SSE_STATUS_VALUES`（提取自原内联常量）+ `SSE_TERMINAL_KEYS` / `SSE_TERMINAL_ECHO_KEYS`。
- `trace_sidecar.py:46-98`（新增）：`_sse_field`（顶层优先、`data` 回退）+ `sse_terminal_payload`（terminal-bearing 判定与紧凑证据）。
- `trace_sidecar.py:101-127`：`sse_frame_decision` —— 原三分支语义逐字保留，新增 `"terminal"` 分支（`:123-126`）。
- `trace_sidecar.py:130-149`（新增）：`handle_sse_payload`（解析 / 判定 / 写盘 / 计数；`bad_json` 路径保持）。
- `trace_sidecar.py:230-264`：`sse_reader` 仅改调用点（`:255`）与 meta 计数（`:262-264`）；抓取 / 重连 / `timeout=60` / 截止 / stall / 资源断言未改。
- 原过滤块 `trace_sidecar.py:150-161`（旧行号）已由上述函数取代。

**测试结果**

| 项 | 结果 |
|---|---|
| RED（终端终态全丢） | `FAIL` exit 1，wall 0.551s；`{"ok": false, "tests": 5, "failures": 3, "errors": 0}`；`AssertionError: 5 != 0 ... dropped 5` / `1 != 0 ... got 0` / `13 != 8 ... kept 8 != expected 13`；对照 2 用例 `ok`（判据非恒真） |
| GREEN（修复后） | `PASS` exit 0，wall 0.544s；`{"ok": true, "tests": 5, "failures": 0, "errors": 0}` |
| 消融 | 关闭 `"terminal"` 分支 → RED 重现；恢复后文件 SHA256 与消融前备份逐字一致（`708C3FDA…52B8`）；终态（仅补一行 docstring）`3B0AC66D…DFF6` |
| 器械自检 | `sse_frame_decision` 调用数 18 == fixture 帧数 18（>0）；`counters["frames"]=18`；GREEN 保留 13 条；`bad_json` 不计数 |
| 回归 | E5 采集口径**无其它既有单测**；`py_compile` 两文件 ok；`trace_sidecar.py --help` 正常；`run_e5.py` 仅子进程调用，`analyze_e5.py` 只读 `type/sid/status` |

**证据**

- `test_reports/r15/w1/e8/README.md`（索引）、`red/RED.md`、`green/GREEN.md`、`ablation/README.md`、`cleanup.json`。
- F40 全量证据：`test_reports/r15/w1/e8/f40/red/**`、`f40/green/**`（含 6 值状态、time_wall、preflight、resources、orphans）。

**经验教训（D-Tn 登记）**

- `D-T1`：本缺陷本身即判据盲区——「白名单按 status 判」漏掉「terminal 载荷但无 status」的合法帧；修法不是放宽到全量，而是**补一条与生产端 `_bp3_is_terminal_bearing` 同构的判据**。
- `D-T3`：首版 fixture 的 `only_frame_terminal` 缺 `data.sessionID`，导致 GREEN 首跑报 sid 断言失败；已修 fixture 并重跑（不是放宽断言）。
- `D-T2`（轻）：证据编码——断言消息含中文时，子进程 stderr 按控制台编码落盘成乱码；改为 ASCII 断言消息 + `PYTHONIOENCODING=utf-8`。

**残余 / 边界**

- 本叶只修采集面；「桥侧 TX-MAP 静默降级」仍按 E5b 方案 A/B/C 由另叶/人类裁决。
- `sid` 仍只从 `data` 取（未改口径）；若未来出现只在顶层带 `sessionID` 的 terminal 帧，`sid` 会为 `null` 但帧仍保留（落盘优先于元数据完整，且不扩大改动面）。

---

## 三段交接

- **(1) 工程过程**：读 E5b 缺陷登记与 `u0_http_bridge.py` terminal 语义 → 行为保持提取（S1）→ F40 跑 RED（S2）→ 加 terminal-bearing 分支（S3）→ 消融复红 + F40 GREEN（S4）→ 回归与冒烟（S5）。
- **(2) 交接状态**：**已闭合（通道 A）**；通道 B（MDLT）按委派契约不在本叶范围，留待 E5 live 重跑（判据：`sse.jsonl` 出现带 `terminal_*` 的 `session.idle` 行）。
- **(3) 最终结果**：`trace_sidecar.py` 白名单已覆盖 terminal-bearing `session.idle`，既有行为不变；RED 3 failures / GREEN 5-5 PASS（同一 fixture，F40 唯一入口）；证据 = `test_reports/r15/w1/e8/`。
