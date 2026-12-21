# F702 面-A · PKG 门前子点证据包（1-01a / 1-01c / 1-01e + 骨架）

> **run-scoped 目录**：`test_reports/f702/pkg/20261124T_faceA_101ace/`
> **归属**：F702 面-A 门与预置面 · 叶（1-01 门前子点 = a/c/e + 骨架，M4/J18 限定）
> **consumer**：面-A leader（FC10 门前子点证据）+ 面-E（发行层 4-02 承接）
> **纪律**：三值/四值不混用；BLOCKED 不写 PASS；未改 `cherry-studio-v1.9/` / `public/` / `modules/` 源文件；未写 current-note；未宣称 1-01/FC10 闭合。

---

## 一、三值（本包结论，诚实边界）

| 子点 | 三值 | 已达成（真实） | 阻塞点 |
|---|---|---|---|
| **1-01a** 构建流水线与产物骨架 | **`未闭合`**（含 BLOCKED 子态） | 构建链/scripts 审计、版本注入点、产物命名、签名·AV 配置位、配置指纹、sha256 机制设计+可执行脚本、骨架不变量、重建可复现口径 | 真实安装产物未生成 + 重建未实跑 = `BLOCKED(needs_build_window)`（网络+>300s） |
| **1-01c** Python 桥冻结/内嵌 | **`未闭合`**（含 BLOCKED 子态） | 桥启动方式审计、多包依赖面（8 包实测）、第三方依赖面、5 方案对比、8 失败模式、冻结骨架（scan/plan/verify 已跑 scan/plan）、门后 1-01b 边界 | 冻结产物未生成 + 干净机无 python 起桥未验证 = `BLOCKED(needs_build_window)` + `BLOCKED(cert/cleanroom)` |
| **1-01e** 签名证书 | **`未闭合`**（含 BLOCKED 子态） | 现有签名机制审计（env/signtool/时间戳）、签名骨架、前置清单 C1–C5、Authenticode 校验命令、无签名二进制盘点两法、6 失败模式 | 证书=人类外部密钥，本叶不持有 → `BLOCKED(cert_human_external)`；签名产物+校验待人类 |

> **不宣称闭合**：三子点均为 `未闭合`；本包只交付「门前可做部分 = 审计 + 骨架 + sha256 机制 + 方案 + 验证路径」，**不含**「已验证成功」。

---

## 二、产出路径清单

```
test_reports/f702/pkg/20261124T_faceA_101ace/
├── README.md                                 # 本文件（三值 + 路径 + 闸门包）
├── 1-01a/
│   └── build-pipeline-audit.md               # 构建流水线审计 + 骨架 + sha256 机制 + 可复现验证路径
├── 1-01c/
│   └── bridge-freeze-audit.md                # 桥冻结/内嵌审计 + 方案对比 + 失败模式 + 骨架指引
├── 1-01e/
│   └── signing-skeleton.md                   # 签名骨架 + 前置清单 + 校验/盘点方法
├── tools/                                    # 非产品码骨架（不进 modules/、不进 cherry）
│   ├── freeze_bridge_skeleton.py             # scan / plan / verify（scan+plan 已实跑）
│   └── record_artifacts.py                   # 产物 sha256 记录机制（已自检实跑）
└── evidence/
    ├── config-fingerprint.txt                # 8 个构建配置文件 sha256（真实只读采集）
    ├── env-snapshot.txt                      # 工具链/依赖/资源环境快照（真实采集）
    ├── bridge-freeze-scan.json               # 骨架 scan 实跑输出（8 包实测）
    ├── freeze-plan-embeddable.txt            # 骨架 plan 输出（embeddable dry-run）
    └── selfcheck_tools/                      # record_artifacts 自检产物（sha256sums+manifest）
        ├── sha256sums.txt
        └── manifest.json
```

---

## 三、已实际执行的证据（防「文档写了=已验证」）

| 动作 | 命令（可复算） | 结果 |
|---|---|---|
| 配置指纹 | `Get-FileHash` 8 文件（见 config-fingerprint.txt） | 已落盘，可复算 |
| 冻结闭包近似扫描 | `python tools/freeze_bridge_skeleton.py scan --modules-dir modules` | rc=0，落 `bridge-freeze-scan.json`；8 包实测 |
| 冻结方案 dry-run | `python tools/freeze_bridge_skeleton.py plan --method embeddable --modules-dir modules` | rc=0，落 `freeze-plan-embeddable.txt` |
| sha256 记录自检 | `python tools/record_artifacts.py tools evidence/selfcheck_tools --version 1.9.13 --config-fingerprint evidence/config-fingerprint.txt --label selftest` | rc=0；2 文件 / 13409 字节，落 sha256sums+manifest |

> 以上 4 项 = **已发生**事实。**未发生**：真实 build/installer、真实 freeze、真实签名与 Authenticode 校验（均 BLOCKED，见 §四）。

---

## 四、闸门包（需人类提供 / 授权项 · 选项 + 默认 + 不答后果）

| # | 需人类项 | 选项 | 默认（不答时） | 不答后果 |
|---|---|---|---|---|
| G-1 | **签名证书材料**（C1 证书路径 / C2 密钥容器 / C3 CSP） | ①提供 env 值（仅注入，不落仓）②暂不签名（`WIN_SIGN` 空） | ②暂不签名 | 1-01e 恒 `BLOCKED`；发行包无签名，干净机 AV/SmartScreen 风险↑ |
| G-2 | **签名授权 [V]** + 是否改 `verifyUpdateCodeSignature=false→true` | ①授权签名且保持 false ②授权签名且改 true（更新链校验，安全↑但需重测 updater）③不授权 | ③不授权 | 1-01e 不推进；4-02 发行层无签名产物 |
| G-3 | **build window 授权**（网络下载 electron 41.2.1/prebuild/rtk + 全链 >300s 单轮） | ①授权一轮（记录 RSS/耗时，超墙即停）②分批离线预下再跑 ③暂不跑 | ③暂不跑 | 1-01a/1-01c 停在骨架；真实产物/复现/freeze 均不产出 |
| G-4 | **冻结算法定档** | ①embeddable python+原样模块树（零改桥、低风险）②PyInstaller onedir ③Nuitka | ①（低风险首选） | 1-01c 无法进入实施；1-01b launcher 无产物可接 |
| G-5 | **干净机验收环境**（1-01c / 1-01g 共用） | ①Win 全新 profile/VM ②暂缺 | ②暂缺 | 「无系统 python 起桥 `/healthz` 200+SSE」恒 `BLOCKED` |

> 本叶只**准备**闸门包，不裁决（face-spec INV-A-3 / §六 人裁点）。

---

## 五、未闭合项（交回面-A leader）

1. 1-01a：`.env` 缺失、`node_modules\.bin` 无 electron-builder/pnpm 软链、真实产物 + sha256 双跑一致验证 → 待 G-3 build window。
2. 1-01c：PyInstaller/Nuitka 未装、embeddable python 未下载；§二 `推断` 项（yaml/numpy/scipy/PIL 是否在 bridge 闭包）须 `scan`+真实 import 图坐实；`zstandard` 是否真在闭包须实测 → 待 G-3 + G-4。
3. 1-01e：证书 C1–C5 + Authenticode 校验 + 无签名二进制盘点 → 待 G-1/G-2。
4. 门后联动（不属本叶）：1-01b（launcher 接包内桥，触 `OpenCodeKernelManager.ts`）、1-01d（renderer onboarding）——**本叶未触碰**。
5. 1-01e 若 1-01c 产物为 exe（PyInstaller/Nuitka），须纳入签名集合（跨子点联动，门后）。

---

## 六、元纪律自查结论（G0 · 叶）

- **角色**：叶（上级显式指定），非主线程；完成最小可验收单元（1-01a/c/e + 骨架），不越级宣称闭合。
- **拓扑复核**：三子点为同一叶内 3 个独立闭合判据（写面互不相同：build config 审计 / 桥冻结 / 签名），无共享基线需升中层；不占 ISO-KB/DEV-SI，未起 dev 实例。
- **自建产物独立核对**：`tools/*.py`、`evidence/*` 为自建——已实跑 scan/plan/record 取得 rc=0 证据；**结论性数字（8 包 / 依赖面）已注明「近似扫描 vs 精确闭包」边界**，并显式要求门后独立 import 图坐实；不把自审当独立验证（§四 已列真实/BLOCKED 分离）。
- **诚实边界**：三子点均 `未闭合`；BLOCKED 未写 PASS；「文档方案」未写成「已验证」。
- **未触碰**：门后子点 1-01b/1-01d、`cherry-studio-v1.9/` 源文件、`public/**`、current-note、共享核/桥。
