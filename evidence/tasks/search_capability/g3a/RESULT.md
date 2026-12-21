---
timestamp: "2026-11-29 14:05:00"
issue_id: "模块0-20261129-g3a"
status: "已完成"
related_files:
  - "D:/eureka_agent/cherry-studio-v1.9/src/main/services/EurekaFilesService.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/main/ipc.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/preload/index.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/main/services/__tests__/EurekaFilesService.test.ts"
affected_modules: ["模块0"]
---

# g3a 文件代理主进程客户端 结果

## 一、交付物

| 文件 | 变更 |
|---|---|
| `src/main/services/EurekaFilesService.ts` | 新增服务类 + IPC 注册 |
| `src/main/ipc.ts` | +1 import、+1 注册调用（未改既有 handler） |
| `src/preload/index.ts` | +type import、+`eurekaFiles` 命名空间区段 |
| `src/preload/index.d.ts` | **不存在，按要求跳过** |
| `src/main/services/__tests__/EurekaFilesService.test.ts` | 新增 8 例单测 |

## 二、服务方法

- `uploadFile({ filePath, purpose? })` → `{ ok, status, file?, error? }`
  - 本地校验：缺文件 `files_file_not_found` / 非普通文件 `files_not_a_file` / 超限 `files_file_too_large`（不发请求）。
  - 大小上限：图片 64MiB / 文本 32MiB / 其他 100MiB（按扩展名近似）。
  - 手工 multipart：`purpose` 严格在 `file` 之前；显式 `Content-Length`（桥端硬要求）。
  - 超时 180s（AbortController）；错误映射：网络 `files_upstream_unreachable`、超时 `files_timeout`、503 `files_provider_unavailable`。
- `listFiles(query?)` → `{ ok, status, data?, error? }`，透传 `after/limit/order/purpose`。
- `deleteFile(fileId)` → `{ ok, status, data?, error? }`，`DELETE /api/files/:id`。
- `isAvailable()` → `boolean`（`GET /healthz`，短探测，不抛错）。
- `registerIpcHandlers()` → 注册三条通道。

## 三、IPC 通道 + preload 形状

- 通道（字面量常量，未改 `packages/shared/IpcChannel.ts/.js`）：
  - `eureka-files-upload`
  - `eureka-files-list`
  - `eureka-files-delete`
- IPC 信封：`{ success: boolean; data?; error?: { code, message } }`。
- preload：`window.api.eurekaFiles = { upload(opts), list(query?), remove(fileId) }`。

## 四、桥地址解析复用点

- 复用 `src/main/apiServer/portSpectrum.ts` 的 `resolveBridgeBaseUrl()`（与 `EurekaTuiLauncher` / `EurekaModeControlService` 同源）。
- 解析抛错时退回 `http://127.0.0.1:${EUREKA_BRIDGE_PORT || 8770}`（fail-loud WARN 后兜底）。

## 五、验证（真实数字）

- 单测：`vitest run --project main src/main/services/__tests__/EurekaFilesService.test.ts`
  - **1 test file passed / 8 tests passed / 0 failed**，duration ≈ 0.9s。
  - 覆盖：multipart 字段顺序 + Content-Length + 无 Authorization + 响应对照；缺文件；本地超限不发请求不读文件；上游 503（带 code / 裸 503）；超时；list 查询参数；delete 路径；healthz 可达性。
- 类型检查：`tsgo --noEmit -p tsconfig.node.json --composite false`
  - 本批文件 **0 error**。
  - 残留 **1 条非本批既有错误**：`src/main/services/idepanel/traceAggregator.ts(308,11)`（不在本叶写面，未触碰）。

## 六、残余风险

1. **大文件内存占用**：上传时整文件读入 `Buffer`（最坏 100MiB × 并发），峰值内存较高；桥端亦要求 `Content-Length`，暂以整体 buffer 换确定性。
2. **未用原生 FormData**：为避免 undici 隐式 `chunked`（桥端会 411）与字段顺序不可控，改手工 multipart；因此不依赖 Node FormData 兼容性。
3. **delete id 编码**：客户端 `encodeURIComponent`，桥端再 `quote(fid, safe="")`，对含 `%`/`/` 的异形 id 可能双重编码；DeepSeek 实际 id（`file-xxx`）无此问题。
4. **`isAvailable` 仅探 `/healthz`**：不代表 Files 上游可用（缺 key 时 healthz 仍 200，上传才 503）。

## 七、未闭合项

- 无（本叶范围内）。
