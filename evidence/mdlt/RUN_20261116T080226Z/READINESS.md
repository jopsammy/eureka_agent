# READINESS — MDLT RUN_20261116T080226Z (dev-58)

- 时间（本地 / UTC）：2026-11-16 16:02–16:07 / 2026-11-16T08:02:26Z–08:06:22Z
- 目标：dev offset 58（vite 5231 / CDP 9391 / API 23391）+ 真实 UI + 模型 `deepseek-flash` + 最小提示词注入 MDLT
- 写面：仅 `mdlt/**`（本 run 目录）+ `test_reports/instances/OFFSET_REGISTRY.md` 追加领用/释放行

## 1. 启动与资源

| 项 | 事实 | 判定 |
|---|---|---|
| dev 实例 | **已存在**（2026-11-16 15:35 由 `start_dev.py --require-kernel --scope instance` 拉起，PID 26796 → vite node 12740 → electron 22388） | 复用（未新起，避免双 dev） |
| `EUREKA_SPECTRUM_OFFSET` | 58（runtime_ports 记录 `spectrumOffset: 58`、`instanceTag: dev-58`） | 一致 |
| 端口 | 5231 LISTEN owner 12740（vite node） / 9391 & 23391 LISTEN owner 22388（electron） / 4096 LISTEN owner 15880（opencode） / 8770 LISTEN owner 25864（bridge） | 全链路在听 |
| 端口三源 | `runtime_ports_dev-58.json` api=23391 == 实际 LISTEN 23391 == renderer `apiServerActualPort`=23391 == main `getStatus.config.port`=23391（见 `gn004_semantics_20261116/preflight.json` 与本次 `evidence/preflight_facts.json`） | 一致 |
| 资源 | avail 9392–9738MB（≥6144）；harness RSS 33.9MB（<1024）；dev 栈进程树 RSS ≈4.0GB（vite node 1.75GB + electron 0.53GB + 其它 renderer 进程） | 资源门 PASS |
| 其他 dev | 5173 / 9333 空闲；未发现第二套 dev | 门 PASS（但 offset 58 为他支线实例，见 §2） |
| 共享核 | `GET :4096/api/health` = `{"healthy":true}` | 未触碰 |
| 共享桥 | `GET :8770/healthz`：kernelChannel=up，rejected=0，sseWriteFailures=0 | 未重启 |

## 2. 实例归属 / 并发事实（重要）

- `OFFSET_REGISTRY.md` 已有 offset 58 领用行：**`| 58 | dev 隔离实例（GN-004 语义切薄 UI 验证；tag=dev-58） | 模块0/12 | 在用 | 2026-11-16 15:35 |`**。
- 该实例当前由 **`test_reports/gn004_semantics_20261116/mdlt_gn004_identity_dev58.py`** 支线（经 F40 适配器，`gn004_mdlt_identity_dev58_r4`，15:58:37–15:59:29 PASS）**以并发租户方式使用**；本 run 为**串行借用**（未新起 dev；避免双 dev 与 avail 跌破 6144）。
- 本 run 已按纪律追加自己的领用行（标记 co-tenant / serial），并在收尾追加释放行。
- 本 run **未改变**该实例的模型绑定、未点选任何模型、未注入提示词（原因见 §3）。模型选择器仅做「打开—读取—ESC」的只读观测。

## 3. 模型门（决定性）

**要求模型：`deepseek-flash`。真实 UI 的可选模型列表不含该 ID。**

证据（均只读，经 F40 适配器执行）：

1. `evidence/model_picker_recon.json` — 真实 UI 点开 eureka agent 模型选择器（`SelectAgentBaseModelButton`）后，面板条目恰为：
   - `deepseek-v4-flash`
   - `deepseek-v4-pro`
   （provider 显示「深度求索」= Cherry provider id `deepseek`）
2. 同文件 `enabled_providers`：启用 provider 仅 `deepseek` → `["deepseek-v4-flash","deepseek-v4-pro"]`、`cherryin` → `[]`；全 store 扫描 `model.id === "deepseek-flash"` 命中 **0**。
3. eureka agent 当前绑定：`deepseek:deepseek-v4-flash`（`/v1/agents`）。
4. 内核侧对照（`evidence/preflight_facts.json`）：
   - `GET :4096/provider` → provider `deepseek`（`source=api`，hasKey=true）模型 = `["deepseek-flash","deepseek-v4-pro"]`（该 ID 在内核内置注册表存在）；
   - `GET :4096/config` → 实际 config provider 仅 `Cherry-deepseek`（`@ai-sdk/openai-compatible`，`https://api.deepseek.com/v1`），模型 = `["deepseek-v4-flash","deepseek-v4-pro"]`；默认 `model=Cherry-deepseek/deepseek-v4-flash`。
   - ⇒ `deepseek-flash` 只在 `/provider` 的内置注册表出现，**未经 Cherry 真实 UI 与 kernel config 暴露**，无法通过「真实 UI 选择」落到 eureka agent。

**门红先证 / 器械自检**：`evidence/gate_redfirst.json` — selfcheck 5/5（预唤醒、面板打开=1、条目非空、模型按钮命中、store 扫描发生）；GREEN 5/5；RED 3/3 均以 `AssertionError(expected)` 证明判据非恒真。`adapter_facts` 两 case PASS。

## 4. 附加观察到的事实（非本 run 的结论）

- 该实例渲染层持续显示：`获取会话失败 / 错误: session_list_failed Failed to list sessions`；主进程日志同时段报 `ApiServerSessionsHandlers ... RangeError: Maximum call stack size exceeded (SessionService.listSessions)`。属**该实例/该支线运行态**的现象，本 run 未对其进行产品红/绿判定。
- 会话历史中可见他支线注入痕迹（`MDLT-GN004-ID-155731/155838` 等），进一步证实 co-tenant 状态。

## 5. 结论

- 启动/端口/CDP/桥/核/UI/输入口：**就绪（READY）**。
- 模型门：**BLOCKED(model_unavailable：真实 UI 无 `deepseek-flash`)**。
- 未做最小提示词注入（遵守「不得用 `deepseek-v4-flash` 冒充」）。
