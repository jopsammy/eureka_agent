# f29 WP1 锚点更新草稿（交 GL 合并）

> 时间：2026-11-02 · 来源：S5 W1 P 车道 f29 WP1 通道 B 第二轮
> 用途：本文件只作 **GL 合并草稿**；按委派书 §1 未直接改写 `.trae/specs/f29-runtime-config/**`（另一组并行改 FC6）。

## 一、可直接替换/追加的表述

### 1. `checklist.md` WP1 行（原「当前不可判定」）

**建议新表述**：

> **WP1** | probe 探测核心 + 骨架对标物清单 + 拒绝路径零落盘 → **通道 A 已闭合（2026-11-01，89/89 红绿）**；**通道 B 第二轮已闭合（2026-11-02）**：设置页 `#/settings/eureka` 挂载 `EurekaProbeButton`，八环 1–6、8 PASS；环 7（EACCES degraded 负例）降级行为 PASS 但 EACCES 确认 `当前不可判定`（renderer `file.get` 的 `existsSync` 将 EACCES 坍缩为 false，本机无法稳定制造可区分 EACCES）。证据 `test_reports/f29/w1/wp1_channel_B_round2.md` + `ring1–ring8*.json`。

### 2. `spec.md` §四 FC1 证据形态（追加）

**建议追加**：`UI 活测（通道 B）` 证据 = `test_reports/f29/w1/wp1_channel_B_round2.md`（八环逐环机判 + 器械自检 + 18 条红先证）；挂点 = `SettingsPage.tsx` eureka 菜单/路由区段（§4.2.1 D 组 2026-11-02 批#3）。

### 3. `tasks.md` WP1 状态（追加）

**建议追加**：WP1 = **通道 A 已闭合 + 通道 B 已闭合（环 7 EACCES 确认当前不可判定，按委派书允许口径）**；实现落点 `EurekaConfigSettings.tsx` + `SettingsPage.tsx` 两处挂载；**不宣称 f29 闭合**。

### 4. `note.md` 接续入口（追加）

**建议追加**：
- 做到哪：f29 WP1 通道 B 第二轮完成（2026-11-02 20:27）。
- 为什么停：环 7 EACCES 确认不可判定（非产品红）；f29 闭合依赖 FC0–FC10 全谱，WP1 不单独闭合支线。
- 未闭合：EACCES 真实权限负例（需 main 侧可区分 ENOENT/EACCES 的通道或 ACL 受控实验，属后续）。
- 接续：GL 合并本草稿 → 更新 checklist/spec/tasks/note；下一入口 = WP 后续工作包。

## 二、建议记录的事实（可复核）

| 事实 | 值 |
|---|---|
| offset | 21（vite 5194 / cdp 9354 / api 23354） |
| 产品文件 SHA256 | `SettingsPage.tsx` = `42B0464F…F4275CA3`；`EurekaConfigSettings.tsx` = `193415A4…60700A7F` |
| 八环 | 1 PASS / 2 PASS / 3 PASS / 4 PASS / 5 PASS / 6 PASS / 7 当前不可判定 / 8 PASS |
| 红先证 | 18/18 RED + 18/18 GREEN |
| 静态 | typecheck 本批 0 新增错误；oxlint 0/0 |
| 清理 | dev-21 已清理（详见 `dev21_cleanup.json`） |

## 三、未改动的锚点

- `.trae/specs/f29-runtime-config/{spec,tasks,checklist,note}.md` 原文未动（并行组改 FC6）。
- `test_reports/f29/w1/channel_B_status.md` 保留原文，仅追加「第二轮更新」指引（见该文件末尾）。
