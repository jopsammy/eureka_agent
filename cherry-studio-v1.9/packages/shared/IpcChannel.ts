export enum IpcChannel {
  App_GetCacheSize = 'app:get-cache-size',
  App_ClearCache = 'app:clear-cache',
  App_SetLaunchOnBoot = 'app:set-launch-on-boot',
  App_SetLanguage = 'app:set-language',
  App_SetEnableSpellCheck = 'app:set-enable-spell-check',
  App_SetSpellCheckLanguages = 'app:set-spell-check-languages',
  App_CheckForUpdate = 'app:check-for-update',
  App_QuitAndInstall = 'app:quit-and-install',
  App_Reload = 'app:reload',
  App_Quit = 'app:quit',
  App_Info = 'app:info',
  App_Proxy = 'app:proxy',
  App_SetLaunchToTray = 'app:set-launch-to-tray',
  App_SetTray = 'app:set-tray',
  App_SetTrayOnClose = 'app:set-tray-on-close',
  App_SetTheme = 'app:set-theme',
  App_SetAutoUpdate = 'app:set-auto-update',
  App_SetTestPlan = 'app:set-test-plan',
  App_SetTestChannel = 'app:set-test-channel',
  App_HandleZoomFactor = 'app:handle-zoom-factor',
  App_Select = 'app:select',
  App_HasWritePermission = 'app:has-write-permission',
  App_ResolvePath = 'app:resolve-path',
  App_IsPathInside = 'app:is-path-inside',
  App_Copy = 'app:copy',
  App_SetStopQuitApp = 'app:set-stop-quit-app',
  App_SetAppDataPath = 'app:set-app-data-path',
  App_GetDataPathFromArgs = 'app:get-data-path-from-args',
  App_FlushAppData = 'app:flush-app-data',
  App_IsNotEmptyDir = 'app:is-not-empty-dir',
  App_RelaunchApp = 'app:relaunch-app',
  App_ResetData = 'app:reset-data',
  App_IsBinaryExist = 'app:is-binary-exist',
  App_GetBinaryPath = 'app:get-binary-path',
  App_InstallUvBinary = 'app:install-uv-binary',
  App_InstallBunBinary = 'app:install-bun-binary',
  App_InstallOvmsBinary = 'app:install-ovms-binary',
  App_LogToMain = 'app:log-to-main',
  App_SaveData = 'app:save-data',
  App_GetDiskInfo = 'app:get-disk-info',
  App_SetFullScreen = 'app:set-full-screen',
  App_IsFullScreen = 'app:is-full-screen',
  App_GetSystemFonts = 'app:get-system-fonts',
  App_GetIpCountry = 'app:get-ip-country',
  APP_CrashRenderProcess = 'app:crash-render-process',

  App_MacIsProcessTrusted = 'app:mac-is-process-trusted',
  App_MacRequestProcessTrust = 'app:mac-request-process-trust',

  App_QuoteToMain = 'app:quote-to-main',
  App_SetDisableHardwareAcceleration = 'app:set-disable-hardware-acceleration',
  App_SetUseSystemTitleBar = 'app:set-use-system-title-bar',

  Notification_Send = 'notification:send',
  Notification_OnClick = 'notification:on-click',

  Webview_SetOpenLinkExternal = 'webview:set-open-link-external',
  Webview_SetSpellCheckEnabled = 'webview:set-spell-check-enabled',
  Webview_SearchHotkey = 'webview:search-hotkey',
  Webview_PrintToPDF = 'webview:print-to-pdf',
  Webview_SaveAsHTML = 'webview:save-as-html',

  // Open
  Open_Path = 'open:path',
  Open_Website = 'open:website',

  Minapp = 'minapp',

  Config_Set = 'config:set',
  Config_Get = 'config:get',

  MiniWindow_Show = 'miniwindow:show',
  MiniWindow_Hide = 'miniwindow:hide',
  MiniWindow_Close = 'miniwindow:close',
  MiniWindow_Toggle = 'miniwindow:toggle',
  MiniWindow_SetPin = 'miniwindow:set-pin',

  // Mcp
  Mcp_AddServer = 'mcp:add-server',
  Mcp_RemoveServer = 'mcp:remove-server',
  Mcp_RestartServer = 'mcp:restart-server',
  Mcp_StopServer = 'mcp:stop-server',
  Mcp_ListTools = 'mcp:list-tools',
  Mcp_CallTool = 'mcp:call-tool',
  Mcp_ListPrompts = 'mcp:list-prompts',
  Mcp_GetPrompt = 'mcp:get-prompt',
  Mcp_ListResources = 'mcp:list-resources',
  Mcp_GetResource = 'mcp:get-resource',
  Mcp_GetInstallInfo = 'mcp:get-install-info',
  Mcp_ServersChanged = 'mcp:servers-changed',
  Mcp_ServersUpdated = 'mcp:servers-updated',
  Mcp_CheckConnectivity = 'mcp:check-connectivity',
  Mcp_UploadDxt = 'mcp:upload-dxt',
  Mcp_AbortTool = 'mcp:abort-tool',
  Mcp_ResolveHubTool = 'mcp:resolve-hub-tool',
  Mcp_GetServerVersion = 'mcp:get-server-version',
  Mcp_Progress = 'mcp:progress',
  Mcp_GetServerLogs = 'mcp:get-server-logs',
  Mcp_ServerLog = 'mcp:server-log',
  // Python
  Python_Execute = 'python:execute',

  // agent messages
  AgentMessage_PersistExchange = 'agent-message:persist-exchange',
  AgentMessage_GetHistory = 'agent-message:get-history',

  AgentToolPermission_Request = 'agent-tool-permission:request',
  AgentToolPermission_Response = 'agent-tool-permission:response',
  AgentToolPermission_Result = 'agent-tool-permission:result',

  // Agent session stream (IM channel -> renderer real-time)
  AgentSessionStream_Subscribe = 'agent-session-stream:subscribe',
  AgentSessionStream_Unsubscribe = 'agent-session-stream:unsubscribe',
  AgentSessionStream_Abort = 'agent-session-stream:abort',
  AgentSessionStream_Chunk = 'agent-session-stream:chunk',
  // B6（f27 追加批，2026-10-22）：F34 `subagent.arbitration` 叠加态推送（main → renderer）。
  // payload 为主进程映射后的仲裁事件（sessionId/rootSessionId/parentSessionId = cherry id，
  // kernelSessionId 保留原始核 id；add-only）。**不是** C1 `state` 的替代通道。
  AgentSessionStream_Arbitration = 'agent-session-stream:arbitration',
  // S3b 回传修复：按治理子会话 id 反查 Madoka 事务状态（委派块自愈收口数据源）
  AgentSessionStream_GetGovernanceChildStatus = 'agent-session-stream:get-governance-child-status',
  // 停止全停（2026-08-24 人类裁决）：中断治理子会话执行 + 事务落 execution_failed（人类中止）
  AgentSessionStream_InterruptGovernanceChild = 'agent-session-stream:interrupt-governance-child',
  // 2026-08-25 方案C：子会话生命周期状态查询（渲染层只显示，不猜状态）
  AgentSessionStream_GetGovernanceChildLifecycle = 'agent-session-stream:get-governance-child-lifecycle',
  // F-L/F-M Batch 2（2026-08-30）：会话快照回填——渲染层打开视图时按 dirty/无缓存
  // 拉核消息全量（fetchKernelSessionMessages + kernelMessagesToPersisted）注入 store
  AgentSessionStream_GetSessionSnapshot = 'agent-session-stream:get-session-snapshot',
  // F-L/F-M Batch 1（2026-08-30）：会话 dirty 标记查询/清除（relay 无观看时置位）
  AgentSessionStream_IsSessionDirty = 'agent-session-stream:is-session-dirty',
  AgentSessionStream_ClearSessionDirty = 'agent-session-stream:clear-session-dirty',
  AgentSession_Changed = 'agent-session:changed',
  // F21 R17 D5（2026-10-11）：会话列表变更广播（GUI 建行成功 / 核镜像登记面实际新增
  //（K3 口 onKernelMirrorRegistryUpdated）/ 自愈收口）→ 渲染层 useSessions 重拉列表。
  // payload = { agentId: string | null }（null/缺省 = 全量刷新——回填批等跨 agent 场景）。
  AgentSession_ListChanged = 'agent-session:list-changed',
  // B3 P0-1 data_0005（2026-09-01）：合并映射快照拉取/消费标记——渲染层首轮启动时
  // 失效重建被删行 topicId 对应的 Dexie 缓存（以核快照为权威源回填）
  AgentSession_GetSessionMergeMap = 'agent-session:get-session-merge-map',
  AgentSession_MarkSessionMergeMapApplied = 'agent-session:mark-session-merge-map-applied',
  // DK-2（2026-09-26，变更档 20260926_模块0_OB9信号呈现链未随D1归零.md）：
  // u6 awaiting 持久化真相的渲染层双源——启动/激活时对账拉取（renderer → main
  // invoke 读 u6_awaiting_signals 未核销行）+ 主进程落账后零触点推送（main →
  // renderer send；推送丢失由对账拉取兜底）
  AgentSession_GetU6AwaitingSignals = 'agent-session:get-u6-awaiting-signals',
  AgentSession_U6AwaitingPublished = 'agent-session:u6-awaiting-published',

  // S4.5 T13（2026-09-02）：C1 IDE 面板——E1 进程内 IPC 命名空间 ide-panel:
  //（设计书 v2 E1.2；主进程侧 fs/chokidar，面板与对话流同窗同进程）
  IdePanel_ReadFile = 'ide-panel:read-file',
  IdePanel_ListTree = 'ide-panel:list-tree',
  IdePanel_SaveFile = 'ide-panel:save-file',
  // main → renderer 推送（防抖 + E2 指纹闸门过滤后的电平帧）
  IdePanel_FsEvent = 'ide-panel:fs-event',
  // S4.5 T14 Batch 2（2026-09-02）：C2 人机协同交互面——契约 1.0.0 冻结后增量
  //（invoke +6 / 推送 +3；物理通道值 kebab-case 对齐 T13 先例，契约映射登记
  //  20260902_模块0_idepanel契约草案.md §2.3-C）
  IdePanel_Search = 'ide-panel:search',
  IdePanel_Reveal = 'ide-panel:reveal',
  IdePanel_GetGateState = 'ide-panel:get-gate-state',
  IdePanel_SessionDiff = 'ide-panel:session-diff',
  IdePanel_WatchRoots = 'ide-panel:watch-roots',
  IdePanel_UnwatchRoots = 'ide-panel:unwatch-roots',
  IdePanel_GateChange = 'ide-panel:gate-change',
  IdePanel_TraceEvent = 'ide-panel:trace-event',
  IdePanel_TerminalEvent = 'ide-panel:terminal-event',
  // F7 §七 降级可见性（2026-09-14，add-only）：watcher 宿主健康/降级事件单通道推送
  //（缓存续期：宿主状态翻转 BACKOFF/QUIESCED + 子进程 fault-report + 恢复 RUNNING）
  IdePanel_WatcherHealth = 'ide-panel:watcher-health',
  // F21 M4-B2（2026-10-09，add-only；契约 = public/schema/ide_panel @1.1.0 提案，Geass 落盘）：
  // 人类终端——invoke 4（terminal-spawn/write/resize/kill）+ 推送 1（human-terminal-event）。
  // 独立推送通道**不复用 terminal-event**（agent 三态帧语义 + 消费方路由零混流——提案 §3.5）。
  IdePanel_TerminalSpawn = 'ide-panel:terminal-spawn',
  IdePanel_TerminalWrite = 'ide-panel:terminal-write',
  IdePanel_TerminalResize = 'ide-panel:terminal-resize',
  IdePanel_TerminalKill = 'ide-panel:terminal-kill',
  IdePanel_HumanTerminalEvent = 'ide-panel:human-terminal-event',

  // f9-blackbox T4（2026-09-18，add-only；契约 = public/schema/blackbox/ipc.schema.json @1.1.0）：
  // blackbox: 命名空间——invoke 3（getSnapshot / exportDiagnostics / panelVisibility[1.1.0]）
  // + 推送 4（snapshot 电平 / pulse 恒 500ms 不可见节拍 / chain 链层帧 / export-progress 脱敏进度[#19]）
  Blackbox_GetSnapshot = 'blackbox:getSnapshot',
  Blackbox_ExportDiagnostics = 'blackbox:exportDiagnostics',
  Blackbox_PanelVisibility = 'blackbox:panelVisibility',
  Blackbox_RenderReport = 'blackbox:renderReport',
  Blackbox_Snapshot = 'blackbox:snapshot',
  Blackbox_Pulse = 'blackbox:pulse',
  Blackbox_Chain = 'blackbox:chain',
  Blackbox_ExportProgress = 'blackbox:export-progress',

  // WeChat channel
  WeChat_QrLogin = 'wechat:qr-login',
  WeChat_HasCredentials = 'wechat:has-credentials',

  // Feishu channel
  Feishu_QrLogin = 'feishu:qr-login',

  // Channel status & logs
  Channel_StatusChange = 'channel:status-change',
  Channel_Log = 'channel:log',
  Channel_GetLogs = 'channel:get-logs',
  Channel_GetStatuses = 'channel:get-statuses',

  //copilot
  Copilot_GetAuthMessage = 'copilot:get-auth-message',
  Copilot_GetCopilotToken = 'copilot:get-copilot-token',
  Copilot_SaveCopilotToken = 'copilot:save-copilot-token',
  Copilot_GetToken = 'copilot:get-token',
  Copilot_Logout = 'copilot:logout',
  Copilot_GetUser = 'copilot:get-user',

  // CherryIN OAuth
  CherryIN_SaveToken = 'cherryin:save-token',
  CherryIN_HasToken = 'cherryin:has-token',
  CherryIN_GetBalance = 'cherryin:get-balance',
  CherryIN_Logout = 'cherryin:logout',
  CherryIN_StartOAuthFlow = 'cherryin:start-oauth-flow',
  CherryIN_ExchangeToken = 'cherryin:exchange-token',

  // obsidian
  Obsidian_GetVaults = 'obsidian:get-vaults',
  Obsidian_GetFiles = 'obsidian:get-files',

  // nutstore
  Nutstore_GetSsoUrl = 'nutstore:get-sso-url',
  Nutstore_DecryptToken = 'nutstore:decrypt-token',
  Nutstore_GetDirectoryContents = 'nutstore:get-directory-contents',

  //aes
  Aes_Encrypt = 'aes:encrypt',
  Aes_Decrypt = 'aes:decrypt',

  Gemini_UploadFile = 'gemini:upload-file',
  Gemini_Base64File = 'gemini:base64-file',
  Gemini_RetrieveFile = 'gemini:retrieve-file',
  Gemini_ListFiles = 'gemini:list-files',
  Gemini_DeleteFile = 'gemini:delete-file',

  // VertexAI
  VertexAI_GetAuthHeaders = 'vertexai:get-auth-headers',
  VertexAI_GetAccessToken = 'vertexai:get-access-token',
  VertexAI_ClearAuthCache = 'vertexai:clear-auth-cache',

  Windows_ResetMinimumSize = 'window:reset-minimum-size',
  Windows_SetMinimumSize = 'window:set-minimum-size',
  Windows_Resize = 'window:resize',
  Windows_GetSize = 'window:get-size',
  Windows_Minimize = 'window:minimize',
  Windows_Maximize = 'window:maximize',
  Windows_Unmaximize = 'window:unmaximize',
  Windows_Close = 'window:close',
  Windows_IsMaximized = 'window:is-maximized',
  Windows_MaximizedChanged = 'window:maximized-changed',
  Windows_NavigateToAbout = 'window:navigate-to-about',

  KnowledgeBase_Create = 'knowledge-base:create',
  KnowledgeBase_Reset = 'knowledge-base:reset',
  KnowledgeBase_Delete = 'knowledge-base:delete',
  KnowledgeBase_Add = 'knowledge-base:add',
  KnowledgeBase_Remove = 'knowledge-base:remove',
  KnowledgeBase_Search = 'knowledge-base:search',
  KnowledgeBase_Rerank = 'knowledge-base:rerank',

  //file
  File_Open = 'file:open',
  File_OpenPath = 'file:openPath',
  File_Save = 'file:save',
  File_Select = 'file:select',
  File_Upload = 'file:upload',
  File_Clear = 'file:clear',
  File_Read = 'file:read',
  File_ReadExternal = 'file:readExternal',
  File_Delete = 'file:delete',
  File_DeleteDir = 'file:deleteDir',
  File_DeleteExternalFile = 'file:deleteExternalFile',
  File_DeleteExternalDir = 'file:deleteExternalDir',
  File_Move = 'file:move',
  File_MoveDir = 'file:moveDir',
  File_Rename = 'file:rename',
  File_RenameDir = 'file:renameDir',
  File_Get = 'file:get',
  File_SelectFolder = 'file:selectFolder',
  File_CreateTempFile = 'file:createTempFile',
  File_Mkdir = 'file:mkdir',
  File_Write = 'file:write',
  File_WriteWithId = 'file:writeWithId',
  File_SaveImage = 'file:saveImage',
  File_Base64Image = 'file:base64Image',
  File_SaveBase64Image = 'file:saveBase64Image',
  File_SavePastedImage = 'file:savePastedImage',
  File_Download = 'file:download',
  File_Copy = 'file:copy',
  File_BinaryImage = 'file:binaryImage',
  File_Base64File = 'file:base64File',
  File_GetPdfInfo = 'file:getPdfInfo',
  Fs_Read = 'fs:read',
  Fs_ReadText = 'fs:readText',
  File_OpenWithRelativePath = 'file:openWithRelativePath',
  File_IsTextFile = 'file:isTextFile',
  File_IsDirectory = 'file:isDirectory',
  File_ListDirectory = 'file:listDirectory',
  File_GetDirectoryStructure = 'file:getDirectoryStructure',
  File_CheckFileName = 'file:checkFileName',
  File_ValidateNotesDirectory = 'file:validateNotesDirectory',
  File_StartWatcher = 'file:startWatcher',
  File_StopWatcher = 'file:stopWatcher',
  File_PauseWatcher = 'file:pauseWatcher',
  File_ResumeWatcher = 'file:resumeWatcher',
  File_BatchUploadMarkdown = 'file:batchUploadMarkdown',
  File_ShowInFolder = 'file:showInFolder',

  // PDF
  Pdf_ExtractText = 'pdf:extractText',

  // file service
  FileService_Upload = 'file-service:upload',
  FileService_List = 'file-service:list',
  FileService_Delete = 'file-service:delete',
  FileService_Retrieve = 'file-service:retrieve',

  Export_Word = 'export:word',

  Shortcuts_Update = 'shortcuts:update',

  // backup
  Backup_Backup = 'backup:backup',
  Backup_Restore = 'backup:restore',
  Backup_BackupToWebdav = 'backup:backupToWebdav',
  Backup_RestoreFromWebdav = 'backup:restoreFromWebdav',
  Backup_ListWebdavFiles = 'backup:listWebdavFiles',
  Backup_CheckConnection = 'backup:checkConnection',
  Backup_CreateDirectory = 'backup:createDirectory',
  Backup_DeleteWebdavFile = 'backup:deleteWebdavFile',
  Backup_BackupToLocalDir = 'backup:backupToLocalDir',
  Backup_RestoreFromLocalBackup = 'backup:restoreFromLocalBackup',
  Backup_ListLocalBackupFiles = 'backup:listLocalBackupFiles',
  Backup_DeleteLocalBackupFile = 'backup:deleteLocalBackupFile',
  Backup_BackupToS3 = 'backup:backupToS3',
  Backup_RestoreFromS3 = 'backup:restoreFromS3',
  Backup_ListS3Files = 'backup:listS3Files',
  Backup_DeleteS3File = 'backup:deleteS3File',
  Backup_CheckS3Connection = 'backup:checkS3Connection',
  Backup_CreateLanTransferBackup = 'backup:createLanTransferBackup',
  Backup_DeleteLanTransferBackup = 'backup:deleteLanTransferBackup',

  // zip
  Zip_Compress = 'zip:compress',
  Zip_Decompress = 'zip:decompress',

  // system
  System_GetDeviceType = 'system:getDeviceType',
  System_GetHostname = 'system:getHostname',
  System_GetCpuName = 'system:getCpuName',
  System_CheckGitBash = 'system:checkGitBash',
  System_GetGitBashPath = 'system:getGitBashPath',
  System_GetGitBashPathInfo = 'system:getGitBashPathInfo',
  System_SetGitBashPath = 'system:setGitBashPath',

  // DevTools
  System_ToggleDevTools = 'system:toggleDevTools',

  // Eureka opencode kernel
  Kernel_EnsureReady = 'kernel:ensureReady',

  // F3-A（f26·2026-11-07）：UI 唯一模式通道——渲染层 → 主进程（读机器令牌）→ POST 桥。
  // 渲染层禁止直接 fetch 模式端点；失败由 useToggleTransition.onCommit 回滚。
  EurekaApplyTier = 'eureka:apply-tier',
  EurekaGetTier = 'eureka:get-tier',
  // f26 W4-M1c（C5）·2026-11-08：madoka 层启闭同步（渲染层 toggle → 主进程读令牌 → POST 桥
  // /api/madoka/state → 模块3 单一状态源）。渲染层不直接 fetch；与 EurekaApplyTier 同通道纪律。
  EurekaSetMadokaEnabled = 'eureka:set-madoka-enabled',

  // f48 W4-C4（2026-12-04）：eureka 托盘/退出/健康/隐藏 IPC（内部通道，非 public 契约）。
  EurekaTray_GetHealth = 'eureka:tray:get-health',
  EurekaTray_HealthChanged = 'eureka:tray:health-changed',
  EurekaTray_HideAll = 'eureka:tray:hide-all',
  EurekaTray_ShowAll = 'eureka:tray:show-all',
  // 测试自省通道（N5）：仅 EUREKA_TEST_HOOKS=1 注册/preload 暴露，生产禁用。
  EurekaTest_RequestClose = 'eureka.test.requestClose',
  EurekaTest_TrayInvoke = 'eureka.tray.invoke',
  EurekaTest_ExitRequest = 'eureka.exit.request',
  EurekaTest_TrayDescribe = 'eureka.tray.describe',
  EurekaTest_WindowDescribe = 'eureka.window.describe',
  EurekaTest_Describe = 'eureka.test.describe',

  // events
  BackupProgress = 'backup-progress',
  ThemeUpdated = 'theme:updated',
  RestoreProgress = 'restore-progress',
  UpdateError = 'update-error',
  UpdateAvailable = 'update-available',
  UpdateNotAvailable = 'update-not-available',
  DownloadProgress = 'download-progress',
  UpdateDownloaded = 'update-downloaded',
  DownloadUpdate = 'download-update',

  DirectoryProcessingPercent = 'directory-processing-percent',

  FullscreenStatusChanged = 'fullscreen-status-changed',

  HideMiniWindow = 'hide-mini-window',
  ShowMiniWindow = 'show-mini-window',

  ReduxStoreReady = 'redux-store-ready',

  // Search Window
  SearchWindow_Open = 'search-window:open',
  SearchWindow_Close = 'search-window:close',
  SearchWindow_OpenUrl = 'search-window:open-url',

  //Store Sync
  StoreSync_Subscribe = 'store-sync:subscribe',
  StoreSync_Unsubscribe = 'store-sync:unsubscribe',
  StoreSync_OnUpdate = 'store-sync:on-update',
  StoreSync_BroadcastSync = 'store-sync:broadcast-sync',

  // Provider
  Provider_AddKey = 'provider:add-key',

  //Selection Assistant
  Selection_TextSelected = 'selection:text-selected',
  Selection_ToolbarHide = 'selection:toolbar-hide',
  Selection_ToolbarVisibilityChange = 'selection:toolbar-visibility-change',
  Selection_ToolbarDetermineSize = 'selection:toolbar-determine-size',
  Selection_WriteToClipboard = 'selection:write-to-clipboard',
  Selection_SetEnabled = 'selection:set-enabled',
  Selection_SetTriggerMode = 'selection:set-trigger-mode',
  Selection_SetFilterMode = 'selection:set-filter-mode',
  Selection_SetFilterList = 'selection:set-filter-list',
  Selection_SetFollowToolbar = 'selection:set-follow-toolbar',
  Selection_SetRemeberWinSize = 'selection:set-remeber-win-size',
  Selection_ActionWindowClose = 'selection:action-window-close',
  Selection_ActionWindowMinimize = 'selection:action-window-minimize',
  Selection_ActionWindowPin = 'selection:action-window-pin',
  Selection_ProcessAction = 'selection:process-action',
  Selection_UpdateActionData = 'selection:update-action-data',
  Selection_GetLinuxEnvInfo = 'selection:get-linux-env-info',

  // Memory
  Memory_Add = 'memory:add',
  Memory_Search = 'memory:search',
  Memory_List = 'memory:list',
  Memory_Delete = 'memory:delete',
  Memory_Update = 'memory:update',
  Memory_Get = 'memory:get',
  Memory_SetConfig = 'memory:set-config',
  Memory_DeleteUser = 'memory:delete-user',
  Memory_DeleteAllMemoriesForUser = 'memory:delete-all-memories-for-user',
  Memory_GetUsersList = 'memory:get-users-list',
  Memory_MigrateMemoryDb = 'memory:migrate-memory-db',

  // TRACE
  TRACE_SAVE_DATA = 'trace:saveData',
  TRACE_GET_DATA = 'trace:getData',
  TRACE_SAVE_ENTITY = 'trace:saveEntity',
  TRACE_GET_ENTITY = 'trace:getEntity',
  TRACE_BIND_TOPIC = 'trace:bindTopic',
  TRACE_CLEAN_TOPIC = 'trace:cleanTopic',
  TRACE_TOKEN_USAGE = 'trace:tokenUsage',
  TRACE_CLEAN_HISTORY = 'trace:cleanHistory',
  TRACE_OPEN_WINDOW = 'trace:openWindow',
  TRACE_SET_TITLE = 'trace:setTitle',
  TRACE_ADD_END_MESSAGE = 'trace:addEndMessage',
  TRACE_CLEAN_LOCAL_DATA = 'trace:cleanLocalData',
  TRACE_ADD_STREAM_MESSAGE = 'trace:addStreamMessage',

  // API Server
  ApiServer_Start = 'api-server:start',
  ApiServer_Stop = 'api-server:stop',
  ApiServer_Restart = 'api-server:restart',
  ApiServer_GetStatus = 'api-server:get-status',
  ApiServer_Ready = 'api-server:ready',
  // NOTE: This api is not be used.
  ApiServer_GetConfig = 'api-server:get-config',

  // Eureka Instance（F21 E4，2026-10-05）——E60 多开产品内入口（内部 IPC，非 public 契约）
  EurekaInstance_GetInfo = 'eureka-instance:get-info',
  EurekaInstance_PreviewSpawn = 'eureka-instance:preview-spawn',
  EurekaInstance_Spawn = 'eureka-instance:spawn',
  // F21 R4-B（2026-10-06）：多开配置 seed 一次性读取（读后即删，单向播种导入面）
  EurekaInstance_ReadSeed = 'eureka-instance:read-seed',
  // F21 R8-1b（2026-10-07）：就绪判定（runtime_ports 出现 + vite/api 口 LISTENING；三段式反馈）
  EurekaInstance_AwaitReady = 'eureka-instance:await-ready',

  // Anthropic OAuth
  Anthropic_StartOAuthFlow = 'anthropic:start-oauth-flow',
  Anthropic_CompleteOAuthWithCode = 'anthropic:complete-oauth-with-code',
  Anthropic_CancelOAuthFlow = 'anthropic:cancel-oauth-flow',
  Anthropic_GetAccessToken = 'anthropic:get-access-token',
  Anthropic_HasCredentials = 'anthropic:has-credentials',
  Anthropic_ClearCredentials = 'anthropic:clear-credentials',

  // ExternalApps
  ExternalApps_DetectInstalled = 'external-apps:detect-installed',

  // OCR
  OCR_ocr = 'ocr:ocr',
  OCR_ListProviders = 'ocr:list-providers',

  // OVMS
  Ovms_IsSupported = 'ovms:is-supported',
  Ovms_AddModel = 'ovms:add-model',
  Ovms_StopAddModel = 'ovms:stop-addmodel',
  Ovms_GetModels = 'ovms:get-models',
  Ovms_IsRunning = 'ovms:is-running',
  Ovms_GetStatus = 'ovms:get-status',
  Ovms_RunOVMS = 'ovms:run-ovms',
  Ovms_StopOVMS = 'ovms:stop-ovms',

  // CherryAI
  Cherryai_GetSignature = 'cherryai:get-signature',

  // Local Transfer
  LocalTransfer_ListServices = 'local-transfer:list',
  LocalTransfer_StartScan = 'local-transfer:start-scan',
  LocalTransfer_StopScan = 'local-transfer:stop-scan',
  LocalTransfer_ServicesUpdated = 'local-transfer:services-updated',
  LocalTransfer_Connect = 'local-transfer:connect',
  LocalTransfer_Disconnect = 'local-transfer:disconnect',
  LocalTransfer_ClientEvent = 'local-transfer:client-event',
  LocalTransfer_SendFile = 'local-transfer:send-file',
  LocalTransfer_CancelTransfer = 'local-transfer:cancel-transfer',

  // Analytics
  Analytics_TrackTokenUsage = 'analytics:track-token-usage'
}
