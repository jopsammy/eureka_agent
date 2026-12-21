# D5（G20 主进程消费 / F702 面-B ④）· verdict — **待独立复核**

> 叶：verify-only。**判定 owner ≠ 实现者 → 整体 `待独立复核`（非产品 PASS 声明）。**
> run = `20261126T041422Z`；证据目录 = `test_reports/f702/d/d5/run-20261126T041422Z/`。
> 判据来源 = 面 `face-checklist` §二 D5 行 + face-topology §三 D5（`TYPE_MAPPERS 识别 / store≠unknown / H1/H2 可采`）+ 任务书 m1–m5。
> 写面 = **仅新增 3 个测试资产**（见 §六）；EAS 产品文件 **0 改动**（sha256 前后一致）；不改 `modules/**` / `public/**` / R15 冻结区。

## 一、静态核验（`已具备`，可复算 → p0/static_forensics.md）
- TYPE_MAPPERS 三态齐：`786 delta / 787 started / 788 ended`（当前文件 10231 行，行号较 D-pre 漂移）。
- 映射函数真实：`mapTextStart:573 / mapTextDelta:584 / mapTextEnd:598`（`mapTextDelta` 补 `text`+`textDelta`）。
- GetHistory 现读核真相：`getAgentSessionHistoryEnvelope:2657` → `fetchKernelSessionMessages:2463` → 桥 `/api/session/:id/message`（2470）；三值信封 + `running`（2738）未回退。

## 二、m1–m5 四值（区分「帧级」与「live」）

| 判据 | 帧级 | LIVE | 证据 |
|---|---|---|---|
| **m1** TYPE_MAPPERS 三态识别 | **PASS** | **PASS** | 帧：`p1_frames/green_mapped_vitest.txt`（5 passed）；RED：`red_raw_vitest.txt`（4 failed，缺陷复现）。live：`p2_live/green_live_mapping_vitest.txt`（2 passed，真核帧 started/delta/ended） |
| **m2** 文本非空可达 | **PASS** | **PASS** | 帧：累文=="Hello"/"FullText"；live：真模型 `EUREKA-D5-OK` 经 A3→EAS 累文非空（`live_frames.json.joined_delta_text`）。`.message-assistant` 内容非空的等价机判 = store MAIN_TEXT 块含正文（见 m3） |
| **m3** store 归类 ≠ unknown | **PASS** | **PASS** | `green_store_renderer.txt`（帧）/ `green_live_store_renderer.txt`（live）：真 `setupChannelStream`→`AiSdkToChunkAdapter`→`BlockManager`→redux，assistant 块 **MAIN_TEXT**、无 `unknown` 型块携带正文 |
| **m4** H1/H2 所需字段可采 | **PASS** | **PASS** | text-start `id=textID(prt_)`、`messageID(msg_)`；text-end `id==start.id`；delta `partID/messageID`（帧 `green_mapped`、live `green_live_mapping`）。**注**：H1/H2 的**时间戳数值**由 AiSdkToChunkAdapter `time_first_token_millsec/time_completion_millsec` 运行期计算，帧级仅证「身份字段可采」；真实时序数值属 live 观测量，本叶未取（见 §五残余） |
| **m5** 无重复渲染（同 part 不双发） | **PASS** | **PASS** | 同 part `text-start/text-end` 各恰 1（帧 m5、live 身份用例）；A3 侧双形互斥由 A3 c3 已证（`a/a3/.../green.json`） |

> 判定纪律：帧级与 live **分别标注**；live 为「真核→真桥 A3→真 EAS→真 store」事件流等价证据（任务书允许「EAS 产出→事件流→渲染/store」），**未以帧级冒充 live**。

## 三、LIVE（人类 2026-11-26 批准 live 窗口）= **PASS**
- 隔离栈：**专用 prokaryon 核 23446 + 专用桥 8786**（无 Electron/vite/cdp/api；offset 13 领用登记，避开 1–10 保留段）。
- 真模型（`deepseek:deepseek-flash`，密钥只读注入，不打印/落盘）提示词「只回复 EUREKA-D5-OK」→ 核产 durable `part.text*` → 桥 A3 → 桥 SSE 收 `session.next.text.{started,delta,ended}`（真核 part id `prt_…`/`msg_…`），文本 `EUREKA-D5-OK`。
- 证据：`p2_live/live_frames.json`（3 文本帧 + 13 总帧，`raw_part_text_count=1`）、`p2_live/live_summary.json`（`verdict=PASS, marker_present=true`）、`p2_live/cleanup.json`。
- 资源/清场：avail 14801MB（≥6144）；kernel≈轻量 python + bridge≈轻量；cleanup=桥 `--stop`(rc=0，guardKilled+bridgeKilled) + kernel 精确 `taskkill /PID 4032 /T /F`；**23446/8786 释放且 FREE**；**共享 23336/8770/8779/4096 + f42 offset11 + 人类 Cherry 23333 全未触碰**（前后均无监听）。

## 四、红先证（两跑，真实 EAS，不改产品）
- RED（`p1_frames/red_raw_vitest.txt`，A3 前原始 `part.text*`）：**4 failed / 1 passed** — `expected [] to include 'text-start'` 等，G20 缺陷可复现、非恒真。
- GREEN（`p1_frames/green_mapped_vitest.txt`，A3 映射后）：**5 passed**。
- 详见 `p1_frames/red_first.md`。

## 五、残余 / 未闭合
- **`ended.text` 直渲染**：`mapTextEnd` 不带 text；单条形可见依赖 A3 `delta(全文)`（已满足）。若未来要求 `ended.text` 直渲染需 D5 侧补 —— 本叶 verify-only 未改（避免与 relay 双发抑制冲突；见 D-pre §6）。
- **H1/H2 时间戳数值**：帧级仅证身份字段可采；真实首可见/终态**时序数值**需在渲染层 adapter metrics 处采集，本叶 LIVE 走事件流等价（未起 Electron/CDP），未取数值 —— 建议面-D/后续 live 补（不影响 D5 映射可达结论）。
- **A4 delta 分类**：`DELTA_EVENT_TYPES` 仅 `text.delta/reasoning.delta`；更多 delta 名分类属 A4（不在本叶）。本叶只证 A3 产的 `session.next.text.*` 可达。
- **正式机测入口**：adapter 对 vitest main/renderer（boot RSS 常 >1GB 默认门，同 D2）与专用 live python 栈**不适用** → `UNDECIDABLE(entry_not_applicable)` + 原始输出（各 `.txt` / `live_summary.json`）。**不写 adapter PASS。**

## 六、是否做改动（**默认零改动** 已满足）
- EAS：**0 改动**（SHA256 PRE=POST=`67CBBC719EC1B36E091F011A62A0B197D412867508FB936F53DFD9A17AA669DA`）。
- 仅新增**测试资产**（不改产品语义；D2 同例）：
  - `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.d5FrameMapping.test.ts`
  - `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.d5LiveMapping.test.ts`
  - `cherry-studio-v1.9/src/renderer/src/store/thunk/__tests__/d5FrameStore.test.ts`
- 未触碰 R15 冻结区（mirror/stop-fresh/120ms TTL）与 `modules/**`/`public/**`。

## 七、结论（不夸大）
- **映射层静态 + 帧级 + live 事件流等价 = 全绿（m1–m5）**；D5 端到端「新核 UI 文本可达」在 A3 落地后 **已实证可达**。
- **整体 `待独立复核`**（判定 owner ≠ 实现者）；H1/H2 时序数值与 Electron DOM 实渲染未取（等价链已过，非阻塞）。
