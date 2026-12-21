# f24/baseline —— 改前基线快照（工作包 R-00）

> **支线**：f24 全局双通道测试套装 + 全工程语义映射表 ｜ **工作包**：L3-R-00（B0 前置批）｜ **承载判据**：C-f24-4
> **产出日期**：2026-10-17 ｜ **探测时间戳**：环境 17:05:50 / 统计 17:08:22（+08:00）
> **性质**：**改前对照物**（V-f24-4 冻结后只追加不覆写）——f24 后续复跑（A-08 通道 A 全局复跑 / B-07 通道 B 全局复跑）以本目录为**零劣化对照基线**。

## 文件清单

| 文件 | 类型 | 说明 |
|---|---|---|
| `baseline_snapshot_20261017.md` | **主快照（权威）** | 环境指纹 + 现状数字链 + 既有报告数字引用 + 复算命令 + 时间戳 + 字段自检 + 三段交接 |
| `probe_env.py` | 探测脚本 | 环境指纹（OS/内存/python/node/pnpm/vitest/端口/git）；只读；可复跑 |
| `probe_counts.py` | 探测脚本 | 静态统计（测试文件数 + 用例近似数）；只读；可复跑 |
| `verify_r00.py` | 自检脚本 | R-00 字段齐 / 路径存在性 / 器械自检 / 红先证两跑制（`green` / `red` 两模式） |
| `raw_env_20261017.json` / `env_fingerprint_20261017.txt` | 原始输出 | 环境指 probe 的 JSON + 人类可读版 |
| `raw_counts_20261017.json` / `counts_20261017.txt` | 原始输出 | 静态统计的 JSON + 人类可读版 |

## 复跑入口（一键）

```powershell
python test_reports\f24\baseline\probe_env.py            # 环境指纹 -> raw_env_<日期>.json + env_fingerprint_<日期>.txt
python test_reports\f24\baseline\probe_counts.py         # 静态统计 -> raw_counts_<日期>.json + counts_<日期>.txt
python test_reports\f24\baseline\verify_r00.py green     # 自检（期望全部通过；EXIT=0）
python test_reports\f24\baseline\verify_r00.py red       # 红先证（期望 3/3 反事实如期 AssertionError；EXIT=0）
```

> 本机约束：运行 npm/node 系工具须经 Python subprocess（PowerShell 直调 `node.exe` 被安全层拦截）；脚本已内建 `creationflags=0x08000000`（无窗）。脚本内建 **deadline + 迭代上限 + 资源阈值断言**（AGENTS.md §4.16）。

## 口径声明（重要）

1. **静态近似 ≠ 运行收集**：`probe_counts.py` 为文件系统静态计数（近似），**不执行任何测试套件**（轻量设计，单次 <5s）。运行时精确数字由通道 A 各层复跑产出（`test_reports/f24/channelA/`）。
2. **现状 + 历史双轨**：主快照 §2.1 = 本次实测现状；§2.2 = 既有报告数字引用（T18.1 / f13 B0/B2/T9B/T9G / f23），不重算历史，只引用（复算入口见各来源文件）。
3. **探针资产计数口径**：排除 `node_modules` 与快照副本目录（`presnap*` / `userdata*` / `red_env` / `green_ws` / `red_ws` / `baselines` / `sandbox` / `*.snap`）后的 py/mjs 文件计数（量级锚定用；精确清单归 R-02 探针索引）。
4. **环境语义**：本快照"改前"状态为**纯净环境**（vite/api/cdp/bridge/kernel 端口全空闲，无实例在跑）；git 无 commit（HEAD unborn），版本锚以文件系统为准。

## 边界（本工作包写面）

- **只读探测 + 只写本目录**；未触碰被测物 / 配置文件 / `public/**` / `.trae/rules/**` / 根 `AGENTS.md` / `modules/**` / 核 `opencode/**`。
- 未启动/停止任何进程；未执行任何测试套件。

## 下游衔接

- **A-08 / B-07（全局复跑）**：对照本快照 §2.1 + §2.2 产出逐项数字链，判定"零劣化"。
- **R-01（可复跑入口 runbook）**：本目录脚本可作为 runbook 的环境段引用。
- **R-02（探针资产索引）**：`probes:*` 计数为量级锚，精确索引在 `ledger/reuse_index.md`。
