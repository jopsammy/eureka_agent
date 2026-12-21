# f39 W1-K2 · opencode 核 dist 构建证据（2026-11-06）

> 只做构建 + 静态验证；**未重启共享核（4096 / pid 12348）或桥（8770 / pid 23272）**，未启 dev，未改 public/cherry。

## 一、构建命令

构建前因 Windows 锁定运行中的 `opencode.exe`，将旧 `dist` **原子重命名保留**为：
`opencode/packages/opencode/dist_prev_20261105_w1k2`（运行中的 pid 12348 不受影响，端口/健康不变）。

```powershell
cd D:\eureka_agent\opencode\packages\opencode
bun run script/build.ts --single --skip-install
```

- **RC = 0**
- **耗时 = 37.35 s**
- 命令依据：`packages/opencode/package.json` 的 `build` = `bun run script/build.ts`；opencode `AGENTS.md` 允许单目标构建。
- 构建日志：`build.log`（含 `Loaded models.dev snapshot` / `building opencode-windows-x64` / `Smoke test passed`）

## 二、dist 结果

| 项 | 值 |
|---|---|
| dist 路径 | `D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64` |
| 可执行文件 | `...\dist\opencode-windows-x64\bin\opencode.exe` |
| version | **`0.0.0-dev-202611061357`**（`package.json` + smoke `--version` 一致） |
| 大小 | 176,501,248 bytes |
| mtime | 2026-11-06T21:58:19.0288757+08:00 |
| SHA256 | `BA4F04FD44A3B026671F176912F84AF7884676E00DED15D3BBBE9070481E39A6` |
| 旧 dist 备份 | `...\dist_prev_20261105_w1k2\opencode-windows-x64\bin\opencode.exe` |
| 旧 SHA256 / mtime | `46838B0CA206CBCA058FC04FD36315F16CC498975EFD99771794A8E4671DE2CC` / 2026-10-24T12:07:24.2093266+08:00 |

构建模式：`--single`（win32-x64）+ `--skip-install`，**包含嵌入 Web UI**（`createEmbeddedWebUIBundle` 执行，`packages/app/dist` 已生成）；未手工改 generated。

## 三、dist 静态验证（关键字符串）

对新 `opencode.exe` 原始字节扫描：

| 字符串 | 命中次数 |
|---|---|
| `affectedSessionIds` | 4 |
| `cancelBackgroundJobs` | 3 |
| `parentSessionId` | 4 |
| `cancelledSessionIds` | 6 |
| `unresolvedSessionIds` | 2 |

证据：`dist_strings.txt`。说明新闭包/响应字段已进入产物（minify 保留属性名）。

## 四、受影响测试（构建后复跑，RC=0）

| 命令 | 结果 | 日志 |
|---|---|---|
| `bun test test/session/cancel-background-jobs.test.ts` | 4 pass / 0 fail | `test_3layer.log` |
| `bun test test/session/prompt.test.ts -t "cancel returns the running target session id"` | 1 pass | `test_target_cancel.log` |
| `bun test test/server/httpapi-session.test.ts` | 24 pass / 0 fail | `test_httpapi_session.log` |

## 五、共享面未动确认

- 核 pid **12348** 存活；LISTEN `127.0.0.1:4096` owner = **12348**；`GET http://127.0.0.1:4096/api/health` → **200 `{"healthy":true}`**
- 桥 pid **23272** 存活；LISTEN `127.0.0.1:8770` owner = **23272**
- lease：`state=ready`、`pid=12348`、`actualPort=4096`、`guardPid=15000`
- 未执行 `kernel_standalone --stop` / 任何 kill / 任何 dev 启动

## 六、是否可安全重启

**构建产物已就绪且 smoke 通过；但“现在直接重启共享核”不是本叶可单方执行的动作。**

- 技术层面：新 `dist/.../opencode.exe` 可被 guardian 的 `DEFAULT_KERNEL_BIN` 直接加载；旧产物已备份可回退。
- 纪律层面：共享核 4096 重启会重置全部支线会话，必须走 `§4.15` 跨线协同 + 人类窗口（`cross-branch-coordination`），不得本叶单方重启。
- 风险点：旧核当前仍从被重命名后的 `dist_prev_20261105_w1k2` 文件运行（进程仍存活/健康）；**下次重启后** guardian 将自动使用新 `dist`。若直接删 `dist_prev` 会破坏当前运行进程的磁盘引用，**回退/清理必须在新核重启成功且旧 pid 退出后再做**。

## 七、重启后的 live 验证建议（供人类/协同窗口）

1. 优先在 **SI / offset 独立实例**（自有核端口）验证，不占用共享 4096；共享核重启后再做正式三源对账。
2. 真实核探针：
   - 建 A（root）→ B（child，等其 job completed）→ C（grandchild，running）。
   - `POST /session/A/abort`（带 terminal body）→ 断言 `affectedSessionIds` 含 C；target 自身 running 时也含 A。
   - `GET /session/status` 断言 A/B/C 均不再 busy。
3. U0 桥：`POST /api/session/A/interrupt` → 断言 `{"data":{"affectedSessionIds":[...]}}` 非空；`POST /api/governance/child/C/interrupt` → settlement 字段保留且含 `affectedSessionIds`。
4. 失败/缺失断言：目标 running 但 K 不含目标 ⇒ `R-TARGET-MISSING` 红；3 层 C 未停而由 `/children` 树腿兜底 ⇒ `R-KERNEL-RECURSE-GAP` 红。
5. 回退命令（仅协调窗口内、先停核）：停止 guardian/核 → `Rename-Item dist dist_w1k2_new` → `Rename-Item dist_prev_20261105_w1k2 dist` → 重启 guardian。
