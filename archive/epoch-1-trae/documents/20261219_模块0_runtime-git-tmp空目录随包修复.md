---
timestamp: "2026-12-19 14:10:00"
issue_id: "模块0-20261219-01"
status: "已完成"
related_files:
  - "D:/eureka_agent/cherry-studio-v1.9/scripts/before-pack.js"
  - "D:/eureka_agent/cherry-studio-v1.9/electron-builder.yml"
  - "D:/eureka_agent/test_reports/packaging_run_20261218/git_tmp_fix/verify_git_tmp_fix.py"
  - "D:/eureka_agent/test_reports/packaging_run_20261218/git_tmp_fix/verify_result.json"
  - "D:/eureka_agent/test_reports/packaging_run_20261218/git_tmp_fix/static_check.txt"
affected_modules: ["模块0"]
---

# runtime/git/tmp 空目录随包修复

## 第一章：问题分析

- **问题现象**：第二轮首次成功打包的 postpack 取证发现，`resources/runtime/git/tmp` 在 staged 态存在（before-pack 创建的空目录），但 `dist/win-unpacked/resources/runtime/git/tmp` 缺失；同级的 `git/etc` 存在。
- **影响范围**：P-28 选 D 的 MSYS `/tmp` 支持。打包后 Git Bash 运行时可能重新出现 `could not find /tmp` 警告与 heredoc 临时文件问题；`packaging-preflight.js` 只检查 staged 目录，未能拦截该差异。
- **根因分析**：`scripts/before-pack.js` 的 `ensureRuntimeGitBash` 仅用 `runtimeEnsureDir(path.join(gitDir, 'tmp'))` 创建空目录。`electron-builder.yml` 的 `extraResources` 项 `- from: resources/runtime/git / to: runtime/git` 无 filter，但 electron-builder 复制资源时不保留空目录，导致 `tmp` 未被随包。`git/etc` 因含文件而保留。

## 第二章：修复方案

- **方案描述**：在 `ensureRuntimeGitBash` 创建 `git/tmp` 之后写入固定占位文件 `KEEP.txt`（UTF-8，内容 `MSYS/Git Bash /tmp 目录占位，请勿删除\n`），使 `tmp` 成为非空目录，随 `extraResources` 递归复制进入 `win-unpacked/resources/runtime/git/tmp/`。每次 staging 覆盖写入固定内容，幂等；无需修改 `electron-builder.yml` 与 `packaging-preflight.js`。
- **替代方案**：① 改 `electron-builder.yml` 加 filter/额外条目——不能解决空目录丢弃，且改动打包配置面；② 在 `packaging-preflight.js` 增加 win-unpacked 校验——只能发现不能修复，留待下一轮 full pack 取证验证。
- **风险评估**：`git/tmp` 不在 before-pack 模块/镜像禁入扫描范围内（`inspectStagedRuntimeModules` / `inspectAddedMirrorForbidden` 只扫 `runtime/modules`），`KEEP.txt` 不被判定违规；文件名不与 MSYS 临时文件冲突；`assertRuntimeBundle` 对 `git/tmp` 的存在性检查继续通过。未改 `dist`/`resources`。

## 第三章：实现步骤

- [x] `cherry-studio-v1.9/scripts/before-pack.js:1041-1048`：保留 `runtimeEnsureDir(path.join(gitDir, 'tmp'))`，紧随其后 `fs.writeFileSync(path.join(gitDir, 'tmp', 'KEEP.txt'), 'MSYS/Git Bash /tmp 目录占位，请勿删除\n', 'utf-8')`；其余逻辑不改。
- [x] `node --check scripts/before-pack.js`（经 Python subprocess 调 node，cwd=cherry-studio-v1.9）：rc=0。
- [x] 静态核对 `packaging-preflight.js` 对 before-pack 的字符串断言（tmp 创建行、bash 复制、bash --version、`assertRuntimeBundle` 必检 `git/tmp`）：全部仍成立。
- [x] 最小 fake gitDir staging 验证（不运行 electron-builder）：复制 staged `resources/runtime/git`（排除 `tmp`）到 `test_reports/packaging_run_20261218/git_tmp_fix/fake_git`，以 `Module._compile` 加载 `ensureRuntimeGitBash` 连续调用两次；结果：`tmp/KEEP.txt` 生成（47 bytes，sha256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373`），`bash --version` 两次均为 GNU bash 5.3.20，幂等。验证后已清理 `fake_git` 临时副本，结果保存在 `verify_result.json`。

## 第四章：预期效果

- **验证方式**：下一轮 full pack 后检查 `dist/win-unpacked/resources/runtime/git/tmp/KEEP.txt` 存在（内容与原占位一致），并确认 `git/tmp` 目录随包；可复算 `verify_result.json` / `static_check.txt`。
- **残余**：`dist/win-unpacked` 为既有产物，本次不改；空目录丢弃现象的实际修复效果待下一轮 full pack 验证。
- **回滚方案**：删除 `before-pack.js` 中新增的 `KEEP.txt` 写入块即可回到原状。

## 最终结果

- 修改：`cherry-studio-v1.9/scripts/before-pack.js:1043-1047`（新增占位文件写入）；未改 `packaging-preflight.js`、`electron-builder.yml`、`dist`、`resources`。
- 验证：`node --check` rc=0；preflight 静态断言全通过；fake gitDir 函数级 staging 验证通过（KEEP.txt 生成、幂等、bash 可用）；未运行 electron-builder 与完整打包。
- 证据落点：`test_reports/packaging_run_20261218/git_tmp_fix/{verify_git_tmp_fix.py,verify_result.json,static_check.py,static_check.txt}`。
