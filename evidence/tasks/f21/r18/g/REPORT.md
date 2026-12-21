# F21 R18 lane G 报告：核侧 grep 修复 P0（解析容错）+ P1（limit 默认 + max-filesize 参数化）

> 时间：2026-10-12 凌晨（本机）｜人类批语：「D系列优化批准 / grep 修复批准」｜涉核定向修复（S1 先例：最小 diff + 留痕）
> 纪律：只动 `packages/core` 三个源/测文件 + 新增 1 测文件（`git status` 其余脏文件为他 lane 既有改动，非本批）；未重启共享核/桥/dev；无窗；单跑 ≤5min；自起 PID 精确清理。

## 0. TL;DR

- **P0 根因实锤 + 修复**：非 UTF-8 行时 rg `--json` 输出 `{"lines":{"bytes":base64}}`（缺 `text`）→ 修前 schema 必炸 "Invalid ripgrep match output"；>64KB 单记录 → 必炸 "Ripgrep JSON record exceeded 65536 bytes"。修复 = 双形态解码（bytes→lossy text）+ 坏记录跳过计数告警 + 4KiB 文本裁剪（下游 2000 截断不变）+ >16MB 整体跳过。**单坏行不再杀死整单**。
- **P1 实现于 v2 工具/服务层**（`core/tool/grep.ts` 默认 `limit=1000`、`maxFileSize=1MiB`；`ripgrep.ts` 透传 `--max-filesize`），**附重要更正**：生产会话面实际是 **legacy grep**（固定 limit=100、无 maxfs；57/218 生产输出带 "(more matches available)" 实证）——D2 的 limit 归因错位；P0 修复两栈通吃，legacy 的 maxfs 未接线（登记为未闭合/另批）。
- **红→绿（同装置三对齐）**：服务级 4 fail→8 pass；隔离核旧（deployed exe）→ 新（staged rebuild）：`/find` **500 → 200（n=3）**；会话 grep `NEEDLE_A` **error → completed "Found 3 matches"**；相关套件 39 pass/0 fail；typecheck EXIT=0。
- **构建**：bun 单目标 staging 构建 37s（smoke 通过，SHA256 `F0BEE019…`）；in-place dist 替换被共享核文件锁阻（PID 36412），**未强推**（未闭合项）。
- **回退**：源码反向 diff（`out/final_source.diff`）+ dist 快照（`snapshots/dist_pre/…`，`B9847E38…`）。

## 1. 红先证（观测层先行，三级）

| 级 | 装置 | RED（修前） | GREEN（修后） |
|---|---|---|---|
| raw rg | `out/red_rg_raw.json` | bytes 记录无 text（schema 必炸）；70KB 行记录 70,212B | —（两形态均被记录） |
| 服务级（bun test） | `out/red_service_test.log` → `out/green_service_test.log` | 3 pass / **4 fail**（错误串与生产逐字一致） | **8 pass / 0 fail** |
| 隔离核 4611（deployed exe） | `isolated/old/out/live_result_old.json` | `/find` **500**；会话 grep error `Invalid ripgrep match output` | — |
| 隔离核 4611（staged rebuild） | `isolated/new/out/live_result_new.json` | — | `/find` **200 n=3**（ascii+gbk+长行；长行 text_len=2003 截断）；会话 **completed "Found 3 matches"** |

消融（工具级默认值承重性，`out/ablation_limit_red.log` / `ablation_maxfs_red.log`）：limit 默认还原 MAX_SAFE_INTEGER → 收 1200 ≠ 1000（红）；去 maxfs 默认 → big.txt 复现（红）；还原全绿。

## 2. 器械自检（§4.13）

两跑均全真：注入发生性（user part 落库）、调用命中（grep_calls_total=3）、端口 owner == 自起 PID、kernel_alive、session_db_hits=1；RG 二进制 preseed（`DECDD499…` = D1 标定一致）；隔离核启动日志确认加载 preseeded rg（首跑曾因 GitHub 下载 rg 失败而无效——已修夹具并重跑，失败现场如实否定）。**共享核 DB（opencode-dev.db）前后 mtime 一致（未触碰）**。

## 3. 构建与 dist 基线

| 件 | 路径 | SHA256 | 备注 |
|---|---|---|---|
| 修前 dist exe（deployed，锁定中） | `snapshots/dist_pre/opencode-windows-x64/bin/opencode.exe` | `B9847E38CE1BBE8165F15799CB20B6173A397960012C3C921BCB3CAD8FF5A1DF` | 143,625,216B；写锁=共享核 PID 36412 |
| 修后 staging exe（新构建） | `build/opencode-windows-x64/bin/opencode.exe` | `F0BEE0190F2D066616EA6767BA617D3ADFEB40F29A6429274AD02801C274CEAE` | 175,967,232B；`--version` = `0.0.0-dev-202610111842`；全量（含 web UI embed） |
| 修前源码 | `snapshots/src_pre/`（git blob 逐字节校验一致） | 见 `out/hashes.json` | ripgrep.ts `5841B450…` / tool_grep.ts `E2D59350…` |
| 修后源码 | `snapshots/src_post/` | 见 `out/hashes.json` | ripgrep.ts `F9D6341A…` / tool_grep.ts `3F186EFA…` |

构建方式 = temp 驱动 `script/build-r18g.ts`（复制自 `script/build.ts` 改写输出根为 staging；**跑后即删**，副本留 `scripts/build_staging_r18g.ts`）+ `--skip-install` 等效（不重复装跨平台包）。**总耗时 37s（≤15min 时间盒）**。

## 4. 隔离核验证（4611，参考 probe 做法）

- 夹具：`isolated/<phase>/`（XDG 四根 + minimal config + plugin/rg preseed）+ `TEMP/opencode/r18_g/<phase>/proj/`（kernel cwd；p0 ascii/gbk/long + p1_dense 2000 命中 + p1_size big 1.6MB/small）。
- 驱动：`scripts/g1_fixture.py` + `scripts/g2_run_phase.py old|new`（HTTP `/find` 确定性 + 模型驱动 grep 逐环机判 + 器械自检 + 精确清理）。
- 结果：old=PASS（红侧预期）/ new=PASS（绿侧）——见 `isolated/*/out/live_result_*.json` 与 `live_*_log.txt`。**会话面输出证明为 legacy 工具**（`Found 100 matches (more matches available)`）——P1 在会话面不可观测（v2 层改动；agent 工具集 `tool_ids` 亦无 maxFileSize 参数）。

## 5. 未闭合项（如实登记）

1. **in-place dist 替换未做**：共享核运行中持有 exe 写锁；staging 件已产出，替换+生效需停核窗口（或下次常规重建自动携带源码修复）。
2. **legacy 面 P1 未接线**：`packages/opencode/src/tool/grep.ts` 无 max-filesize 参数（不在本批授权文件清单内）；如需生产立即可见，建议另批。
3. **D2 §5.3 归因更正**：已写入变更档；不改动 D2 报告原文（历史保真）。
4. 32MB→16MB 硬跳过阈值（`MAX_RECORD_SKIP_BYTES=16MiB`）为工程判断，无生产实测样本（U2 坏行源仍未定位——本批以合成复现闭环）。

## 6. 证据清单

- 变更档：`.trae/documents/20261012_模块0_R18核grep解析容错与参数化.md`
- 代码：`opencode/packages/core/src/{ripgrep.ts,tool/grep.ts}`；测试：`test/{ripgrep.test.ts,tool-grep.test.ts}`（入库为永久回归资产）
- 差异：`out/final_source.diff`（仅本批 4 文件）｜`out/hashes.json`｜`out/git_status.txt`
- 日志：`out/red_service_test.log`（4 fail）｜`green_service_test2.log`（8 pass；首跑 `green_service_test.log`=7 pass——GN-004 R18 建议更正已执行 2026-10-12）｜`green_tool_test.log`（2 pass）｜`green_full_tests.log`（39 pass）｜`typecheck_core2.log`（EXIT=0）｜`build_staging.log`（37s）
- 活测：`isolated/old/out/{live_result_old.json,live_old_log.txt,kernel_stdout.log}`｜`isolated/new/out/{live_result_new.json,live_new_log.txt,kernel_stdout.log}`｜`tool_ids` 与 `/find` 明细在各 result JSON
- 脚本：`scripts/{g1_fixture.py,g2_run_phase.py,build_staging_r18g.ts,red_repro.py,inspect_prod_grep.py}`
