# D5 P0 静态核验（G20 主进程映射）· run=20261126T041422Z

> 文件：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（EAS，**当前 10231 行**；D-pre 记 10143，行号已漂移，下面按现文件实测）。
> 只读；EAS sha256 = `67CBBC719EC1B36E091F011A62A0B197D412867508FB936F53DFD9A17AA669DA`（核对见终态）。
> 判定：`已具备`（三态映射 + GetHistory 读核真相），无回退。

## 1. TYPE_MAPPERS 三态（`已具备`）

命令：
```powershell
$f="D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\EurekaAgentService.ts"
Select-String -Path $f -Pattern "session\.next\.text\.(started|delta|ended)'\s*:"
```
输出：
```
786: 'session.next.text.delta': mapTextDelta,
787: 'session.next.text.started': mapTextStart,
788: 'session.next.text.ended': mapTextEnd,
```

分发表 `mapToTextStreamPart`（809-815）按 `TYPE_MAPPERS[etype]` 命中；`CONTROL_EVENT_TYPES` 先分流（812）。三键齐、映射函数真实（见 §2）。

## 2. 映射函数真实（`已具备`；mapTextEnd 不带 text = 已知，非缺陷）

命令：
```powershell
Select-String -Path $f -Pattern "function mapText(Start|Delta|End)\("
(Get-Content $f)[597..605]     # mapTextEnd body 598-606
```
输出：
```
573: function mapTextStart(...)   -> type:'text-start', ...(textID?{id})
584: function mapTextDelta(...)   -> type:'text-delta', text:delta, textDelta:delta, ...(messageID/partID)
598: function mapTextEnd(...)     -> type:'text-end', ...(textID?{id}), ...(messageID)   ← 不带 text
```
- `mapTextDelta` 补 `text`+`textDelta`（565-567 契约），故渲染链（ChannelMessageHandler 仅从 `text-delta` 累文；AiSdkToChunkAdapter 取 `chunk.text`）有源。
- **残余（已知）**：`mapTextEnd` 不带 `text`。单条形可见依赖 A3 产的 `delta(全文)`（已满足，见 p1/p2）；若需 `ended.text` 直渲染，属 D5 侧可选补强，非本叶（verify-only）改动。

## 3. GetHistory 现读核真相（`已具备`，未回退）

命令：
```powershell
Select-String -Path $f -Pattern "export async function getAgentSessionHistoryEnvelope|const records = await fetchKernelSessionMessages|status: 'ok', messages: persisted"
Select-String -Path $f -Pattern "export async function fetchKernelSessionMessages|/api/session/\$\{kernelSessionId\}/message"
```
输出：
```
2657: export async function getAgentSessionHistoryEnvelope(sessionId)
2710: const records = await fetchKernelSessionMessages(resolvedKernelSessionId, { onError ... })
2738: return { status: 'ok', messages: persisted, running: lastTurnInFlight }
2463: export async function fetchKernelSessionMessages(...)
2470:   const response = await fetch(`${resolveBridgeBaseUrl()}/api/session/${kernelSessionId}/message`, ...)
```
- GetHistory 每次调用现读核真相（桥 `/api/session/:id/message`），非本地缓存 ⇒ idle 后取即含完整历史。
- 三值信封（ok/confirmed-empty/unavailable）+ `running`（probe busy）在位（2607-2739）。

## 4. 结论
- **G20 映射层（TYPE_MAPPERS 三态）与历史补全能力均 `已具备`，无回退**；D-pre「映射层已实质完成、代码疑似零改动」成立。
- 端到端依赖 A3（durable `part.text*` → `session.next.text.*`）：**A3 已落地**（`u0_http_bridge.py` `_DurableTextMapper` 2914-3072，per-connection 映射 8334/8471-8472）→ 现无阻塞，已由 p1（帧级）+ p2（LIVE）实证。
