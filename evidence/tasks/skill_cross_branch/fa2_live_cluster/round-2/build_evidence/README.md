# round-2 构建证据索引（build_evidence）

> 对应 `round-2/env_build_trace.md`；全部为构建期产出（只读留档）。

| 文件 | 用途 |
|---|---|
| `normalize_mtime.ps1` | mtime 确定性归一化执行脚本（UTF-8 BOM；T0=2026-10-08 显式映射） |
| `mtime_proof.txt` | mtime 期望 vs 实际全表（ALL PASS）+ 抽样打印 |
| `gen_manifest.py` | 全量哈希 + mtime 校验 + manifest ×2 + 跨克隆一致性 + file tree 生成器 |
| `cross_clone_equality.txt` | w41 vs w42 逐文件 sha256/mtime 全等证明 |
| `file_tree_w41.txt` / `file_tree_w42.txt` | 两克隆完整树（文件名/字节/mtime） |
| `scan_pollution.py` | 零污染扫描器（词表 v3 + 白名单/路径豁免显式登记） |
| `scan_pollution_run1.json/.md` | 首扫（内容冻结后·归一化前）：ALL CLEAN |
| `scan_pollution_run2.json/.md` | 终扫（归一化后）：ALL CLEAN |
| `run_verify_capture.py` | 工作区 verify 运行捕获器（原始 UTF-8 输出 + exit code） |
| `verify_red_w41.txt` / `verify_red_w42.txt` | 初始态红验 = 5 FAIL / exit 1 |
| `verify_green_w41.txt` / `verify_green_w42.txt` | 正确终态绿验 = 5 PASS / exit 0（临时副本，已删） |
| `prep_green.py` | 绿验「正确终态」准备脚本（仅用于临时副本） |
| `check_verbatim.py` | 设计档代码块 vs 上盘文件字节级 verbatim 校验 |
| `draft_verbatim_check.txt` | verbatim 结果（16/17 字节级一致 + interface v0 就裁 + C5 子串） |
| `fence_index.txt` | 设计档代码块索引（映射用） |
| `verify_diff_vs_v2.txt` | `tools/verify.py` v3 vs v2 基础 unified diff（3 变更组） |
| `verify_freeze.py` | 冻结校验器（两克隆 vs manifest + v2 目标哈希） |
| `final_freeze_check.txt` | 冻结校验结果：ALL OK |
| `gen_launch_manifest.py` | `round-2/manifest_v3.json` 生成器（臂映射 + 哈希） |
| `round1_disposition.md` | round-1 处置（登记式替代说明；含审计 pattern） |
