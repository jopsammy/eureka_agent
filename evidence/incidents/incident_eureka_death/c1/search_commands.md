# C1 叶静态检索命令与关键命中

> 只读（grep/read）。以下为得到结论的关键检索与命中（file:line）。
> 排除 `out-offset-*/main/index.js`（打包产物，行超长且非源码）与 phaseC/F_frozen（历史快照）。

## 端点 / 合流

```
# 桥 status / active 共用合流键
u0_http_bridge.py:7099-7127  _handle_session_status  -> _coalesced_read("session-status", ...)  (:7121)
u0_http_bridge.py:8081-8115  _handle_native_active_sessions -> _coalesced_read("session-status", ...) (:8093)
u0_http_bridge.py:10230      _WAIT_TIMEOUT_S = 300.0
u0_http_bridge.py:10271      leader: result = fn()           # 在 handler 线程同步实算
u0_http_bridge.py:10297-10299 follower: ent["event"].wait(300) -> KernelTimeoutError
u0_http_bridge.py:8026-8039  /api/session/{sid}/state -> fetch_session_state (无合流)
u0_http_bridge.py:6782       route: ^/api/session/(?P<sid>[^/]+)/state$ -> _handle_native_session_state
u0_capacity_params.py:84     BRIDGE_MAX_WORKERS = 24
u0_capacity_params.py:93     BRIDGE_LISTEN_BACKLOG = 128
u0_capacity_params.py:158    BRIDGE_READ_COALESCE_TTL_MS = 500
```

## 核侧 O(N) 扇出

```
http_api.py:201-239   _opencode_session_status: 分页 20x200 -> 逐会话 service.state(sid)
router.py:1196-1217   state(): 内存命中 -> shard GET /session/{id}/state timeout=5.0
router.py:1363,1463   durable: fetch_events(limit=5000)
```

## 调用方（/api/session/active）

```
useClusterTerminalFacts.ts:48   V2_FACTS_POLL_INTERVAL_MS = 5_000
useClusterTerminalFacts.ts:49   V2_FACTS_FETCH_TIMEOUT_MS = 5_000
useClusterTerminalFacts.ts:429  getActive = api.getKernelActiveSessions
useClusterTerminalFacts.ts:437,440 inFlight 抑制
useClusterTerminalFacts.ts:443  const active = await withTimeout(getActive(), ...)
useClusterTerminalFacts.ts:450-461 Promise.all(ids.map(getState))   # O(N) 并发 /state
useClusterTerminalFacts.ts:522-524 setInterval(poll, 5000)
EurekaAgentService.ts:5626-5629 getKernelActiveSessions -> /api/session/active (timeout 5000)
EurekaAgentService.ts:5447-5450 KERNEL_SESSION_VIEW_TIMEOUT_MS = 5000
sessionStreamIpc.ts:689         getKernelActiveSessions()
```

## 调用方（/api/session/status）

```
turnConvergenceSentinel.ts:99   POLL_INTERVAL_MS = 5_000
turnConvergenceSentinel.ts:100  PROBE_TIMEOUT_MS = 5_000
turnConvergenceSentinel.ts:132-151 probeKernelBusyFromBridge -> GET /api/session/status
turnConvergenceSentinel.ts:465-474 缺 kernelSessionId 才回退全表
EurekaAgentService.ts:5342-5366 getKernelBusySessionIds -> /api/session/status (?fresh=1)
EurekaAgentService.ts:5377-5384 getKernelBusySessionIdsSingleFlight
EurekaAgentService.ts:5398-5438 getKernelBusySessionIdsCoalesced (120ms TTL + 单飞)
EurekaAgentService.ts:5823      settleTaskChildFromKernelTruth -> getKernelBusySessionIdsSingleFlight
EurekaAgentService.ts:1585      abort preBusy = getKernelBusySessionIdsCoalesced()
idePanelWiring.ts:62            listKernelBusySessionIds: () => getKernelBusySessionIds()  # 无缓存
gateState.ts:483-486            busy 腿 += deps.listKernelBusySessionIds()
sessionStreamIpc.ts:309         getBusyKernelIds: () => getKernelBusySessionIdsCoalesced()
AgentChat.tsx:106               SELF_HEAL_LOOKUP_COOLDOWN_MS = 15_000
AgentChat.tsx:557               getGovernanceChildStatus(...)
AgentChat.tsx:799-802           setInterval(runHygienePass, 15000)
useRunningDelegatedSessions.ts:28,161-163 DELEGATED_AUTHORITY_LOOKUP_COOLDOWN_MS=15000
```

## 集群树 / 子树活动

```
ClusterTreeTrigger.tsx:1443-1456  subtreeActivityApi = agentSessionStream.clusterSubtreeActivity
ClusterTreeTrigger.tsx:1488-1498  Promise.all(subtreeActivityNodeIds.map(...))   # 每节点并发
ClusterTreeTrigger.tsx:1519-1523  setInterval(refresh, 1500) while subroutine active
AgentChat.tsx:441                 setInterval(clusterSubtreeActivity, 2000) (subagent view)
sessionStreamIpc.ts:275           SUBTREE_ACTIVITY_DEADLINE_MS = 4000
sessionStreamIpc.ts:277           KERNEL_SESSION_LIST_TTL_MS = 2000
sessionStreamIpc.ts:307-315       defaultSubtreeActivityDeps (getBusyKernelIds + listKernelSessionsCached)
```

## 错误文案

```
EurekaAgentService.ts:118  KERNEL_HTTP_TIMEOUT_MS = 30000
EurekaAgentService.ts:144  GOVERNANCE_HTTP_TIMEOUT_MS = 5000
EurekaAgentService.ts:582-619 eurekaBridgeRequest
EurekaAgentService.ts:589-592 controller.abort(new DOMException('Eureka kernel request timeout','TimeoutError'))
EurekaAgentService.ts:606-608 HTTP 504 -> 'Kernel returned HTTP {status} ...'
EurekaAgentService.ts:1620-1655 超时前查 /state 终态再决定文案
errorClassifier.ts:217-227 timeout/fetch failed/econnrefused -> 'error.diagnosis.network'
ErrorDiagnosisService.ts:158 'fetch failed' 识别
i18n/locales/zh-cn.json:1906  "network": "无法连接到服务器，请检查网络或代理设置"
```

## 日志证据（只读）

```
modules/模块0_核适配层/data/logs/bridge.log
  - "GET /api/session/active HTTP/1.1" 504   （23:41:27 同秒成片）
  - "GET /api/session/status HTTP/1.1" 504
  - KernelTimeoutError: 只读合流等待超时（300.0s，领导者在途未归）: session-status
    @ 23:46:27 / 23:51:27 / 23:56:27 / 00:06:28（步长 300s）
```
