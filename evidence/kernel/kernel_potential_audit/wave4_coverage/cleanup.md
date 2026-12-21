# 第 4 波 · 清理与零改动声明（cleanup）

> 目的：证明本波**未启进程、未跑 live、未改产品**，并给出可复核的写面清单与验证口径。

## 1. 零改动声明

| 面 | 声明 | 证据方式 |
|---|---|---|
| `modules/**` | **未写**（只读 Read/Grep/Glob + python 只读读文本） | 本会话所有 Edit/Write 调用目标均为 `test_reports/kernel_potential_audit/wave4_coverage/**`；无 Edit/Write 指向 `modules/**` |
| `public/**` | **未写**（`config_template/subagent_limits.schema.json` 仅经 read 工具只读） | 同上 |
| `cherry-studio-v1.9/**` | **未写**（只读） | 同上 |
| `final/REPORT.*` | **未写**（合并归上层） | `final/` 下无本波产物；增量只落 `REPORT_DELTA.md` |
| `opencode/**`（核参考仓） | **未写** | 未打开写工具 |

> ⚠️ **可复核性边界（诚实声明）**：`git status --porcelain -- modules public cherry-studio-v1.9` 返回 `?? modules/`、`?? public/`、`?? cherry-studio-v1.9/`——这三个目录在本仓**整体未被 git 跟踪**，因此 git **无法逐文件证明**"本波未改"。本声明依据是**写工具调用清单**（本会话仅对 `wave4_coverage/**` 调用 Write），不是 git 差异。另：`modules/**` 存在他支线运行时活动（`data/` 等），与本波无关。

## 2. 进程 / live / 资源

| 项 | 状态 |
|---|---|
| 启动进程（dev / 核 / 桥 / 浏览器） | **无**（0 次 spawn；未调用任何 start/launch 类命令） |
| 连接端口 / CDP / SSE / HTTP | **无**（未发任何网络请求；未用 playwright/curl） |
| 跑测试 / 跑探针 / profile | **无**（未调用 `test_entry_adapter.py`、未跑 vitest/playwright/脚本） |
| 杀进程 / 清端口 | **无**（未 kill 任何 PID；未触碰共享核/桥/人类实例） |
| 资源占用 | 仅文本读取 + 1 次 python JSON 生成（秒级、无长循环、无等待） |
| 工作区外写 | 仅临时生成器 `C:\Users\jopsa\AppData\Local\Temp\opencode\gen_addendum.py`（预批准临时目录；非工程内产物） |

## 3. 本波写面清单（全部产物）

| 路径 | 性质 | 大小 |
|---|---|---|
| `wave4_coverage/ADDENDUM.md` | 交付：补卡表 + 覆盖矩阵 + 复核 | 19,525 B |
| `wave4_coverage/addendum_gaps.json` | 交付：机器可读 12 卡 | 41,756 B |
| `wave4_coverage/REPORT_DELTA.md` | 交付：v1.1 增量段落 | 10,773 B |
| `wave4_coverage/cleanup.md` | 交付：本文件 | — |
| `wave4_coverage/_contract.md` | 组级契约（中层冻结基线） | 4,021 B |
| `wave4_coverage/_leaf1/cards.json` + `notes.md` | 叶1 原始产物（W4-01..08） | 16,408 + 27,789 B |
| `wave4_coverage/_leaf2/cards.json` + `notes.md` | 叶2 原始产物（W4-09..12） | 13,185 + 19,584 B |

> 叶产物**保留原样**（不覆写）；中层更正记录在 `ADDENDUM.md` §3.2 与 `addendum_gaps.json#corrections`，便于回溯"叶说了什么 / 中层改了什么"。

## 4. 需要上层接手的事项（不在本波闭合）

1. **合并到 `final/REPORT.*`**：按 `REPORT_DELTA.md` §Δ0–§Δ7 合并；本波不改 final。
2. **G2 全局锚点同步**：本波未写 `current-note.md`（子代理/中层不写全局现状锚点）；由主线程 closeout 时补 2026-11-18 第 4 波段（`final/gaps.json` 的 U14 已登记该缺口）。
3. **U8 测量执行**：需另起受控轮次（埋点在 R15 写面），并按 §4 的时间墙/红先证执行。
4. **W4-06 接线点裁定**：若生产接线点落在 R15 Q-1 未列文件，按闸门包返回上级。

## 5. 复核命令（只读，可复算）

```powershell
# 1) 交付物存在性
Get-ChildItem -LiteralPath "D:\eureka_agent\test_reports\kernel_potential_audit\wave4_coverage" -Recurse -File

# 2) JSON 可解析 + 卡数/优先级/并入
$env:PYTHONIOENCODING='utf-8'; python -c "import json,io; d=json.load(io.open(r'D:\eureka_agent\test_reports\kernel_potential_audit\wave4_coverage\addendum_gaps.json',encoding='utf-8')); print(len(d['cards']), d['meta']['counts']); print([(c['id'],c['priority'],c['merge_into']) for c in d['cards']])"

# 3) 关键源码判据抽查（只读）
$env:PYTHONIOENCODING='utf-8'; python -c "import io; L=io.open(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\subagentState.ts',encoding='utf-8').read().split(chr(10)); print(chr(10).join('%d: %s'%(i+1,L[i]) for i in range(293,311)))"
```
