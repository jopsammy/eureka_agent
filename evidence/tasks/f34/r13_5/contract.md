# R13.5 预注册契约（contract.md）

> 跑前冻结。依据 `R13_5_GUIDE.md` §5/§7/§9。**本契约不因结果改判据**。
> 波普尔之剑：定标尺 → 布探针 → 证据勘察 → 结构性触发 → 先红/红归因锚 → 收口；探测模式只产异常候选。

## 1. 对端与测量对象

- 对端（coding 域，确定性机制）：**F34 终止链的「新核是否在路径上」与各段耗时归属**。
  其内部状态（新核是否被调用、各段由谁构成）不可直接从产品自我声明读出；结论须由独立证据（端口 owner、进程命令行、代码调用面、DB/日志、主进程/渲染层时间戳）判定。
- 观测面：端口/进程、代码调用面（U0/cherry/harness）、F701 wire MANIFEST、R13 已有逐样本时间戳。
- 参照通道：旧核 4096 路径的 R13 已有样本（只作对照，不作 R13.5 新值）；F701 wire 清单的 `route_owner`。

## 2. 阶段 0 硬门（A0-wiring，不过门即停止）

| 断言 | 合格判据（全满足才 PASS） | 证据来源 |
|---|---|---|
| W-A 新核在运行 | F701 prokaryon HTTP 服务在监听；端口 owner 的进程命令行指向 `模块i_EurekaProkaryon`（或 F701 指定入口） | 实时端口/进程枚举 |
| W-B F34 路径使用新核 | `modules/模块0_核适配层` / cherry 主进程 / F34 harness 中存在对新核端点的运行时调用（非仅文档/设置页） | 代码检索 + 调用面 file:line |
| W-C 旧核不在路径 | F34 live 路径的 kernel base 不是 4096/旧 opencode，或旧核 endpoint 未被调用 | 运行期配置/调用面 |
| W-D flag 读回 | 存在新核 feature flag/配置且可读回（非缺省即旧核） | 配置/flag 读取 |
| W-E A_main 分离 | `A_main_kernel` 与 F34 `A_main` 分别记录，事件语义不混 | 探针/schema |

**任一 W-* 不满足 ⇒ A0-wiring = FAIL ⇒ R13.5 = `WIRING_FAIL`；停止，不跑阶段 1–4 性能臂。**

## 3. 样本量与顺序（预注册；若门失败则标记 SKIPPED）

- live 臂：每臂 n≥21，串行、不并发、fresh mount、独立实例、随机顺序；**禁止同实例 OFF→ON 切臂**。
- 静态臂：n≥100；方差大时 3 repeats。
- 每样本 fresh mount；环境（offset/端口/核/桥/资源）逐样本记录。

## 4. 慢模式定义（预注册）

- 不用事实上的 200ms。
- 以 **A0-static + A2-quiescent** 的 `D_DOM` p99 为底噪 B；**慢样本 := D_DOM > B + 30ms**。
- A0-static/A2-quiescent 未跑（门失败）⇒ 慢模式阈值 = `null`（未标定），不得沿用 200ms。

## 5. 主判据

- 逐样本段分解（frame→store / store→commit / commit→DOM，恒等式）优先于 p50；**禁止 p50 相加冒充逐样本分解**。
- 未归属 ms：逐样本 `B_render − (frame→store + store→commit + commit→DOM)` 的绝对值最大者；**>30ms ⇒ UNDECIDABLE**。
- 缺失字段一律 `null`/`—`，不得填 0；ESTIMATE 不得写成 MEASURED。

## 6. 停止条件（触发任一即停）

- A0-wiring 失败；frame/turn id 无法配对或 clock skew 超阈值；observer 未建立/STALL；同实例切臂；>30ms 未归属；只有 p50 没有逐样本；无红先证/归因锚；资源门失败；试图在 R13.5 内改产品优化。

## 7. 环境

- 共享核 4096 / 桥 8770 只读，不重启；23333 不碰；独立 dev offset 51（先查占用登记）；F40 唯一入口；单案≤120s、片≤300s、单步≤30s、stall 30s；avail≥6144；finally 清理。
- 只写 `test_reports/f34/r13_5/**`；不改 `r12_equiv3/**` 冻结区、不改产品代码、不写 public。
