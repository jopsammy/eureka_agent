/**
 * IDE 面板类型投影（S4.5 T14.5 从 cherry packages/shared/agents/types.ts 迁出）。
 *
 * 权威 = public/schema/ide_panel/*.schema.json @1.0.0（2026-09-02 冻结，schema 落位
 * 裁决 B 方案）；本文件 IdePanel* 类型为编译期投影，漂移由 cherry 侧
 * idePanelContract.test（ajv 双向断言）拦截——契约变更走 s0601，不直接改本文件。
 *
 * 迁移范围裁决（登记于变更文档 20260903_模块8_IDE协同面资产收敛.md 实施记录）：
 * T14.5 任务字面口径为「Batch 2 投影迁移 13 新类型」，但 C1 段 6 类型（FileStat /
 * ReadFileResult / TreeNode / ListTreeResult / SaveFileResult / FsEventFrame）与
 * Batch 2 段 13 类型同属 ide_panel 契约 1.0.0 的 TS 投影、同权威同变更流，且迁出
 * 组件（IdeFileTree/hostApi 等）直接消费 C1 类型——拆分搬迁会造成投影双源。
 * 故 19 类型整体迁出；types.ts 其余内容（U6/治理回传/通道安全等核侧共享面）
 * 属 V7 锁死登记范畴，留 cherry 原状。
 */

// ---- C1 IDE 面板（S4.5 T13 · E1 进程内 IPC 契约投影） ----

/** ide-panel:read-file 返回的文件 stat（E2 指纹双键）。投影：types.schema FileStat。 */
export interface IdePanelFileStat {
  mtimeMs: number
  size: number
}

/** ide-panel:read-file 结果（content + stat + MD5 内容指纹）。投影：ipc.schema ReadFileResponse。 */
export interface IdePanelReadFileResult {
  content: string
  stat: IdePanelFileStat
  hash: string
}

/**
 * ide-panel:read-file-binary 结果（2026-12-05 PDF 浏览：二进制原始字节通道）。
 *
 * 通道 = 字面量 `'ide-panel:read-file-binary'`（不改 IpcChannel.ts）；请求 `{ path }`。
 * 响应：`dataBase64`（原始 Buffer 的 base64）+ `mime`（按扩展名，pdf→application/pdf）
 * + `stat`（mtime+size 双键）+ `hash`（内容 MD5，与 fingerprintFile 同口径）。
 * 投影：ipc.schema ReadFileBinaryResponse（契约 1.1.0 增量由主线程经 s0601 落地，
 * 本文件为编译期投影，schema 未更新前以「实现行为 + 接口形状」断言）。
 */
export interface IdePanelReadFileBinaryResult {
  dataBase64: string
  mime: string
  stat: IdePanelFileStat
  hash: string
}

/** ide-panel:list-tree 资源树节点（E14 多 root 的单 root 枚举单元；'/' 分隔路径）。投影：types.schema TreeNode。 */
export interface IdePanelTreeNode {
  path: string
  name: string
  type: 'file' | 'directory'
  children?: IdePanelTreeNode[]
}

/**
 * ide-panel:list-tree 降级标记（E48 · OB-49）：watcher 宿主不可用时主进程降级为
 * 可读（不 reject），经此可选字段显式告知渲染侧（对齐主进程 idePanelIpc.ts
 * IdePanelDegraded 契约——watch=目录监听未挂，无 fs-event 推送需手动刷新）。
 * 改前渲染层投影缺失本字段 ⇒ 主进程生产的降级标记在类型层即不可见（静默根因②）。
 */
export interface IdePanelDegradedInfo {
  capability: 'fingerprint-seed' | 'watch'
  reason: string
}

/** ide-panel:list-tree 结果。投影：ipc.schema ListTreeResponse。 */
export interface IdePanelListTreeResult {
  tree: IdePanelTreeNode[]
  degraded?: IdePanelDegradedInfo
}

/** ide-panel:save-file 结果（写后 MD5——面板自身写入的指纹同步值）。投影：ipc.schema SaveFileResponse。 */
export interface IdePanelSaveFileResult {
  hash: string
}

/**
 * ide-panel:fs-event 推送帧（E1.2 main→renderer）：防抖 100ms 合并 + E2 磁盘
 * 指纹闸门过滤后的电平帧——renderer 收到的每帧都是磁盘真变化；content/hash
 * 仅在 change/add 且指纹变化时附带（重建一次读一次）。投影：frames.schema FsEventFrame。
 */
export interface IdePanelFsEventFrame {
  root: string
  path: string
  kind: 'change' | 'add' | 'unlink'
  content?: string
  hash?: string
}

// ---- C2 IDE 面板增量（S4.5 T14 Batch 2 主进程落地；投影——权威同上 ide_panel 1.0.0） ----

/** 致锁会话条目（锁条「一键聚焦该会话」寻址键——E17.4）。投影：types.schema LockReasonSession。 */
export interface IdePanelLockSession {
  session_id: string
  agent: string
  status: string
}

/**
 * 锁原因双判别形（E17.1 两致锁源）：sessions=root 下全部非终态会话清单（任一
 * 存活即锁——保守，全量呈现供逐会话聚焦）；source_unavailable=状态源不可达
 * fail-closed（编辑是特权操作，默认拒绝）。投影：types.schema LockReason。
 */
export type IdePanelLockReason =
  | { kind: 'sessions'; sessions: IdePanelLockSession[] }
  | { kind: 'source_unavailable' }

/** ide-panel:get-gate-state 结果。投影：ipc.schema GetGateStateResponse。 */
export interface IdePanelGateStateResult {
  locked: boolean
  reason: IdePanelLockReason | null
}

/** ide-panel:gate-change 推送帧（E17 电平推送）。投影：frames.schema GateChangeFrame。 */
export interface IdePanelGateChangeFrame {
  root: string
  locked: boolean
  reason: IdePanelLockReason | null
}

/** 全局搜索行级命中（E19；点击跳转走 E5 同链路 reveal）。投影：types.schema SearchHit。 */
export interface IdePanelSearchHit {
  path: string
  line: number
  text: string
}

/** 搜索选项（E19；maxHits 缺省 1000 截断标注）。投影：ipc.schema SearchOpts。 */
export interface IdePanelSearchOpts {
  glob?: string
  maxHits?: number
}

/** ide-panel:search 结果（truncated=达 maxHits 截断标注）。投影：ipc.schema SearchResponse。 */
export interface IdePanelSearchResult {
  hits: IdePanelSearchHit[]
  truncated: boolean
}

/**
 * 面板追踪事件（E6.2；main 聚合器双源——agent 事件流 + chokidar）。投影：types.schema PanelTraceEvent。
 *
 * R2b：kind 随主进程 traceAggregator.ToolKind 扩为 7 工具值（grep/glob/webfetch/websearch 新增），
 * 并保留既有 'fs'（chokidar 文件系统帧）。模块8 无 trace 渲染面（M3-B 时间线已下线），
 * 故新增 kind 无专属样式——消费侧按中性兜底处理。
 */
export interface IdePanelPanelTraceEvent {
  kind: 'edit' | 'write' | 'bash' | 'grep' | 'glob' | 'webfetch' | 'websearch' | 'fs'
  path?: string
  agent: string
  session_id: string
  summary: string
  exit_code?: number
  ts: string
  event_id: string
}

/**
 * 终端流事件（E6.2 三态帧）：chunk 缺省=命令开始帧；带 chunk=输出增量帧；
 * 带 exit_code=结束帧——chunk 与 exit_code 不得同帧（schema oneOf 互斥钉死）。
 * 投影：types.schema TerminalStreamEvent。
 *
 * 1.1.0（2026-10-06 s0601 MINOR，F21 B1 多终端）：三态帧新增可选 invocation_id
 * （bash 工具调用标识 = 桥接 callID，一次调用唯一）——渲染层按 (session_id,
 * invocation_id) 分桶为调用级 tab；缺省=旧帧/异常路径 → 「未标注」兼容桶。
 */
export interface IdePanelTerminalStreamEvent {
  session_id: string
  agent: string
  command: string
  invocation_id?: string
  chunk?: string
  stream: 'stdout' | 'stderr'
  exit_code?: number
  ts: string
  event_id: string
}

/**
 * 会话改动清单条目（E18）。投影：ipc.schema SessionDiffChangedEntry。
 *
 * M4-S（2026-10-09，F21 M4 批契约 MINOR〔`diffable`，提交号 F21:M4:contract-minor-01〕，
 * 落盘归 Geass）：新增可选 `diffable` = 能否渲染内容级 diff——added 恒 true；
 * modified/deleted = 基线内容快照文件存在（主进程 stat 预判，预算 ≤200）；
 * 存量基线（baselineId=会话 id 无路径分隔符形态）→ modified/deleted false；
 * 旧响应缺省（undefined）→ 渲染层按旧行为回退（仍尝试快照读取）。
 */
export interface IdePanelSessionDiffEntry {
  path: string
  kind: 'modified' | 'added' | 'deleted'
  diffable?: boolean
}

/** ide-panel:session-diff 结果（E18 基线比对）。投影：ipc.schema SessionDiffResponse。 */
export interface IdePanelSessionDiffResult {
  changed: IdePanelSessionDiffEntry[]
  baselineId: string
}

/** ide-panel:reveal 结果三态（E5.1：missing 是响应态非错误码）。投影：ipc.schema RevealResponse。 */
export interface IdePanelRevealResult {
  status: 'ok' | 'clamped' | 'missing'
  opened: boolean
}

/** ide-panel:watch-roots / unwatch-roots 结果（幂等对账视图）。投影：ipc.schema WatchRootsResponse。 */
export interface IdePanelWatchRootsResult {
  watching: string[]
}

/**
 * ide-panel:file-copy 单条复制结果（2026-12-05 资源树复制/粘贴）。
 *
 * 通道 = 字面量 `'ide-panel:file-copy'`（不改 IpcChannel.ts）；请求 `{ sources, destDir }`。
 * 投影：ipc.schema FileCopyEntry（契约 1.2.0 增量由主线程经 s0601 落地，本文件为编译期投影）。
 */
export interface IdePanelFileCopyEntry {
  source: string
  dest: string
}

/** ide-panel:file-copy 响应——实际落盘的目标路径（冲突改名的最终名）。投影：ipc.schema FileCopyResponse。 */
export interface IdePanelFileCopyResult {
  copied: IdePanelFileCopyEntry[]
}

/**
 * F7 §七 降级可见性：watcher 宿主健康/降级事件（main → renderer 推送
 * ide-panel:watcher-health）。
 *
 * 【非 public/schema 投影】——本载荷暂无公共契约锚（public/ 受保护，契约化需走 s0601
 * 提请人类授权）。权威定义 = cherry 主进程
 * `src/main/services/idepanel/watcher/client/watcherHost.ts` 的 `WatcherHealthEvent`
 * （本接口为其结构等价投影）。见变更文档
 * .trae/documents/20260914_模块8_watcher降级可见性.md §未闭合项。
 */
export interface IdePanelWatcherHealthFrame {
  /** 事件时刻宿主生命周期状态（RUNNING=健康；BACKOFF/QUIESCED/STOPPED=降级）。 */
  state: 'STOPPED' | 'RUNNING' | 'BACKOFF' | 'QUIESCED'
  /** state-change = 状态翻转；fault = 子进程故障上报；recovered = 降级后恢复。 */
  kind: 'state-change' | 'fault' | 'recovered'
  /** fault 透传 detail（其余为空）。 */
  detail?: string
  /** 事件时刻毫秒时间戳。 */
  atMs: number
}

// ---- F21 M4-B2 人类终端（2026-10-09；契约提案 ide_panel 1.1.0〔ipc/frames〕+ 1.2.0
//〔types〕，提交号 F21:M4:contract-minor-01，落盘归 Geass）。人类直操面——不经 agent
// 治理链（提案 §3.6 / 变更档 20261009_模块8_人类终端实现.md 第四章）。

/** ide-panel:terminal-spawn 请求（契约 §3.5：cols 20..500 / rows 5..200 / cwd 可选）。 */
export interface IdePanelHumanTerminalSpawnOpts {
  cols: number
  rows: number
  cwd?: string
}

/** ide-panel:terminal-spawn 响应（terminal_id = 主进程 PTY id，ht- 前缀）。投影：ipc.schema TerminalSpawnResponse。 */
export interface IdePanelHumanTerminalSpawnResult {
  terminal_id: string
  pid: number
  cols: number
  rows: number
  shell: string
}

/** terminal-write / terminal-resize 响应（applied 恒 true——失败经 [IDE_PANEL_*] reject 承载）。 */
export interface IdePanelHumanTerminalApplyResult {
  applied: true
}

/** ide-panel:terminal-kill 响应（幂等：已不存在 → killed:false 不报错——契约 §3.5）。 */
export interface IdePanelHumanTerminalKillResult {
  killed: boolean
}

/** human-terminal-event data 态（原始输出——UTF-8/ANSI 保真；event_id 供渲染层去重）。 */
export interface IdePanelHumanTerminalDataEvent {
  terminal_id: string
  data: string
  event_id: string
}

/** human-terminal-event exit 态（进程自然终止；与 data 态互斥不同帧——关 tab kill 不产此帧）。 */
export interface IdePanelHumanTerminalExitEvent {
  terminal_id: string
  exit_code: number
  signal?: number
  event_id: string
}

/** human-terminal-event 推送帧两态联合（投影：types.schema HumanTerminalStreamEvent）。 */
export type IdePanelHumanTerminalStreamEvent = IdePanelHumanTerminalDataEvent | IdePanelHumanTerminalExitEvent
