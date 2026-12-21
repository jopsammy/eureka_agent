# f28 残余 live 收口叶（2026-11-04，offset 34）

> **性质**：S5 W1 f28「残余 live 收口」执行叶。前置事实：共享桥 8770 于 2026-11-04 16:26 受控重启为**新码 PID 23416**（kernelChannel up）；共享核 4096 = PID 25096；人类 Cherry 23333 = PID 26436（仅观测）。
> **边界**：只写 `test_reports/f28/w1/residual_live_20261104/` + `.trae/specs/f28-capability-fusion/`（append-only）+ `.trae/documents/` 变更档；**未写** `public/`、`opencode/`、`cherry`、`modules/` 生产源码、`useTopic.ts`、`Sessions.tsx`、`current-note.md`、s5 四锚；未 git；未重启共享核/桥；未触碰人类 Cherry 23333。
> **不自宣 f28 闭合、不代人类签收。**

## 〇、结论速览（三值 + 四值）

| 判据 | 三值 | 四值 / 关键证据 |
|---|---|---|
| **C3** 桥层 compact 生产贯通 | **已闭合（生产面；架构残余 G-C1-1）** | 前置门 PASS；`POST /api/session/:sid/summarize` 无 body → **200 `{"data": true}`**；核 compaction `summary_assistant 0→1`、`compaction_parts 0→1`；case 23.9s ≤120s；`c3_compact.json` / `run_summary.json`；残余：`map_error` 仅测试消费、模块0→模块3 import（G-C1-1） |
| **C6** 跨层幂等（新码 8770 生产面） | **已闭合（本叶 scope；O3 / 跨进程残余）** | 同 key 两次 fork → 同一 child `ses_e5a4e5791ffeBvZPh2HJk25TnY`；**桥删 child → 同 key → 新 child**（tombstone）；**核直删 child → 同 key → 新 child**（liveness）；revert 同 target 两次 → 同 `revert.messageID`；unrevert → null；compact 同边界两次 → 200/200 且 compaction 计数 `1→1→1`（回放，无第二条）；compact 键 `cap.compact:<sid>:content-2-5ad100367af56761`（**内容边界键**，非旧 `:session`）；case 1.3s；`c6_fork_tombstone.json`；残余：O3（编辑既有 part 不改 compact 边界）、跨进程 in-flight 未覆盖 |
| **C2** 机制层语义 + 运行时承接 | **未闭合（机制侧达成；语义模块无生产消费者）** | `capability_semantics` 12/12、`SEMANTIC_VERSION=1.1.0`、`validate_semantics` PASS、红先证 `AssertionError`；**运行时：8770 实际加载的是 `capability_keys` + C6 新码（tombstone/liveness/内容边界键均 live），并未加载 `capability_semantics`（静态扫描 production_hits=[]，仅 test 命中）** → 「8770 已加载 capability_semantics」不成立，如实登记 |
| **C5-2** reload 持久化 | **BLOCKED(resource)** | 实现 + 单测已达成（上一批 40 passed + RED）；本轮 offset 34 真机前置门：端口三源/eureka/路由/provider/输入口全 PASS，**资源 free 4543.6MB < 6144MB → BLOCKED(resource)**，**未注入、未 fork/revert/reload**，不报假绿；`mdlt_c52.json` |
| **C8-i18n** | **未闭合（他车道红）** | `i18n:check` exit 1；唯一红点 = `message.subagent` 键序（zh-cn/en-us/zh-tw 各 1 处）；f28 键 `messageMenubar.eureka` / `chat.topics.eureka` 均 `parent_sorted=true`；**未跨车道修**；A/B/C 闸门包保留 |
| **C8-typecheck** | **未闭合（既有基线）** | `typecheck:web` 2 条（`R2C1DetailSafe.r2c1.test.tsx` 的 `clusterIso`）+ `typecheck:node` 1 条（`EurekaAgentService.R9BusContract.test.ts`），均非 f28；f28 文件零错误 |
| **C8-双通道聚合** | **未闭合** | C3/C6 生产面 PASS；C5-2 BLOCKED(resource)；i18n/typecheck 基线未全绿 → 不能称双通道全绿 |
| **C1 / C4 / C5-1 / C5-3 / C7** | 本叶未改判 | 沿用前批结论（C1/C4/C5-1/C5-3 已闭合；C7 当前不可判定 public 半项） |

**f28 整体仍未闭合、不可签收。** 本叶把 **C3 / C6** 从「未闭合（BLOCKED/附带观测）」推进为 **生产面 PASS（8770 新码）**；C2 因语义模块无生产消费者维持未闭合；C5-2 仍受资源门阻塞。

## 一、环境与前置门

| 项 | 结果 |
|---|---|
| 共享桥 8770 | owner **23416**；`GET /healthz` 200；kernelChannel `up`；kernelBaseUrl `http://127.0.0.1:4096` |
| 共享核 4096 | owner **25096**；`GET /api/health` 200 `{"healthy":true}` |
| 人类 Cherry 23333 | owner 26436（仅观测，未触碰） |
| offset 34 | vite 5207 / cdp 9367 / api 23367；领用前 127.0.0.1 三口 FREE；已登记 `test_reports/instances/OFFSET_REGISTRY.md` |
| 8770 新码证据 | 启动 16:26 晚于 `u0_http_bridge.py` 14:41 / `u0_capability_ledger.py` 15:53 修改；运行行为命中 tombstone/liveness/compact 内容边界键（C6） |
| 前置门 | C3/C6 生产探针：实例归属/端口三源/桥核 API/模式/资源 全 PASS（首次 avail 7338.9MB）；C5-2 dev-34：端口三源/agent API/eureka/路由/provider/输入口 PASS，资源 FAIL（4543.6MB） |

> **任务前提更正（如实登记）**：任务书称 8770「已加载 f28 `capability_semantics`」。本叶核实：8770 加载的是 `模块3.capability_keys`（经 `u0_capability_ledger`）与 C6 新码；`capability_semantics` **无任何生产消费者**（production_hits=[]），故该表述不成立。C2 语义仍为机制侧资产。

## 二、C3 生产复跑（PASS）

- 专用会话 `ses_e5a4eb4a7ffeqOBKTdxfj1I16m`；needle `F28RESID-9751`。
- 真实回合完成：assistant 文本含 needle（核消息可检索）；`POST /api/session/:sid/summarize` **无 body** → **200 `{"data": true}`**。
- compaction 前后：`summary_assistant 0→1`，`compaction_parts 0→1`。
- 模式：常规档 → 指挥档（exposed）→ 恢复模块7 默认档。
- 证据：`c3_compact.json`、`preflight.json`、`run_summary.json`；case 23.9s。

## 三、C6 生产复跑（PASS）

| 边 | 结果 |
|---|---|
| 同 key 两次 fork | 200/200 → **同一 child**（`ses_e5a4e5791ffeBvZPh2HJk25TnY`）；账本 fork 行 1 条 |
| 桥删除 child → 同 key | 删除 200；再 fork 200 → **新 child** `ses_e5a4e574affeHv0sIshcD34H30` ≠ 已删 id；账本出现 tombstone |
| 核直删 child（绕过桥）→ 同 key | 删除 200；再 fork 200 → **新 child** `ses_e5a4e5709ffeuxD4GvIbPL1lnu` ≠ 已删 id（liveness 失效后重建） |
| revert 同 target ×2 | 200/200；核 `revert.messageID` 两次一致（`msg_1a5b14bc0001SAWqNY6t7qgUXo`）；unrevert → `revert=null` |
| compact 同边界 ×2 | 200/200 且均 `data=true`；compaction 计数 `1→1→1`（**回放，无第二条**）；case 1.3s |
| canonical 键 | fork：`cap.fork:<sid>:<mid>:ui-<mid>`；compact：`cap.compact:<sid>:content-2-5ad100367af56761`；**旧 `:session` 键不存在** |

**红先证 / 器械自检**：C3 旧路径（核空 body）400 `Missing key ["providerID"]`（历史）；C6 同 key 反事实断言 `assert c1 != c2` → `AssertionError`（历史 PROD 已留证）；本轮器械自检 = 8770/4096/23333 owner 前后不变、needle 核侧可检索、fork child GET 200、账本行与 tombstone 可读、compact 边界键形态机判。

> 清理：三次 child 删除（其中两次对已删 id 返回 502 = 预期，残留校验 `gone=true`）、测试会话删除 200、核侧 404 且不在会话表；mode 恢复；owner 不变；清理四值 PASS。

## 四、C2 机制层语义与运行时承接

`s2_semantics_check.json`：

- `validate_semantics()` PASS；12 能力；分类计数 `natural 3 / convergent 1 / replay 1 / creative 3 / terminal 3 / local 1`；`key_source` 唯一；与 `capability_keys` 的 `set/creative/requires_target` 三项全等。
- 红先证：把 `fork` 从 `creative` 改为 `natural` → `AssertionError`（判据非恒真）。
- 消费扫描：`capability_semantics` **production_hits=[]**，仅 `test_capability_semantics.py` 命中；正控 `capability_keys` 在生产文件 `u0_capability_ledger.py` / `u0_http_bridge.py` / `u0_session_capability_bridge.py` 命中 → 扫描器非空。
- **结论**：C2 机制侧已达成；运行时幂等由 C6 新码 live 承接；但「语义模块被 8770 加载/消费」不成立，C2 整条维持**未闭合**。

## 五、C5-2 reload 持久化（BLOCKED(resource)）

- offset 34 dev 启动成功：vite 5207 / cdp 9367 / api 23367（owner 一致）；`runtime_ports_dev-34.json` 三源一致。
- 前置门（注入前）：端口三源 PASS；agent API `/health` + `/v1/agents` 200；eureka `madokaEnabled=true`（真实 UI 开关，`data-madoka-state=eureka`）；路由 `#/agents`；provider/model/apiKey PASS；输入口 PASS。
- **资源 FAIL**：`free = 4543.6MB < 6144MB`（目标 8192）；harness RSS 36.0MB < 1GB。
- 判定：**BLOCKED(resource)**；**未注入、未触发 fork/revert/reload**，不报假成功。
- 实现与单测（上一批 `c45_20261104/`）：`useTopicState.ts` 缓存读取 + `useMessageOperations.ts` 写/清标记；4 个 f28 测试文件 **40 passed**，`F28_C5_PERSIST_RED=1` → 1 failed（判据非恒真）。
- **「reload 后 Redux 丢失是否保留」= 未观测（BLOCKED）**：因资源门未过，未执行 reload，不能以单测代替真机结论。单测仅覆盖「清空 messages store 后 selector 回落 localStorage」的实现路径；真机行为仍待复跑。
- 资源结构说明：dev-34 启动前 free 7338.9MB，启动后 4543.6MB（dev 树约 2.8–3.3GB）；清理后 free 7881.9MB。在当前并行负载下，任何等价 dev 实例启动后都会把 free 压回 6144 以下——这不是本叶可控的产品问题，需等待整机资源窗。
- 修复/复跑建议：待 `free ≥6144MB`（目标 ≥8192）窗口，运行
  `python test_reports/f28/w1/residual_live_20261104/mdlt_c52.py`（内建单案 ≤120s、四值、无 dev 重启；需 dev-34 在跑）。
- 已知边界（沿用）：localStorage 是 **UI 投影缓存**，非第二套能力实现；topic 删除不主动回收缓存；UI 外 unrevert 不会自动对账。

## 六、C8 i18n / typecheck / 双通道

### 6.1 i18n（复核）

- `python run_pnpm.py run i18n:check` → **exit 1**（`i18n_check_rerun.txt`）。
- 唯一乱序对象三语言均 = `message.subagent`（`cancelled` 在 `anchorPath` 前）；f28 键：`messageMenubar.eureka`（index 0，parent_sorted）、`chat.topics.eureka`（index 5，parent_sorted）。
- **未跨车道修**；闸门包（沿用）：**A** 授权 f28 机械排序（零值变更补丁已备未应用）/ **B** 转 f8·W1-β / **C** 登记残余。

### 6.2 typecheck（复核）

- `typecheck:web` exit 2：2 条，均在 `R2C1DetailSafe.r2c1.test.tsx`（`clusterIso` 无 `ISO_DEPTH_FACTOR` / `ISO_SLOT_FACTOR`）。
- `typecheck:node` exit 2：1 条，`EurekaAgentService.R9BusContract.test.ts:140`（`service.invoke` unknown）。
- 均为既有基线，非 f28；f28 本批文件不在错误行。

### 6.3 双通道聚合（本叶增量）

| 层 | 通道 A | 通道 B | 结论 |
|---|---|---|---|
| 机制 | `test_capability_semantics` 26 passed/2 skipped；RED 2 failed (rc=1) | 语义无生产消费者（静态机判） | 机制侧绿，运行时未加载 |
| 桥 | `test_f28_*` 5 文件 64 passed/8 skipped/67 subtests；RED 7 failed (rc=1) | **8770 新码 live：C3 compact 200 + C6 tombstone/liveness/内容边界键** | **生产面 PASS** |
| 渲染 | C45 40 passed（历史） | C5-2 **BLOCKED(resource)** | 未闭合 |
| 核 | `opencode/**` 零改动（历史弱闭合） | needle 核侧可检索 | 零改动维持 |

## 七、红先证 / 器械自检

| 项 | 结果 |
|---|---|
| C2 语义红先证 | `fork creative→natural` → `AssertionError`；pytest `F28_SEMANTICS_RED=1` → 2 failed / rc=1 |
| C6 单元红先证 | `F28_CLEAN_RED=1` / `F28_WP5_RED_FIRST=1` / `F28_ROUTE_RED=1` → 7 failed / rc=1（含 tombstone、边界不稳定、旁路 handler） |
| C6 live 反事实 | 历史 PROD 已证 `assert c1 != c2` → `AssertionError`；本轮同 key 同 child + 删后新 child 双跑对照 |
| C5-2 器械自检 | CDP 连接 OK、页面 URL `http://127.0.0.1:5207/`、eureka 锚命中、端口三源一致、harness RSS 36MB；**观测动作（注入/reload）未发生 → 不得报红/绿** |
| C5-2 四值 | 前置资源 FAIL → **BLOCKED(resource)**；不写成产品红/绿 |

## 八、清理与资源

| 项 | 结果 |
|---|---|
| C3/C6 测试会话与 child | 全部删除；核侧 404 且不在会话表；无残留 |
| 模式 | 恢复模块7 默认档（常规档） |
| 共享面 owner | 8770=23416 / 4096=25096 / 23333=26436 前后不变 |
| dev-34 | 见 `cleanup_dev34.json`（精确 PID，不 `/T`、不按名）；5207/9367/23367 释放 |
| 资源 | C3/C6 探针 preflight avail 7338.9MB；C5-2 注入前 4543.6MB（<6144 → BLOCKED） |
| 副作用 | 默认 `capability_ledger.jsonl` 新增本轮 fork/compact/tombstone/session.delete 行（生产路径自身行为）；测试会话父/子已删 |

## 九、闸门包（交组级 lead / 人类）

1. **G-C2-1（语义生产消费者）**：`capability_semantics` 仍无生产消费者。选项：A 接受「机制侧定义 + C6 运行时承接」口径并闭合 C2（需人类/组级裁）；B 在桥/编排增加只读消费点（新写面，需授权）；C 维持未闭合。
2. **G-C5-1（资源窗）**：C5-2 真机 reload 需 `free ≥6144MB`（目标 8192）窗口；当前 4543.6MB → BLOCKED(resource)。非产品红。复跑命令已给。
3. **G-C8-1（i18n 他车道）**：A 授权 f28 机械排序 `message.subagent`（零值变更，补丁在 `c7c8_20261104/message_subagent_sort.patch`，未应用）/ B 转 f8·W1-β / C 登记残余。
4. **G-C1-1 / I4（待裁）**：模块0 → 模块3 `capability_keys` 直接 import 仍在；选项 A 人类/Geass 例外 / B 改 public 契约或注入式（s0601）/ C 维持未闭合。
5. **GN-004**：本叶未自宣闭合、未代签收；建议组级在合并本叶证据后发起 GN-004 T3 复审。
6. **任务前提更正**：8770 未加载 `capability_semantics`（无生产消费者）；已加载 `capability_keys` + C6 新码。请组级同步口径。

## 十、三段交接（rules-5 §二）

- **(1) 工程过程**：读必读材料与四锚 → 确认 8770/4096/23333 owner 与端口 → C3/C6 新码生产探针（每案 ≤120s）→ C2 语义校验 + 消费扫描 → offset 34 dev 启动 → C5-2 前置门（资源 FAIL）→ i18n/typecheck 复核 → 本 README + 四锚 append + 变更档。
- **(2) 交接状态**：**C3 / C6 生产面已闭合（8770 新码）**；**C2 未闭合（机制侧达成；语义模块无生产消费者）**；**C5-2 BLOCKED(resource)**；**C8 未闭合（i18n 他车道 / typecheck 基线）**；f28 整体**未闭合、不可签收**。
- **(3) 最终结果**：证据 `preflight.json` / `c3_compact.json` / `c6_fork_tombstone.json` / `c2_semantics_check.json` / `mdlt_c52.json` / `i18n_check_rerun.txt` / `typecheck_*_rerun.txt` / `pytest_c2_*` / `pytest_c6_*` / `ledger_snapshot.jsonl` / `cleanup_dev34.json`；共享面未重启、owner 不变。

## 十一、复算命令

```powershell
# C3/C6 生产面（HTTP-only；需 8770=23416 / 4096=25096）
python test_reports/f28/w1/residual_live_20261104/probe_new_8770.py
# C2 语义 + 消费扫描
python test_reports/f28/w1/residual_live_20261104/check_c2_semantics.py
# C5-2（需 dev-34 在跑；资源门 ≥6144MB）
python test_reports/f28/w1/residual_live_20261104/mdlt_c52.py
# 通道 A
python -m pytest modules/模块3_控制面闸门/test_capability_semantics.py -q
python -m pytest modules/模块0_核适配层/test_f28_capability_ledger.py modules/模块0_核适配层/test_f28_cross_layer_idempotency.py modules/模块0_核适配层/test_f28_route_coverage.py modules/模块0_核适配层/test_u0_session_capability_bridge.py modules/模块0_核适配层/test_u0_bridge_f26_f28_routes.py -q
# C8
python run_pnpm.py run i18n:check
python run_pnpm.py run typecheck:web
python run_pnpm.py run typecheck:node
```
