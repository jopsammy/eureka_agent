# Final add-on live verification（默认栈）— P0 / 不完整说明 / 批处理

- 时间：2026-12-08 ~19:29–19:35 +08:00
- 角色：final add-on live verification 叶（不再向下委派；只写 `test_reports/` 证据，未改代码）
- 入口：U0 bridge `http://127.0.0.1:8770`（create/prompt）+ Prokaryon 核 `http://127.0.0.1:23336`（SSE `/api/event` + `/session/{sid}/state` + `/session/{sid}/message`），真实 provider（deepseek-flash）
- 证据目录：`test_reports/search_capability/live_retrieval_20261208/final_live_addon_20261208T192953/`
- 判定值：PASS / FAIL / BLOCKED / UNDECIDABLE（不压扁）

## 0. 协同纪律召回（本节点）
叶角色逐节点召回：① 翁法罗斯之环 M4-ringofamphoreus（边界判定，不向下派发）② 石心十人 TSL（检测/停手/升级）③ lelouch G0（叶角色 + 自建结论外置核对）。产物与证据落本目录。

## 1. 受控重启默认栈

现状（重启前）：核口 23336 实际 owner 为 **pid 31636（19:07:51 启动）**，早于三处代码 mtime（`builtin_tools.py` 19:10:49 / `prompt_assembly.py` 19:10:55 / `execution.py` 19:18:29）→ 未加载 19:xx 代码；侧车仍记已死 pid 18656。dev child=24672、electron=29944、bridge=18140、HSG guard=8952。无其他栈。

重启方式（精确 PID/端口，不按名/树杀他路）：
1. `python start_dev.py --stop --json` → 精确停止本实例（本环境该实例树内含核/桥/HSG，随树一并停止；见残余 R4）。
2. `python start_dev.py --json` → 新起默认栈（核口空闲 → 自起新核加载 19:xx 代码）。

重启后（PASS）：
| 组件 | 端口 | PID | 启动 |
|---|---|---|---|
| 核 Prokaryon | 23336 | 18724 | 19:30:36（reused=false）|
| 桥 U0 | 8770 | 19108 | 19:30:48 |
| vite | 5173 | 34712 | 19:30:51 |
| electron（CDP/API）| 9333 / 23334 | 18256 | 19:31:02 |
| HSG 星轨 | 8779 | 30860 | 19:31:13 |

- start 返回：`status=ready`，`elapsedMs=39840`，`owner_check.ok=true`。
- 新核 pid 18724 启动(19:30:36) **晚于**三处代码 mtime → 加载 19:xx 代码；侧车已更新为新 pid、`reused=false`。

健康验证（全 200）：核 `/healthz`=200、桥 `/healthz`=200（kernelChannel=up）、vite=200、CDP `/json/version`=200、`/api/madoka/state`=200（**该路由在桥 8770**；核上无此路由，404 属正常）。

## 2. 三项活测（真实 bridge+kernel，会话 `workspace_root=D:\eureka_agent`、model deepseek-flash、terminal=completed）

### 2a. P0（花括号 pattern）— **PASS**
- 会话 `ses_shgk4hhbcyk3a6ecak4kbgsx`；glob 原样调用 `pattern=*{会议,纪要}* , path=.`（pattern_verbatim=true）。
- 工具返回：`ok=false, error_code=unsupported_pattern`；`content.state=INCOMPLETE`、`claim=no_match_not_proven`、`next_action=narrow`、`scan_incomplete=true`、`coverage.path_complete=false`、`content_complete=false`、`stop_reason=unsupported_pattern`、`message` 非空（明确“未执行扫描≠不存在”）。
- 结论：**P0 假 ABSENT/trust 已消除**，不再误报“不存在”。

### 2b. 不完整说明（无 include grep）— **PASS**
- 会话 `ses_hhokn2aqnhl4osbpfqc726en`；grep `pattern=宣发, path=test_reports`（无 include）。
- 实际返回：`state=INCOMPLETE`、`scan_incomplete=true`、`next_action=continue`、`coverage.path_complete=false`、`stop_reason=budget`、`match_count=0`、`scanned_files=20000`、`elapsed_ms≈15003`、`message` 非空。
- 命中 budget-incomplete：message + scan_incomplete 如实出现，path_complete=false 诚实标注未扫完。`next_action=continue`（有 resume）为合法非-trust 值。
- 说明：oracle v1 曾误要求 incomplete 必为 `narrow`（过严），已修正为接受 `{narrow, continue}`（budget+resume 路径）——**属判据修正，非产品变更**；产品单测 `test_zero_match_budget_incomplete_message` 亦只断言 INCOMPLETE+scan_incomplete+message。

### 2c. 批处理（同一 assistant 消息两个独立调用）— **PASS**
- 会话 `ses_kudectmuyfs7m72hf4dz62oc`：
  - `call grep(governance_submit, modules) @ t=3.715` 与 `call glob(*.md, .) @ t=3.715` **同一时刻 = 同一批**；
  - `result grep @4.399 (ok, 798ms)`、`result glob @4.457 (ok, 32ms)`（均在两次 call 之后）。
- 批墙 vs 单工具 self：wall=742ms、self_sum=830ms、`overlap_ratio=1.118>1` → 两工具**时间重叠（并行迹象）**；`max_active` 非直读，由同刻双 call + overlap 推断 ≥2。
- 结论：模型配合把两个只读发现工具放进同一消息并同批执行。（按契约：并行 live 不强制成功；此处观察到并行。）

## 3. 新代码加载的行为级三角证明
- `builtin_tools.py`(19:10) → P0 `unsupported_pattern/INCOMPLETE/scan_incomplete`（旧行为是假 ABSENT/trust）。
- `prompt_assembly.py`(19:10) → eureka 模型把两工具并入一条消息（DISCOVERY_BATCHING_HINT eureka-only）。
- `execution.py`(19:18) → 同批两只读工具时间重叠（并行路径，overlap_ratio 1.118）。

## 4. 资源
probe 进程 RSS 26–30MB；系统 avail 8092–9038MB（≥6144 门）。单轮均在时限内（P0 ≈1.4s 出工具调用；grep 扫描 ≈15s；batching ≈4.5s 出结果）。

## 5. 残余 / 观察
- R1 incomplete 走的是 budget-incomplete（扫 20000 文件）路径，未额外采集“complete”样例（非必需，字段诚实）。
- R2 batching 硬证据=两次 call 同刻（同批）；overlap_ratio=1.118 因工具极快而较粗，max_active 为推断非直读。
- R3 create 响应未回显 workspace_root(null)，但会话 terminal metadata `workspace_root=D:\eureka_agent` 确证根目录正确。
- R4（文档偏差）本单栈环境的 `start_dev --stop` 会随 dev 树一并停掉核/桥/HSG（它们在本实例树内）；STARTUP 文本称“永不杀核/共享桥”——因本环境无独立 bridge/HSG guardian 树，表述与实际有偏差。未影响他路（无他栈）。
- R5 **不自闭合**：待人类 [V] 验收。

## 6. 保留与停止方式
- 默认**保留栈运行**（收尾实测：kernel 18724 / bridge 19108 / vite 34712 / electron 18256 / HSG 30860 全 200，avail 8942MB）。
- 后续停止：`python D:\eureka_agent\start_dev.py --stop --json`（本实例按 pid/端口精确清理；本环境会同停核/桥/HSG）。

## 证据文件清单（本目录）
- `pre_restart_ports.txt` / `pre_restart_mem.txt` / `pre_*_healthz.json` / `pre_madoka_state.json` / `pre_startdev_status.json`
- `restart_01_stop.json` / `restart_02_start.json` / `post_restart_ports.txt`
- `post_kernel_healthz.json` / `post_bridge_healthz.json` / `post_madoka_state.json` / `post_kernel_log_tail.txt`
- `p0/judge.json`·`p0/case_result.json` / `incomplete/judge.json`·`case_result.json` / `batching/judge.json`·`case_result.json`
- `raw_frames/{p0,incomplete,batching}_kernel.jsonl`
- `_probe/addon_probe.py` / `summary.json` / 本 `REPORT.md`
