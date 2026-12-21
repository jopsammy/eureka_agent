# permanent_bill.md · 永久账单（FC-06）

> **判据**：`FC-06` = 永久账单（`spec.md §10.1`）+ 禁区（`spec.md §10.2`，14 项）。
> **性质**：这些税项**不会因本轮实现而消失**；本文件只记录"承认它、限定它、谁在还"。
> **纪律**：不得把"已缓解"写成"已消除"；不得用「不劣化」掩盖未还的账。

## 一、永久账单（13 项）

| # | 税项 | 形态 | 缓解 / 边界 | A0 具体动作 | 残余风险 |
|---|---|---|---|---|---|
| 1 | **多本账** | legacy V1 + V2 事实源 + 治理账 + 提交账 + `.anchors` | §九 维度分权威；差异逐条归因 | `authority_layers.md` 归因口径 + 复算查询；差异计数待运行期填 | 跨维引用缺失仍可能漏检（须运行期对账） |
| 2 | **改名不可逆** | 已固化生成客户端 | 映射表 + 兼容测试；V2 / s0601 | `compat_proposal@0`（10 面 + 双写窗口 + 回滚）；**不直写 `public/`** | 第三方客户端未登记 → 迁移期破坏 |
| 3 | **SQLite 单写者串行** | 事务单许可 | 分区 / 换存储（重写项） | A0 承认单写者；gateway 独占写连接；WAL 多读 | 写吞吐上限 = M2 的物理天花板（须实测） |
| 4 | **因果 / ack / outbox 缺失** | 跨原核追踪无载 | J3 新建契约 | `truth_hot_contract@0` 落 `causation_id`/`correlation_id`；ack/outbox 显式登记**未采用** + 重开条件 | ack/outbox 在 FULL-WIRE 前仍是缺口 |
| 5 | **fencing 弱** | 默认静默跳过 + `claim()` 无条件覆盖 | 显式 lease/fencing + 冲突显式失败（AEP 依赖） | `aep_lease`/`aep_fencing_counter`；409 `EUREKA_FENCING_STALE`；禁止静默 return | lease 过期窗口内的短暂双写猜测（由 token 拒绝兜底） |
| 6 | **硬删能力** | `remove()` 公开且被调用 | 消除或降级为治理授权动作 | A0 **不提供**删除 API；启动守卫 + 静态扫描 + `T-HOT-7` | 运维手工 `DELETE` 无 DB 级阻断（仅测试/扫描兜底） |
| 7 | **双执行路径收敛税** | V1/V2 并存且都接线 | A0 收敛；先契约测试 | `execution_contract@0` 单一执行契约；A0-EXEC 先过契约测试再接线 | 收敛期行为差异需 E0-SEM 证明等价 |
| 8 | **观测面税** | 四指标无现成定义 / 无基线 | 新定义 + 外部探针 | `metrics_contract@0`（M1–M4 + AEP 子项 + `n_min_design`）；**全部 `[UNMEASURED]`** | 首轮基线本身可能不可复算（须同探针重跑） |
| 9 | **夹具只读税** | 只能适配，不能改造 | 适配层 | 只读消费；不改夹具；缺失 → `BLOCKED` | 夹具缺口可能使 E 轮不可判定 |
| 10 | **AEP 控制器税** | 调参、滞后、抖动、迁移开销 | 滞回 / 冷却 / 预测扩容 / drain；每轮记录 `scale_events` | 配置级控制器 + `app_scale_event` 只增日志；默认参数为 `[推断]` 初值 | thrash 阈值须由 E 轮实测校准；首轮可能抖动 |
| 11 | **AEP 迁移风险** | split-brain / 因果断裂 | lease + fencing + 迁移幂等断言（FC-26） | AEP-3/AEP-5 断言 + 反例；handoff 边界 seq N→N+1 | 网络分区类故障 A0 未注入（须 E 轮补） |
| 12 | **AEP 进程预算** | 多进程放大内存与启动峰值 | 资源口径 = **进程树合计**；max + 资源门 + 串行启动；**不承诺 8GB/100 concurrent** | `/healthz.pool.shards[].pid/rss_bytes`；`max_shards`；`avail ≥ 6144MB` 门 | 100 会话内存仍 `[UNMEASURED]`；8GB 承诺被明确禁止 |
| 13 | **多会话共享 executor 约束税** | 基于 `[推断]`（7–246MB/session） | 实测推翻 → V4 重开 | M3 全扫描 `N_sweep` 实测；不把推断当基线 | 若实测远高于推断，AEP 形态可能需 V4 重裁 |

## 二、账单的"谁在还"

| 税项 | 还款责任方 | 何时验 |
|---|---|---|
| 多本账 / 差异归因 | A0-READ + A0-METER（对账查询）+ E0-ANALYSIS | CP1 / E0 |
| 改名不可逆 | A0-COMPAT（提案）+ 人类 V2 | `public/` 变更前 |
| SQLite 单写 | A0-HOT（写通道）+ A0-METER（M2 实测） | E0 |
| 因果 / ack / outbox | A0-HOT（字段）+ FULL-WIRE（重开 outbox） | A0 / FULL |
| fencing | A0-EXEC（lease）+ A0-HOT（写门） | CP1 / E0 |
| 硬删 | A0-HOT | A0 契约测试 |
| 双路径收敛 | A0-EXEC | CP1 |
| 观测面 | A0-METER | E0 |
| 夹具只读 | G-M | E0 |
| AEP 三类 | A0-EXEC + E0-TREAT | E0 / GN-REVIEW |
| 多会话共享推断 | A0-METER（M3） | E0 |

## 三、禁区（14 项）

> **`process-per-agent` 不在禁区**：默认执行面 = AEP；它只作**有界隔离层**（V4 门 + 资源-收益证明，见 `spec.md §7.2`）。

| # | 禁区 | 审计方式 | A0 自保动作 |
|---|---|---|---|
| 1 | 修改 `opencode/` 参考基线 | `git diff` / 指纹 | 全包只读；不写 `opencode/**` |
| 2 | 直改 `public/` | MD5 前后一致 | 只出提案；`governance_submit(contract)` 唯一路径 |
| 3 | 写 `.eureka/**` 白名单外路径 | 路径审计 | 只读 `.eureka/specs/F701_eureka-prokaryon/**` |
| 4 | 渲染层指标混入核侧实验 / 跨层承诺 / **宣称 8GB 承载 100 concurrent** | 词表 + 正则 `\bA_main\b(?!_kernel)` + 文本扫描 | `metrics_contract@0 §八` 明列不计入项 |
| 5 | 推断冒充实测 | `[UNMEASURED]` 标注核对 | 全文标注 `[推断]`/`[UNMEASURED]` |
| 6 | 按进程名杀进程 / 跨支线清场 / **M4 杀共享核** | 命令审计 + 实例归属自检 | M4 只杀本实例 shard pid；契约写死 |
| 7 | 未授权 >5min | `time_wall.json` | 本包为文档包，不跑 live；下游按墙 |
| 8 | 绕过 F40 唯一入口 | 执行日志审计 | 契约要求唯一入口 |
| 9 | 执行面写裁决 / 终态 / 闭合 | 代码审计（I-5） | 终态 producer = `event/terminal.py`；分片无权 |
| 10 | legacy `SessionV1` / 读模型作权威 | 契约 / 代码审计 | `authority_layers.md` 四行；读模型只读 |
| 11 | 未协同的跨支线共享写面单方写 | 命令审计 + 协同锚点 | 本包写面仅 `modules/模块i_EurekaProkaryon/**` |
| 12 | 未预注册即跑 / 当轮改阈值 / 预注册回填阈值 | `prereg` 时序 + manifest 时序 + 内容审计 | `metrics_contract@0` 不给阈值；`W_ms` 只来自预注册 |
| 13 | 处理臂自测当基线 / A 实现者做 F 或 ANALYSIS | owner 记录 + 构建指纹 | 契约要求独立 owner（属下游执行纪律） |
| 14 | 重开 V1 / 落点未经人类显式授权；自行裁定 V2/V4/V5/V6 | 文本 / 契约审计 | 本包不重开 V1、不改落点、不自批契约 |

## 四、状态

| 项 | 状态 |
|---|---|
| 账单 13 项逐条有缓解/边界/责任方 | **已交付** |
| 禁区 14 项逐条有审计方式 | **已交付** |
| 账单是否"已还清" | **否**（永久账单，不存在还清） |
| 禁区违反计数 | **`[UNMEASURED]`**（运行期审计项；本包无 live） |
