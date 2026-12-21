# f31 D3 · G-SET-API 设置面板 API key MDLT —— 结论（通道 B）

> offset 12（vite 5185 / cdp 9345 / api 23345）· 共享核 4096 + 桥 8770（attach，未重启）· 2026-10-19 · 实例已释放。

## 一、逐环结论

| 环 | 结果 | 依据 |
|---|---|---|
| L1 设置面板录入 key → store `apiKey` 更新 + `enabled=true` | **PASS** | `green.txt`（len=35，enabled=true，enabledWithKey=1；录入走原生 setter+rAF input；enabled 经 provider 开关点击） |
| L2 key-only 首轮核同步（`No syncable providers`=0 且 `kernel provider synced|already synced`≥1） | **FAIL** | `chain_result.json`：`Synced providers`+1、`Kernel config changed`+1，但 `kernel provider synced`=0、`no bound model`+1 |
| L3 key-only 注入 prompt → assistant 文本非空 | **功能 PASS / 归属不符** | 助手回复 `OK`（核 DB role=assistant + DOM `.message-assistant`）；但核会话 model=`Cherry-deepseek/deepseek-flash`，来自**全局残留**（全局 config sha 未变）→ 非设置面板 key 驱动 |
| L2 扩展（UI 选模型 `deepseek-v4-flash` 后） | **PASS（幂等）** | `already synced Δ=1`、`no bound model Δ=0`；全局 config 早已有同 key/model → 幂等命中而非新写 |
| L3 扩展 | **PASS** | 助手 `OK`；复用内核会话，model 仍 `deepseek-flash` |
| key 覆盖（更新） | **PASS** | `update.txt`：35→36（sentinel）→35（还原） |
| 收尾 | **CLEAN** | `cleanup.json`：5185/9345/23345 全 closed；共享 4096/8770 未动 |

## 二、核心发现（G-SET-API 为真缺口）

1. **设置面板填 key 不驱动核同步**：eureka agent 行在实例启动时以 `model=''` 创建；录入 key 后不回填 agent/session 模型 ⇒ 首轮 `syncKernelProvider` 空绑定返回 null（`no bound model`）。
2. **写入面与读取面错位**：`syncAllProviders` 把 provider 写进 **per-instance** `opencode.json`（含 key + deepseek-v4-flash/pro），但共享核不读该文件；且 shared offset 实例**跳过核重启**（仅 WARN）。
3. **全局残留掩盖缺口**：首轮 prompt 经**启动前即存在的**全局 `Cherry-deepseek`（同 key）落到核默认模型 `deepseek-flash`，表现为“会话可用”，从而掩盖了设置面板路径未生效。
4. **UI 绑定模型后同步才被调用**：得到 `already synced`（幂等匹配，非新写）；且复用中的内核会话 model 不随 Cherry 侧绑定更新。

## 三、边界（未证明项）

- **未**向共享全局核配置写入新 key：该文件跨支线共享、超出本任务写面；因此“新 key 传播进共享核”未被验证。
- 侧观察：`runtime_ports_dev-12.json` kernel=4097，实际共享核为 4096。

## 四、器械自检 / 红先证

见 `machinery_selfcheck.md`（四类自检全通过；key 非空 / L3 role-correct / L2 三组红先证；并记录一次已纠正的**器械假绿**：user echo 被误当 assistant 输出）。密钥零明文落盘（`_secret_scan.py`：0 命中；日志中一行无关 `sk-` token 已脱敏）。
