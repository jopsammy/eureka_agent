# Cherry 构建证据（2026-12-18 会话映射全量幂等统一 · 叶 C）

## 第一轮构建（a–d / workspaceRoot / SI scope）

- 构建命令：`pnpm.cmd exec electron-vite build`（cwd=`D:\eureka_agent\cherry-studio-v1.9`，等价 `run_pnpm.py exec electron-vite build` 全量日志落盘）
- 构建日志：`test_reports/session_idempotency_20261218/evidence/cherry_build.log`
- 构建返回码：`EXIT_CODE = 0`
- `out/` 原始备份：`test_reports/session_idempotency_20261218/evidence/out_backup_pre_unify/`（复制前/后目录字节数均 = 124,346,947 bytes）
- `out/main/index.js`：mtime `2026-12-18T01:29:14.001339`，size `27,253,454`，SHA256 `fa9171dfeff13b2f3288ff3a3c7def478edfeb7f8268b71807ddcf3f94cf80`

## 第二轮构建（e–h 跨实例一致性：backfill 不覆盖/不复活 · patch/sync 不回滚改名）

- 构建日志：`test_reports/session_idempotency_20261218/evidence/cherry_build2.log`
- 构建返回码：`EXIT_CODE = 0`
- 原备份 `out_backup_pre_unify/` 保留不变（未覆盖）

### 构建产物（最新）

| 项 | 值 |
|---|---|
| 路径 | `D:\eureka_agent\cherry-studio-v1.9\out\main\index.js` |
| mtime | `2026-12-18T01:32:58.133974`（本地时间） |
| size | `27,255,451` bytes |
| SHA256 | `1891c6e46984d574e001e7a11883e6e604dd63ae88c3384713c958ce0815be17` |

### mtime 对比（产物晚于本次 src 最新 mtime）

| 源文件 | mtime |
|---|---|
| `workspaceSessionDirectory.ts` | 2026-12-18T01:31:32.432132 |
| `SessionService.ts` | 2026-12-18T01:31:37.952753 |
| `EurekaAgentService.ts` | 2026-12-18T01:27:56.907354 |
| `__tests__/workspaceSessionDirectory.test.ts` | 2026-12-18T01:31:12.021828 |
| `__tests__/SessionService.sessionDirectory.test.ts` | 2026-12-18T01:31:17.440758 |
| `__tests__/EurekaAgentService.kernelMirrorWorkspace.test.ts` | 2026-12-18T01:27:07.310360 |

结论：`out/main/index.js` mtime（01:32:58）晚于全部改动 src 的最新 mtime（01:31:37）。

### 新语义标记（`out/main/index.js` 计数）

- `listKnownRootSessionIds`: 2
- `preserveDirectoryDisplayName`: 3
- `kernelMirrorCherryId`: 2
- `findLiveRootSessionByKernelId`: 2
- `self-iteration-`: 7
- `workspaceRoot`: 29

## 测试日志

- RED（第一轮）：`evidence/cherry_red.log`（实现前 3 目标测试文件失败，17 项失败断言）
- GREEN（第一轮）：`evidence/cherry_green.log`（3 files passed / 77 tests passed / 0 failed）
- REGRESS（第一轮）：`evidence/cherry_regress.log`（7 files passed / 177 tests passed / 0 failed）
- RED（第二轮）：`evidence/cherry_red2.log`（5 项失败：listKnownRootSessionIds 未实现 + e/f/g/h 未修复）
- GREEN（第二轮）：`evidence/cherry_green2.log`（3 files passed / 82 tests passed / 0 failed）
- REGRESS（第二轮）：`evidence/cherry_regress2.log`（1 failed / 6 passed files；1 failed / 181 passed tests — 失败项 = 既有 `SessionService.e62.test.ts` A4-dedup，其断言「本地行权威 name=local-authoritative」与冻结口径「目录 name 显示权威」+ backfill 跳过既有目录行冲突，已作为闸门包返回 group lead 裁决）
- REGRESS（第三轮，e62 A4-dedup 对齐新口径后；仅测试变更、src 无改动、不重复 build）：`evidence/cherry_regress3.log` — Test Files 7 passed (7)，Tests 182 passed (182)，0 failed
  - `out/main/index.js` 复核：mtime `2026-12-18T01:32:58.133974` / size `27,255,451` / SHA256 `1891c6e46984d574e001e7a11883e6e604dd63ae88c3384713c958ce0815be17`（与第二轮构建产物一致）
  - 仅 `SessionService.e62.test.ts` mtime 更新（2026-12-18T01:33:46.495882），src 全部早于 out build（最新 src 01:31:37），无需重建。

## 第四轮构建（Phase 2 FAIL 修复：根出生目录 upsert 保留目录 name · SI env trim）

- 构建日志：`test_reports/session_idempotency_20261218/evidence/cherry_build3.log`
- 构建返回码：`EXIT_CODE = 0`
- 原备份 `out_backup_pre_unify/` 保留不变（未覆盖）

### 构建产物（最新）

| 项 | 值 |
|---|---|
| 路径 | `D:\eureka_agent\cherry-studio-v1.9\out\main\index.js` |
| mtime | `2026-12-18T01:42:38.952249`（本地时间） |
| size | `27,255,865` bytes |
| SHA256 | `df0d997778c910282b8065615a3dcc986fa60755bbc47b577ac9731e888446ab` |

### mtime 对比

| 源文件 | mtime |
|---|---|
| `workspaceSessionDirectory.ts` | 2026-12-18T01:41:55.288880 |
| `SessionService.ts` | 2026-12-18T01:41:54.954777 |
| `EurekaAgentService.ts` | 2026-12-18T01:27:56.907354 |
| `__tests__/workspaceSessionDirectory.test.ts` | 2026-12-18T01:41:41.995979 |
| `__tests__/SessionService.sessionDirectory.test.ts` | 2026-12-18T01:41:41.355772 |

结论：`out/main/index.js` mtime（01:42:38）晚于全部改动 src 最新 mtime（01:41:55）。

### 新语义标记

- `preserveDirectoryDisplayName`: 4
- `listKnownRootSessionIds`: 2
- `kernelMirrorCherryId`: 2
- `self-iteration-`: 7

## 第四轮测试日志

- RED（第四轮）：`evidence/cherry_red3.log` — 3 failed（c) 目录 name 被 custom-title 覆盖 / i) 预置目录新名被覆盖 / SI env `' 1 '` 未 trim）
- GREEN（第四轮）：`evidence/cherry_green3.log` — Test Files 3 passed (3)，Tests 84 passed (84)，0 failed
- REGRESS（第四轮）：`evidence/cherry_regress4.log` — Test Files 7 passed (7)，Tests 184 passed (184)，0 failed
