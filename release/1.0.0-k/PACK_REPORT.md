# Eureka Agent 1.0.0-k 打包报告（PACK_REPORT）

- **日期**：2026-12-22
- **版本**：`1.0.0-k`
- **版本变更**：`cherry-studio-v1.9/package.json` `version` 由 `1.0.0-j` 改为 `1.0.0-k`（仅此字段；业务代码未改）
- **旧 dist 归档**：原 `cherry-studio-v1.9/dist`（1.0.0-j 构建，含 win-unpacked）已整目录移动至 `D:\eureka_agent_archive_20261222\external\cherry-artifacts\dist-1.0.0-j-20261222\`

## 包含的 1.0.0-k 三项修复摘要

1. **声明层同源 + legacy 限定**：`resource_boundary_declaration.schema.json` 的 27 条默认声明与 Python `DEFAULT_DECLARATIONS`、Cherry TS `a3Boundary.ts` 逐条对齐；`rules-0`（双本及打包模板）补充「legacy 核限定」口径。
2. **attach_file 桥密钥与降级**：桥侧按 `provider_keys` overlay 读取密钥；附加文件读取不可读时返回 503（可读 503 语义）。
3. **多实例档位**：修复常规模式（regular mode）token；增加跨窗口 `eureka:tier-changed` 同步提示。

## Preflight（`node.exe scripts/packaging-preflight.js`，cwd `cherry-studio-v1.9`）

- 结果：`rc=0`，耗时 1.97s
- 汇总：**PASS=329 WARN=3 FAIL=0**
- WARN（均为清理源不存在提示，非阻断）：
  - `modules/模块0_核适配层/data/cui/ROOT`
  - `modules/模块14_崔判官系统/cui/native/target/release/deps`
  - `modules/模块17_anyaforger-system/.pytest_cache/v/cache/lastfailed`
- 完整日志：`release/1.0.0-k/preflight.log`

## 打包

- 方式：`python run_pnpm.py pack:win:x64`（仓库根，内部切 `cherry-studio-v1.9`；直接成功，未走降级重试路径）
- 返回码：`PACK_RC=0`
- 耗时：`280.9s`

## 产物验证

- 路径：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-k-x64-setup.exe`
- 大小：`806,575,014 bytes`
- mtime：`2026-12-22T04:16:21`
- sha256：`13c00168ff6b192200c24e3aaab51336b31e0e48560e6e018a178f0949781453`
- VersionInfo：`FileVersion=1.0.0-k`、`ProductVersion=1.0.0-k`、`ProductName=Eureka Agent`、`CompanyName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`
- `dist` 顶层：`Eureka-Agent-1.0.0-k-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`
- `win-unpacked` 顶层：`Eureka Agent.exe`、`resources/`（含 `app.asar`、`app.asar.unpacked/`、`runtime/` 等）、`locales/` 以及 Electron 运行库；`win-unpacked/Eureka Agent.exe` FileVersion 同为 `1.0.0-k`

## staged / runtime 核对

- `resources/runtime/manifest.json`：`components.bridge_guardian.version` / `templates.version` / `modules.version` / `public.version` 均为 `1.0.0-k`，`generatedAt=2026-12-21T20:12:06.974Z`
- staged `resources/runtime/public/config_template/resource_boundary_declaration.schema.json` 含 **27** 条默认声明（sha256 `63f60f5b263a52ef96206f41106fa42a2c92a939a3d75f96a7d02dd4d5cb4f0f`，与 `public/` 源及 dist 内副本逐字节一致）
- staged 与 dist 的 `templates/eureka/rules/rules-0.md` 均含「legacy 核限定」段
- 仓库核对：`test_reports/` 仅 `.gitkeep`；`git status --short` 仅原有 1.0.0-k 三项修复源码/规则改动 + `cherry-studio-v1.9/package.json` + 变更档 `archive/epoch-1-trae/documents/20261222_模块0_版本号1.0.0-k.md` + `release/1.0.0-k/`，无构建产物跟踪或密钥泄漏；未 commit/push

## 备注

- `typecheck:web` 既有 23 errors 未变（本叶未重跑）
- 目标机安装 / 首启 / 干净机 / 签名信任链待人类验证
- 未执行 git commit/push
