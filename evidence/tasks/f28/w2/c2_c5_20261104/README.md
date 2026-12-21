# f28 C2 生产消费 + C5-2 reload 持久化复跑叶（2026-11-04，offset 34）

> **性质**：f28「C2 生产消费 + C5-2 reload」补干净叶。
> **前置**：共享桥 8770 = PID 23416（16:26 受控重启的新码，kernelChannel up）；共享核 4096 = PID 25096；人类 Cherry 23333 = PID 26436（仅观测）。
> **边界**：写 `modules/模块0_核适配层/`（C2 生产消费 + 测试）+ `test_reports/f28/w2/c2_c5_20261104/` + `.trae/specs/f28-capability-fusion/`（append-only）+ `.trae/documents/` 变更档 + `OFFSET_REGISTRY` 领用/释放；**未写** `public/`、`opencode/`、`cherry/**`、`useTopic.ts`、`Sessions.tsx`、`current-note.md`、s5 四锚；未重启共享核/桥；未触碰 23333；未 git。
> **不签收 f28、不代人类裁收。**

## 〇、结论速览

| 判据 | 结论 | 关键证据 |
|---|---|---|
| **C2 生产消费**（机制语义 → 生产只读消费者） | **已闭合（本叶 scope，通道 A + 生产路径运行时证明）** | 桥导入即 `validate_semantics()`（fail-closed）+ `GET /api/capability/semantics` 只读投影；`8 passed/1 skipped`，RED 1 failed；新进程生产路径 `200/12 项`；8770 旧码同端点 404（负对照）；篡改投影源 → `AssertionError`。**8770 生效仍需协同重启窗口**（见 §三 / 闸门包 G-C2-8770-1） |
| **C5-2 reload 持久化** | **PASS（四值 PASS）** | offset 34 真机：前置门全 PASS（资源 6528.6MB）；UI fork → 徽标 `fork` + localStorage `fork` → reload 保留（`timeOrigin` 变 / `navType=reload`）→ UI revert → 徽标 `revert` + localStorage `revert` → reload 保留；单案 43.6s |
| **C6 回归（含 C3）** | **PASS（不回退）** | 8770 生产面复跑：C3 compact 无 body → 200 `{"data":true}`、compaction `0→1 / 0→1`（20.7s）；C6 8/8 检查 true（同 key 同 child / 桥删 tombstone / 核删 liveness / revert 同 target / compact 内容边界回放 `1→1→1`，1.4s） |
| **C8-双通道聚合** | 本叶未改判 | C2/C3/C5-2/C6 通过；i18n/typecheck 既有他车道红未在本叶修复 → 不称双通道全绿 |
| **f28 整体** | **仍未闭合、不可签收** | 见 §八 闸门包 |

## 一、环境与前置门

| 项 | 结果 |
|---|---|
| 8770 | owner 23416；`GET /healthz` 200；kernelChannel up |
| 4096 | owner 25096；`GET /api/health` 200 |
| 23333 | owner 26436（仅观测） |
| offset 34 | vite 5207 / cdp 9367 / api 23367；领用前 FREE；`runtime_ports_dev-34.json` 三源一致（bridge 8770 / kernel 4096） |
| 资源 | 启动前 free 14.1GB；C5-2 preflight free 6528.6MB（≥6144）；harness RSS 36.4MB（<1GB）；收尾 free 7045MB |

## 二、C2：`capability_semantics` 最小生产只读消费者

### 2.1 实现（`modules/模块0_核适配层/u0_http_bridge.py`）

1. **导入即消费（fail-closed）**：`from 模块3_控制面闸门 import capability_semantics as _cap_semantics`；模块加载即执行一次 `validate_semantics()`（语义表与 `capability_keys` 不一致 → `AssertionError`，桥拒绝启动）。
2. **只读投影**：`capability_semantics_projection()` 每次调用先对**当前投影源**重新校验，再返回 `semanticVersion / keySource / count / capabilities[12]`（`capability / idempotency / requiresTarget / eurekaSemantic`）。
3. **只读端点**：`GET /api/capability/semantics`（`_handle_capability_semantics`），无写副作用，供 C6 / 观测面消费。
4. 导入期快照 `CAPABILITY_SEMANTICS`（生产消费的直接证据）。

### 2.2 通道 A（过饱和机械化）

- `python -m pytest modules/模块0_核适配层/test_f28_capability_semantics_consumer.py -q` → **8 passed / 1 skipped**（0.38s）。
- RED：`F28_C2_CONSUMER_RED=1` 同命令 → **1 failed（`AssertionError not raised`）**，判据非恒真。
- 既有回归：`test_u0_bridge_f26_f28_routes` / `test_f28_capability_ledger` / `test_f28_route_coverage` / `test_capability_semantics` → 55 passed / 7 skipped / 32 subtests；`test_u0_http_bridge.py` → **71 passed**。

### 2.3 运行时证明（`c2_consumer_live.py`，PASS 1.7s）

| 探针 | 结果 |
|---|---|
| A 新进程导入生产模块 | `semantics_module_loaded=true`；`projection_count=12`；`semantic_version=1.1.0`；`route_present=true` |
| B 新进程生产 HTTP（ephemeral 端口，`create_bridge_server`） | `GET /api/capability/semantics` → **200**，`count=12`；监听 owner = 探针自身 PID（器械自检成立）；用后 `shutdown/close` |
| C 8770 负对照 | 同端点 → **404**（运行中进程为改码前启动，Python 模块已驻留）→ **不是产品红**，是「8770 尚未加载」的事实 |
| D 红先证 | 篡改投影源（缺 `export`）→ `AssertionError`（`缺失=['export']`），guard 有区分力 |

**如实口径**：本轮把 `capability_semantics` 接成**真实生产只读消费者**，并在**新生产进程**上证明其生效；**8770 为改码前进程，不重启不可能加载**（禁止重启共享桥）。故「8770 生效」= **待协同重启窗口**（§4.15），本轮不冒充。

## 三、C5-2：真实 dev-34 UI fork/revert + reload 持久化（PASS）

- 触发链（真实 eureka 回合）：原生 textarea setter + `input` + Enter → 真实模型回合（needle 在 DOM 与核消息双向命中）→ 消息菜单 `fork` → 徽标 + localStorage → `Page.reload` → 保留 → 菜单 `revert` → 徽标 + localStorage → `Page.reload` → 保留。
- **器械自检**：`timeOrigin` 两轮均变化 + `navType=reload`；sentinel needle 在核侧可检索；fork/revert 请求经 CDP `Fetch.requestPaused` 实捕（`POST http://127.0.0.1:8770/api/session/<sid>/fork|revert`，携带 `X-Eureka-Idempotency-Key` / `X-Eureka-Request-Id`）；徽标选择器命中数 >0。
- **四值 = PASS**；单案 43.6s（≤120s），总 43.6s（≤300s）。

| 阶段 | 观察 |
|---|---|
| fork | `[data-eureka-topic-state] = fork`；localStorage `eureka:topic-state:agent-session:<topic> = fork` |
| reload(fork) | `timeOrigin` 变；`navType=reload`；badge=fork；localStorage=fork |
| revert | badge=revert；localStorage=revert |
| reload(revert) | `timeOrigin` 变；`navType=reload`；badge=revert；localStorage=revert |

**技术说明（器械事实）**：消息列表视口 601px，累计多回合后消息菜单触发点/菜单项落于视口外（y≈760–800），OS 级鼠标点击不可达。探针先 `scrollIntoView`，对菜单触发/菜单项采用 **DOM `.click()` 派发**（仍是 React 真实处理器 → 真实桥请求，已由 Fetch 捕获证实）；注入链路仍是真实 textarea + Enter。已登记为 UI 级机测的视口边界事实，不改变行为链判据。

**清理**：unrevert 200；localStorage 实测键清除；核侧删除本轮全部 `F28C52-*` 会话（父 + fork 子，共 5 条，`leftover=0`）；dev-34 按 `dev34_launcher_pid.json` 精确清理（5207/9367/23367 FREE）；共享 owner 前后不变。

## 四、C6（含 C3）回归：PASS

`probe_regression_8770.py`（HTTP-only，8770 生产面；C3 20.7s / C6 1.4s）：

- C3：`POST /api/session/:sid/summarize` 无 body → 200 `{"data": true}`；`summary_assistant 0→1`、`compaction_parts 0→1`。
- C6：同 key ×2 → 同 child；桥删 → 新 child（tombstone）；核直删 → 新 child（liveness）；revert 同 target → 同 `messageID`；compact 同内容边界 ×2 → 200/200 且 `1→1→1`（回放）；canonical 键 `cap.fork:...:ui-<mid>` / `cap.compact:...:content-2-<sha1[:16]>`，无旧 `:session` 键。
- 清理：3 个 child（其中 2 次已删返回 502 = 预期）+ 测试会话删除；owner 不变。

## 五、红先证 / 器械自检汇总

| 项 | 结果 |
|---|---|
| C2 单测 RED | `F28_C2_CONSUMER_RED=1` → 1 failed（判据非恒真） |
| C2 运行时红先证 | 篡改投影源 → `AssertionError` |
| C2 负对照 | 8770 旧码同端点 404（探针可识别「未消费」） |
| C5-2 reload 自检 | `timeOrigin` 变 + `navType=reload`（两轮） |
| C5-2 注入自检 | textarea 注入长度 42；DOM needle true；**核消息 needle true** |
| C5-2 行为自检 | Fetch 实捕 fork/revert 到 8770 且带幂等头；徽标锚命中 |
| C6 自检 | owner 前后不变；同 key 同 child；删后新 child；compact 计数不增 |

## 六、清理与资源

| 项 | 结果 |
|---|---|
| 测试会话/子会话 | F28C52-* 全部删除（核侧 leftover=0） |
| localStorage | 实测键清除 |
| dev-34 | 精确 PID 清理；三端口 FREE；`cleanup_dev34.json` verdict=PASS |
| 共享面 | 8770=23416 / 4096=25096 / 23333=26436 前后不变 |
| 资源 | 峰值 preflight 前 free 14.1GB；C5-2 期间 ≥6.1GB；收尾 7.0GB；harness RSS <40MB |
| 副作用 | 生产账本新增本轮 fork/revert/compact/session.delete 行（生产路径自身行为） |

## 七、历史证据更正（如实登记）

- `test_reports/f28/w1/residual_live_20261104/mdlt_c52.json` 曾被本轮早期一次复跑**覆盖**（脚本 `HERE` 硬编码为 w1 目录，已在本叶副本修正为 w2）。w1 的历史结论（BLOCKED(resource)，free 4543.6MB，未注入）以其 `README.md §五` 原文为准；本轮未篡改历史叙述。

## 八、闸门包（交组级 lead / 人类）

1. **G-C2-8770-1（8770 生效窗口）**：C2 生产消费者已实现并在新生产进程证明；8770（23416）为改码前进程，**需协同重启窗口**（§4.15，影响全支线）后才生效。选项：A 组级排期受控重启 8770 并复跑 `c2_consumer_live.py` 的 B/C 探针；B 接受「生产路径消费成立（新进程证据）+ 8770 待窗口」；C 其他。
2. **G-C2-I4-1（跨模块只读 import）**：新增 `模块0 → 模块3.capability_semantics` 只读 import，与既有 `u0_capability_ledger → capability_keys` 同属 I4/G-C1-1 残余类别。选项：A 归入既有 I4 例外口径；B 后续改注入式/契约面（需 s0601）；C 维持登记。
3. **G-C5-2-1（UI 机测视口事实）**：菜单触发/项在 601px 视口外，探针用 DOM `.click()` 派发（已由 Fetch 捕获证明行为链真实）。选项：A 接受为本工程 UI 机测标准手法（入 §4.13 族册）；B 要求探针改为键盘/滚动后真实鼠标点击；C 其他。
4. **C8 双通道**：本叶未改判 i18n / typecheck 他车道红；不称双通道全绿。
5. **GN-004**：本叶未自宣 f28 闭合、未代签收；建议组级合并本叶证据后发起 GN-004 T3 复审。

## 九、三段交接（rules-5 §二）

- **(1) 工程过程**：读前置与四锚 → C2 实现（桥消费 + 路由 + 测试）→ 单测绿/红两跑 → 运行时四探针 → C6/C3 回归 → offset 34 领用/启动/前置门 → C5-2 MDLT（多轮器械校正，最终 PASS）→ 清理/释放 → 本 README + 四锚 append + 变更档。
- **(2) 交接状态**：**C2 已闭合（本叶 scope；8770 待重启窗口）**；**C5-2 PASS**；**C6/C3 PASS 无回退**；**C8 未改判**；**f28 整体未闭合、不可签收**。
- **(3) 最终结果**：`c2_consumer_live.json` / `mdlt_c52.json` / `preflight.json` / `c3_compact.json` / `c6_fork_tombstone.json` / `run_summary.json` / `cleanup_dev34.json`；代码 = `u0_http_bridge.py` + `test_f28_capability_semantics_consumer.py`；变更档 = `.trae/documents/20261104_模块0_f28C2语义生产消费.md`。

## 十、复算命令

```powershell
# C2 通道 A（绿 / 红）
python -m pytest modules/模块0_核适配层/test_f28_capability_semantics_consumer.py -q
$env:F28_C2_CONSUMER_RED="1"; python -m pytest modules/模块0_核适配层/test_f28_capability_semantics_consumer.py -q
# C2 运行时（A/B/C/D 四探针；无需 dev）
python test_reports/f28/w2/c2_c5_20261104/c2_consumer_live.py
# C3/C6 生产回归（HTTP-only）
python test_reports/f28/w2/c2_c5_20261104/probe_regression_8770.py
# C5-2（需 dev-34 在跑，资源门 ≥6144MB）
python test_reports/f28/w2/c2_c5_20261104/launch_dev34.py
python test_reports/f28/w2/c2_c5_20261104/wait_dev34.py
python test_reports/f28/w2/c2_c5_20261104/mdlt_c52.py
python test_reports/f28/w2/c2_c5_20261104/cleanup_dev34.py
```
