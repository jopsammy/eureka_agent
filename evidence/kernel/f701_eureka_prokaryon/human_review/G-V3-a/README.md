# G-V3-a 证据包（**PARTIAL**）

> **状态**：`PARTIAL` —— **未达 G-V3-a 触发条件**，**不是** V3-a 门提交，**不得**作为「批准继续全面工程」的依据。

## 为什么是 PARTIAL

G-V3-a 的触发 = 最小架构 + E0 + `VERDICT` → `G-ROUND-GO` 通过 → `F0`（AR0）后。

本轮到达：

- **A0 最小架构全部落地**（8 个工作包，各自实测自检通过；集成 smoke 经 F40 适配器 PASS）
- **E0 预注册落盘**（41/41 机判 PASS，`thresholds="UNMEASURED"`）
- **E0 前置门 preflight 完成**（端口/资源/隔离机制/基线可启动性）

未到达：

- **E0 测量链未执行** → 无 `verdict.json` → 无 `G-ROUND-GO` → **无 F0**
- 阻塞三项：`arm_adapter_missing`（基线臂适配层）/ `m2_scale_over_wall`（N=100 超单轮墙）/ `credential_injection_pending`（凭据注入待裁）

## 文件

| 文件 | 说明 |
|---|---|
| `PARTIAL_REPORT.html` | 主报告（自包含；内嵌 5 张图） |
| `make_charts.py` | 图表生成器（matplotlib；CJK 字体 = Microsoft YaHei） |
| `charts/*.png` | 图 1–5 |
| `charts.json` | 图表数据摘要（机读；含各包自述计数与目录实测规模） |

## 复现

```powershell
python -W ignore "test_reports\f701_eureka_prokaryon\human_review\G-V3-a\make_charts.py"
```

## 纪律

- 所有图只画**已有证据**的数字；未实测一律 `UNMEASURED` / `BLOCKED`，**无占位数**。
- 四指标仍全 `[UNMEASURED]`（M2 = `BLOCKED`）；`BLOCKED`/`UNDECIDABLE` **不得**写成产品红/绿。
- 不宣称 A0 闭合、不宣称任何指标达标、不宣称新核可替代旧核。


---

## 2026-11-10 更新（E0 已跑；结论仍是 PARTIAL）

- **新报告**：`E0_PARTIAL_REPORT.html`（v2，含**真实 A/B 数值**）+ `make_e0_charts.py` + `charts/e0_m1..m4.png` / `e0_gates.png`
- **E0 结果**：M1 PASS（63.5ms vs 461.0ms）｜**M2 FAIL**（1.576 vs 12.041 eps）｜M3 PASS｜M4 PASS（fixture_limited）
- **VERDICT = `not_met`**（独立 owner）｜**G-ROUND-GO = false**（verdict ∧ SEM BLOCKED ∧ AEP MISSING）｜**F0 未启动**
- 因此本目录**仍不是 V3-a 门提交**；`PARTIAL_REPORT.html`（v1）保留作历史对照。
