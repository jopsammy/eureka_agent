# F21 R14 Lane A（案5 回合中断）修复报告（≤600 字）

**结论：四件修复落地并双通道验证；对 l2 α 原 HIT 形态 live 三跑全绿。**

## 四件 before/after

1. **D_self 核 idle 前置**（sentinel:280-287）：before 核 busy 盲区照结算（α HIT 根因）；after 结算条件加 `reachable ∧ sid ∉ busyIds`（同 D_div 口径），busy ⇒ 交正常终态/主进程看门狗。
2. **tryResumeOnSentinel busy 回报**（coordinator +300×`: 'busy'`；messageThunk SSE/频道双路径）：before busy ⇒ `'fallback'` 落「中断」错误块（人类实例 12:17:04 机制）；after busy ⇒ 回报归因、不 fallback（继续 processing）。
3. **latch 加固**（sentinel:271-277）：before 单拍瞬断+恢复即 latch 重连证据；after 连续 ≥2 拍不可达（瞬断持续 ≥1 拍确认级）才置 reconnectAt，单拍 blip 不 latch。
4. **SSE 路径迟到终态清理**（messageThunk）：before 收敛错误块在消息翻 success 后残留（人类实例至今可见）；after 抽共享 `removeTurnConvergenceErrorBlocks`（对齐 R12 案2(c)），finish 到达即清理；频道闭包同函数（行为恒等）。

## 红先证两跑（反事实留档）

预修跑红：sentinel 2 断言红（`'D_self'`≠null / ≠`'D_div'`）+ r14a 3 断言红（busy 错误块在场 ×2、迟到终态未清理 ×1）。后修跑绿：sentinel 19P、r14a 3P、b3 24P。RED 反事实（REDFIRST=1）sentinel 4/4 + b3 4/4 全 AssertionError（判据非恒真）。

## 复跑结果（MDLT live，不重启 dev）

fa2 单拍 blip：未 latch、无错误块、success（113.5s）。fa1 持续断+busy：无错误块、success（115.0s）。fa3 idle 收敛：错误块在场（fail-closed 保留）→迟到终态后清理（errs 1→0）+success（128.5s）。对 l2 α 原 HIT 全转绿。

## 回归

messageStreaming 全目录 A/B 对照：修前/修后失败集**恒等**（15 个环境态文件）＝前置环境退化（R13B dist 重建 + rolldown-vite mock 旁路族；jsdom 工程 `@ide-panel` collect 炸），与本批无因果。r12b 补环境替身后 6/7、f17r4 4/8（余项 A/B 恒败=环境）。G-哨兵前拦截更新有 G⑥ 论证（缺陷契约变更连带，非放宽）。

## 残余

①「无 M4 绑定+busy」分支维持 R12-B fail-closed（范围外，登记）；②探针洪峰/桥饱和另案；③jsdom 套件 `@ide-panel` 替身需求分支级处置。

## 改动清单/路径

源码：`turnConvergenceSentinel.ts`(+27/-6)、`connectionRecoveryCoordinator.ts`(+16/-2)、`messageThunk.ts`(+77/-45)；测试：`turnConvergenceSentinel.test.ts`、`connectionRecovery.f17r5b3.test.ts`、新 `messageThunk.r14a.test.ts`、r12b/f17r4 环境替身。变更档：`.trae/documents/20261011_模块8_R14A_回合中断修复.md`。证据：`test_reports/f21/r14/fa/`（INDEX.md 全谱；快照 `.before/.after`）。
