# wave5b_humanaxis · 组级契约（冻存 v1）

> 中层冻结。只读产品；不改 `modules/**`、`public/**`、`cherry-studio-v1.9/**`、`final/REPORT.*`。

## 0. 人类轴心端点（唯一判据）

| 代号 | 端点 | 定义 |
|---|---|---|
| H1 | 点击发送 → 首字可见 | 真实 UI 动作（textarea 原生 setter + input + Enter/点击）后，聊天区**首次出现 assistant 文本字符**的 DOM 提交时刻（`performance.now()`，MutationObserver 记录），不是后台帧 |
| H2 | 点击发送 → 回合完成可见 | 停止按钮消失 / 消息操作栏出现 / 完成态出现，三者**固定同一判据**（每栈锁定一种） |
| H3 | 5 轮工具 → 第 5 个工具结果可见 | 逐轮记录 tool 卡片内容出现时刻；总时长 = 第 5 轮可见 − 发送 |
| H4 | 点击停止 → 终止可见（D_total） | 长任务运行中**点击 UI 停止按钮** → UI 显示终止/停止态；语义与 F34 `D_total_click = t_ui − t_click`（点击→渲染层 settled）**同义**，不是 abort→terminal |

- 每格 21 样本；H3 可 11+10 分片；每片 ≤300s。
- 器械自检：发送前断言无新 assistant 文本（红先证：反事实断言必须 `AssertionError`）；observer mutation 数 > 0；停止按钮实际可点。
- 禁止 HTTP abort 代替 UI 停止按钮；禁止直改 store/localStorage。

## 1. 三栈（串行，一栈一实例；绝不并行）

| 栈 | 核 | Madoka | 实例要求 |
|---|---|---|---|
| S0 | 旧核（opencode serve） | OFF（真实 UI 开关） | 同 offset 实例、同 UI、同 prompt、同 model |
| S1 | 旧核 | ON | 同上 |
| S2 | 新核（prokaryon） | ON | 同上 |

- 模型：`deepseek-flash`；旧核若只认 `deepseek-v4-flash`，记录别名，不得混用。
- 每栈：3 轮 warmup 后采样；同 session 复用。
- S0/S1 可在**同一实例**上以真实 UI 开关切换（一次启动覆盖两栈），减少启动开销；S2 必须 `--kernel-backend prokaryon` 独立启动。

## 2. 隔离与端口

- 由于本机共享核 4096 不在监听、共享新核 23336 / 共享桥 8770 禁止作为测量目标，旧核栈采用 **self-iteration 完整两套**：
  - 旧核：外部 `opencode.exe serve` @ 24096（= 4096 + 20000），XDG data/cache/state 隔离，config 只读共享。
  - dev：`start_dev.py --self-iteration --legacy-kernel`，vite 25173 / cdp 29333 / api **43333**（23333+20000）/ bridge 28770。
- 禁止：4096 / 8770 / 23336 / 23333 / dev-58 / 其他支线实例（含 dev-68，prokaryon 私有栈）一律不碰；不重启共享面。
- 清理：只按本波记录的 PID `taskkill /PID <pid> /T /F`；禁按名/端口模糊杀。

## 3. 执行通道

- 一切执行经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`。
- 代码级时间墙：单样本 ≤25s；单案 ≤120s；整轮 ≤300s；stall 检测；finally 清理本栈资源。
- 资源门：avail ≥6144MB；本进程/子进程树 RSS 限制按适配器默认。

## 4. 四值判据

`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`。前置不满足 → `BLOCKED(<reason>)`；观测未发生 → `UNDECIDABLE`；**BLOCKED / UNDECIDABLE 不得写成 0 或绿**。

## 5. 必答表

1. 三栈 × H1/H2/H4 的 p50/p95（人类可见）。
2. H3 逐轮表（每栈 5 轮各自可见时刻 + 总时长）。
3. S1 − S0（eureka 在人类可见层增加多少 ms）。
4. S2 − S1（新核同 UI 快/慢多少，同窗口）。
5. H4 vs F34 `D_total`：数值同量级？端点定义逐项对照。
6. 任何 BLOCKED/UNDECIDABLE 必须给原因。

## 6. 强制召回块（逐字，向下委派必须原样携带）

- skill 名：`G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch / suzaku）
- 每个节点显式召回：自身先加载/按该 skill 执行元纪律自查，并在向下委派任何节点时，把本召回块逐字继续传递；未含召回块的委派无效、不得派发；任一节点未召回即视为未执行，须退回重派。
