# R15 W1-E5 · incidents（器械缺陷 / 环境事故 / 外部变更）

> 纪律：测试缺陷不得转写成产品红/绿；每条均给证据与处置。

## I-1 探针语法缺陷（D-T2）— 已修
- 现象：`probe_r15_e5.py` 首次 F40 运行 0.5s `SyntaxError: invalid syntax`（docstring 被我的头部替换截断）。
- 证据：`f40/c01/01_probe_r15_e5.py/stderr.log`（首次）+ `result.json`（FAIL nonzero_exit）。
- 处置：恢复 docstring 范围；`ast.parse` 通过；重跑（不算产品红/绿）。

## I-2 PowerShell 读写引入 UTF-8→GBK 损坏（D-T2）— 已修
- 现象：`run_e5.py` 中 `TRUTH_DB` 与 run2 prompt 中文被 `Get-Content -Raw`（按 ANSI 解码）→ `Set-Content` 回写后变成乱码，导致探针 `kernel_face_mismatch:prokaryon / db_missing`（F40 BLOCKED）。
- 证据：`f40/c01/.../stdout.json` 中 `kernel_db` 路径乱码；修复前的 3 行非 ASCII 扫描记录。
- 处置：改为按行索引以 UTF-8 重写；全 harness 非法字符扫描 0；重跑有效。
- 教训：不改用 PowerShell 文本 round-trip 编辑 UTF-8 源文件；一律 `Write`/`edit` 或 Python UTF-8 写。

## I-3 F20-MIRROR-DIAG 多行对象解析（D-T2）— 已修
- 现象：winston 把 `F20-MIRROR-DIAG evt/seed { ... }` 打成多行；按“行含 sid”提取得到 0 条（误判为“无 diag”）。
- 处置：改为跨行块正则 `F20-MIRROR-DIAG (evt|seed|probe) \{...\}` + `diag_blocks` 字段；F02R9B（单行 JSON）此前已正确。
- 影响：不影响结论（A-2 结论以 F02R9B + 独立 SSE + 核直询三源交叉）。

## I-4 A-1 首次扫描起点缺陷（D-T1）— 已修
- 现象：首次 A-1 在 run2 prompt 被核 409 拒绝后，`frame_emitted` 误捕 run1 的 `F20 terminal frame emitted`（扫描起点在 run1 之前）。
- 处置：在 prompt 时抓 `off2` 字节偏移；run2 未开始（kernel 409 / kernel_busy=false）时跳过 UI 与帧扫描；A-1 重跑一次（仍 409），`run2_stop_frame=false`。
- 残留说明：`mirror_busy=true` 为终止后重放事件（prompt 409 + run2 nonce 未落核），已在 `cases/a1/a1.json` 保留原文，不当作 run2 busy。

## I-5 资源地板触线（环境 / 非产品）
- 首次 dev-62 启动后 vite node 异常 1.85GB，总实例 3.76GB；系统 avail 低至 5.6–6.3GB。
- 校准案 c01（第 3 次）被 F40 `BLOCKED(resource_avail_low)`（avail_min **6126.7MB** < 6144）。
- 处置：按自起 PID 树精确重启自有实例；重启后 vite 645MB、实例总 2.19GB、avail ~7.2GB；campaign 得以继续。
- 后续仍有一次 c10 触线：avail_min **6104.3MB** → F40 `BLOCKED(resource_avail_low)`（不计入 n，证据保留）。

## I-6 共享 bridge 外部重起（跨支线 / 非本叶）
- 事实：bridge 8770 owner **21836 → 28480**，`startedAt=1794973027413`（**11:37:07**）。
- 归因：`test_reports/instances/dev-58/bridge_guardian_events.log`：11:36:44/51 probe_miss → 11:37:06 `respawn generation=2 reason=watch`；`dev-62` 同窗 `lock_busy`（未抢到锁）。**本叶未启停 bridge**。
- 可比性：A-3 campaign 11:03:31–11:29:xx 全在 gen 21836；A-1 11:40:39 在 gen 28480。**无单案跨代**。kernel 23336 owner 9712 全程未变。
- 处置：登记；cleanup 以最后 preflight（28480）为基线，`shared_unchanged=true`。

## I-7 前置门瞬断（D-T4）
- 现象：c08 批开始 `BLOCKED(shared_kernel_not_healthy:ERR)`；5s 内复测 kernel 23336 `/api/health` 200、bridge 200、owner 均未变。
- 处置：按瞬态通道失败重试一次（未改任何参数）；后续正常。登记为 D-T4（负载敏感/瞬断），不计产品红/绿。

## I-8 无效样本（D-T4 / 样本选择）
- c08、c15、c22：probe `TIMEOUT`（`sample_wall_55.0s`，未产生有效 child busy 窗口）。
- c23：`UNDECIDABLE`（`branch=fast, polls=0`；无 confirm poll 证据）。
- c27：F40 `STALL`（fresh delta -21，桥外部重起窗口附近）。
- 处置：按规则不计入 n，不重跑同 case；以补新 case 达到 n=21 valid。
