# WAIVER — deepseek-v4-flash（仅本轮）

- 时间：2026-11-16 17:32（本地）/ 2026-11-16T09:32:25Z
- 授权人：人类（书面对话指令）
- 授权原文要点：**「本轮 MDLT 允许使用 `deepseek-v4-flash`（仅本轮；v47 `deepseek-flash` 仍是标准；书面豁免）」**
- 适用范围：**仅 `mdlt/RUN_20261116T092540Z` 这一次 MDLT 注入**；不外推到其它 run / 其它支线 / 产品行为结论。
- 标准不变：**v47（AGENTS §4.13）仍要求真实 provider 模型 ID = `deepseek-flash`**；本轮属一次性豁免，不得作为后续轮次默认口径。
- 被豁免的具体限制：上轮「若模型列表没有 `deepseek-flash` → 返回闸门包；不得用 `deepseek-v4-flash` 冒充」——本轮按人类批准**改用 `deepseek-v4-flash`**，并在 RESULT 中显式标注「模型 = v4-flash（豁免）」。
- 实际使用模型核验（内核真相源）：assistant message `modelID=deepseek-v4-flash`、`providerID=Cherry-deepseek`（见 `evidence/mdlt_min_result.json` 与独立复算 `evidence/independent/independent_verdict.json`）。
- 未绑定/未改动模型：进入本轮时 eureka agent 已绑定 `deepseek:deepseek-v4-flash`，**本轮未做任何模型选择或 DB/config 写入**。

## 边界（豁免**不**覆盖的事项）
1. 不覆盖产品/契约修改（本 run 只读产品）。
2. 不覆盖共享核 4096 / 共享桥 8770 的启停或替换。
3. 不覆盖 co-tenant 实例的归属：dev-58 仍由 `模块0/12（gn004_semantics_20261116）` 持有；本 run 仅为串行 co-tenant。
4. 不覆盖未来轮次：下次需重新按 v47 口径请求（或再次显式豁免）。
