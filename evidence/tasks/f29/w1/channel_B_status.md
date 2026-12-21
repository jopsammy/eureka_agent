# f29 WP1 · 通道 B 状态（MDLT）

> 日期：2026-11-01 · 执行者：f29-WP1
> **结论：`当前不可判定`（未启动 dev，未领用 offset，未触共享核/桥）。**

## 一、判定依据（因果链）

1. 通道 B 的第一环判据 = 「工程根上 `EurekaProbeButton` 存在于真实 DOM（`querySelector` 命中 > 0）」。
2. `EurekaProbeButton.tsx` 落地后**没有任何文件 import 它**：
   - §4.2.1 D 组（f29 唯一写面）只列 `EurekaProbeButton.tsx`（新）/ `useEurekaProbe.ts`（新）/ `EurekaMigrationDialog.tsx`（新）/ `EurekaConfigSettings.tsx`（新）/ `useTopic.ts` / `sessionNaming.ts`（新），**不含任何已挂载的宿主文件**；
   - 现存 eureka 入口挂载面均属他支线：`components/app/Sidebar.tsx:37,74`（f26 侧，且 §4.2.1 C 组明示 f26 不写 Sidebar）、`components/Tab/TabContainer.tsx:5,240`（G 组 = f25）、`EurekaQuickStartButton.tsx`（已退役垫片，`madokaStatic.test.ts:38-40` 静态禁止再被 TabContainer 引用）、`AgentNavbar.tsx`（A 组 = 集成叶）。
3. 依委派书 §2 第 2 条 / §4 第 7 条：**不得写未列名文件**去凑挂点；挂点不可用 -> 通道 B 判 `当前不可判定`，dev 窗口可不启动。

完整取证：`test_reports/f29/w1/wp1_gap_audit.md §三`。

## 二、未启动的事实（可复核）

| 项 | 状态 | 复核方式 |
|---|---|---|
| dev 实例 | **未启动** | 全机无本轮新建 dev 进程；`OFFSET_REGISTRY` 追加行标记「未领用」 |
| offset | **未领用** | 未在本轮新增 vite/cdp/api 端口占用 |
| 共享核 4096 / 共享桥 8770 | **未触碰**（未重启、未请求、未探测写路径） | 本批无任何核/桥调用 |
| 真实模型 live 回合 | 未做 | — |
| 写未授权文件 | 无 | 仅 §4.2.1 D 组两文件 + `.eureka` 白名单 + 证据域 |
| 单次测试时长 | 通道 A 单跑 < 10s；typecheck:web 单腿 < 300s | 均 < 5min |

## 三、恢复条件与待执行的断言链（挂点补齐后）

挂点一旦补齐（闸门包选项 A/B/C 任一落地），通道 B 按下列链逐环机判，**不得跳环**：

1. **器械自检**：`timeOrigin` / `nav_type`（若涉 reload）、CDP 连本实例口（9333+N）、进程/端口 owner 与预期一致（IPv4/IPv6 双栈去重）。
2. **DOM 命中**：`document.querySelectorAll('[data-eureka-probe-trigger]').length > 0`（若 0 -> 判 `当前不可判定`，不得报红/绿）。
3. **触发探测**：点击 trigger -> `[data-eureka-probe-state]` 进入 `probing` 并最终落 `ready`；`[data-eureka-probe-result][data-exists]` 与磁盘 `.eureka` 实际存在性一致。
4. **六对标物一致性**：`[data-eureka-pair-<key>]` 六项与磁盘目录逐项比对。
5. **批准 init**：`.eureka` 缺失场景下点 `[data-eureka-probe-approve]` -> 文件系统断言 8 目录 + `.gitkeep` 全部落盘。
6. **拒绝路径零落盘**：缺失场景下点 `[data-eureka-probe-decline]` -> 前后目录清单/MD5 不变，且 `[data-eureka-probe-declined]` 出现。
7. **degraded 负例**：对不可读路径触发 -> `[data-eureka-probe-result][data-degraded]` 非空，且**不出现** init 请示面板。
8. **红先证**：上述每条新判据先做反事实断言（期望 `AssertionError`）再正向断言，两跑证据落盘。

## 四、需要上级裁决的闸门包

见 `wp1_gap_audit.md §六`（选项 A：人类补列挂点文件；B：f26 在 `MadokaSwitch` 预留插槽；C：后置 W2 集成叶）。

---

## 五、第二轮更新（2026-11-02，挂点已补齐）

> 人类裁 D1=A：`AGENTS.md §4.2.1 D 组`（2026-11-02 批#3）补列 `SettingsPage.tsx` eureka 菜单/路由区段；本轮已新建
> `EurekaConfigSettings.tsx` 并挂载 `EurekaProbeButton`，在 offset 21 单实例完成通道 B 八环机判。
>
> **新状态：WP1 通道 B = GREEN（环 1–6、8 PASS；环 7 EACCES 确认 `当前不可判定`，按委派书允许口径）。**
> 本节不覆盖上方原文（历史留痕）；最新证据与逐环结果以 `wp1_channel_B_round2.md` + `ring1–ring8*.json` + `mdlt_summary.json` 为准。

