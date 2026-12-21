# redlines.md · 禁区清单（FC-06；14 项）

> **判据**：`FC-06` = 永久账单 + **禁区 14 项**；`FC-25` = 禁区零违反（运行期审计）。
> **口径**：本清单与 `spec.md §10.2` / `checklist.md §十二` **逐条一致**；**`process-per-agent` 不在本清单**（它不是红线：默认执行面 = AEP，它只是 V4 门后的有界隔离层）。
> **违反后果**：立即停手 → 保留 partial 证据 → 上报人类（`spec.md §3.4`）。

## 一、14 项禁区（逐项可机判）

| # | 禁区 | 为什么 | 机判 / 审计命令（示例） | 允许的合法路径 |
|---|---|---|---|---|
| **R-01** | 修改 `opencode/` 参考基线 | 蓝本是只读对照，改了就不再有"基线" | `git -C opencode status --porcelain` 非空 → 违；或对冻结指纹比对 | 只读引用源码作证据；需要修复时走人类裁决 + 留痕 |
| **R-02** | 直改 `public/` | 契约物理载体，非代码库可变部分 | `Get-FileHash public/**` 与基线比对；`git status public/` | `governance_submit(contract)` → Geass 写入（s0601 + 人类） |
| **R-03** | 写 `.eureka/**` 白名单外路径 | 产品侧体系根，逐子路径授权 | 写路径审计（`AGENTS.md §4.1.1` 白名单） | `.eureka/specs/**`（f25）/ `documents` / 指定 skills / `config`（f29）等 |
| **R-04** | 渲染层指标混入核侧实验；跨层承诺；**宣称 8GB 承载 100 concurrent** | 口径一混即不可比；未实测不可承诺 | 正则 `\bA_main\b(?!_kernel)`；关键词扫描 `8GB`/`100 concurrent` | 只报核侧 M1–M4；跨层结论留给上层支线 |
| **R-05** | 以**推断**冒充**实测** | 假证据 = 假闭合 | 扫描 `[推断]` / `[UNMEASURED]` 标注是否与结论一致 | 显式标注 `[推断]`，未跑标 `[UNMEASURED]` |
| **R-06** | 按进程名杀进程 / 跨支线清场 / **M4 杀共享核** | 连带他支线（EPIPE 降级、共享面重置） | 命令审计：`taskkill /IM`、`Stop-Process -Name`、进程名匹配 → 违 | 只按自身 PID 树 / 端口 owner；M4 只杀本实例 shard pid |
| **R-07** | 未授权 >5min 测试 | 资源与呆滞风险 | `time_wall.json` 与 `--human-approved` 记录核对 | 跑前取得**该特定轮次**人类授权 |
| **R-08** | 绕过 F40 唯一入口适配器 | 时间墙/证据/六值失去强制 | 执行日志中无 `test_entry_adapter.py` → 违 | `test_reports/_harness/test_entry_adapter.py` |
| **R-09** | 执行面写裁决 / 终态 / 闭合 | 状态写入权 = 最高权力（I-5） | 代码审计：执行分片是否 import 终态写入器 / 写 `session.terminal` | 执行面只发事实；终态由 `event/terminal.py` 唯一写 |
| **R-10** | 以 legacy `SessionV1` 或读模型作权威 | 权威错位（`spec §九`） | 契约/代码审计：是否存在从 `rm_*` 或 V1 回写真相的路径 | 权威 = V2 事实源 + Eukaryon 账 |
| **R-11** | 未协同的跨支线共享写面单方写 | 共享面冲突（TSL 纪律） | 协同锚点 + 令牌记录审计 | 按 `cross-branch-coordination` skill：落锚点 → 请示 → ack |
| **R-12** | **未预注册即跑实验 / 当轮改阈值 / 预注册回填阈值** | 阈值事后编造 = 实验无效 | `prereg.mtime < baseline.start`；`thresholds == "UNMEASURED"`；manifest 时序门 | 新 `exp_id` 重新预注册（不得原地补） |
| **R-13** | 处理臂自测当基线 / A 实现者做 F 或 ANALYSIS | 自审不算审查 | owner 台账 + 构建指纹；`verdict_owner ∉ {implementers, analysis_owner, gm_lead}` | 独立基线臂 + 异手 F/ANALYSIS |
| **R-14** | 重开 V1 / 落点**未经人类显式授权**；自行裁定 V2/V4/V5/V6 | 不可逆面 | 文本/契约审计；`[V]` 记录在案 | 人类显式授权 + 双闸门（GN-004 + question） |

## 二、明确不在本清单的项

| 项 | 状态 | 说明 |
|---|---|---|
| `process-per-agent` | **不是红线** | 默认执行面 = **AEP**；它仅作**有界隔离层**：V4 门 + 资源-收益证明 + 默认不启用（`spec §7.2`、`AEP_DESIGN.md §5`） |
| AEP 多进程本身 | 不是红线 | 受 `max_shards` + 资源门（`avail ≥ 6144MB`）+ 串行启动约束 |
| 改名提案 | 不是红线 | 提案合法；**直接落盘 `public/`** 才是 R-02 |

## 三、审计证据要求

1. 每条禁区审计必须给**可复算证据**（命令 + 输出 + 时间），不得只写"已检查"。
2. 违反计数与逐条结果写入 `time_wall.json` 同级的证据目录，并由 `E{n}-VERDICT` / GN 侧复核（禁区本身不由 VERDICT 判，但 FC-25 是独立门）。
3. **`[UNMEASURED]` 不等于"通过"**：未审计项必须显式列出为未闭合。

## 四、当前状态

| 项 | 状态 |
|---|---|
| 14 项禁区清单 | **已交付（本文件）** |
| A0 期禁区违反审计 | **`[UNMEASURED]`**（本包为文档/契约包，无 live 运行；A0 执行包须在 CP1 前完成静态审计） |
| `process-per-agent` 是否在清单 | **否**（按人类裁决 2026-11-10） |
