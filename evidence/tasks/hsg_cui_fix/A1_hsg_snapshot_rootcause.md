# A1 · HSG「锚点星座」`/api/hsg/snapshot anchors=[]` 根因确认（只读）

- 时间：2026-12-08
- 角色：叶（只读根因取证，未改任何产品代码/配置，未 kill/重启任何进程）
- 结论状态：**已证实（架构级冷启动缺口）** — 详见 §4

---

## 1. UI 真正请求哪个 URL（file:line + 请求形态）

| 事实 | 证据 |
|---|---|
| 星座页静态入口 = `./data/real_snapshot.json` | `modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js:41` `const SNAPSHOT_URL = "./data/real_snapshot.json";` |
| 生产 live 端点是 `/api/hsg/snapshot` | `constellation.js:42` `const PROKARYON_URL = "/api/hsg/snapshot";` |
| **只有页面 URL 带 `?source=prokaryon` 才走 live**；否则走静态 | `constellation.js:45-46` `SOURCE_PARAM = URL_PARAMS.get("source"); USE_PROKARYON = SOURCE_PARAM === "prokaryon";` |
| `session_id` 只在**页面 URL**带 `?session_id=` 时透传；否则裸端点 | `constellation.js:47` + `constellation.js:218-221`：`if (!SESSION_PARAM) return PROKARYON_URL; return \`${PROKARYON_URL}?session_id=...\`` |
| live 空态：`anchors.length===0` → 显式标「生产 snapshot 确认空（0）」，**不回退静态** | `constellation.js:252-259` |
| serve.py 透传 query 到桥、原样返回 | `ui/serve.py:514`（保留 query 到产品页）+ `ui/serve.py:536` `if path == "/api/hsg/snapshot": fetch_hsg_snapshot(...)` |
| serve.py 静态 `/api/summary` 读 `ui/data/real_snapshot.json` | `ui/serve.py:69` `SNAPSHOT = MODULE_DIR/"ui"/"data"/"real_snapshot.json"`；`ui/serve.py:545` `/api/summary` |

**产品默认打开哪个**：`ui/react/src/components/HsgEntry.tsx:37` `const REAL_PAGE_URL = 'http://127.0.0.1:8779/'`（**无** `?source=prokaryon`），`:36` 注释「默认静态入口（135）；`?source=prokaryon` 仅供显式 live 诊断，不作默认」。

**⇒ 关键区分**：产品默认的星座页读的是静态 135（`real_snapshot.json`）；空数据出现在**显式 live 诊断路径** `/api/hsg/snapshot`（或任何直接打该端点者）。UI 读取字段：`anchors`（成员）、`relations`、`status`、`coverage`、`confirmed_empty`（`constellation.js:246-261`）。

---

## 2. d2 数据来源结论（谁写、何时写、键控方式）

**链路**：核 `GET /event` SSE → 桥治理消费线程 `_consume_governance_event` → `u0_anchor_d2.observe_kernel_event(event)` → `AnchorD2.apply_change` → 内存 `AnchorIndex`。

- 桥每事件喂 D2：`u0_http_bridge.py:1509-1515` `d2 = _get_anchor_d2(); ... d2.observe_kernel_event(event)`。
- 启动即 `set_wired(True)`：`u0_http_bridge.py:11221-11223`。
- 事件→ChangeRecord 只认**文件写事件**：`u0_anchor_d2.py:1478`（`change_from_kernel_event`）；`prokaryon tool.call/tool.result` 分支 `:1550-1557`；默认 enabled（`prokaryon_tool_enabled` `:1188-1196`，未设 env = 开）。
- **只从「写入事件的字节」里抽 `anchor-header` markdown**（`extract_from_bytes` `:426-447` / `_extract` `:312-423`，头部标记 `HEADER_MARK = b"```anchor-header"` `:53`）。
- 引擎默认 = **进程内内存空索引**：`default_engine()` `:1629-1633` `AnchorD2()`（`AnchorIndex()` 空；无持久索引、无磁盘回填）。
- `candidate_rows()` 只吐 `index` 里累积的行：`:946-967`。
- `is_confirmed_empty()` = `rows==0 and blind==0 and not_ready==0 and timeout==0`：`:997-1003`。

**谁写 / 何时写 / 键控**：
- 写者 = 运行期核产生的**文件写工具事件**（write/edit/patch…），且被写文件内含 ` ```anchor-header ` 块。
- 时机 = **仅在该桥进程生命周期内**、事件流经此桥时。**没有任何启动期冷回填（cold scan）**。
- 键控 = **全局索引，与会话无关**。`hsg_snapshot_payload` 只把 `session_id` 填进响应体，**不用于过滤行**：`u0_http_bridge.py:1263` `session_id = str(params.get("session_id") or "")`，数据源选择 `:1284-1292` 完全不看 session_id。

**⇒ `/api/hsg/snapshot` 的 anchors 与 session_id 无键控关系**。`summary=135` 来自完全独立的**静态离线生成器**：`ui/real_snapshot.py` 扫描三个固定 markdown 语料目录（`real_snapshot.py:194-201`：f701 5 / legacy 86 / h14 44 = 135），走 `extractors.header_declared.extract_declared`，产出 `ui/data/real_snapshot.json`（`generated_at=2026-11-20T10:40:07Z`, `members=135`）。**D2 live 从不读这个静态文件，静态生成器也从不喂 D2。**

---

## 3. 无 query / source=prokaryon / session_id 三种复现

桥（aux HSG 桥）= `http://127.0.0.1:8770`（pid 23324，healthz 200，kernel `23336 up`）；serve=8779（`--bridge-url http://127.0.0.1:8770`）；真实 eureka session id（只读 sqlite `opencode-dev.db` 最新）= `ses_df1bbd8fbffep7BUqNEt0vhamJ`。

复现（PowerShell，只读 GET）：
```powershell
Invoke-WebRequest "http://127.0.0.1:8770/api/hsg/snapshot" -UseBasicParsing
Invoke-WebRequest "http://127.0.0.1:8770/api/hsg/snapshot?source=prokaryon" -UseBasicParsing
Invoke-WebRequest "http://127.0.0.1:8770/api/hsg/snapshot?session_id=ses_df1bbd8fbffep7BUqNEt0vhamJ" -UseBasicParsing
```

实测三态（全部 200，逐字段）：
```
[none]              source=d2 anchors=0 session_id=''                              d2rows=0 confirmed_empty=True index_enabled=False
[source=prokaryon]  source=d2 anchors=0 session_id=''                              d2rows=0 confirmed_empty=True index_enabled=False
[session_id=…]      source=d2 anchors=0 session_id='ses_df1bbd8fbffep7BUqNEt0vhamJ' d2rows=0 confirmed_empty=True index_enabled=False
```
三种输入**结果一致**（session_id 只回显、source 被忽略）。

`GET http://127.0.0.1:8770/healthz` 内 `anchorD2` 关键计数（决定性证据）：
```json
"anchorD2": {"wired": true, "disabled": false, "events_seen": 133, "ingested": 0, "failed": 0,
             "rows": 0, "blind": 0,
             "prokaryon_tool": {"calls": 6, "results": 6, "paired": 0, "change_records": 0,
                                "failed_writes": 0, "unsupported_tools": 6, "replays": 5,
                                "non_write_calls": 0, "degraded": 6, "enabled": true,
                                "last_error": {"code":"D2-E-UNSUPPORTED",
                                               "message":"prokaryon tool 'question' is not a file-write tool"}},
             "index": {"enabled": false, "degraded": false}}
```
判读：**D2 已接线并看到了 133 个事件，但 ingested=0**；本进程窗口内仅 6 次 `question` 工具调用（非写工具），**没有任何 anchor-header 写事件**；`index.enabled=false`（未设 `EUREKA_ANCHOR_INDEX_DIR`，无持久索引，进程重启即清零）。故 rows=0 是**真实「本进程从未收到 anchor-header 写」**，不是读失败。

live session 本应出现的 anchors：135 个锚点全部来自**历史 markdown 语料**（f701/legacy/h14），其 `anchor-header` 文档在本桥进程启动（uptime ≈730s）**之前**就已存在；D2 无启动冷回填 → 本进程不可能看到它们。

---

## 4. 根因判定

**已证实：架构级「HSG live D2 无冷启动数据源」**，不是 session_id 键不匹配，也不是 hsg_signal 推送 bug。

证据链（file:line）：
1. 快照端点只取「持久 index（未启用）→ D2 内存 candidate_rows」：`u0_http_bridge.py:1266-1292`；空+confirmed_empty → 200 `anchors=[]`：`:1330-1354, 1372`。
2. D2 内存引擎启动为空、无冷回填：`u0_anchor_d2.py:1629-1633`（默认 `AnchorD2()` 空 `AnchorIndex`）；桥启动只 `set_wired(True)`+组合 pending/可选 index，**无任何 seed/scan**：`u0_http_bridge.py:11220-11233`。
3. 行仅由「本进程内核写事件且含 anchor-header」累积：`u0_http_bridge.py:1509-1515` → `u0_anchor_d2.py:1478,1550-1557,426-447`。
4. 运行时无写事件：healthz `anchorD2.ingested=0`、`prokaryon_tool.calls=6` 全 `question`（见 §3）。
5. 135 个锚点由**离线静态生成器**扫描固定 markdown 语料得到、与 D2 不相通：`ui/real_snapshot.py:194-201` + `ui/data/real_snapshot.json`（`members=135`, `generated_at=2026-11-20`）；serve.py `/api/summary` 直读该文件 `ui/serve.py:69,545`。
6. 产品默认星轨页读静态 135（不空）：`HsgEntry.tsx:36-37`；空仅出现在显式 `?source=prokaryon` live 诊断路径（`constellation.js:46,252-259`）。

一句话：**`/api/hsg/snapshot` 的 `anchors=[]` = live D2 只有「进程生命周期内的新写」这一条来源，且没有冷启动回填；135 个历史锚点只存在于静态离线产物里，从未进入 D2。**（三选一移除：既非「session_id 键不匹配」，也非「hsg_signal 未推/ Homura 未写」——HSG signal 与 snapshot 行是两套消费面，signal 卡也读 `candidate_rows()`，同样受空索引影响。）

---

## 5. 最小修复落点建议（**不实施**，交 group lead 定夺）

方向：给 live D2 一个**冷启动 seed**（不改 public/、不动 chatbox、可回滚）。按改动面由小到大：

1. **桥启动冷 seed（最小）**：`u0_http_bridge.py:11220-11233`（`set_wired` 之后、`_compose_anchor_runtime` 前后）加一次性、有界冷回填——对既有 anchor-header 文档调用 `u0_anchor_d2.extract_path(...)`（`:450-487`）或 `AnchorD2.apply_change` 语义，把 3 个语料目录（或 `EUREKA_HSG_SCOPE` 映射目录）灌入 `default_engine().index`。需要：①有界（文件数上限、超时、失败跳过记 `blind`/log）；②仅当 `index disabled 且 rows==0` 时执行；③env 开关回退（默认开或由 launcher 显式开）。
2. **持久索引 seed（更稳、可跨重启）**：由 `u0_hsg_standalone`/launcher 设 `EUREKA_ANCHOR_INDEX_DIR` 并在启动时执行一次 `extract_path` 回填，让 `_ANCHOR_INDEX_BACKEND.rows()`（`u0_http_bridge.py:1266-1282`）非空；`hsg_snapshot_payload` 已优先读 index，无需改端点。
3. **serve.py 兜底（仅诊断面）**：`ui/serve.py:536` 在 200+`confirmed_empty=true`+`anchors=[]` 时，可选地把 `real_snapshot.json` 投影为 `hsg-snapshot/v1` 返回（要显式标 `source=static-fallback`，**不得伪装 live**）。**注意**：此改动会让 live 端点回退静态，可能掩盖 D2 缺口，建议只作最后兜底且显式标注。

推荐 **方向 2**（launcher 冷 seed + 持久 index）最贴合「aux 守护在 engage 时拉起、星座真有数据、不塞回 chatbox」的设计意图；方向 1 为不引入新 env 的最小补丁。两者都不碰 `public/`、不改静态生成器、不动核。

---

## 6. 未闭合 / 不确定项

- **未闭合**：无法在本只读窗口证明「某个真实 eureka 会话曾通过核 write 工具写过含 `anchor-header` 的 md 并应被 D2 收到」——本进程窗口 `ingested=0` 且仅 6 次 `question`，故只能证明「本进程无写事件」，不能排除「其它会话/其它桥实例曾写过」。但即便如此，D2 无持久 index（`index.enabled=false`），跨进程/跨重启不保留，也无法解释 `summary=135` 被 live 读到。
- **当前不可判定**：137?「产品用户实际看到的星座是否为空」——默认入口（`HsgEntry.tsx:37` 无 `?source`）读静态 135 应为非空；若现场确为空，需确认现场 iframe URL 是否被改成 `?source=prokaryon`，或 `ui/data/real_snapshot.json` 是否缺失（本机该文件存在、160319B、135 members，`/api/summary` 200）。此项需现场 URL / 文件在场性二选一复核。
- 未下拉任何子节点（叶自闭环，未委派）。
