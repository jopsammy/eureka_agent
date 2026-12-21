# release_1_0_0_h / version 报告

## 改动

- `cherry-studio-v1.9/package.json`：`version` 字段 `1.0.0-g` → `1.0.0-h`（仅此字段变化，JSON 解析合法，顶层 14 键）。
- 新增 `.trae/documents/20261220_模块0_版本号1.0.0-h.md`。
- 本报告及 `test_reports/release_1_0_0_h/version/**` 证据。

## 本轮版本包含项（简述）

- 修复 HSG / CUI 辅助守护进程 cwd 保留名问题。
- 打包态深隔离自迭代多开支持扩展（含多开浅隔离新窗口支持延续）。
- blackbox 诊断导出增强。
- 准备重新打包。

## 验证

- Python `json.loads` 解析通过，`version=1.0.0-h`。
- 变更前后 JSON 深度对比：`changed_keys=["version"]`，`only_version_changed=true`。
- 行级 diff：仅 package.json 第 3 行变化。
- SHA256：before `4DD73F05D8FE690DF7A2696D3C541B8505BF0189331C33C69910FF1D2F41B7CB`；after `C1C41429B3FDB304F1F8B3322113A1D24DB673AAC7AE83D24E4A02CC06B7FDE7`（before 哈希与 1.0.0-g 文档 after 哈希一致，可交叉验证）。

## 未改动（只报告）

- `cherry-studio-v1.9/resources/runtime/manifest.json` 4 处组件版本仍为 `1.0.0-g`（第 44/155/166/177 行：bridge_guardian / templates / modules / public）。
- `src/main/services/blackbox/__tests__/targetDiagnostics.test.ts` 3 处夹具字符串 `1.0.0-g`（第 149/196/475 行，测试夹具，未改）。
- 未运行打包、未改锁文件/源码/current-note/public。

## 证据文件

- `test_reports/release_1_0_0_h/version/package_json.before.json`
- `test_reports/release_1_0_0_h/version/package_json.diff`
- `test_reports/release_1_0_0_h/version/readback.txt`
- `test_reports/release_1_0_0_h/version/diff_readback.txt`
- `test_reports/release_1_0_0_h/version/git_diff_excerpt.txt`
- `test_reports/release_1_0_0_h/version/verification.json`
- `test_reports/release_1_0_0_h/version/REPORT.md`
