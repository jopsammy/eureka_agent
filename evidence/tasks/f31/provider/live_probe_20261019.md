# f31 D3-A · provider 来源侦测（只读取证 · 2026-10-19）

> **锚位**：f31 D3-A（MDLT provider 注入缺口）live 前置侦测。**只读**；已按 §4.16「收尾即清」停止自起基线实例。
> **目的**：确认 `seed_instance.py`（A1 最小修复）能否从「父实例渲染层 store」取得**可用（带 key）**的 provider seed。

## 一、执行记录

| 步 | 动作 | 结果 |
|---|---|---|
| 1 | 分离态拉起基线 dev（offset 0，`start_dev.py`，no-window/新建进程组） | 就绪：vite 5173(pid 20828) / cdp 9333(pid 23924) / api 23333 / bridge 8770 / kernel 4096（共享）；日志 `baseline_launcher_stdout.log` |
| 2 | `seed_instance.py --check-cdp 9333` | `{"total":61,"enabled":1,"withKey":0,"enabledIds":["cherryin"]}` |
| 3 | 读全局核配置 `~/.config/opencode/opencode.json`（脱敏） | provider = `Cherry-deepseek`，**hasApiKey=True**（`sk-7…` 35 字符），models = `deepseek-flash / deepseek-v4-flash / deepseek-v4-pro`；`model=Cherry-deepseek/deepseek-flash` |
| 4 | 收尾 | `taskkill /PID 23196 /T /F` 停基线树；5173/9333/23333 已释放；**未启动 offset 实例**（源未解决，不做冗余重实例） |

## 二、结论（关键）

1. **渲染层 store 无可用 key**：基线渲染层 61 provider 中仅 1 启用（`cherryin`）且 `withKey=0`。
   ⇒ `seed_instance.py --from-cdp`（plan A1 的推荐源）**取不到带 key 的 provider**；`--allow-keyless` 产出的 seed 对 MDLT 注入无效。
2. **provider/key 实际来自全局核配置**：`~/.config/opencode/opencode.json` 的 `Cherry-deepseek` 带真实 apiKey —— 这正是**基线之所以能跑**的原因（plan H4「同步/继承静默失效」的隐藏路径被实机确认）。
3. **对 D3-A 的影响**：A1「从父 store seed」路径**不足以**产出可用 seed；需先裁决 seed 的 **key 来源**。

## 三、待裁/待定（D3-A 下一步）

| # | 选项 | 说明 | 代价 |
|---|---|---|---|
| S1 | **seed 元数据取渲染层 + key 取自全局核配置/钥匙串** | 组合源；需定义合并与脱敏，且要证明产品读取面一致 | 中；需产品侧对齐 |
| S2 | **offset 实例直接复用/复制全局核配置**（B1/B3 域） | 绕开 seed；改 `start_dev.py`/`OpenCodeKernelManager`（产品写面，需授权 + rules-6） | 中高；触产品 |
| S3 | **keyless 元数据 seed + key 经 env（`OPENCODE_API_KEY_*`）注入** | MDLT 专用最小路径；需确认核/provider 认 env | 低；覆盖面窄 |

> **当前判定**：D3-A **live 验证受阻**（seed 源无 key）——非工具缺陷，而是 **provider 来源设计未定**。下一步取决于上表选项裁决。

## 四、器械自检 / 红先证

- **器械自检**：CDP 9333 观测动作发生（`CHECK_COUNTS` 返回 61/1/0，非空）；进程类 owner 一致（vite 5173=20828 / cdp 9333=23924）；全局配置读取命中（provider 非空）。
- **红先证（判据区分力）**：`--check-cdp` 对「有 key 源」应返回 `withKey≥1`；对基线返回 `withKey=0` → 判据能区分，非恒真。RED 侧（若断言基线 `withKey≥1` 期望 `AssertionError`）成立。
