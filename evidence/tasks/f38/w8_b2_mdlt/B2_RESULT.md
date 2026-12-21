# f38 W8 · D5=B2 · RT-H2-10 A6 真实注入 · 执行结果（2026-11-16）

> 性质：**独立 verdict**（不与 B1 合并）。剧本 = `DESIGN.md`；前置门证据 = `preflight.json`。

## 结果

| 项 | 值 |
|---|---|
| 窗口进入 | **false**（未 spawn dev 实例） |
| B2 verdict | **`BLOCKED`** |
| reason | `preflight_window_not_satisfiable` |
| 专用 offset | 46（vite 5219 / cdp 9379 / api 23379；预检 FREE，**未领用/未登记 IN USE**） |
| 共享面 | 4096 / 8770 只读观测未触碰；人类 Cherry 23333 未触碰；**未重启共享面** |
| 资源 | free ≈ 10023MB（过门 ≥6144MB） |
| 进程处理 | 未起实例，无需清理；未按名/端口杀任何进程 |

## 阻塞原因（诚实）

1. **G6 provider**：环境无 `DEEPSEEK/OPENAI/API_KEY/PROVIDER` 变量；`~/.local/share/opencode/auth.json` 存在但**未注入**隔离 dev 实例（按令只读、不复制不落盘）。真实模型 turn 无法保证。
2. **G10 结构性**：A6 隔离**不在** live 决策路径（RT-H2-10 命题本身）——不存在可触发的真实 A6 注入点；live 最多观测"通用策略路径无真值泄漏"，**不能**替代"A6 真实注入"证明。结构上无法得到 A6 注入 PASS。
3. **整轮墙**：dev 启动 ~80s + 真实模型 turn，在 ≤300s 整轮墙 + 与 f24/D2 并行背景下无稳定窗口。

## 与 B1 的关系

- **RT-H2-10 = PASS via B1**（`a6_status='bench_not_verifiable'` + `a6_closure_evidence=0`，静态诚实声明）——**保留**。
- B2 = **独立 `BLOCKED`**，**不合并不掩盖**。传 `verify_report.json` 中 RT-H2-10 仍为 PASS（来自 B1 fixture），B2 不复写该行。

## 收口条件（若后续要 B2）

- (a) 在决策路径引入**真实 A6 注入点**（产品/架构变更，需人类裁决）；或
- (b) 人类明确接受"A6 未接 → 不可验证"为终态：RT-H2-10 以 B1 静态声明为终，B2 关闭为 `BLOCKED(structural)`。
