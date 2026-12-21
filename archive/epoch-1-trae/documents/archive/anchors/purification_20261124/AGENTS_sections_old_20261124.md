# AGENTS.md 旧现状段归档（2026-11-24 锚点净化 · Wave2）

> **来源**：`D:\eureka_agent\AGENTS.md` 改前快照 `AGENTS_pre-purification.md`（74,797 B，SHA256 `7C8FC94133790919085D7272D55D93A542CE10F8C555A174552F645BA1D2DD51`）。
> **抽离日期**：2026-11-24。**原文逐字（含标点），仅去除行首行号**；不改写、不润色。
> **覆盖范围**：① §4.3「当前阶段执行性锚点——此刻在哪」旧段（快照 L190–L194）；② §六 旧现状段（快照 L556–L562，其中实际被替换的仅 L558；L556 标题、L560–L562 保留于 AGENTS 原位）；③ 头部版本戳旧行（快照 L3）。
> **去向**：AGENTS.md 原位已重写为 2026-11-24 现状（激进档：只留此刻有效 + 强制路由）；本文件承担可审计性。

---

## 一、§4.3 旧段（快照 L190–L194，原文逐字）

```markdown
#### 当前阶段执行性锚点——此刻在哪

这些文件随阶段推进持续更新，是跨断面恢复状态的最小依赖集。**S4.5「统一闭合」= 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」= MVP-1 达成）**；**S5 阶段 E · W1 进行中**：W0 f23 已闭合（2026-10-17）；W1 主线条件闭合（2026-10-21）；W1-β 未闭合；当前活跃 f25/f26/f27/f28/f29/f34/f37/f38/f39/f40。**现行状态一律以 [current-note.md](file:///d:/eureka_agent/current-note.md) §七字段（首屏）为唯一权威现状源，本节只给结论级摘要。** 旧段（2026-10-13 S4.5 口径）原文 → [note/28](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/28_AGENTS_旧状态段_20261104.md)。现行规格 = [converge-s45-unified](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)（S4.5 已闭合）+ [s5-finalization](file:///d:/eureka_agent/.trae/specs/s5-finalization/spec.md)（S5 进行中）+ [f7-watcher-optimization](file:///d:/eureka_agent/.trae/specs/f7-watcher-optimization/spec.md)（F7）；锚点历史与留痕路由中枢 = 根级 [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md)。

**支线 F12 / f13 / f14 闭合登记（原文）** → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §四-1（各自 spec/note 为进度源；残余 → current-note 七字段④）。
```

---

## 二、§六 旧现状段（快照 L556–L562，原文逐字）

```markdown
## 六、当前阶段指引（S4.5 已闭合；S5 阶段 E · W1 进行中）

> **2026-11-07 现状（唯一权威 = [current-note.md](file:///d:/eureka_agent/current-note.md) §七字段）**：S5 阶段 E · W1 进行中；F40 唯一测试入口适配器已落并上提 §4.13/§4.10/§4.16；f39 run-state T10/T11/T13(B/root)/LIVE-1/2/3 经适配器 PASS（T10 main runId 逐字一致未完成）；f24-golden-baseline v4 GN-004 T1-R4 = 阻断（HARD-5），GB1 未开启。历史阶段口径 / 2026-11-04 旧状态 / 一级事故全文 → [note/32](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/32_AGENTS_六历史状态段_20261107.md)；接续入口 = current-note 七字段。

### 6.1/§6.2 S2 执行必读输入（已归档）

原 §6.1（S2 执行必读输入 14 项）与 §6.2（参考资料）系 S2 执行期清单，S2 已于 2026-08-13 闭合——2026-09-04 锚点优化抽离至 [.trae/documents/archive/anchors/note/07_AGENTS_S2执行必读输入.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/07_AGENTS_S2执行必读输入.md)（原文保真，回溯用）。
```

> 说明：本次仅重写 L558 单行；L556 标题（宏观「S4.5 已闭合；S5 阶段 E · W1 进行中」仍准确）与 L560–L562（S2 期清单归档指针）原样保留。

---

## 三、头部版本戳旧行（快照 L3，原文逐字）

```markdown
> **规则版本 `v47`（2026-11-10）**；修订记录 / 历史留痕 / 旧版本 → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §二。**current-note 为全局关键机制；任务 spec 必须含主线程 G2；子代理只读；note 不替代。**
```

> 说明：仅版本串 `v47（2026-11-10）` 改写为 `v48（2026-11-20）`；同条后续语义文字零改动。

---

## 四、旧段被判定陈旧的理由（审计摘要）

1. 活跃清单 f34 已于 2026-11-24 program-level 闭合，旧段仍列「当前活跃」；「现行规格」3 份清单漏 F701 / f41 / R15–R18 / f38 / f36 / ursl 等磁盘实存目录。
2. §六 停在 2026-11-07 断面（距磁盘 17 天），对 F34 / F701 / F701-a 闭合、F41 12/12 签收、R18 基线零提及；「f39…PASS」只报 PASS 未报 T10 未完成，易被读成全绿。
3. 头部 `v47（2026-11-10）` 与正文 §4.13「v13→v48」/ §4.16「2026-11-20 修订」自相矛盾（文件内互打 #6）。

详细诊断见 `.trae/documents/20261124_模块0_AGENTS锚点净化.md` 与只读盘点报告 `anchor-purification\L2_agents_stale.md`。
