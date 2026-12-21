# H-11 · LEDGER

## 叶身份与边界

| 项 | 值 |
|---|---|
| 叶 | H-11（f37 Homura-s-gun / W5 / 通道 A/B） |
| 续接 | **同会话续接**（无新建 subagent、无新 `task_id`）：第二轮 = B-10 修复复验；第三轮 = G-HSG-W5 P1-3 恒真 guard 修复 + H-10 错误态语义适配 |
| 唯一写面 | `test_reports/f37/hsg/h11/**`（工具、证据、临时副本均在写面内） |
| 未改 | `modules/模块13.../{ui,core,signal_api,views,validators}`、`public/`、`.anchors/` |
| 未做 | 未提交 git；未跑真实回合/live；未接产品运行时；未用共享 4096/8770/共享 dev；无可见窗 |
| 不宣称 | W5 闭合、F37 闭合、C-HSG-11/16 签收、B-C9-01 产品面签收 |

## Subagent 调度台账

| 字段 | 值 |
|---|---|
| 本叶是否拉起 subagent | **否**（无嵌套委派；无新 `task_id`） |
| 续接方式 | 同一会话直接续接；规则 7 口径：无可回填的 subagent `task_id` |
| GN-004 | 未在本叶拉起（越级闭合归上级 / H-12） |
| 人类信号 | 无（P1-3 以代码修复 + 证据回应，不改产品源码） |

## 运行记录（本叶本地）

### 第一轮（H-10 修复 B-10 前；历史）

| 命令 | 返回 | 关键数字 | 用时 |
|---|---|---|---|
| `run_h11_a.py` | 0 | 65/65 checks；25/25 红先证 | 12.2 s |
| `run_h11_b.py` | 1 | 21/22 checks；13/13 红先证；**B-10 发现 H11-F1（P3）** | 17.5 s |
| `merge_evidence.py` | 0 | 38 案；1 GREEN 失败（B-10） | <1 s |

### 第二轮（H-10 修复 B-10 后；历史）

| 命令 | 返回 | 关键数字 | 用时 |
|---|---|---|---|
| `run_h11_a.py` | 0 | 67/67 checks；27/27 红先证；h10 复跑 56/56 + node 26/26 + red 23/23 | 12.0 s |
| `run_h11_b.py` | 0 | 22/22 checks；13/13 用例；B-10 PASS | 17.9 s |
| `merge_evidence.py` | 0 | 40/40 RED；40/40 GREEN | <1 s |

### 第三轮（P1-3 恒真 guard 修复 + H-10 错误态 `—/不可判定` 适配；现行）

| 命令 | 返回 | 关键数字 | 用时 |
|---|---|---|---|
| `run_h11_a.py` | 0 | **机器 67/67 + 2 declared-only（不计绿）**；**29/29 红先证**；h10 复跑 56/56 + node 27/27 + red 27/27 | 19.5 s |
| `run_h11_b.py` | 0 | **22/22 checks；13/13 用例；13/13 红先证**；B-10 PASS（`—/不可判定` 语义） | 17.8 s |
| `merge_evidence.py` | 0 | **42/42 RED；42/42 GREEN；instrument_ok=true；无 findings** | <1 s |

## P1-3 修复记录（恒真项处置）

| 原问题 | 处置 | 观测证据 |
|---|---|---|
| `run_h11_a.py:557-559` A-GUARD-03/04 硬编码 `True` 计入绿色；`run_h11_b.py` B-BOUND-01 同类硬编码 | **删除硬编码**：A 改为 `window_observability()` / `network_observability()`；B 改为观测实际请求 URL（回环/外网/共享口） | 见下三行 |
| A-GUARD-03 无可见窗 | AST 审计 3 个 `subprocess.run` 站点全部携带 `NO_WINDOW` + 真实子进程枚举自身可见窗口 | 探针 PID 23460；全系统窗口 260；**自身可见 = 0** |
| B-BOUND-01 本地 harness 边界（原硬编码 True） | 改为观测浏览器实际请求 URL：全部回环、无外网、无共享端口 | 105 条请求全部 127.0.0.1；外网 []；共享口命中 [] |
| A-GUARD-04 零外网/无产品进程 | 进程内 `socket.connect/connect_ex/bind` 计数 + 子进程 argv 审计 + 复跑 harness 静态审计 | 网络调用 **0**；外网 0；共享口 4096/4097/8770/8779 命中 **0**；产品进程 **0**；h10 harness 仅 loopback URL |
| 残余不可全量观测项 | 显式 `declared_only`（DECL-01 无外部观察者全运行期枚举 / DECL-02 子进程 connect 未插桩），**不计入机器绿** | `counts.machine=67/67`、`declared_only=2`、`counted_as_green=false` |

## 三值状态（本叶）

| 项 | 状态 | 说明 |
|---|---|---|
| 通道 A | **已闭合** | 机器 67/67（含可观测 guard）；红先证 29/29；2 项 declared-only 不计绿 |
| 通道 B | **已闭合** | 22/22；13/13 用例；错误态 `—/不可判定` 语义钉住 |
| 红先证器械 | **成立** | 42/42 RED 均真抛出；42/42 GREEN 通过 |
| 器械自检 | **成立** | DOM 命中/页面加载/snapshot 请求/headless/同源/零改树/无窗探针 |
| C-HSG-16 live | **未执行** | 本地 harness ≠ 产品 live；归 H-12 / 人类活测 |
| B-C9-01 产品面 | **部分执行** | 本地 harness 已执行并机判；SI 私面 dev UI 未启动 |
| W5 / F37 | **不宣称** | 本叶只交付验证证据 |

## 发现 / 未执行登记

| ID | 级别 | 摘要 | 归属 | 状态 |
|---|---|---|---|---|
| H11-F1 | P3 | 未知视图快照：未捕获异常 + 界面滞留旧视图 + 无显式错误/空态 | H-10 / W5 | **已修复并复验（B-10 PASS；`resolved_findings`）** |
| H11-P1-3 | P1 | A-GUARD-03/04 硬编码 `True` 计入绿色 | H-11（本叶） | **已修复**（可观测 guard + declared_only 剔除） |
| C-HSG-16-live | — | 真实会话 push 四边界 + 零上下文行动 | H-12 / 人类活测 | **未执行** |
| B-C9-01-product-live | — | SI 私面 dev UI 面 | H-12 / 人类活测 | **未执行**（本地 harness 已替代执行并标注） |

## 证据路径

- `channel_a.json` / `channel_b.json` / `red_first.json` / `selfcheck.json` / `perf.json` / `verdict.json`
- `tmp/snapshots/`（6 个对抗快照）、`tmp/shots/`（20 张 JPG）、`tmp/reuse/`（H-08/H-09/H-10 复跑副本）、`tmp/protected_tree_audit*.json`
- 复跑 harness：`tools/{h11_common,run_h11_a,ui_contract.mjs,run_h11_b,merge_evidence}.py|mjs`

## W5.1 MDLT 速度对比

- actual_agent_id：`ses_e72d2bdd9ffeTXt0Pbd4EV5aZm`（GL-0 回填）
- 旧平铺 86 vs 新星座：p50 98.542/154.317ms；p95 118.634/183.690ms；DOM 714/129；首屏文本字节 2,703/1,329；总传输 30,646/200,179B；7 轮、负载敏感。
- 红先证 3/3、自检 16/16；product-live 未执行；未触共享 4096/8770。
- 证据：`test_reports/f37/hsg/h11/mdlt_entry_speed.{md,json}`、`tools/run_leaf_b_speed.py`、`tools/leaf_b_baseline.py`。
