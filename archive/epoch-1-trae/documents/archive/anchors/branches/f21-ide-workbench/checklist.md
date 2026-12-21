# Checklist —— F21 IDE 工作台舒适度与入口

> 判据编号 K1~K8 与 spec §四一致；`[V]` = 价值判断节点；**渲染类 K1~K4 经 F16 复核**。
> 本清单分三段：**阶段 A 调研**、**阶段 B 口径定稿**、**阶段 C 落实实施**。
> **终态（2026-10-12）**：F21 = 已闭合（人类批准「F21批准闭合」；GN-004 R18 警示放行，无 `[SOFT_BLOCK]`）。勾选为终态保留；冗长过程注已压缩 + 指针（tasks 对应批次 / [归档 14](file:///d:/eureka_agent/.trae/documents/archive/anchors/spec/14_f21_过程叙事_20261013.md)）。

---

## 阶段 A —— 调研/方案（可立即执行，零产品改动）

- [x] 探针目录 `test_reports/f21/{e1,e2,e3,e4,e5}/` 已建立（2026-10-05 主线程）
- [x] **E1**：A1~A4 选型对比表**定稿** + 可行性预判（薄封装存在且代价低=已验证）+ 拟采纳（A3，回退 A2）已落 note
- [x] **E1**：宿主注入探针已试（真实 Chromium 6/6 绿：markdown+GFM+mermaid 上屏/可卸载/错误降级；MermaidPreview 闭包无 Redux 直接复用），结论落 note
- [x] **E1**：mermaid 单例共享验证已做（零双份实证）；Monaco markdown-only 结论已记录（**已验证可行**，须 cherry 补 2 alias，可选增强交 CP2 [V]）
- [x] **E2**：B1~B4 选型对比表**定稿** + 可行性预判（B3 高置信）+ 拟采纳（B3 主 + B2 辅）已落 note
- [x] **E2**：先红断言已建（2 红如期 `red_e2_direct.txt`；e48/e12 基线 10 绿；删探针后 121 绿；临时文件零残留）
- [x] **E3**：C1~C4 选型对比表**定稿** + 可行性预判 + 拟采纳（C1；C2 否决定稿）已落 note
- [x] **E3**：`@xterm/addon-fit@^0.11.0` 版本兼容（registry 同列车实证）+ 度量对比（800×300 少 8 列 2 行；公式按 12px 错标定；字号建议 11→12）已试，结论落 note；⚠️ external 正则须扩（spec 描述实测为假）
- [x] **E4**：D1~D4 选型对比表**定稿** + 可行性预判（dev=可行已验证；打包=部分可行撞锁缺口）+ 拟采纳（D1 dev v1，无需回落 D2）已落 note
- [x] **E4**：第二实例 env 路径（最小 2 变量红先证实证）+ 单例锁观测（userData 粒度，electron 源码实证）探针已做（只读/受控，零进程残留）
- [x] **E5**：F1~F3 选型对比表**定稿** + 可行性预判（升级「高（行为面）」）+ 拟采纳（F1）已落 note
- [x] **E5**：自迭代端口谱/落点复现（隔离子进程全绿）+ `app.relaunch` env 探针已做（**无 env 注入定论**；标记载体=args flag + argv→env 转换；relaunch IPC 已存在=新事实）
- [x] **K8 = CP1 达成**：五张选型对比表 + 可行性预判 + 拟采纳结论已落 note；全部「未验证」项如实标注（E1×6 / E2×7 / E3×5 / E4×6 / E5×5，见各 research_report.md；GN-004 复核 = 警示放行无 [SOFT_BLOCK]，观察项①计数已按 GN-004 修正为 6/7/5/6/5）

---

## 阶段 B —— 口径定稿（CP2，`[V]` 双重闸门）

- [x] GN-004 独立审查已执行（`[V]` 闸门1；`ses_ef57e55abffe9aaDYJdI4Ryh05` 警示放行无 [SOFT_BLOCK]，观察项①已修正、②已登记）
- [x] 人类裁决已拉起（`[V]` 闸门2；四轮：六问 → E3 样张+E5 重设计 → E5 藏式三点 → 六点梳理二次确认「确认，按此实施」）
- [x] **E1** 默认态 = **预览态**；开关 = EditorToolbar 明显按钮切回原始，状态持久 idePanelStore —— 已定稿
- [x] **E1** Monaco markdown-only 源码高亮 = **纳入**（cherry electron.vite.config.ts 补 2 alias）—— 已定稿
- [x] **E2** 收敛口径 = **B3 按需浮现 主 + B2 可折叠 辅** —— 已定稿
- [x] **E3** 选型 = **C1**；字号 = **12px**（样张裁决）；依赖 `@xterm/addon-fit@^0.11.0` = **已授权** —— 已定稿
- [x] **E4** 入口形态 = **顶栏一键 + 二次确认**（D1 dev v1；打包撞锁缺口登记）—— 已定稿
- [x] **E5** 入口形态 = **Blackbox 面板藏式暗红按钮**（四轮裁决，六点二次确认；取代 F1/F2）—— 已定稿
- [x] **K7**：E4/E5 取代 f14「不做 GUI 开关」口径**已登记**（`.trae/documents/20261005_模块0_E4E5产品内入口取代f14不做GUI开关口径.md`，s0401 已过闸，人类原话留痕 ×5；note 审查记录同步）

---

## 阶段 C —— 落实实施（逐 E）

### 一、markdown/mermaid 渲染 + 关闭开关（E1，K1/K2）
- [x] `deps.ts` 注入面扩面（`MarkdownPreview?` + `getIdePanelMarkdownPreview()`）+ cherry `idePanelHost.ts:17,54` 挂点接线完成（2026-10-05）
- [x] 预览态渲染 `.md`（ReactMarkdown+remarkGfm；```mermaid 代码块经既有 `MermaidPreview` 渲染；解析失败 PreviewError 降级不炸——cherry browser 4/4 绿实证）
- [x] 明显按钮一键切回「原始文本」（`PreviewToggleButton`，data-testid `ide-panel-editor-preview-toggle`）；开关往返先红后绿（改前 5 红 / 改后 10/10 绿）
- [x] 开关状态存 `idePanelStore.markdownPreview`（默认 true，纯 UI 态，**未入 public 契约**；重开面板保持）
- [x] **K1 + K2 经 F16 复核**（B1，2026-10-05；K2 达成；K1 半场产品红→fix_k1 修复后活体转绿〔svg 15702B/spinner=0/帧差 0.1488〕；证据 = `test_reports/f21/live/{,fix_k1}/`；Monaco markdown-only 高亮已纳入）；详情 → 归档14 §C1
- [x] 若回落 A2：N/A（CP2 定稿 A3 未回落）

### 二、monaco 默认面治理（E2，K3）
- [x] diff/时间线**按需浮现**：无数据不渲染不占位（`IdePanel.tsx:445` `(ctx?.affectedFiles?.length ?? 0) > 0` / `:464` `traces.length > 0 || watcherHealth.length > 0`；B2 折叠 `CollapseHeader` 同落）
- [x] 与 `editorMaximized` 交互幂等（B3 仅在 `!editorMaximized` 分支内；R5 三用例实证）
- [x] 编辑器默认面治理（fontSize 维持 12 与终端对齐防倒挂——决策登记变更档；`readOnly`/`minimap off` 保留）
- [x] **未触 `IdeEditorPane.tsx`**（E1 文件面零触碰，diff 摘要实证）
- [x] **K3 经 F16 复核**（B1，2026-10-05 达成·分半场：缺席半场两判据钉死 + diff 浮现=结构性不可判定〔publishEc7Context 零生产调用点，GN-004 独立 grep 证实〕+ 时间线缺席=环境性〔follow=filesystem 恒有 traces〕；证据 `test_reports/f21/live/`）

### 三、终端可读性（E3，K4）
- [x] `@xterm/addon-fit@^0.11.0` 引入（CP2 人类已授权；`vite.config.ts:18` external 正则已扩 `@xterm/(xterm|addon-fit)`）
- [x] 精确 fit 替代近似度量（`fitAddon.fit()`）；字号 11→12（CP2 样张裁决）；保留「仅底部自动滚」；回放不变（reflow 实证）
- [x] **产出「xterm vs 备选」选型结论文档** = `test_reports/f21/e3/xterm_vs_alternatives_final.md`
- [x] 先红后绿（jsdom RED 3 红 / GREEN 7/7 + 真实 Chromium 探针 11px=119×25 vs 12px=109×21 + 反事实必败）；**K4 经 F16 复核 = 已达成**（B1，2026-10-05：12px+精确fit 实证〔屏宽 209=29×7.207、旧公式溢出 +14.4px〕，证据 `test_reports/f21/live/`）

### 四、多开按钮（E4，K5）
- [x] 宿主主进程「以浅隔离 env 拉起新实例」能力落地（`EurekaInstanceLauncher.ts`：spawn `start_dev.py --no-kill` + offset N∈{100..2000} 四口全空最小 N，永非 0 + detached/unref 独立生命周期 + env 消毒）
- [x] cherry 渲染入口 UI（`SpawnInstanceButton.tsx` → `AgentNavbar.tsx:96-97`，仅 dev 渲染）+ 显式态提示（实例 tag / 端口谱）+ 二次确认
- [x] 与 E60 运行时实际口一致校验——单测级红绿已闭合（反事实 6/6 AssertionError / GREEN main 22/22 + UI 6/6）；**「真起第二实例端到端」= 已达成**（2026-10-06 终局：greens 12/12、api 23433 +29s 就位、`scheduled_tasks` 12 表在档、基线零连坐、零残留；证据 = `test_reports/f21/live/b2final2/`）；详情 → 归档14 §C2
- [x] K7 口径取代登记完成（CP2 V.2 已落）
- [x] 若 D1 不可行：N/A（R.4 实证 dev 可行；**打包撞锁缺口登记不做**，spec §三 E4 + 变更档）

### 五、自迭代模式按钮（E5，K6；CP2 终裁 = Blackbox 藏式暗红按钮）
- [x] Blackbox 面板挂点 wrapper（`blackboxHost.ts:44,297` add-only 带登记注释，**模块10 零改动**）：暗红小圆钮 + hover 梗文案（`SelfIterationTrigger.tsx`）
- [x] 二次确认警告梗弹层（「都说了不要点。」/「我意已决，点火」/「饶它一命」+ `destroyOnHidden`）
- [x] 确认后经共用 spawn IPC 拉起自迭代实例（`spawnInstance({mode:'self-iteration'})` → `start_dev.py --self-iteration --no-kill`；新窗口并行、零 relaunch、零打断；全族 env 消毒 25 键 + SUFFIX 槽位算法）
- [x] 回显当前实例 tag/mode ✓ 已落；与 E61 端口谱一致校验——单测级红绿已闭合（反事实 7/7 AssertionError / GREEN main 38/38 + UI 9/9，全程 mock spawn 零真进程）；**点火→端口谱就位端到端 = 已达成**（2026-10-05 B2r：真点火 +20s 三口就位、runtime_ports/数据根全对、1.9s 清零零残留、不撞 23333；api 43333 未单独点火复证 = GN-004 观察项⑧登记；证据 = `test_reports/f21/live/b2retest/`）；详情 → 归档14 §C3
- [x] K7 口径取代登记完成（与 E4 合并登记：`.trae/documents/20261005_模块0_E4E5产品内入口取代f14不做GUI开关口径.md`）

### 六、收口（CP5，`[V]`）
- [x] **K1~K8 逐条对账**全通过（2026-10-06：K1✓ K2✓ K3✓分半场 K4✓ K5✓〔三层根因链收口 greens 12/12〕 K6✓ K7✓ K8✓；GN-004 终审独立复算证实）
- [x] **渲染类 K1~K4 经 F16 复核**（2026-10-05~06 通道 B 全链：B1/fix_k1/B2/B2r/B2f2；证据 `test_reports/f21/live/**`）
- [x] `dist/` 已重建且 **SHA256 已留**（10-05 基线 24 件 = `test_reports/f21/dist_sha256_after_rebuild.json`；多终端批复建后 25 件 = `test_reports/f21/b1/…`；R9-3 批后 26 件，2026-10-07 复核；GN-004 O-1 已澄清）；终态谱系（R10~R18 = 28 件 `F0BEE019`）→ tasks §R17/R18；详情 → 归档14 §C4
- [ ] GN-004 交付前审查通过 + 人类终审 [V]（R 批收口包：GN-004 终审 + 人类终审 [V] 待呈）
- [x] note 更新（三段交接 + 七字段 + 批次台账）+ 主控登记（2026-10-06/07 本轮回填：R 批 + rverify/rverifyB/d1fix/d1live/r4seed 全量登记；主控登记待 GN-004 后）

---

## 阶段 R —— 人类活测返工批（2026-10-06 `[V]` 不批准七项 → 逐项闭合）

- [x] **R1 终端**：R1-A 折叠/最大化（rverify A 绿）+ R1-B 多终端「会话分组+调用级 tab」（rverifyB G1~G5 绿；契约 1.0.0→1.1.0）
- [x] **R2 验收环境辅助**：obs⑩ Fix-1（stdout 落屏）+ rverifyB 演示帧（终端效果可看）
- [x] **R3 遮挡（纯 bug）**：zIndex 1250（rverify A 视觉级绿）
- [x] **R4 多开配置迁移**：seed 方案 B（r4seed 真 spawn：C1~C3/C4a/C5~C7；C4b 当前不可判定）
- [x] **R5 锁定条**：单灯牌（rverify A 绿）
- [x] **R6 搜索**：文件名优先（rverify A 绿）
- [x] **R7 obs⑧⑩**：obs⑧ 点火（api 43333 绿；kernel 腿当前不可判定）+ obs⑩ stdout 流式（活体绿）
- [x] **D1（活体抓出）**：帧 session_id 双层回退（d1fix 红绿 + d1live 新实例活体绿）
- [x] **遗留登记**：D2（环境扰动窗，建议与 F17 交叉核对）/ R4 C4b（证据链替代待认）——**均列入第五次验收呈报**；baseline 已于 2026-10-07 晚清洁重启，**消费 D1 及全部 R9 修复** ✅
- [ ] **人类终审 [V]**（R 批收口包）

---

## 阶段 R8 —— 人类第三轮不通过五项（2026-10-07）

- [x] **R8-1/2 多开与自迭代**：并发守卫 + 就绪三段 + 核共享（+F1 实际核口对齐）——demo 案 A / demo2 案 D·E 实证
- [x] **R8-3 顶栏实例徽标**（+F2 空态/服务态/top 可达）——demo2 案 B′ 空态徽标帧实证
- [x] **R8-4 IDE 加 root 可达性**（去硬闸门 + 头部入口 + 浏览）——demo 案 A17 / demo2 实证
- [x] **R8-6 watcher 路径漂移修复**（四级解析 + env 注入）——demo `[host-hb]` 心跳 / demo2 实证
- [x] **F1 收尾**（自迭代 seed + awaitReady 兜底 + shared 核口对齐）——demo2 案 B′/D/E
- [x] **R8-5 活测手法修正 + craft 入册**（§B-增补10 = F21-B-38~B-45；拆分评估=不拆留痕；s0401 ALLOWED）
- [x] **GN-004（R8 批）**（警示放行无 [SOFT_BLOCK]；O-2/O-4/O-7 已落实；O-1/O-3 登记）
- [ ] **人类终审**（N1 D5 替代连坐 / N2 awaitReady api=null 竞速 / N3 空态 IDE 入口 / N5 baseline 重启后 UI 轨复验）

---

## 阶段 R9 —— 人类第四轮不通过五项 + 追命（黑窗/浏览器弹窗）（2026-10-07）· 已执行

- [x] R9-1 顶栏徽标精简（常规=纯点 hover tag 一词；多开/自迭代=点+二字；RED 5→GREEN 14/14+回归 24/24）
- [x] R9-1a blackbox 实例标识增强（导出 instance.json + 面板 `data-blackbox-instance-tag`；无 s0601）
- [x] R9-2 实例内不可用：α 调查（桥 SSE 协程饿死+守护误判→孤儿桥 8771/8773 定谳）→ β 修复（严格正口/错口自杀/复探收养/误判门槛）+ 弹窗全歼（浏览器 devOriginGuard + 全链 64 文件旗标 + 看护闸）
- [x] R9-3 锁定/可编辑徽标并入「IDE面板」标题行（模块8 219/219 + dist 重建）
- [x] R9-4 红钮文案极简（逐字落装）
- [x] R9-5 拉起黑框修复（`start_dev.py` CREATE_NO_WINDOW + 全仓 2482 spawn 点审计、64 文件补旗标）
- [x] 统一全面活测（双形态；"能开≠能用"）：骨架全绿 + obs⑧ kernel 腿闭合 + F1~F4 修复 + SI 配置生成源修复 + 双形态回合 GREEN + 侧车刷新
- [x] **GN-004（收口包）**：警示放行（无 [SOFT_BLOCK]；观察项 OBS-5~15 已处置/登记）
- [x] **craft 入册**：§B-增补11（F21-B-46~B-64）+ §A×1（H4 批准；s0401 ALLOWED；手册 213,661B）
- [x] **人类终审（第五次验收）= 不批准（2026-10-08，8 项）** → R10 批立案

### R10 批（2026-10-08 五轮不通过 8 项）

- [x] **W1**：#1 归因终判完成
- [x] **W2**：#8 归因完成（非 F21 引入）
- [x] **W3**：#2 终端聚合完成
- [x] **W4**：#3+#4 完成
- [x] **W5**：#5 搜索修复完成
- [x] **W6**：#6+#7 完成
- [x] **W8**：桥 SSE 池修复完成（静态+mock；通道 B 延 W7）
- [x] **W9**：model=空 + 发送 400 修复完成（通道 B 延 W7）
- [x] **W7-1**：环境重建 + W3~W6 live 抽查全绿（dev-280 四案；OFFSET_REGISTRY 首建）（ses_ee4f804faffe5TBXZiA0unk0uD）
- [x] **W7-2**：dist 终版重建完成（26 件幂等；ses_ee4d61c2dffe0r1SKebdx11lS8）
- [ ] **W7-3**：GN-004 终审 + 呈人类第六次验收
- [x] **W10-1**：多开阻塞归因与容量预算完成（策略因 9/11≈82%；端口撞号 0/16；单实例 2642MB/15 进程；安全 N=3~4；参数建议 24/48/32）（`ses_ee5b6ad86ffe7nfHX55NbYTvLR`）
- [x] **W10-2**：桥容量完成（u0_capacity_params.py 单点定义 24/48/32；RED 7f/4p→GREEN 11/11；回归全绿）（`ses_ee581bcb3ffexGYGeLpaZtfLQd`）
- [x] **W10-3**：并行实测完成（**多开可用 ✓**：3 实例并存+并发回合 5/5+桥爆测全绿；W8/W9 通道 B live 通过）（`ses_ee581abacffeizlKd6uiBJt3n0`）
- [x] **W10-4**：落盘完成（craft §B-增补12 12 条 + AGENTS v29〔v28 顺延〕）（ses_ee5117062ffeC4cQCO2wjKZYRM）
- [x] **W10-5**：完成（RED 8f/2p→GREEN 10/10+13/13；runbook 就绪；live 过渡留协同窗口）（ses_ee52f9ca2ffe5PBCKXCRpF3zj6）
- [x] **M1**：SI 隔离审计 + 启动审计 + dev-300 交付（ses_ee4c3b23fffeR3iYmHSEfyWk27）
- [x] **M2**：SI 隔离补口 + STARTUP 修正（红先证 4f→4p；回归 40/40）（ses_ee4bb13bbffeGFLi9UYFfAAvbb）
- [x] **M3-A**：搜索性能修复完成（取消/预算/并发；红先证两跑；收口活验 G×7 绿；证据 `test_reports/f21/r10/m3_c/live_search.json`）（ses_ee453f2f4ffeS2GL4k2931Vt8b）
- [x] **M3-B**：时间线下线与 diff 认知重造完成（双通道；收口活验 G×6 绿；证据 `test_reports/f21/r10/m3_c/live_timeline_diff.json`）（ses_ee453dae7ffeHT3hFtQU7AvmCQ）
- [x] **M3-C**：三修收口完成（组合回归全绿〔cherry idepanel 首跑 2 红已对照归因=时序 flake〕；dist 25 件幂等；dev-300 重启 attach 零触碰；13 绿 + 红先证全过；回填 + handover）（ses_ee43f671dffevoAcyLv6ueR22u）

### M4 批（2026-10-08 晚追加）

> 双流编辑登记见 note §7.1：M4-A（含 live）与 M4-B Stage 1 已由本流完成并落盘，请消费勿重做。
>
> **批状态 = 未闭合（2026-10-09 人类指令「暂不判闭合」）**——完成面 = M4-A / A-live / S / B2 / C；**闭合门四件**：契约落定（awaiting_human）/ 契约正负例 / GN-004 / 人类终验。

- [x] **M4-A**：diff 区全屏最大化完成（三态互斥；编辑器/终端保挂载；RED 10F/1P→GREEN 11/11；module8 34/262；tsc 0；live：dev-300 6/6 绿 + dist `9568B33D…` 两跑幂等；证据 = `test_reports/f21/r10/m4_a_diff_max/`）（`ses_ee3d61cd1ffeyQIKKoH62kd6jt` + live `ses_ee3ca6f8affeo6Dgzm6q0a8F50`）；详情 → 归档14 §C5
- [x] **M4-B Stage 1**：人类终端可行性 + 设计 + 契约提案完成（选型实锤 @homebridge/node-pty-prebuilt-multiarch〔N-API 中立、零窗、kill 5/5〕；零生产改动；**待人类授权**）（ses_ee3d60499ffeXg5O5ViHCu2cI0）
- [x] **M4-S**：缺快照预判（diffable）+ 清单降噪完成（双通道红绿；35/270 + 27/295；契约 MINOR 并入同次提案）（ses_ee3b02d91ffe1r124UUxumqdCr）
- [x] **M4-B Stage 2**：人类终端实现完成（module8 37/288 + cherry 28/307 + 双 tc 0；Electron 7b 首验 PASS；变更档 模块8-20261009-02）（ses_ee39ed77affektkxCkNk2p6PTL）
- [x] **M4-C**：收口完成（组合回归 37/288 + 28/307 + 双 tc 0；dist 26 件 `BECDF8CC…` 两跑幂等；dev-300 重启；三案+B2b 全绿〔15 绿 + 红先证 15/15〕；F20 零扰动；**契约落定子项 = 待 Geass 落盘〔阻断项〕**）（`ses_ee38a6476ffeYnHffrtjF5ldeP`）；详情 → 归档14 §C6
- [ ] **M4 批闭合门**：契约落定（awaiting_human）→ 契约正负例 → GN-004（M4 批+s0601 适配）→ 人类终验（四件齐方可判闭合）

### R15 批（2026-10-11 十轮问题 · 五路并行调查 → 行动批）

> 本节随 R15-D craft 固定化先行落位；R15 批其余 lane 明细随批登记补齐（立案档 = `.trae/documents/20261011_模块0_F21十轮问题登记与R15调查汇报.md`）。

- [x] **R15-D 渲染正确性机测（MDLT-RC）固定化**：craft 候选报告（`.trae/documents/20261011_模块0_MDLT-RC机制craft候选.md`）→ GN-004 通道审查 → H4 批准 → s0401 → 追加族册 `.trae/documents/工艺锚点族/10_机器活测与对账手册.md` §B-增补13（F21-B-77）+ 探针登记（手册 §二）+ 本 checklist 引用行落定（2026-10-12；证据 `test_reports/f21/r18/craft/`）
- [x] **渲染正确性机测引用（通道 B · MDLT-RC）**：凡渲染类修复复验 / 人类渲染类反馈立案 / 合并收口回归，须对目标会话（主会话 + 子会话下钻）按 MDLT-RC 机制跑三层六族断言；**放行硬项** = 器械自检 5 项全过 + A6 尾窗（tail_k=60）与 A3 主文本 store 一致性全绿（FAIL 项须全部带差分归因）；未过不得进人类活测

---

## 红线（不可逾越）

> **GN-004 交付前审查注记（2026-10-07，警示放行无 [SOFT_BLOCK]）**：以下红线已由 GN-004 独立逐条复核通过（见其报告 §3.6：public 仅契约流程两件 / E60E61 运行时零改动 / dist 25/25 对现盘 / 零残留 / start_dev.py 改动归属 F19 档）；勾选框留待终审点检（GN-004 O-3）。

- [x] **未擅动 `public/**`**（E1/E3 若新增依赖须人类授权 + s0401）
- [x] **未在 F16 未就绪时勾选渲染类判据**（K1~K4 一律标「当前不可判定」）
- [x] **未把「机测绿」当渲染类闭合**（须 F16 人类视角真值）
- [x] **未在未登记的情况下取代 f14「不做 GUI 开关」口径**（K7 强制；登记须过 s0401）
- [x] **未修改 E60/E61 既有运行时逻辑**（仅新增产品内入口消费之：读 `runtime_ports`/端口谱/`EUREKA_SELF_ITERATION`）
- [x] **`dist/` 重建已留 SHA256**，未留则视为未闭合
- [x] **未重启人类在跑的实例**（E4/E5 探针仅只读/受控）
- [x] **未触碰 F19/F20 在写文件**（文件级串行，冲突即让行）
- [x] **未以机测单独结论顶替人类所见**；口径类 `[V]` 均经人类裁决

---

## F16 依赖与二次规划（复核对账）

- [x] K1/K2/K3/K4 的「人类可见观感」项已标注**依赖 F16**（强依赖；spec §五.1 表）
- [x] **二次规划触发条件**已记录（spec §五.2；F16 于 2026-10-05 人类复呈终审批准闭合 ⇒ 已触发）
- [x] **待补内容清单**（5 项）已在 note 显式登记（note §四：全部转为「实施期经 F16 手法复核」，复核通道已就绪）
- [x] F16 就绪后：K1~K4 复核安排已按 F16 产出落定（note §四「实施期复核安排」+ GN-004 三随附条件；旧「机测绿即闭合」判据已作废留痕）；通道 B 执行 = 本轮

---

## 支线闭合登记（2026-10-12）

- [x] **人类批准「F21批准闭合」**（2026-10-12）——R1~R18 全批收口 + GN-004 R18 警示放行（无 `[SOFT_BLOCK]`）；闭合登记 = note §八 + current-note「F21 支线闭合登记（2026-10-12）」段 + tasks 尾；残余登记见 tasks（非阻塞）
