# f30 · B6 · D5b-anim · Madoka 开关「logo 动态变换」动效规格（实施级）

> **头部声明（人类 2026-10-18 指令落实）**：本 spec **取代 r2 `D5a_r2_plan.md §1.1「双图标滑块」的视觉主体**——开关视觉 = **logo 动态变换**（💬/🚀 双图标与火箭一并弃用：「火箭不要了，直接从 logo 开始动手」）。**组件架构（`EurekaToggle` 载波/接口）、状态机（r2 §3）、落位（左栏顶 / 顶栏最左）、交互结果（click=翻转+落位）不变**；仅视觉层与过渡动画由本 spec 定义。
> **人类原话（逐字，设计总纲）**：「chatbox 就是云的聊天的 icon 没问题。从 chatbox 转 eureka，就是先有个 E，然后有信号呼吸，同时 blackbox 有个动效，然后完事了，blackbox 演出完毕，那个小圆同时也飞进那个 E 里，形成完整的 logo。反过来，从 eureka 转到 chatbox，就是先那个小圆从 logo 内从左向右飞走，然后又三个信号弧呼吸出现，完事后又流畅地变成 chatbox 和聊天云。」
> **依据**：`blackbox_survey.md`（演出联动调研 + 闸门包 G-BB）· `D5a_r2_plan.md`（§3 状态机 / §2.4 火箭退役）· `test_reports/f30/b2_logo/color_schemes/03-ember/mark.svg`（A-sliced-e 几何 + ember token）。
> **行号快照 2026-10-17/18**；「推断」项已标注。

---

## §1 元素定义（96 网格 · 与 A 几何逐字一致）

> 全部坐标在 **96×96 viewBox** 内（logo 源几何 1:1，禁止重画）；控件渲染时整体缩放（32px 显示 ⇒ ×1/3）。

### 1.1 E（墨色几何组）

沿 `b2_logo/color_schemes/03-ember/mark.svg:5-10` 逐字：

| 元素 | 几何 | 色 |
|---|---|---|
| 竖直轴 | `rect x=14 y=14 w=16 h=68 rx=3` | **ink `#C2410C`** |
| 上横杠 | `rect x=38 y=14 w=44 h=16 rx=3` | ink |
| 中横杠 | `rect x=38 y=40 w=26 h=16 rx=3` | ink |
| 下横杠 | `rect x=38 y=66 w=44 h=16 rx=3` | ink |
| **小圆** | `circle cx=75.5 cy=48 r=6.5` | **accent `#F5A623`** |

> 色 = ember 方案 token（`03-ember/tokens.json`：primary `#C2410C` / accent `#F5A623`）。**若二次 V5 配色终选他套 → 仅换 `--mk-ink`/`--mk-accent` 两个 token，几何与动效不动。**
> 过渡期「E（圆不在）」= 上表**去掉小圆**（4 个 rect）——即人类「就有那个 E 的矩形在，然后那个圆就不在」。

### 1.2 三个信号弧（「找信号」意象 · 与 E 零重叠）

- **形态/位置定死**：**以「小圆将落到的地方」`(75.5, 48)` 为圆心**，三条**右向开口**同心弧（扫描/搜寻意象——信号自应许之地向外搜寻）：
  - `r = 8 / 14 / 20`；**扫掠 ±45°**；`stroke = #C2410C`（ink 同族）、`stroke-width = 4`、`stroke-linecap = round`、`fill = none`。
  - Path（d 值直接可用）：
    - `M 81.16 42.34 A 8 8 0 0 1 81.16 53.66`
    - `M 85.40 38.10 A 14 14 0 0 1 85.40 57.90`
    - `M 89.64 33.86 A 20 20 0 0 1 89.64 62.14`
- **与 E 不重叠（几何证明）**：弧 y 域 `[33.86, 62.14]`（含 4 宽 stroke 余量 ≥1.86px）⊂ 上横杠下沿 `30` 与下横杠上沿 `66` 之间；弧 x 域 `≥81.16` > 中横杠右端 `64`；弧在裁决盒 `[0,96]` 内（最右 95.5）；小圆飞行期间圆不在场 ⇒ 无第三重叠。
- 语义：呼吸 = 「搜寻中」；小圆 = 「找到的信号」——**圆飞入弧心 = 搜寻完成**（叙事自洽）。

### 1.3 聊天云（chatbox 端核心图形 · 中性色）

96 网格内（并集填充，无接缝；建议 `translate(0,1)` 与 E 光学对中——**推断，按截图微调**）：

- 云体（fill 中性 `#5C6472` = ember `wordmark_sub`）：
  - `circle (34,44) r15`、`circle (54,38) r19`、`circle (68,46) r13`、`rect (24,46,52,18) rx9`
  - 尾角：`path M 30 58 L 26 72 L 46 62 Z`（左下「聊天气泡」尾）
- 三点挖空（fill = 背景/挖空色，亮色主题 `#FFFFFF`；暗色主题用 surface 色 var）：`(42,54) (54,54) (66,54) r3`
- 几何边界 ≈ x19–81 / y19–72（视觉中心 ≈(50,45.5)，与 E 中心 (48,48) 接近——对中微调值随 D5b 实测）。

### 1.4 控件盒与锚点

| 项 | 值 |
|---|---|
| 视觉盒 | **32×32**（96 网格 ×1/3）；命中区建议 **36×36**（含 2px padding） |
| 落位 | 不变（r2 §1.2）：左模式=左栏最顶首元素；顶栏模式=顶栏最左 + 分隔线 |
| overflow | `visible`（小圆飞行起点在 96 外 x≤108——溢出 ≤4px@32px 显示；左栏 50px 宽/顶栏左右均有裕量） |
| DOM 锚 | `data-madoka-switch`（容器）· `data-madoka-state="chatbox\|eureka"` · **新增 `data-madoka-phase="idle\|engaging\|arriving\|leaving\|searching\|to-chatbox\|error"`**（供 D5b 通道 B 机判） |
| ARIA | `role="switch"` + `aria-checked` + `aria-label`（i18n `eureka.madoka.aria`）；键盘 `Space`/`Enter`；focus 环；engaging 期 `aria-disabled` |

---

## §2 控件形态（两端静息 + 过渡形态）

| 态 | 视觉 |
|---|---|
| **静息·chatbox** | 仅**聊天云**（中性色；`data-madoka-state="chatbox"`） |
| **静息·eureka** | **完整 logo**（E 墨色 + 小圆 accent；`data-madoka-state="eureka"`） |
| **过渡·前向** | 云→E（圆不在）→ 三弧呼吸（循环）→ 圆飞入 → 完整 logo（§3） |
| **过渡·反向** | 圆飞出 → 三弧呼吸（定长）→ E→云（§4） |
| **失败** | 弧停 → E 退云 + 容器微抖 + 红环闪 + toast（§3.4） |

**交互（简化声明）**：单击 = **翻转 + 落位**（OFF→engage→`/agents`；ON→落位 `/`）。r2 §1.3 的「拨向某侧 / 逐侧语义」随滑块形态**一并退役**；「已在 ON 回工作区」的 1 动作路径 = 顶栏模式下的 `/agents` tab（r2 U3a 可关 tab）或左模式二次点击。**备选语义**（可修正项）：ON 且不在工作区时单击 = 回工作区（保持 ON）、在工作区单击 = 关——列 `D5b_anim_brief.md` 修正点，随整体确认一句话可换。

---

## §3 前向时序（chatbox → eureka）关键帧表

> 基准时长 @1×；速度倍率 `sp`（demo 慢放用）以 `calc(var(--sp) * Xms)` 同乘。**t=0 = 点击拨动**。phase：`engaging`（S0 起）→ `arriving`（S2 起）→ `idle`（落圆毕）。

| 段 | 起 t | 元素 | 起 → 止 | 时长 | 缓动（cubic-bezier） | 备注 |
|---|---|---|---|---|---|---|
| **S0-a 云退** | 0 | 云 | opacity 1→0；scale 1→0.72（origin 中心） | 240ms | `.45,0,.9,.55`（easeIn） | 先让位 |
| **S0-b 轴入** | 60ms | E 竖直轴 | opacity 0→1；scaleY 0.45→1（origin 中心） | 220ms | `.1,.75,.3,1`（easeOut） | E 先立轴 |
| **S0-c 横杠入** | 120/170/220ms | 上/中/下横杠 | opacity 0→1；translateX −10px→0 | 各 200ms | easeOut 同 b | 依次展开（stagger 50） |
| **S1-a 弧入** | 380/520/660ms | 弧 r8/r14/r20（内→外） | opacity 0→0.85；scale 0.85→1（origin `75.5 48`） | 各 240ms | easeOut | stagger 140 |
| **S1-b 弧呼吸（循环）** | ≈900ms 起 | 三弧 | opacity 0.16→0.9→0.16（+scale 1→1.05→1） | 1600ms 无限循环 easeInOut | — | 相位差 −0/−533/−1066ms（外弧滞后=波向外走） |
| **S1-c engage 等待** | — | （开关不动，弧持续呼吸） | engage 链（Git Bash→核→API Server→模型→agent→导航 `/agents`）耗时全额在此消化 | 可变（冷启动可达数十秒） | — | 工具提示显示阶段文案 |
| **S1-d blackbox 演出** | 导航后 | （页面侧演出卡片自行播放，~2.8s，见 survey §一） | 开关侧只**观测** `[data-blackbox="bringup"]`（出现→移除=完毕） | ~2.8s | — | 缺口走兜底（§5.2） |
| **S2-a 弧收** | `arriveT` | 弧（外→内：r20→r14→r8） | opacity →0 | 各 200ms stagger 70 | easeIn | 「搜寻收束」 |
| **S2-b 圆飞入** | `arriveT+120ms` | 小圆 | 起 (108,48) 透明 → 78% 过冲 x=−1.5px → 落 (75.5,48)；90% 压扁 scale(1.14,.86) → 100% scale(1) | 520ms | `.22,.8,.3,1` | **从右向左**；10% 处 opacity→1 |
| **S2-c 落点光环** | `arriveT+560ms` | 光环圆（stroke `#F5A623` w2） | scale 0.55→1.9；opacity 0.75→0 | 420ms | easeOut | 「着地」一记 |
| **S3 静息** | ≈`arriveT+980ms` | 完整 logo | phase → `idle`；`data-madoka-state="eureka"` | — | — | 完成回调 |

**`arriveT`（落圆触发）条件** = `engageDone && bringupDone` 且已满足**最低呼吸节拍**（弧入完成后 ≥1200ms，与 `T_MIN_MS` 同族——防「一闪而过」）：

```
arriveT = max(engageT, bringupDoneT, arcsEnterT + 1200ms)
```

### 3.4 失败回弹（engage 链 throw）

| 步 | 元素 | 动作 | 时长/缓动 |
|---|---|---|---|
| 1 | 弧 | opacity→0（无 stagger 收） | 200ms easeIn |
| 2 | E | 按 R3 快放（×0.85）退回云 | ≈450ms |
| 3 | 容器 | translateX ±2px 抖动 ×3 往返 | 240ms |
| 4 | 错误环 | stroke `#E5484D`（通用错误红；**不得**用黑盒全域唯一告警赤 `#B0362F`）opacity 0.8→0 | 380ms |
| 5 | toast | 复用 `EurekaQuickStartButton.tsx:165` 文案源 | — |

phase → `error` → `idle`；`data-madoka-state` 保持 `chatbox`。

---

## §4 反向时序（eureka → chatbox）关键帧表

> t=0 = 点击拨动（ON→OFF；**机制不停、上下文保留**——r2 §3.2 不变）。phase：`leaving` → `searching` → `to-chatbox` → `idle`。

| 段 | 起 t | 元素 | 起 → 止 | 时长 | 缓动 | 备注 |
|---|---|---|---|---|---|---|
| **R1 圆飞出** | 0 | 小圆 | (75.5,48) → 45% 处 (18px,−6px) 弧线 → (108,48)；opacity 1→0（75% 起淡出） | 520ms | `.4,0,.55,1` | **从左向右飞走**（右上方小弧） |
| **R2-a 弧入** | 380/520/660ms | 弧（同 S1-a） | 同 S1-a | 各 240ms | easeOut | 「信号弧呼吸出现」 |
| **R2-b 弧呼吸** | ≈900ms | 三弧 | 同 S1-b 循环 | 至 2200ms | — | **定长窗口**（无外部事件；搜寻仪式节拍 ≈1.3s） |
| **R2-c 弧收** | 2200ms | 弧（外→内） | opacity→0 | 各 200ms stagger 70 | easeIn | — |
| **R3-a 横杠退** | 2280ms | 下/中/上横杠 | opacity→0；translateX→−10px | 各 180ms stagger 60 | easeIn | E 拆解 |
| **R3-b 轴退** | 2420ms | 竖直轴 | opacity→0；scaleY→0.45 | 200ms | `.45,0,.9,.55` | — |
| **R3-c 云入** | 2580ms | 云 | opacity 0→1；scale 0.8→1 | 340ms | easeOut | 「流畅地变成聊天云」 |
| **R4 静息** | ≈2920ms | 云 | phase → `idle`；state=`chatbox` | — | — | 导航落位 `/` 已在拨动即行 |

**反向总时长 ≈ 3.76s（实装口径；改注 2026-10-19，GN-004 O1/O2）**（@1×）。**改注**：本节表为初稿时序（估时 ≈2.9s 与「弧收尾 ↔ E 拆解」正交重叠表述作废，保留为历史引文）；**实装与裁定以「顺播（相位严格序进）」为准**——`leaving 520ms → searching 2540ms → to-chatbox 700ms = 3760ms`（`useMadokaMode.ts` 常量），弧收尾与 E 拆解不重叠。理由：序进相位可视更清晰、与实装单源一致。全部改注登记见 §9。

---

## §5 状态机对齐与 blackbox 联动接入

### 5.1 状态机（与 r2 §3 对齐）

- `phase=engaging` = S0~S1（锁定输入、`aria-disabled`）；`phase=arriving` = S2；落圆 → `idle` + `madokaEnabled=true` 持久。
- 反向：`leaving/searching/to-chatbox`（输入锁定至 **3.76s**（实装；原 2.9s 为初稿估时，改注见 §4/§9）完）；`idle` + `madokaEnabled=false`。
- 失败：`error`（§3.4）。
- **落位导航**：`/agents` 导航发生于 engage 链完成时（S1-c 末）；`/` 落位发生于拨动瞬间（R1 并行）。

### 5.2 blackbox 联动接入（依 `blackbox_survey.md` §四 G-BB；本 spec 按 **G-A（推荐）** 写实施口径）

- **观测契约**（新 hook `useBlackboxBringupWatch`）：
  - 在 S1-c 末（导航前）**武装**：`MutationObserver(document.documentElement, {childList:true, subtree:true})`；目标 = `document.querySelector('[data-blackbox="bringup"]')`（出现=演出开始；移除=演出完毕）。
  - 一次性 deadline：**grace 4000ms**（导航后未见演出 → 兜底 resolve）/ **硬顶 20000ms**（安全收口）；resolve 后立即 disarm。
  - 兜底语义：`bringupDone=true`（等价于「无演出」）→ `arriveT` 由 `max(engageT, arcsEnterT+1200ms)` 决定。
  - 触发源设计依据：DOM 锚 `data-blackbox="bringup"`（`BlackboxBringup.tsx:459-464`）；每会话一次性守卫导致后续 engage 无演出（`BlackboxCorner.tsx:58-80`）→ 兜底为真实缺口闭合；**不读他模块 sessionStorage 私有键**、**不 import `@eureka/blackbox`**（反向 allowlist 仅两路径，`depDag.assert.test.ts:76-79`）。
- **G-B 升级路径（不实施，仅登记）**：若人类要「每次 engage 重放演出 + 结构化信号」→ 走闸门包 G-B（模块10 add-only 事件 + f9 授权；建议并入 f26 W2 拨动接演出结算面）。
- **reduced-motion 降级**：`prefers-reduced-motion: reduce` → 无循环/无飞行：云↔E↔logo 交叉淡入 160ms；弧省略；圆直接淡入；观测/兜底逻辑不变（仅视觉降级）。

---

## §6 实施规格

### 6.1 组件落点与文件（与 r2 §3/§8 登记面一致）

| 文件 | 职责 |
|---|---|
| `components/Eureka/EurekaToggle.tsx` | f26 WP4 登记载波：通用两态控制壳（接口 `<EurekaToggle value onTransition onChange>` 不变）；**视觉层 = 本 spec**（SVG 标记 + 相位 class 编排） |
| `components/Eureka/MadokaSwitch.tsx` | eureka 专用装配：落位（左栏顶/顶栏最左）、tooltip/i18n、click=翻转+落位接线、`data-madoka-*` 锚 |
| `hooks/useMadokaMode.ts`（**实装载体**；改注 2026-10-19，GN-004 O3） | 相位编排（engaging/arriving/leaving/searching/to-chatbox/error）+ 切换编排（enter/leave/toggle）；计时常量 LEAVE 520 / SEARCH 2540 / TO_CHATBOX 700 / 最短呼吸 1200 / 等。**初稿名义载体 `hooks/useToggleTransition.ts` 未被创建**（保留为历史引文）——实装收敛为 `useMadokaMode.ts` + `components/Eureka/madokaCore.ts`（纯逻辑：deriveVisual / decideToggle / resolveGuardRedirect / shouldBootLand，无 React/store 依赖）。**f26 对账**：WP4 载波名以实装为准或 W2 协商（登记项） |
| `hooks/useEurekaEngage.ts` | engage 链（抽自 `EurekaQuickStartButton.tsx:141-169`，r2 §2.4） |
| `hooks/useBlackboxBringupWatch.ts` | §5.2 观测契约（G-A） |

### 6.2 SVG 结构（与 A 几何一致 · 纯 class 驱动）

```
<svg viewBox="0 0 96 96" class="mk" style="overflow:visible">
  <g class="mk-cloud">…（§1.3 形状，fill=var(--mk-cloud)；挖空用 surface 色）</g>
  <g class="mk-e" fill="var(--mk-ink)">4×rect（§1.1 坐标逐字）</g>
  <g class="mk-arcs" fill="none" stroke="var(--mk-ink)" stroke-width="4" stroke-linecap="round">3×path（§1.2 d 逐字）</g>
  <circle class="mk-dot" cx="75.5" cy="48" r="6.5" fill="var(--mk-accent)"/>
</svg>
```

### 6.3 动画技术选型（推荐 = CSS keyframes + 相位 class 编排）

- **CSS keyframes + `data-madoka-phase` 派生 class**：全部动效 = `transform`/`opacity`（GPU 合成友好）；循环（弧呼吸）= CSS `infinite`；一次性序列由 transition controller 按相位挂 class（JS 只做**状态编排**，不做逐帧）。
- **理由**：零依赖（不引 GSAP；模块10 用 GSAP 属其自身域，不复用于 cherry 侧）；`prefers-reduced-motion` 一等公民；SVG 元素 CSS transform 单位 = user units（Electron 41/Chromium 支持）。
- **备选（记录否决不引入）**：WAAPI 编排整链——需要动态时长插值时才优；本场景循环+固定关键帧，CSS 足够（`--sp` 慢放仅加变量）。
- **速度变量（改注 2026-10-19，GN-004 O3）**：实装未引入 `--sp`——`EurekaToggle.tsx` 采用**固定 ms keyframes + 相位 class**（`data-madoka-visual`）；`--sp` 仅存在于 demo（`animation_demo/index.html` 慢放）。初稿表述「所有 `animation-duration/-delay` 以 `calc(var(--sp) * Xms)` 表达」作废（保留为历史引文）。

### 6.4 机判锚（D5b 通道 B）

- 静息态：`data-madoka-state` ∈ {chatbox, eureka}；过渡：`data-madoka-phase` 序列可采样（engaging→arriving→idle）。
- 联动观测：`[data-blackbox="bringup"]` 出现/移除（与开关侧观察同源——**同类锚互为器械自检**：D5b 可断言「演出在观测窗内出现，且开关在移除后才落圆」）。
- 红先证：反事实断言（如 eureka 态断言 phase 仍在 `arriving` 期望 AssertionError）＋正向断言两跑。

---

## §7 参数总表（单一真相源 · 实施照抄）

**色（ember token；CSS vars）**：`--mk-ink:#C2410C` · `--mk-accent:#F5A623` · `--mk-cloud:#5C6472` · 错误红 `#E5484D`（仅错误环；**不得**用 `#B0362F`）· 云挖空 = 表面色变量（亮 `#FFFFFF`）。

**几何**：viewBox 96；E 4 rect（§1.1 逐字）；dot (75.5,48,r6.5)；弧 r 8/14/20 · ±45° · stroke 4 · round；云（§1.3）；控件 32×32（命中 36）。

**时长/缓动**：
| 名 | 值 |
|---|---|
| S0 云退 / 轴入 / 杠入 | 240ms `(.45,0,.9,.55)` / 220ms `(.1,.75,.3,1)`（t=60） / 各 200ms（t=120/170/220，stagger 50） |
| S1 弧入 | 各 240ms（t=380/520/660，stagger 140） |
| S1 弧呼吸 | 1600ms infinite easeInOut（相位 −0/−533/−1066） |
| S2 弧收 | 200ms（stagger 70，外→内） |
| S2 圆飞 | 520ms `(.22,.8,.3,1)`（t+120；起点 x=108；78% 过冲 −1.5px；90% 压扁） |
| S2 光环 | 420ms easeOut（t+560） |
| arriveT | `max(engageT, bringupDoneT, arcsEnterT+1200ms)` |
| R1 圆出 | 520ms `(.4,0,.55,1)`（45% 拱点 (18,−6)） |
| R2 弧窗 | 入 380/520/660 → 呼吸至 2200 → 收 200ms |
| R3 E 退 / 云入 | 杠 180ms（stagger 60，下/中/上）· 轴 200ms（t+140）· 云 340ms（t+300） |
| reduced-motion | 160ms 交叉淡入；无循环/无飞行 |
| **R 段（实装值；改注 O1/O2）** | leave 520 · searching 2540 · to-chatbox 700（总 **3760ms**；严格顺播，无重叠） |

---

## §8 验证要点（D5b 执行面）

- **可预览 demo**：`test_reports/f30/b6_sidebar/animation_demo/index.html`（本地直开；双向播放 + 慢放 + 长等待/手动「演出完毕」模拟 + 注记）。
- **通道 A（组件层）**：EurekaToggle 相位 class 映射单测（renderer-browser，§4.8 口径）；reduced-motion 分支断言。
- **通道 B（DOM 机判）**：`data-madoka-phase` 序列采样；`[data-blackbox="bringup"]` 联动观测命中/兜底两分支；器械自检（开关锚命中>0 + 演出锚出现性）+ 红先证两跑（§6.4）。
- **回归面**：r2 §1.3 交互语义变化（双侧→单击）需同步 D5b 通道 B 判据与 brief；`AgentNavbar`/`EurekaQuickStartButton` 交叠登记沿用 r2 §8。

---

*D5b-anim 规格产出：2026-10-18 · 仅写 `test_reports/f30/b6_sidebar/**`；cherry/模块10 只读。*

---

## §9 改注登记（2026-10-19，GN-004 观察项 O1~O3 处置；L1 落账）

> 处置原则：**更新 spec 至实装形态 + 留改注**（原文保真：被改表述以引文保留在各就地改注中）。

| # | 观察项 | 处置（就地落点） |
|---|---|---|
| **O1** | §4 反向时长 2.9s（初稿估时） vs 实装 3.76s | §4 总时长行 + §5.1 锁定时长 + §7 表 R 段行：全部改为**实装口径 3.76s**（= 520 + 2540 + 700，`useMadokaMode.ts`）；初稿值保留为引文。 |
| **O2** | brief 未闭合④「弧收尾 ↔ E 拆解重叠时序」（demo 顺播 vs spec 正交重叠） | **声明以「顺播（相位严格序进）」为准**：§4 改注 + §7 R 段行；理由 = 实装相位机序进、避免同窗混叠的视觉噪点、与实现单源一致；`D5b_anim_brief.md` 未闭合④ 已同步结项。 |
| **O3** | `useToggleTransition` / `--sp` 与实装结构偏差 | §6.1 载体行改为实装（`useMadokaMode` + `madokaCore`；`useToggleTransition` 未创建，f26 对账登记）；§6.3 速度变量改注（实装为固定 ms keyframes，`--sp` 仅 demo）。 |

**O4/O5 说明**：原文未随批传递（已检索 f30 四锚 / `test_reports/f30/**` / current-note 未得）；延伸备忘已落 `note.md`（实现说明三项），**待主线程补传 O4/O5 原文后校勘补登**。
