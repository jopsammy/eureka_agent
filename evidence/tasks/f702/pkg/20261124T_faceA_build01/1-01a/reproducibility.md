# 1-01a · reproducibility（重建可复现 —— 第一次基线 + 第二次 PENDING）

> 叶 F702 面-A · run=`20261124T_faceA_build01`
> 口径沿用前轮 `1-01a/build-pipeline-audit.md §4.3`：可复现单元 = `out/` bundle（期望逐字节一致）；安装/解包目录 = 结构可复现（忽略外壳/时间戳/签名字段）。

---

## 一、第一次构建（基线，本轮已产出）

来源 run：`build_log.md` §三（Run#3 `electron-builder --dir -c.npmRebuild=false`，rc=0）+ Run#2 的 `electron-vite build` 已产 `out/`。

### 1.1 单元 A —— `out/` bundle（可复现单元）

| 字段 | 值 |
|---|---|
| 根 | `cherry-studio-v1.9/out/`（main/preload/renderer/proxy） |
| 文件数 | **3001** |
| 总字节 | **114,934,803** |
| 每文件 sha256 | `1-01a/evidence_hashes/out_sha256sums.txt`（3001 行，标准两列） |
| **单元指纹（整棵树的单一哈希）** | `b802f0cd4024af279f4133ae74fc8be4fc7ca578f4aa0471a3eb982982b0a112`（= 对 out_sha256sums.txt 再哈希） |
| 关键文件 | `out/main/index.js` sha256 `2fb3f3591673b25d70c31b1ebcc99a7e5944279641693b5092ff75cdcac9cec9`（26,665,716 字节） |

### 1.2 单元 B —— `dist/win-unpacked/`（打包解包目录）

| 字段 | 值 |
|---|---|
| 根 | `cherry-studio-v1.9/dist/win-unpacked/` |
| 文件数 | **267** |
| 总字节 | **764,008,107** |
| 每文件 sha256 | `1-01a/evidence_hashes/win_unpacked_sha256sums.txt`（267 行） |
| **单元指纹** | `0412ee21e0fa97df632092e4b7538c532ca1ddac8621bd2933ed9a442de02b09` |
| 关键文件 | `Eureka Agent.exe` sha256 `d6b7a237aa5523b8b3b3775a209340e383e66c342a12dfcb07ebef381e189d54`（222,939,136 字节）；`resources/app.asar` sha256 `9f5748f2ef8c141acc190705d65521cb70d4103fd818300e8be5e5a211e2ec5a`（370,545,866 字节） |

> 完整 `artifacts.json`（每文件 sha256 + 总字节 + role/source 区分）：`1-01a/artifacts.json`（402,624 字节；units = out_bundle(3001) + dist_win_unpacked(267)）。

---

## 二、第二次构建（比对）—— **PENDING(second_build_authorization)**

- 本轮人类仅授权**一次** build window；第二次重建比对**未执行**（不自行跑）。
- **待授权后执行**（最小可复现比对路径）：
  1. 清理生成目录：`Remove-Item -Recurse -Force cherry-studio-v1.9\out, cherry-studio-v1.9\dist`（仅产物，无源影响）；
  2. 复跑同一命令链（记录时长/RSS）：`electron-vite build && electron-builder --dir -c.npmRebuild=false`（经 `tools/run_build_watchdog.py`）；
  3. 复算 sha256：`python tools/make_artifacts_json.py --repo <cherry> --json <new/artifacts.json>`；
  4. 比对：`out_sha256sums.txt` 两次 `diff`（期望空 = bundle 逐字节一致）；`win_unpacked_sha256sums.txt` 两次 diff（预期差异应仅限「外壳/时间戳/签名」白名单，见 §三）。
- **判据（预注册，防事后凑绿）**：
  - 单元 A（out/）：两次单元指纹**完全一致** → 判 `REPRODUCIBLE`；否则逐条列出差异文件并归因（疑：bundle 内嵌构建时间戳/路径）。
  - 单元 B（win-unpacked）：允许差异白名单 = `Eureka Agent.exe`（asar integrity 资源写入 / PE 时间戳）、`resources/app.asar`（若 input 含时间戳）、签名字段；**白名单外任何差异 = 不可复现**，须归因。
  - 红先证：先构造「改 1 字符」的 out/ 副本证明 diff 脚本能红，再证同树两次为绿。

---

## 三、可复现性已知风险（本轮观察，供第二次比对预置白名单）

| 风险 | 影响单元 | 说明 |
|---|---|---|
| asar 打包时间戳/integrity | B | `app.asar` 可能含 mtime → 字节变动 |
| PE 时间戳 / asar integrity resource | B | `Eureka Agent.exe` 被 electron-builder 写 integrity resource → 每次可能变 |
| 签名 | B | WinAuthenticode 时间戳字段（本轮未签，故 NULL） |
| renderer/bundle 构建是否内嵌时间 | A | `sourcemap=false`、`inlineDynamicImports` 有利一致；但若某模块注入 `Date.now()`/build id 则差异性出现 |
| rtk / 跨平台可选包 | A/B | 本轮 rtk 下载失败沿用仓内 rtk.exe（确定性来源，利好复现）；跨平台可选包按 win-x64 排除（确定性） |

---

## 四、诚实边界

- 本页**仅记录第一次基线的 sha256 与单元指纹 = 已发生事实**；「重建可复现」的**判定结论 = 未产生**（第二次未跑）。
- **不得**把「有基线 sha256」写成「已证明可复现」。第二次重建比对 = `PENDING(second_build_authorization)`。
