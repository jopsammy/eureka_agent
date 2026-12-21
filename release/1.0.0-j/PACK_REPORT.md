# Eureka Agent 1.0.0-j 打包报告（PACK_REPORT）

- **日期**：2026-12-22
- **版本变更**：`cherry-studio-v1.9/package.json` `version` 由 `1.0.0-i` 改为 `1.0.0-j`（仅此字段；业务代码未改）
- **旧 dist 归档**：原 `cherry-studio-v1.9/dist`（1.0.0-i 重建包 + win-unpacked）整目录已移动至 `D:\eureka_agent_archive_20261222\external\cherry-artifacts\dist-1.0.0-i-20261222\`

## Preflight（`node.exe scripts/packaging-preflight.js`，cwd `cherry-studio-v1.9`）

- 结果：`rc=0`，耗时 1.5s
- 汇总：**PASS=329 WARN=3 FAIL=0**
- WARN（均为清理源不存在提示，非阻断）：
  - `modules/模块0_核适配层/data/cui/ROOT`
  - `modules/模块14_运行关系系统/cui/native/target/release/deps`
  - `modules/模块17_anyaforger-system/.pytest_cache/v/cache/lastfailed`
- 完整日志：`release/1.0.0-j/preflight.log`

## 打包

- 方式：`python run_pnpm.py pack:win:x64`（仓库根，内部切 `cherry-studio-v1.9`；直接成功，未走降级路径）
- 返回码：`EXIT_CODE = 0`
- 耗时：run_pnpm.py 未打印精确耗时；由产物时间戳 `out/main` 2026-12-22T02:41:18 → setup 2026-12-22T02:46:03 约 285s（参考值）

## 产物验证

- 路径：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-j-x64-setup.exe`
- 大小：`806,596,976 bytes`
- mtime：`2026-12-22T02:46:03`
- sha256：`5fb9f91b83251c315176d66bff01e378476dad9fb26fd85448fd44a48a6ff397`
- VersionInfo：`FileVersion=1.0.0-j`、`ProductVersion=1.0.0-j`、`ProductName=Eureka Agent`、`CompanyName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`
- `dist` 顶层：`Eureka-Agent-1.0.0-j-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`（`win-unpacked` 存在）
- `builder-debug.yml`：内容为文件过滤/配置调试信息，未出现版本号字段（不含 `1.0.0-j`/`version`/`productVersion` 行）
- `resources/runtime/manifest.json`：`bridge_guardian` / `templates` / `modules` / `public` 四组件 `version=1.0.0-j`，`generatedAt=2026-12-21T18:41:37.836Z`
- `win-unpacked/resources/app.asar` 根 `package.json`：`version=1.0.0-j`、`name=EurekaAgent`
- 仓库状态：`test_reports/` 仅 `.gitkeep`；`git status --short` 仅 `M cherry-studio-v1.9/package.json`、变更档 `archive/epoch-1-trae/documents/20261222_模块0_版本号1.0.0-j.md`、未跟踪 `release/1.0.0-j/`；无被跟踪构建产物

## 备注

- `typecheck:web` 既有 23 errors 未变（本叶未运行 typecheck）。
- 目标机实装 / 首启 / 干净机 / 签名信任链待人类验证。
- 未执行 git commit/push。
