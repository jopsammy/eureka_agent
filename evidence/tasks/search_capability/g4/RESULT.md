# G4 — 设置页「上传文件到 DeepSeek」子区（叶实现 + 自测）

> 位点：`EurekaConfigSettings.tsx` → 「搜索与文件」SettingGroup 内新增子区。
> 契约：消费 preload `window.api.eurekaFiles.upload({filePath,purpose})` →
> `{success, data?{id,filename,bytes,purpose,created_at}, error?{code,message}}`（通道 `eureka-files-upload`）。

## 新增子区字段

| 字段 / 动作 | 机判锚 | 说明 |
|---|---|---|
| 选择文件 | `data-eureka-files-upload-pick` | 调 `window.api.file.select({properties:['openFile']})`，取首个 `FileMetadata.path`（仅存路径/名，不存文件内容） |
| 已选展示 | `data-eureka-files-upload-selected` | 文件名（回落路径） |
| purpose 下拉 | `data-eureka-files-upload-purpose` | 默认 = 分区 `filesDefaultPurpose`，可本地覆盖（`uploadPurposeOverride ?? filesDefaultPurpose`） |
| 上传按钮 | `data-eureka-files-upload-button` | 调 `window.api.eurekaFiles.upload`；无文件 / uploading 时禁用 |
| file_id 只读框 | `data-eureka-files-upload-file-id` | 成功后展示 `data.id` |
| 复制按钮 | `data-eureka-files-upload-copy` | `navigator.clipboard.writeText`；失败置 copy-state=`failed` 并展示提示 |
| 状态行 | `data-eureka-files-upload-status` / `-error` / `-copy-state` | idle/uploading/success/error；error 显示 `code + message` |
| 提示 | `data-eureka-files-upload-hint` | 贴 file_id 到对话 / agent 调 `attach_file` |

约束落实：不上传密钥；文件内容不进入 renderer 状态（仅路径 + IPC 信封结果）；单次一个文件。
`files_provider_unavailable` → `formatUploadError` 追加「桥未配置 DeepSeek 密钥」。

## 文件选择 API

复用 cherry 既有能力 `window.api.file.select(options)`（`IpcChannel.File_Select` → `FileStorage.selectFile`），
返回 `FileMetadata[] | null`（含 `path`，不含内容）。**未新建 IPC**。

## i18n（三语言追加 10 key，`settings.eureka.files.*`）

`uploadTitle / uploadPick / uploadPurpose / uploadButton / uploading / uploadFailed / uploadFileId / uploadCopy / uploadCopied / uploadHint`
（zh-cn / en-us / zh-tw；JSON 解析校验通过）。

## 测试

- 文件：`src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts`（jsdom `renderer` project）。
- 新增 `runEurekaFileUpload` / `formatUploadError` 纯逻辑 wiring 组（mock `window.api.eurekaFiles.upload`，不真上传）：
  成功折叠 / 失败携带 code+message / provider 不可用可读提示 / IPC 异常→`files_ipc_error` / 缺 `data.id` 不判成功（各含红先证）。
- 结果：`vitest run --project renderer <该文件>` → **12 tests passed**（原 8 + 新 4，全绿，RC=0）。
  运行方式：本机 node 经 Python subprocess 调用 `node node_modules/vitest/vitest.mjs`（AGENTS 工具链约束）。

## 残余 / 交接

- 契约中「组件渲染冒烟」：mount React 树属「渲染组件测试」，按 AGENTS §4.8 只能走 `renderer-browser` project；
  本叶可写面不含 `vitest.config.ts`（无法把 `.test.ts` 加入 browser include），故改为 **mock 化 wiring 纯逻辑冒烟**（AGENTS §4.8 例外允许）。
  → 若需真 Chromium 组件冒烟，需主线程在 `vitest.config.ts` 的 `renderer-browser.include` 增列并另立 `.tsx`（超出本叶写面）。
- 未跑全量 typecheck/lint（成本窗口限制）；组件类型依赖 preload `WindowApiType`（含 `eurekaFiles`），结构上匹配。
- `files_provider_unavailable` 的「桥未配置密钥」为中文硬编码提示（无对应 i18n key，任务未给）；其余界面文案走 i18n。
