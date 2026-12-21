# F702 面-A · PKG 门前子点 · 授权 build window 执行（1-01a / 1-01c / 1-01e）

> run 目录：`test_reports/f702/pkg/20261124T_faceA_build01/`
> 叶（1-01 门前子点 = a/c/e + 骨架，M4/J18）。人类 2026-11-24 授权「一轮超墙 build window（仅本轮）」。
> 纪律：三值/四值不混用；BLOCKED 不写 PASS；不改 `cherry-studio-v1.9/` 源、`modules/` 源、`public/**`；未写 current-note；未宣称 1-01/FC10 闭合。

---

## 一、三值结论

| 子点 | 三值 | 要点 |
|---|---|---|
| **1-01a 产物** | **`未闭合`**（部分 green + build gate red） | ✅ 已产 `out/`(3001 文件/114,934,803B) 与 `dist/win-unpacked/`(267 文件/764,008,107B) + 全量 sha256(`1-01a/artifacts.json`)；❌ 规范门 `npm run build:unpack` **FAILED**（typecheck:web / 模块12 TS6133）；安装目录仅经 `-c.npmRebuild=false` 取得（跳 node-pty 不必要 rebuild，ylabel 明确） |
| **1-01a 可复现性** | **`PENDING(second_build_authorization)`** | 已记录**第一次基线**（out/ 单元指纹 `b802f0cd…`，win-unpacked 单元指纹 `0412ee21…`）；第二次重建比对**未跑**（本轮仅一次 window 授权） |
| **1-01c 桥冻结** | **`未闭合`**（`BLOCKED(needs_build_window)`+`BLOCKED(cleanroom)`） | 前轮骨架/方案在案；本轮专注 1-01a 构建，未实施冻结（PyInstaller/Nuitka/embeddable 均需装/下载 + 干净机）；闭包 8 包已前轮实测 |
| **1-01e 签名** | **`BLOCKED(cert_human_external)`** | 证书稍后提供；本轮交付「证书到位一键校验脚本」`cert_ready_checks.ps1`（**已实测**，出 unsigned 基线 81 件）+ C1–C5 清单；不自签 |

> **不宣称闭合**；不把「产物已生成」写成「规范构建门已绿 / 可复现已证 / 已签名」。

---

## 二、产出路径

```
test_reports/f702/pkg/20261124T_faceA_build01/
├── README.md
├── 1-01a/
│   ├── build_log.md              # 3 run 命令原文/rc/时长/峰值RSS/网络依赖/清理
│   ├── artifacts.json            # 产物清单 + 每文件 sha256 + 总字节（role=artifact，源不参与）
│   ├── reproducibility.md        # 第一次基线 sha256；第二次 PENDING
│   └── evidence_hashes/
│       ├── out_sha256sums.txt        # 3001 行
│       └── win_unpacked_sha256sums.txt # 267 行
├── 1-01e/
│   ├── cert_ready_checks.ps1    # 证书到位一键校验（已实测 InventoryOnly）
│   └── cert-ready-checklist.md  # C1–C5 + 盘点命令 + 判据
├── tools/
│   ├── run_build_watchdog.py    # 代码级 1800s 墙 + 资源门 + PID 树清理（本轮实际使用）
│   ├── record_artifacts.py      # sha256 记录
│   └── make_artifacts_json.py   # 合并 artifacts.json
└── evidence/
    ├── build_unpack.{log,result.json}         # Run#1 build:unpack FAILED(typecheck)
    ├── build_artifact.{log,result.json}       # Run#2 e-vite+eb FAILED(node-pty)
    ├── build_pack_norebuild.{log,result.json} # Run#3 eb --dir COMPLETED
    ├── unsigned_inventory_baseline.txt        # 81 二进制盘点（1-01e 基线）
    ├── cert_ready_inventory.txt               # cert_ready_checks 逐文件输出
    └── cert_ready_inventory.stdout.txt        # 脚本 stdout
```

## 三、产物 sha256 摘要（详见 artifacts.json）

| 单元 | 文件数 | 总字节 | 单元指纹(=sha256sums 再哈希) |
|---|---|---|---|
| `out/` bundle | 3001 | 114,934,803 | `b802f0cd4024af279f4133ae74fc8be4fc7ca578f4aa0471a3eb982982b0a112` |
| `dist/win-unpacked/` | 267 | 764,008,107 | `0412ee21e0fa97df632092e4b7538c532ca1ddac8621bd2933ed9a442de02b09` |
| 关键：`Eureka Agent.exe` | — | 222,939,136 | `d6b7a237aa5523b8b3b3775a209340e383e66c342a12dfcb07ebef381e189d54` |
| 关键：`resources/app.asar` | — | 370,545,866 | `9f5748f2ef8c141acc190705d65521cb70d4103fd818300e8be5e5a211e2ec5a` |
| 关键：`out/main/index.js` | — | 26,665,716 | `2fb3f3591673b25d70c31b1ebcc99a7e5944279641693b5092ff75cdcac9cec9` |

## 四、闸门包（本轮产生 / 仍需人类）

| # | 项 | 说明 | 默认（不答） | 不答后果 |
|---|---|---|---|---|
| G-2b | **模块12 TS6133 是否处置**（`ClusterTreeNode.tsx:41 canTerminateLifecycle` 未使用） | 该缺陷阻塞规范 `build:unpack` 的 typecheck:web；不在本叶写面 | 不处置（保持 red） | 规范构建门维持 FAILED；安装包只能走 gate-bypassed 路径 |
| G-3b | **第二次构建授权**（重建可复现比对） | 本轮仅一次 window | 不跑 | 1-01a 可复现性维持 `PENDING` |
| G-1/G-2 | **签名证书 C1–C3 + 授权 C5** | 稍后提供 | BLOCKED | 1-01e 维持 BLOCKED |
| G-4b | **node-pty rebuild 策略**（当前 `-c.npmRebuild=false` 跳过） | 或修复 winpty.gyp / 用 prebuild；属门后或他面 | 维持跳过 | 干净机 ABI 正确性未证（1-01g 域） |
| G-5 | 干净机验收环境 | 1-01c/1-01g | 暂缺 | 桥/运行干净机域 BLOCKED |
| G-2c | **`src/main/apiServer/generated/openapi-spec.json` 被规范脚本重生成**（Run#1 `generate:openapi`+biome "Fixed 1 file"） | 非手改；生成物；无 git 基线可回滚 | 接受重生成形态 | 该项属「src 下生成物被脚本改写」，须人类知悉/确认（见 build_log §六） |

## 五、未闭合项
1. 规范构建门 red：模块12 TS6133（非本叶写面；需 G-2b 裁决 / 他面修）。
2. 可复现性：第二次重建比对待 G-3b。
3. node-pty 原生 rebuild：`winpty.gyp` 缺失致 rebuild 失败；本轮以 `npmRebuild=false` 绕过（ABI 正确性=1-01g 域）。
4. 1-01c 冻结实施、1-01e 签名绿侧：待证书/网络/干净机。
5. `dependency not found on disk` 含 `pump@3.0.3`——存疑项，记待查（打包 rc=0 未阻断）。

## 六、元纪律自查（G0 · 叶）
- 角色：叶（上级指定）；闭合=1-01a 构建执行 + 1-01e 校验脚本；不越级宣称闭合。
- 拓扑：单叶单窗口串行（3 run 为同一目标的失败→绕过→成功链），无组级共享基线，不建中层/不派子代理。
- 自建产物独立核对：watchdog 与 sha256 工具为自建；关键数字（时长/RSS/文件数/字节/sha256）**均为工具实测落盘**，非手填；可复现性判定**未**自作（第二次未跑=PENDING）。
- 诚实边界：规范门 FAILED 与 gate-bypassed 产物**明确分列**；BLOCKED/PENDING 未写 PASS；未改受保护源；清理按 PID 树。
