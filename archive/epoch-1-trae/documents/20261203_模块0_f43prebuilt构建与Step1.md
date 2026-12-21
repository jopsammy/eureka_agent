---
timestamp: "2026-12-03 04:16:00"
issue_id: "模块0-20261203-09"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/f43/p3b/build_prebuilt.py"
  - "d:/eureka_agent/test_reports/f43/p3b/measure_prebuilt_firstscreen.py"
  - "d:/eureka_agent/test_reports/f43/p3b/PREBUILT_STEP1.md"
  - "d:/eureka_agent/test_reports/f43/p3b/PREBUILT_STEP1_STATS.json"
  - "d:/eureka_agent/cherry-studio-v1.9/out/renderer/index.html"
affected_modules: ["模块0"]
---

# f43 P3b · prebuilt 构建与 Step1 测量

## 第一章：问题分析

- **问题现象**：`cherry-studio-v1.9/out/renderer/index.html` 停留于 2026-11-26（旧 ≈7.10 天），prebuilt 路径 `block` 策略会以 `prebuilt_stale` 拒绝启动；Step1 只有 dev 基线（P0b n=9 p50 95.2s），缺 prebuilt 实测。
- **影响范围**：f43 Track S 人类 bat 路径（默认 chatbox+prebuilt）、prebuilt Step1 验收。
- **根因（两步）**：
  1. prebuilt 产物未刷新（renderer 旧）。
  2. 更深层：prebuilt（`electron-vite preview`，`NODE_ENV=production`）下 `isDev=false`（`src/main/constant.ts:4`），导致 CDP remote-debugging（`src/main/index.ts:136`）与 LoggerService console/stdout（`LoggerService.ts:180`）均被 dev 门控关闭，叠加 `start_dev.py:6355` 的 `ELECTRON_NO_ATTACH_CONSOLE=1` ⇒ `start_dev` 两条就绪观测全部失效，`chatbox_ready` 永不发出（即便渲染层 ~1s 已可交互）。

## 第二章：修复方案

- 本波**只做构建 + 测量 + 诊断，不改源码**（任务约束）。
- 构建：Python subprocess 调 `node electron-vite.js build`（offset 0，清 `EUREKA_SPECTRUM_OFFSET`），跳过 openapi/typecheck，不动 HMR。
- 测量：官方通道已证实 BLOCKED；改用同一 strict 首屏门的 app 日志作**第二证据源**（源未改），经 `test_entry_adapter.py` 采集 n≥21。
- **替代方案/否决**：直接放大 case timeout 等 `chatbox_ready`（否决——通道根本不发，非慢）；改 main/start_dev 启用 CDP/console（否决——超本波写面，转闸门包 §四）。
- **风险**：二证据源与官方 `chatbox_ready` 语义需在报告中显式区分（已声明）；不得据此宣称官方门通过。

## 第三章：实现步骤

- [x] `test_reports/f43/p3b/build_prebuilt.py` → 构建，rc=0 / 20.32s。
- [x] 校验 `out/renderer/index.html` mtime 刷新；`test_prebuilt_staleness.py` real_out=fresh。
- [x] `test_reports/f43/p3b/measure_prebuilt_firstscreen.py` → 经适配器 n=25 PASS。
- [x] `_aggregate_prebuilt.py` → `PREBUILT_STEP1_STATS.json`（p50/p95/mean/std/bootstrap CI + 分阶段）。
- [x] 人类路径等价启动 + bringup 事件核对 + app 日志 bb-probe 核对 + 精确清场。
- [x] 写 `PREBUILT_STEP1.md`；本变更档。

## 第四章：预期效果

- **验证方式**：构建 rc=0；real_out=fresh；n=25/25 PASS，p50 6837ms / p95 7239ms / CI[6835,6853]（vs dev p50 95218/p95 105666）；人类路径 status=timeout（诚实失败，无假绿），bringup 止于「等待首屏」，app 日志 bb-probe 证明可交互。
- **实际结果**：见上；Step1 二证据源 ≈6.8s（≪20s），prebuilt 消除 Vite 转译瓶颈；残余瓶颈 = 主进程 init（migration≈4.2s/api≈5.9s）+ Electron 冷启 + renderer≈1.0s。
- **残余（未闭合，转闸门包）**：prebuilt 官方 `chatbox_ready` 通道与 bat 人类路径因观测 dev 门控不可用；建议选项 A（start_dev 增 app 日志观测源）。修复后需重跑官方 Step1 + bat 烟测。
- **回滚方案**：`out/` 为构建产物，可用 `electron-vite build` 重建；本波未改源码，无源码回滚需求。
