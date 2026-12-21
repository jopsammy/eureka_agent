# f30 · B6 · D5b-anim 摘要（≤1 页 · 呈裁/预览用）

> **一段话**：开关视觉主体改为**「logo 动态变换」**（火箭与双图标弃用）——静息两端：**chatbox = 聊天云**、**eureka = 完整 logo**（A-sliced-e 几何 + ember token）。**前向（chatbox→eureka）**：云退 → **E 出现（圆不在）** → **三弧呼吸**（找信号，循环至 engage+blackbox 演出皆完）→ 演出完毕 → **小圆从右向左飞入 E** → 完整 logo。**反向（eureka→chatbox）**：**小圆从左向右飞走** → 三弧呼吸（定长）→ 流畅变回聊天云。失败 = 弧停 + E 退云 + 微抖 + 红环闪 + toast。
> **依据**：人类 2026-10-18 逐字指令（logo 动效 + 火箭弃用）；`blackbox_survey.md`（演出联动调研 + 闸门包）；`D5b_animation_spec.md`（实施级规格）。

## 打开 demo（直接看到每一段）

**`test_reports/f30/b6_sidebar/animation_demo/index.html`** —— 双击本地打开（纯前端零依赖）：
- 按钮：`▶ chatbox → eureka` / `▶ eureka → chatbox` / `⚠ 模拟失败回弹` / `复位`；
- `慢 2× / 更慢 4×`（建议先选再播）；`长等待模拟（engage ≈10s）` + `手动：演出完毕`（模拟真实联动信号）；
- 右侧黑箱卡片 = **blackbox 演出合成示意**（真实 ≈2.8s；标注「实时联动以 spec 为准」）；页底注记含时间压缩与 token 说明。

## 关键参数（速览；全表见 spec §7）

| 段 | 时长/缓动 |
|---|---|
| 云退 / E 入 | 240ms easeIn / 轴 220ms（t=60）· 三横杠 stagger 50ms（t=120/170/220） |
| 弧入 / 呼吸 | 各 240ms（t=380/520/660）→ 1600ms 循环（相位 −0/−533/−1066） |
| 圆飞入 | 520ms `(.22,.8,.3,1)`；起点 x=108 右→左；78% 过冲；90% 压扁；落点光环 420ms |
| **落圆条件** | `max(engageT, bringupDoneT, 弧入完+1200ms)` |
| 正/反向总时长（基准） | ≈4.4s+（warm 含演出）/ ≈3.8s（含弧收尾） |
| 色 | E `#C2410C` · 圆 `#F5A623` · 云 `#5C6472` · 错误环 `#E5484D`（**不占**黑盒赤 `#B0362F`） |

## 实施落点

`components/Eureka/EurekaToggle.tsx`（f26 WP4 载波，视觉层=本 spec）· `MadokaSwitch.tsx`（装配/落位/click=翻转+落位）· `hooks/useToggleTransition.ts`（相位编排）· `hooks/useEurekaEngage.ts`（engage 链）· `hooks/useBlackboxBringupWatch.ts`（**G-A：DOM 观测 + 兜底**）；锚：`data-madoka-switch/-state/-phase`。CSS keyframes + 相位 class（零依赖、GPU 合成、reduced-motion 一键降级）。

## 悬念项（需你知悉/可一句话修正）

1. **blackbox 联动政策（闸门 G-BB）**：默认 **G-A**（DOM 观测 `[data-blackbox="bringup"]` 出现/移除 + 无演出兜底节拍；**首演对齐**，同会话二次 engage 无重放）；若你要「**每次 engage 都重放演出 + 严格同步**」→ 需模块10 add-only 事件桥（G-B，需 f9 授权，建议并入 f26 W2）。
2. **交互微调**：单击=翻转+落位（简化；r2「拨向某侧」语义随滑块形态退役）。备选：ON 且不在工作区时单击=回工作区——如需保留请示意。
3. **配色联动**：动效按 ember token 写；若 logo 配色终选他套 → 仅换 ink/accent 两 token，几何与动效不动。

## 未闭合项

① ~~G-BB 政策确认（G-A/G-B/C）~~ → **已决 G-A**（2026-10-18 收尾批；零模块10 改动；G-B 留 f26 W2）；② ~~交互微调项~~ → **已决：单击翻转+落位**（已实施）；③ ~~D5b 实物化时演出观测的运行期实证（通道 B 器械自检 + 红先证）~~ → **已结**：D5b 波单 + 收尾批合并 dev 批（红先证 + 器械自检在案）；④ ~~「弧收尾 ↔ E 拆解」重叠时序（demo 为顺播，spec 为正交重叠）~~ → **已结（2026-10-19，GN-004 O2 处置）：以「顺播（相位严格序进）」为准**——理由：实装相位机序进（leaving→searching→to-chatbox）、避免弧收与 E 拆解同窗混叠；spec §4/§9 已改注。**全项结项（2026-10-19）**。

---

*D5b-anim brief · 2026-10-18 · 全量：`D5b_animation_spec.md` · `blackbox_survey.md` · demo `animation_demo/index.html`*

---

## 处置回执（2026-10-19，L1 落账）

- **人类动效观感**：**通过**（逐字，2026-10-18）。
- **G-BB**：已决 **G-A** 并实施（`useBlackboxBringupWatch`：DOM 观测 + 兜底；模块10 零改动）；G-B（每次 engage 重放）留 f26 W2 登记。
- **交互**：单击翻转+落位（ARIA `role=switch` + Space/Enter），已实施。
- **O1/O2/O3 改注**：`D5b_animation_spec.md` §4/§5.1/§6.1/§6.3/§7 就地更新至实装形态（反向 **3.76s**；**顺播为准**；载体收敛 `useMadokaMode`+`madokaCore`、`--sp` 仅 demo）+ **§9 改注登记**；O4/O5 原文待主线程补传（见 `note.md`）。
- **验收链**：收尾批合并 dev 批（offset 32）四域 red-green-ok；残余开放项见 `note.md` §⑤（U14/U15）。
