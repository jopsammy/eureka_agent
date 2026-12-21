export { IpcChannel };
var IpcChannel;
(function (IpcChannel) {
    IpcChannel["App_GetCacheSize"] = "app:get-cache-size";
    IpcChannel["App_ClearCache"] = "app:clear-cache";
    IpcChannel["App_SetLaunchOnBoot"] = "app:set-launch-on-boot";
    IpcChannel["App_SetLanguage"] = "app:set-language";
    IpcChannel["App_SetEnableSpellCheck"] = "app:set-enable-spell-check";
    IpcChannel["App_SetSpellCheckLanguages"] = "app:set-spell-check-languages";
    IpcChannel["App_CheckForUpdate"] = "app:check-for-update";
    IpcChannel["App_QuitAndInstall"] = "app:quit-and-install";
    IpcChannel["App_Reload"] = "app:reload";
    IpcChannel["App_Quit"] = "app:quit";
    IpcChannel["App_Info"] = "app:info";
    IpcChannel["App_Proxy"] = "app:proxy";
    IpcChannel["App_SetLaunchToTray"] = "app:set-launch-to-tray";
    IpcChannel["App_SetTray"] = "app:set-tray";
    IpcChannel["App_SetTrayOnClose"] = "app:set-tray-on-close";
    IpcChannel["App_SetTheme"] = "app:set-theme";
    IpcChannel["App_SetAutoUpdate"] = "app:set-auto-update";
    IpcChannel["App_SetTestPlan"] = "app:set-test-plan";
    IpcChannel["App_SetTestChannel"] = "app:set-test-channel";
    IpcChannel["App_HandleZoomFactor"] = "app:handle-zoom-factor";
    IpcChannel["App_Select"] = "app:select";
    IpcChannel["App_HasWritePermission"] = "app:has-write-permission";
    IpcChannel["App_ResolvePath"] = "app:resolve-path";
    IpcChannel["App_IsPathInside"] = "app:is-path-inside";
    IpcChannel["App_Copy"] = "app:copy";
    IpcChannel["App_SetStopQuitApp"] = "app:set-stop-quit-app";
    IpcChannel["App_SetAppDataPath"] = "app:set-app-data-path";
    IpcChannel["App_GetDataPathFromArgs"] = "app:get-data-path-from-args";
    IpcChannel["App_FlushAppData"] = "app:flush-app-data";
    IpcChannel["App_IsNotEmptyDir"] = "app:is-not-empty-dir";
    IpcChannel["App_RelaunchApp"] = "app:relaunch-app";
    IpcChannel["App_ResetData"] = "app:reset-data";
    IpcChannel["App_IsBinaryExist"] = "app:is-binary-exist";
    IpcChannel["App_GetBinaryPath"] = "app:get-binary-path";
    IpcChannel["App_InstallUvBinary"] = "app:install-uv-binary";
    IpcChannel["App_InstallBunBinary"] = "app:install-bun-binary";
    IpcChannel["App_InstallOvmsBinary"] = "app:install-ovms-binary";
    IpcChannel["App_LogToMain"] = "app:log-to-main";
    IpcChannel["App_SaveData"] = "app:save-data";
    IpcChannel["App_GetDiskInfo"] = "app:get-disk-info";
    IpcChannel["App_SetFullScreen"] = "app:set-full-screen";
    IpcChannel["App_IsFullScreen"] = "app:is-full-screen";
    IpcChannel["App_GetSystemFonts"] = "app:get-system-fonts";
    IpcChannel["App_GetIpCountry"] = "app:get-ip-country";
    IpcChannel["APP_CrashRenderProcess"] = "app:crash-render-process";
    IpcChannel["App_MacIsProcessTrusted"] = "app:mac-is-process-trusted";
    IpcChannel["App_MacRequestProcessTrust"] = "app:mac-request-process-trust";
    IpcChannel["App_QuoteToMain"] = "app:quote-to-main";
    IpcChannel["App_SetDisableHardwareAcceleration"] = "app:set-disable-hardware-acceleration";
    IpcChannel["App_SetUseSystemTitleBar"] = "app:set-use-system-title-bar";
    IpcChannel["Notification_Send"] = "notification:send";
    IpcChannel["Notification_OnClick"] = "notification:on-click";
    IpcChannel["Webview_SetOpenLinkExternal"] = "webview:set-open-link-external";
    IpcChannel["Webview_SetSpellCheckEnabled"] = "webview:set-spell-check-enabled";
    IpcChannel["Webview_SearchHotkey"] = "webview:search-hotkey";
    IpcChannel["Webview_PrintToPDF"] = "webview:print-to-pdf";
    IpcChannel["Webview_SaveAsHTML"] = "webview:save-as-html";
    // Open
    IpcChannel["Open_Path"] = "open:path";
    IpcChannel["Open_Website"] = "open:website";
    IpcChannel["Minapp"] = "minapp";
    IpcChannel["Config_Set"] = "config:set";
    IpcChannel["Config_Get"] = "config:get";
    IpcChannel["MiniWindow_Show"] = "miniwindow:show";
    IpcChannel["MiniWindow_Hide"] = "miniwindow:hide";
    IpcChannel["MiniWindow_Close"] = "miniwindow:close";
    IpcChannel["MiniWindow_Toggle"] = "miniwindow:toggle";
    IpcChannel["MiniWindow_SetPin"] = "miniwindow:set-pin";
    // Mcp
    IpcChannel["Mcp_AddServer"] = "mcp:add-server";
    IpcChannel["Mcp_RemoveServer"] = "mcp:remove-server";
    IpcChannel["Mcp_RestartServer"] = "mcp:restart-server";
    IpcChannel["Mcp_StopServer"] = "mcp:stop-server";
    IpcChannel["Mcp_ListTools"] = "mcp:list-tools";
    IpcChannel["Mcp_CallTool"] = "mcp:call-tool";
    IpcChannel["Mcp_ListPrompts"] = "mcp:list-prompts";
    IpcChannel["Mcp_GetPrompt"] = "mcp:get-prompt";
    IpcChannel["Mcp_ListResources"] = "mcp:list-resources";
    IpcChannel["Mcp_GetResource"] = "mcp:get-resource";
    IpcChannel["Mcp_GetInstallInfo"] = "mcp:get-install-info";
    IpcChannel["Mcp_ServersChanged"] = "mcp:servers-changed";
    IpcChannel["Mcp_ServersUpdated"] = "mcp:servers-updated";
    IpcChannel["Mcp_CheckConnectivity"] = "mcp:check-connectivity";
    IpcChannel["Mcp_UploadDxt"] = "mcp:upload-dxt";
    IpcChannel["Mcp_AbortTool"] = "mcp:abort-tool";
    IpcChannel["Mcp_ResolveHubTool"] = "mcp:resolve-hub-tool";
    IpcChannel["Mcp_GetServerVersion"] = "mcp:get-server-version";
    IpcChannel["Mcp_Progress"] = "mcp:progress";
    IpcChannel["Mcp_GetServerLogs"] = "mcp:get-server-logs";
    IpcChannel["Mcp_ServerLog"] = "mcp:server-log";
    // Python
    IpcChannel["Python_Execute"] = "python:execute";
    // agent messages
    IpcChannel["AgentMessage_PersistExchange"] = "agent-message:persist-exchange";
    IpcChannel["AgentMessage_GetHistory"] = "agent-message:get-history";
    IpcChannel["AgentToolPermission_Request"] = "agent-tool-permission:request";
    IpcChannel["AgentToolPermission_Response"] = "agent-tool-permission:response";
    IpcChannel["AgentToolPermission_Result"] = "agent-tool-permission:result";
    // Agent session stream (IM channel -> renderer real-time)
    IpcChannel["AgentSessionStream_Subscribe"] = "agent-session-stream:subscribe";
    IpcChannel["AgentSessionStream_Unsubscribe"] = "agent-session-stream:unsubscribe";
    IpcChannel["AgentSessionStream_Abort"] = "agent-session-stream:abort";
    IpcChannel["AgentSessionStream_Chunk"] = "agent-session-stream:chunk";
    // B6（f27 追加批，2026-10-22）：F34 `subagent.arbitration` 叠加态推送（main → renderer）。
    // payload 为主进程映射后的仲裁事件（sessionId/rootSessionId/parentSessionId = cherry id，
    // kernelSessionId 保留原始核 id；add-only）。**不是** C1 `state` 的替代通道。
    IpcChannel["AgentSessionStream_Arbitration"] = "agent-session-stream:arbitration";
    // S3b 回传修复：按治理子会话 id 反查 Madoka 事务状态（委派块自愈收口数据源）
    IpcChannel["AgentSessionStream_GetGovernanceChildStatus"] = "agent-session-stream:get-governance-child-status";
    // 停止全停（2026-08-24 人类裁决）：中断治理子会话执行 + 事务落 execution_failed（人类中止）
    IpcChannel["AgentSessionStream_InterruptGovernanceChild"] = "agent-session-stream:interrupt-governance-child";
    // 2026-08-25 方案C：子会话生命周期状态查询（渲染层只显示，不猜状态）
    IpcChannel["AgentSessionStream_GetGovernanceChildLifecycle"] = "agent-session-stream:get-governance-child-lifecycle";
    // F-L/F-M Batch 2（2026-08-30）：会话快照回填——渲染层打开视图时按 dirty/无缓存
    // 拉核消息全量（fetchKernelSessionMessages + kernelMessagesToPersisted）注入 store
    IpcChannel["AgentSessionStream_GetSessionSnapshot"] = "agent-session-stream:get-session-snapshot";
    // F-L/F-M Batch 1（2026-08-30）：会话 dirty 标记查询/清除（relay 无观看时置位）
    IpcChannel["AgentSessionStream_IsSessionDirty"] = "agent-session-stream:is-session-dirty";
    IpcChannel["AgentSessionStream_ClearSessionDirty"] = "agent-session-stream:clear-session-dirty";
    IpcChannel["AgentSession_Changed"] = "agent-session:changed";
    // F21 R17 D5（2026-10-11）：会话列表变更广播（GUI 建行成功 / 核镜像登记面实际新增
    //（K3 口 onKernelMirrorRegistryUpdated）/ 自愈收口）→ 渲染层 useSessions 重拉列表。
    // payload = { agentId: string | null }（null/缺省 = 全量刷新——回填批等跨 agent 场景）。
    IpcChannel["AgentSession_ListChanged"] = "agent-session:list-changed";
    // B3 P0-1 data_0005（2026-09-01）：合并映射快照拉取/消费标记——渲染层首轮启动时
    // 失效重建被删行 topicId 对应的 Dexie 缓存（以核快照为权威源回填）
    IpcChannel["AgentSession_GetSessionMergeMap"] = "agent-session:get-session-merge-map";
    IpcChannel["AgentSession_MarkSessionMergeMapApplied"] = "agent-session:mark-session-merge-map-applied";
    // DK-2（2026-09-26，变更档 20260926_模块0_OB9信号呈现链未随D1归零.md）：
    // u6 awaiting 持久化真相的渲染层双源——启动/激活时对账拉取（renderer → main
    // invoke 读 u6_awaiting_signals 未核销行）+ 主进程落账后零触点推送（main →
    // renderer send；推送丢失由对账拉取兜底）
    IpcChannel["AgentSession_GetU6AwaitingSignals"] = "agent-session:get-u6-awaiting-signals";
    IpcChannel["AgentSession_U6AwaitingPublished"] = "agent-session:u6-awaiting-published";
    // S4.5 T13（2026-09-02）：C1 IDE 面板——E1 进程内 IPC 命名空间 ide-panel:
    //（设计书 v2 E1.2；主进程侧 fs/chokidar，面板与对话流同窗同进程）
    IpcChannel["IdePanel_ReadFile"] = "ide-panel:read-file";
    IpcChannel["IdePanel_ListTree"] = "ide-panel:list-tree";
    IpcChannel["IdePanel_SaveFile"] = "ide-panel:save-file";
    // main → renderer 推送（防抖 + E2 指纹闸门过滤后的电平帧）
    IpcChannel["IdePanel_FsEvent"] = "ide-panel:fs-event";
    // S4.5 T14 Batch 2（2026-09-02）：C2 人机协同交互面——契约 1.0.0 冻结后增量
    //（invoke +6 / 推送 +3；物理通道值 kebab-case 对齐 T13 先例，契约映射登记
    //  20260902_模块0_idepanel契约草案.md §2.3-C）
    IpcChannel["IdePanel_Search"] = "ide-panel:search";
    IpcChannel["IdePanel_Reveal"] = "ide-panel:reveal";
    IpcChannel["IdePanel_GetGateState"] = "ide-panel:get-gate-state";
    IpcChannel["IdePanel_SessionDiff"] = "ide-panel:session-diff";
    IpcChannel["IdePanel_WatchRoots"] = "ide-panel:watch-roots";
    IpcChannel["IdePanel_UnwatchRoots"] = "ide-panel:unwatch-roots";
    IpcChannel["IdePanel_GateChange"] = "ide-panel:gate-change";
    IpcChannel["IdePanel_TraceEvent"] = "ide-panel:trace-event";
    IpcChannel["IdePanel_TerminalEvent"] = "ide-panel:terminal-event";
    // F7 §七 降级可见性（2026-09-14，add-only）：watcher 宿主健康/降级事件单通道推送
    //（缓存续期：宿主状态翻转 BACKOFF/QUIESCED + 子进程 fault-report + 恢复 RUNNING）
    IpcChannel["IdePanel_WatcherHealth"] = "ide-panel:watcher-health";
    // F21 M4-B2（2026-10-09，add-only；契约 = public/schema/ide_panel @1.1.0 提案，Geass 落盘）：
    // 人类终端——invoke 4（terminal-spawn/write/resize/kill）+ 推送 1（human-terminal-event）。
    // 独立推送通道**不复用 terminal-event**（agent 三态帧语义 + 消费方路由零混流——提案 §3.5）。
    IpcChannel["IdePanel_TerminalSpawn"] = "ide-panel:terminal-spawn";
    IpcChannel["IdePanel_TerminalWrite"] = "ide-panel:terminal-write";
    IpcChannel["IdePanel_TerminalResize"] = "ide-panel:terminal-resize";
    IpcChannel["IdePanel_TerminalKill"] = "ide-panel:terminal-kill";
    IpcChannel["IdePanel_HumanTerminalEvent"] = "ide-panel:human-terminal-event";
    // f9-blackbox T4（2026-09-18，add-only；契约 = public/schema/blackbox/ipc.schema.json @1.1.0）：
    // blackbox: 命名空间——invoke 3（getSnapshot / exportDiagnostics / panelVisibility[1.1.0]）
    // + 推送 4（snapshot 电平 / pulse 恒 500ms 不可见节拍 / chain 链层帧 / export-progress 脱敏进度[#19]）
    IpcChannel["Blackbox_GetSnapshot"] = "blackbox:getSnapshot";
    IpcChannel["Blackbox_ExportDiagnostics"] = "blackbox:exportDiagnostics";
    IpcChannel["Blackbox_PanelVisibility"] = "blackbox:panelVisibility";
    IpcChannel["Blackbox_RenderReport"] = "blackbox:renderReport";
    IpcChannel["Blackbox_Snapshot"] = "blackbox:snapshot";
    IpcChannel["Blackbox_Pulse"] = "blackbox:pulse";
    IpcChannel["Blackbox_Chain"] = "blackbox:chain";
    IpcChannel["Blackbox_ExportProgress"] = "blackbox:export-progress";
    // WeChat channel
    IpcChannel["WeChat_QrLogin"] = "wechat:qr-login";
    IpcChannel["WeChat_HasCredentials"] = "wechat:has-credentials";
    // Feishu channel
    IpcChannel["Feishu_QrLogin"] = "feishu:qr-login";
    // Channel status & logs
    IpcChannel["Channel_StatusChange"] = "channel:status-change";
    IpcChannel["Channel_Log"] = "channel:log";
    IpcChannel["Channel_GetLogs"] = "channel:get-logs";
    IpcChannel["Channel_GetStatuses"] = "channel:get-statuses";
    //copilot
    IpcChannel["Copilot_GetAuthMessage"] = "copilot:get-auth-message";
    IpcChannel["Copilot_GetCopilotToken"] = "copilot:get-copilot-token";
    IpcChannel["Copilot_SaveCopilotToken"] = "copilot:save-copilot-token";
    IpcChannel["Copilot_GetToken"] = "copilot:get-token";
    IpcChannel["Copilot_Logout"] = "copilot:logout";
    IpcChannel["Copilot_GetUser"] = "copilot:get-user";
    // CherryIN OAuth
    IpcChannel["CherryIN_SaveToken"] = "cherryin:save-token";
    IpcChannel["CherryIN_HasToken"] = "cherryin:has-token";
    IpcChannel["CherryIN_GetBalance"] = "cherryin:get-balance";
    IpcChannel["CherryIN_Logout"] = "cherryin:logout";
    IpcChannel["CherryIN_StartOAuthFlow"] = "cherryin:start-oauth-flow";
    IpcChannel["CherryIN_ExchangeToken"] = "cherryin:exchange-token";
    // obsidian
    IpcChannel["Obsidian_GetVaults"] = "obsidian:get-vaults";
    IpcChannel["Obsidian_GetFiles"] = "obsidian:get-files";
    // nutstore
    IpcChannel["Nutstore_GetSsoUrl"] = "nutstore:get-sso-url";
    IpcChannel["Nutstore_DecryptToken"] = "nutstore:decrypt-token";
    IpcChannel["Nutstore_GetDirectoryContents"] = "nutstore:get-directory-contents";
    //aes
    IpcChannel["Aes_Encrypt"] = "aes:encrypt";
    IpcChannel["Aes_Decrypt"] = "aes:decrypt";
    IpcChannel["Gemini_UploadFile"] = "gemini:upload-file";
    IpcChannel["Gemini_Base64File"] = "gemini:base64-file";
    IpcChannel["Gemini_RetrieveFile"] = "gemini:retrieve-file";
    IpcChannel["Gemini_ListFiles"] = "gemini:list-files";
    IpcChannel["Gemini_DeleteFile"] = "gemini:delete-file";
    // VertexAI
    IpcChannel["VertexAI_GetAuthHeaders"] = "vertexai:get-auth-headers";
    IpcChannel["VertexAI_GetAccessToken"] = "vertexai:get-access-token";
    IpcChannel["VertexAI_ClearAuthCache"] = "vertexai:clear-auth-cache";
    IpcChannel["Windows_ResetMinimumSize"] = "window:reset-minimum-size";
    IpcChannel["Windows_SetMinimumSize"] = "window:set-minimum-size";
    IpcChannel["Windows_Resize"] = "window:resize";
    IpcChannel["Windows_GetSize"] = "window:get-size";
    IpcChannel["Windows_Minimize"] = "window:minimize";
    IpcChannel["Windows_Maximize"] = "window:maximize";
    IpcChannel["Windows_Unmaximize"] = "window:unmaximize";
    IpcChannel["Windows_Close"] = "window:close";
    IpcChannel["Windows_IsMaximized"] = "window:is-maximized";
    IpcChannel["Windows_MaximizedChanged"] = "window:maximized-changed";
    IpcChannel["Windows_NavigateToAbout"] = "window:navigate-to-about";
    IpcChannel["KnowledgeBase_Create"] = "knowledge-base:create";
    IpcChannel["KnowledgeBase_Reset"] = "knowledge-base:reset";
    IpcChannel["KnowledgeBase_Delete"] = "knowledge-base:delete";
    IpcChannel["KnowledgeBase_Add"] = "knowledge-base:add";
    IpcChannel["KnowledgeBase_Remove"] = "knowledge-base:remove";
    IpcChannel["KnowledgeBase_Search"] = "knowledge-base:search";
    IpcChannel["KnowledgeBase_Rerank"] = "knowledge-base:rerank";
    //file
    IpcChannel["File_Open"] = "file:open";
    IpcChannel["File_OpenPath"] = "file:openPath";
    IpcChannel["File_Save"] = "file:save";
    IpcChannel["File_Select"] = "file:select";
    IpcChannel["File_Upload"] = "file:upload";
    IpcChannel["File_Clear"] = "file:clear";
    IpcChannel["File_Read"] = "file:read";
    IpcChannel["File_ReadExternal"] = "file:readExternal";
    IpcChannel["File_Delete"] = "file:delete";
    IpcChannel["File_DeleteDir"] = "file:deleteDir";
    IpcChannel["File_DeleteExternalFile"] = "file:deleteExternalFile";
    IpcChannel["File_DeleteExternalDir"] = "file:deleteExternalDir";
    IpcChannel["File_Move"] = "file:move";
    IpcChannel["File_MoveDir"] = "file:moveDir";
    IpcChannel["File_Rename"] = "file:rename";
    IpcChannel["File_RenameDir"] = "file:renameDir";
    IpcChannel["File_Get"] = "file:get";
    IpcChannel["File_SelectFolder"] = "file:selectFolder";
    IpcChannel["File_CreateTempFile"] = "file:createTempFile";
    IpcChannel["File_Mkdir"] = "file:mkdir";
    IpcChannel["File_Write"] = "file:write";
    IpcChannel["File_WriteWithId"] = "file:writeWithId";
    IpcChannel["File_SaveImage"] = "file:saveImage";
    IpcChannel["File_Base64Image"] = "file:base64Image";
    IpcChannel["File_SaveBase64Image"] = "file:saveBase64Image";
    IpcChannel["File_SavePastedImage"] = "file:savePastedImage";
    IpcChannel["File_Download"] = "file:download";
    IpcChannel["File_Copy"] = "file:copy";
    IpcChannel["File_BinaryImage"] = "file:binaryImage";
    IpcChannel["File_Base64File"] = "file:base64File";
    IpcChannel["File_GetPdfInfo"] = "file:getPdfInfo";
    IpcChannel["Fs_Read"] = "fs:read";
    IpcChannel["Fs_ReadText"] = "fs:readText";
    IpcChannel["File_OpenWithRelativePath"] = "file:openWithRelativePath";
    IpcChannel["File_IsTextFile"] = "file:isTextFile";
    IpcChannel["File_IsDirectory"] = "file:isDirectory";
    IpcChannel["File_ListDirectory"] = "file:listDirectory";
    IpcChannel["File_GetDirectoryStructure"] = "file:getDirectoryStructure";
    IpcChannel["File_CheckFileName"] = "file:checkFileName";
    IpcChannel["File_ValidateNotesDirectory"] = "file:validateNotesDirectory";
    IpcChannel["File_StartWatcher"] = "file:startWatcher";
    IpcChannel["File_StopWatcher"] = "file:stopWatcher";
    IpcChannel["File_PauseWatcher"] = "file:pauseWatcher";
    IpcChannel["File_ResumeWatcher"] = "file:resumeWatcher";
    IpcChannel["File_BatchUploadMarkdown"] = "file:batchUploadMarkdown";
    IpcChannel["File_ShowInFolder"] = "file:showInFolder";
    // PDF
    IpcChannel["Pdf_ExtractText"] = "pdf:extractText";
    // file service
    IpcChannel["FileService_Upload"] = "file-service:upload";
    IpcChannel["FileService_List"] = "file-service:list";
    IpcChannel["FileService_Delete"] = "file-service:delete";
    IpcChannel["FileService_Retrieve"] = "file-service:retrieve";
    IpcChannel["Export_Word"] = "export:word";
    IpcChannel["Shortcuts_Update"] = "shortcuts:update";
    // backup
    IpcChannel["Backup_Backup"] = "backup:backup";
    IpcChannel["Backup_Restore"] = "backup:restore";
    IpcChannel["Backup_BackupToWebdav"] = "backup:backupToWebdav";
    IpcChannel["Backup_RestoreFromWebdav"] = "backup:restoreFromWebdav";
    IpcChannel["Backup_ListWebdavFiles"] = "backup:listWebdavFiles";
    IpcChannel["Backup_CheckConnection"] = "backup:checkConnection";
    IpcChannel["Backup_CreateDirectory"] = "backup:createDirectory";
    IpcChannel["Backup_DeleteWebdavFile"] = "backup:deleteWebdavFile";
    IpcChannel["Backup_BackupToLocalDir"] = "backup:backupToLocalDir";
    IpcChannel["Backup_RestoreFromLocalBackup"] = "backup:restoreFromLocalBackup";
    IpcChannel["Backup_ListLocalBackupFiles"] = "backup:listLocalBackupFiles";
    IpcChannel["Backup_DeleteLocalBackupFile"] = "backup:deleteLocalBackupFile";
    IpcChannel["Backup_BackupToS3"] = "backup:backupToS3";
    IpcChannel["Backup_RestoreFromS3"] = "backup:restoreFromS3";
    IpcChannel["Backup_ListS3Files"] = "backup:listS3Files";
    IpcChannel["Backup_DeleteS3File"] = "backup:deleteS3File";
    IpcChannel["Backup_CheckS3Connection"] = "backup:checkS3Connection";
    IpcChannel["Backup_CreateLanTransferBackup"] = "backup:createLanTransferBackup";
    IpcChannel["Backup_DeleteLanTransferBackup"] = "backup:deleteLanTransferBackup";
    // zip
    IpcChannel["Zip_Compress"] = "zip:compress";
    IpcChannel["Zip_Decompress"] = "zip:decompress";
    // system
    IpcChannel["System_GetDeviceType"] = "system:getDeviceType";
    IpcChannel["System_GetHostname"] = "system:getHostname";
    IpcChannel["System_GetCpuName"] = "system:getCpuName";
    IpcChannel["System_CheckGitBash"] = "system:checkGitBash";
    IpcChannel["System_GetGitBashPath"] = "system:getGitBashPath";
    IpcChannel["System_GetGitBashPathInfo"] = "system:getGitBashPathInfo";
    IpcChannel["System_SetGitBashPath"] = "system:setGitBashPath";
    // DevTools
    IpcChannel["System_ToggleDevTools"] = "system:toggleDevTools";
    // Eureka opencode kernel
    IpcChannel["Kernel_EnsureReady"] = "kernel:ensureReady";
    // events
    IpcChannel["BackupProgress"] = "backup-progress";
    IpcChannel["ThemeUpdated"] = "theme:updated";
    IpcChannel["RestoreProgress"] = "restore-progress";
    IpcChannel["UpdateError"] = "update-error";
    IpcChannel["UpdateAvailable"] = "update-available";
    IpcChannel["UpdateNotAvailable"] = "update-not-available";
    IpcChannel["DownloadProgress"] = "download-progress";
    IpcChannel["UpdateDownloaded"] = "update-downloaded";
    IpcChannel["DownloadUpdate"] = "download-update";
    IpcChannel["DirectoryProcessingPercent"] = "directory-processing-percent";
    IpcChannel["FullscreenStatusChanged"] = "fullscreen-status-changed";
    IpcChannel["HideMiniWindow"] = "hide-mini-window";
    IpcChannel["ShowMiniWindow"] = "show-mini-window";
    IpcChannel["ReduxStoreReady"] = "redux-store-ready";
    // Search Window
    IpcChannel["SearchWindow_Open"] = "search-window:open";
    IpcChannel["SearchWindow_Close"] = "search-window:close";
    IpcChannel["SearchWindow_OpenUrl"] = "search-window:open-url";
    //Store Sync
    IpcChannel["StoreSync_Subscribe"] = "store-sync:subscribe";
    IpcChannel["StoreSync_Unsubscribe"] = "store-sync:unsubscribe";
    IpcChannel["StoreSync_OnUpdate"] = "store-sync:on-update";
    IpcChannel["StoreSync_BroadcastSync"] = "store-sync:broadcast-sync";
    // Provider
    IpcChannel["Provider_AddKey"] = "provider:add-key";
    //Selection Assistant
    IpcChannel["Selection_TextSelected"] = "selection:text-selected";
    IpcChannel["Selection_ToolbarHide"] = "selection:toolbar-hide";
    IpcChannel["Selection_ToolbarVisibilityChange"] = "selection:toolbar-visibility-change";
    IpcChannel["Selection_ToolbarDetermineSize"] = "selection:toolbar-determine-size";
    IpcChannel["Selection_WriteToClipboard"] = "selection:write-to-clipboard";
    IpcChannel["Selection_SetEnabled"] = "selection:set-enabled";
    IpcChannel["Selection_SetTriggerMode"] = "selection:set-trigger-mode";
    IpcChannel["Selection_SetFilterMode"] = "selection:set-filter-mode";
    IpcChannel["Selection_SetFilterList"] = "selection:set-filter-list";
    IpcChannel["Selection_SetFollowToolbar"] = "selection:set-follow-toolbar";
    IpcChannel["Selection_SetRemeberWinSize"] = "selection:set-remeber-win-size";
    IpcChannel["Selection_ActionWindowClose"] = "selection:action-window-close";
    IpcChannel["Selection_ActionWindowMinimize"] = "selection:action-window-minimize";
    IpcChannel["Selection_ActionWindowPin"] = "selection:action-window-pin";
    IpcChannel["Selection_ProcessAction"] = "selection:process-action";
    IpcChannel["Selection_UpdateActionData"] = "selection:update-action-data";
    IpcChannel["Selection_GetLinuxEnvInfo"] = "selection:get-linux-env-info";
    // Memory
    IpcChannel["Memory_Add"] = "memory:add";
    IpcChannel["Memory_Search"] = "memory:search";
    IpcChannel["Memory_List"] = "memory:list";
    IpcChannel["Memory_Delete"] = "memory:delete";
    IpcChannel["Memory_Update"] = "memory:update";
    IpcChannel["Memory_Get"] = "memory:get";
    IpcChannel["Memory_SetConfig"] = "memory:set-config";
    IpcChannel["Memory_DeleteUser"] = "memory:delete-user";
    IpcChannel["Memory_DeleteAllMemoriesForUser"] = "memory:delete-all-memories-for-user";
    IpcChannel["Memory_GetUsersList"] = "memory:get-users-list";
    IpcChannel["Memory_MigrateMemoryDb"] = "memory:migrate-memory-db";
    // TRACE
    IpcChannel["TRACE_SAVE_DATA"] = "trace:saveData";
    IpcChannel["TRACE_GET_DATA"] = "trace:getData";
    IpcChannel["TRACE_SAVE_ENTITY"] = "trace:saveEntity";
    IpcChannel["TRACE_GET_ENTITY"] = "trace:getEntity";
    IpcChannel["TRACE_BIND_TOPIC"] = "trace:bindTopic";
    IpcChannel["TRACE_CLEAN_TOPIC"] = "trace:cleanTopic";
    IpcChannel["TRACE_TOKEN_USAGE"] = "trace:tokenUsage";
    IpcChannel["TRACE_CLEAN_HISTORY"] = "trace:cleanHistory";
    IpcChannel["TRACE_OPEN_WINDOW"] = "trace:openWindow";
    IpcChannel["TRACE_SET_TITLE"] = "trace:setTitle";
    IpcChannel["TRACE_ADD_END_MESSAGE"] = "trace:addEndMessage";
    IpcChannel["TRACE_CLEAN_LOCAL_DATA"] = "trace:cleanLocalData";
    IpcChannel["TRACE_ADD_STREAM_MESSAGE"] = "trace:addStreamMessage";
    // API Server
    IpcChannel["ApiServer_Start"] = "api-server:start";
    IpcChannel["ApiServer_Stop"] = "api-server:stop";
    IpcChannel["ApiServer_Restart"] = "api-server:restart";
    IpcChannel["ApiServer_GetStatus"] = "api-server:get-status";
    IpcChannel["ApiServer_Ready"] = "api-server:ready";
    // NOTE: This api is not be used.
    IpcChannel["ApiServer_GetConfig"] = "api-server:get-config";
    // Eureka Instance（F21 E4，2026-10-05）——E60 多开产品内入口（内部 IPC，非 public 契约）
    IpcChannel["EurekaInstance_GetInfo"] = "eureka-instance:get-info";
    IpcChannel["EurekaInstance_PreviewSpawn"] = "eureka-instance:preview-spawn";
    IpcChannel["EurekaInstance_Spawn"] = "eureka-instance:spawn";
    // F21 R4-B（2026-10-06）：多开配置 seed 一次性读取（读后即删，单向播种导入面）
    IpcChannel["EurekaInstance_ReadSeed"] = "eureka-instance:read-seed";
    // F21 R8-1b（2026-10-07）：就绪判定（runtime_ports 出现 + vite/api 口 LISTENING；三段式反馈）
    IpcChannel["EurekaInstance_AwaitReady"] = "eureka-instance:await-ready";
    // Anthropic OAuth
    IpcChannel["Anthropic_StartOAuthFlow"] = "anthropic:start-oauth-flow";
    IpcChannel["Anthropic_CompleteOAuthWithCode"] = "anthropic:complete-oauth-with-code";
    IpcChannel["Anthropic_CancelOAuthFlow"] = "anthropic:cancel-oauth-flow";
    IpcChannel["Anthropic_GetAccessToken"] = "anthropic:get-access-token";
    IpcChannel["Anthropic_HasCredentials"] = "anthropic:has-credentials";
    IpcChannel["Anthropic_ClearCredentials"] = "anthropic:clear-credentials";
    // ExternalApps
    IpcChannel["ExternalApps_DetectInstalled"] = "external-apps:detect-installed";
    // OCR
    IpcChannel["OCR_ocr"] = "ocr:ocr";
    IpcChannel["OCR_ListProviders"] = "ocr:list-providers";
    // OVMS
    IpcChannel["Ovms_IsSupported"] = "ovms:is-supported";
    IpcChannel["Ovms_AddModel"] = "ovms:add-model";
    IpcChannel["Ovms_StopAddModel"] = "ovms:stop-addmodel";
    IpcChannel["Ovms_GetModels"] = "ovms:get-models";
    IpcChannel["Ovms_IsRunning"] = "ovms:is-running";
    IpcChannel["Ovms_GetStatus"] = "ovms:get-status";
    IpcChannel["Ovms_RunOVMS"] = "ovms:run-ovms";
    IpcChannel["Ovms_StopOVMS"] = "ovms:stop-ovms";
    // CherryAI
    IpcChannel["Cherryai_GetSignature"] = "cherryai:get-signature";
    // Local Transfer
    IpcChannel["LocalTransfer_ListServices"] = "local-transfer:list";
    IpcChannel["LocalTransfer_StartScan"] = "local-transfer:start-scan";
    IpcChannel["LocalTransfer_StopScan"] = "local-transfer:stop-scan";
    IpcChannel["LocalTransfer_ServicesUpdated"] = "local-transfer:services-updated";
    IpcChannel["LocalTransfer_Connect"] = "local-transfer:connect";
    IpcChannel["LocalTransfer_Disconnect"] = "local-transfer:disconnect";
    IpcChannel["LocalTransfer_ClientEvent"] = "local-transfer:client-event";
    IpcChannel["LocalTransfer_SendFile"] = "local-transfer:send-file";
    IpcChannel["LocalTransfer_CancelTransfer"] = "local-transfer:cancel-transfer";
    // F3-A（f26·2026-11-07）：UI 唯一模式通道——渲染层 → 主进程（读机器令牌）→ POST 桥。
    // 与 IpcChannel.ts 的 EurekaApplyTier 保持同步（Vite 默认先解析 .js，缺此键会使 UI 通道失效）。
    IpcChannel["EurekaApplyTier"] = "eureka:apply-tier";
    // F3-A（f26·2026-11-07）：启动回读档位（GET 桥，公开只读；渲染层据此同步 UI）。
    IpcChannel["EurekaGetTier"] = "eureka:get-tier";
    // f26 W4-M1c（C5）·2026-11-08：madoka 层启闭同步（与 IpcChannel.ts 的 EurekaSetMadokaEnabled 保持同步）。
    IpcChannel["EurekaSetMadokaEnabled"] = "eureka:set-madoka-enabled";
    // f48 W4-C4（2026-12-04）：eureka 托盘/退出/健康/隐藏 IPC（与 IpcChannel.ts 同键同值；内部通道）。
    IpcChannel["EurekaTray_GetHealth"] = "eureka:tray:get-health";
    IpcChannel["EurekaTray_HealthChanged"] = "eureka:tray:health-changed";
    IpcChannel["EurekaTray_HideAll"] = "eureka:tray:hide-all";
    IpcChannel["EurekaTray_ShowAll"] = "eureka:tray:show-all";
    // 测试自省通道（N5）：仅 EUREKA_TEST_HOOKS=1 注册/preload 暴露，生产禁用。
    IpcChannel["EurekaTest_RequestClose"] = "eureka.test.requestClose";
    IpcChannel["EurekaTest_TrayInvoke"] = "eureka.tray.invoke";
    IpcChannel["EurekaTest_ExitRequest"] = "eureka.exit.request";
    IpcChannel["EurekaTest_TrayDescribe"] = "eureka.tray.describe";
    IpcChannel["EurekaTest_WindowDescribe"] = "eureka.window.describe";
    IpcChannel["EurekaTest_Describe"] = "eureka.test.describe";
    // Analytics
    IpcChannel["Analytics_TrackTokenUsage"] = "analytics:track-token-usage";
})(IpcChannel || (IpcChannel = {}));
