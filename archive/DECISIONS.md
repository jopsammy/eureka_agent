# 核心决策 / 事故 / 设计选择摘要卡

> 共 46 条；只摘有出处的关键节点（不编造）。路径均为 **W4 开仓卫生后（2026-12-22）** 的现行位置：`archive/...` 为归档块路径，根 `AGENTS.md` / `current-note.md` / `ANCHORSHISTORY.md` 为仓库根现行锚点；原文以所列路径为准。

| # | 日期 | 标题 | 一句话摘要 | 原文路径 |
|---|---|---|---|---|
| 1 | 2026-09-03 | T14.5 资产归属裁决 | cherry 基底不进 `modules/`；eureka 前端 UI 资产归 `模块8_IDE协同面`，cherry 仅保留薄挂点与主进程 idepanel 服务层 | `AGENTS.md` §4.2 |
| 2 | 2026-09-21 | cherry↔核 幂等性对账（第二证据源） | 以核真值 / blackbox 会话环 / cherry 登记簿三方通道机械对账；环无≈cherry 无、核有+Cherry 无=分叉信号 | `AGENTS.md` §4.14 |
| 3 | 2026-09-22 | 机测双通道闸门 | 任何测试须同时包含通道 A（过饱和机测）与通道 B（MDLT 机器活测），两通道全绿才可进入人类活测 | `AGENTS.md` §4.13 |
| 4 | 2026-09-22 | F12 锚点体系建立 | 锚点分类理论总纲与工艺锚点族分置（理论存档点 / 族收纳点不混置） | `archive/epoch-1-trae/documents/20260922_模块0_锚点体系建立.md` |
| 5 | 2026-10-05 | Trae→OpenCode 能力迁移 | `OPENCODE_MIGRATION.md` 固化映射与硬边界：`.trae/**` 源侧只读、`.opencode` 为派生工作副本 | `archive/epoch-2-opencode-transition/OPENCODE_MIGRATION.md` |
| 6 | 2026-10-08 | 多开并行活测纪律与资源护栏 | 默认并行、真阻塞口径、offset 领用登记、spawn 资源门、代码级时间墙与单次测试时限 | `AGENTS.md` §4.15/§4.16；`archive/epoch-1-trae/documents/20261008_模块0_自迭代隔离补口与STARTUP多开指引.md` |
| 7 | 2026-10-13 | S4.5 正式全部闭合（MVP-1） | T1~T18 全闭合；收敛 task F16~F22 全闭合；F7 暂当完毕；f8~f14 全闭合 | `archive/epoch-1-trae/documents/20261013_模块0_S4.5闭合登记与锚点净化.md` |
| 8 | 2026-10-16 | Eureka v7 方向修正（f23） | 直接落 `.eureka/` 构造 eureka 形态（含 GN-004 / Geass / Homura） | `archive/epoch-1-trae/specs/f23-ac-paradigm-migration/ledger/human_review_20261016.md` |
| 9 | 2026-10-16 | Madoka 抽象层定义 | Madoka = 罩着 eureka 的一切抽象层（eureka 相对 chatbox 的差异总和）；启闭 eureka = Madoka 开关 | `AGENTS.md` §5.4 |
| 10 | 2026-10-17 | f23 正式闭合 | 人类裁决「批准 F23 正式闭合。确认现状，对齐锚点，为下一波做好准备」 | `archive/epoch-1-trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md` |
| 11 | 2026-10-17 | 一级事故：规则载体误导 | 规则载体口径误导被登记为一级事故（留痕登记） | `ANCHORSHISTORY.md` §四-6 |
| 12 | 2026-10-20 | 拓扑与委派动态优化五要点（AGENTS v38） | 组级语义层正类 / 每轮拓扑复核 / 现状变化驱动锚点调优 / 资源充足时最大化进度 / 中层自主再分拆 | `archive/epoch-1-trae/documents/20261020_模块0_委派拓扑五要点规则补丁.md` |
| 13 | 2026-10-21 | S5 W1 条件闭合 | S5 W1 双通道套装 + 153 条语义映射表条件闭合；A 66/66、B 设计 136/136·执行 28/136；11 条残余 | `ANCHORSHISTORY.md` 七-1 台账 |
| 14 | 2026-11-01 | `.eureka/**` 受控写白名单 + cherry 受控写面 | AGENTS §4.1.1 / §4.2.1 建立逐子路径列名授权（不整树泛化） | `AGENTS.md` §4.1.1/§4.2.1；`ANCHORSHISTORY.md` |
| 15 | 2026-11-04 | 任务四锚统一 + 重入闸门 | `spec.md / topology.md / tasks.md / checklist.md` 四锚标准名与重入读原文闸门 | `archive/epoch-1-trae/documents/20261104_模块0_四锚统一与重入闸门.md` |
| 16 | 2026-11-04 | 元纪律与仪式落地 | 拓扑前提 / 信息集 + 契约/净收益门槛；结构事件触发、防外置空转 | `archive/epoch-1-trae/documents/20261104_模块0_元纪律与仪式落地.md` |
| 17 | 2026-11-07 | kongming 去 T1 与锚点固定口径统一 | 草案 `.eureka/specs` → GN-004 → 人类 [V] → 点名 Homura 固定 `.eureka/.anchors/specs`；固定前不得执行 | `archive/epoch-1-trae/documents/20261107_模块0_kongming去T1与锚点固定口径统一.md` |
| 18 | 2026-11-07 | 测试入口唯一化纪律 / F40 适配器 | 正式执行/复跑/取证一律经 `test_entry_adapter.py`（时间墙 / 资源门 / 证据结构；不是 oracle） | `archive/epoch-1-trae/documents/20261107_模块0_测试入口唯一化纪律.md`；`archive/epoch-1-trae/documents/20261107_模块0_测试入口适配器.md` |
| 19 | 2026-11-07 | f39 runId 探针卡死事故 | 探针卡死事故留痕（事故复盘类） | `archive/epoch-1-trae/documents/20261107_模块0_f39runId探针卡死事故.md` |
| 20 | 2026-11-08 | F3-A UI 唯一模式通道 | 桥机器令牌门 403 + `.eureka/config/mode_switch.jsonl` 审计 + cherry UI IPC；SI MDLT B1–B4 PASS，整体未闭合 | `archive/epoch-1-trae/documents/20261108_模块0_F3A残余裁决包.md` |
| 21 | 2026-11-15 | W3 资源事故检讨 | 资源护栏事故检讨留痕 | `archive/epoch-1-trae/documents/20261115_模块13_W3资源事故检讨.md` |
| 22 | 2026-11-16 | 2048MB 重载测试永久例外 + 内存优化器 | 仅限 cherry renderer-browser / web typecheck 重载运行器，仍须资源门与审批引用；不得再高 | `archive/epoch-1-trae/documents/20261116_模块0_2048永久获批与内存优化器接入.md` |
| 23 | 2026-11-20 | MDLT 体系升级 | AGENTS §4.13 收敛为语义指针；操作细则唯一正本外移 `.opencode/rules/rules-MDLT.md` + `mdlt-machinery` skill | `archive/epoch-1-trae/documents/20261120_模块0_MDLT体系升级.md` |
| 24 | 2026-11-20 | undoA 叶卡死一级事故复盘 | 一级事故复盘留痕（undoA 叶卡死） | `archive/epoch-1-trae/documents/20261120_模块0_undoA叶卡死一级事故复盘.md` |
| 25 | 2026-11-24 | 锚点净化 Wave1（激进档）+ 任务族折叠 | current-note 首屏七字段重写；8 族等折叠、全文冻结至 `archive/anchors/branches/`、原件改指针桩 | `archive/epoch-1-trae/documents/20261124_模块0_锚点净化.md` |
| 26 | 2026-11-24 | X5-zhongda 控制面 skill 与方法论 | 把上游四锚二次切分为人类可观察控制面（3–5 面锚点包 + 人类钥匙 md；P0–P14 方法论） | `archive/epoch-1-trae/documents/20261124_模块0_X5-zhongda控制面skill与方法论.md` |
| 27 | 2026-12-02 | 响应延迟极致调优收口 | 响应延迟调优收口留痕（性能优化类） | `archive/epoch-1-trae/documents/20261202_模块0_响应延迟极致调优收口.md` |
| 28 | 2026-12-04 | Eureka 会话假死事故组级修复 | 会话假死事故的桥接线程饥饿 / 状态扇出等问题组级修复 | `archive/epoch-1-trae/documents/20261204_模块0_Eureka会话假死事故组级修复.md` |
| 29 | 2026-12-04 | f48 GUI 托盘感知与退出治理 | GUI 托盘感知与退出治理（f48 支线） | `archive/epoch-1-trae/documents/20261204_模块0_f48GUI托盘感知与退出治理.md` |
| 30 | 2026-12-10 | 全支线闭合批（47 族 program-level） | `.trae/specs` 47 族闭合 + 激进折叠（773 md 冻结 / 0 失配；213 指针桩 / 0 断链） | `archive/epoch-1-trae/documents/20261210_模块0_全支线闭合与锚点净化.md`；`ANCHORSHISTORY.md` §七-10 |
| 31 | 2026-12-14 | 锚点契约统一与关键进展纪律 | 运行态锚点统一写当前工程仓 `.eureka/.anchors/state/`；关键进展须调度 Homura（规范纪律，不叠加运行时兜底） | `archive/epoch-1-trae/documents/20261214_模块0_锚点契约统一与关键进展纪律.md` |
| 32 | 2026-12-14 | HSG 跟随当前工程仓 | HSG 单服务按 `?repo=` 跟随当前工程仓（`.eureka/.anchors` 优先 + 根 `.anchors` 兼容） | `archive/epoch-1-trae/documents/20261214_模块13_HSG跟随当前工程仓.md` |
| 33 | 2026-12-15 | 锚点固定机械头与草稿归档 | `anchor_freeze.py freeze` 整树封存 + 5 件机械头 `anchor-header/v1` + `FREEZE.json` + `scopes.yaml`；草稿移入 `_draft-archive` | `archive/epoch-1-trae/documents/20261215_模块13_锚点固定机械头与草稿归档.md` |
| 34 | 2026-12-15 | 内置 opencode / opencode-go provider 接入 | 渲染层注册两个内置 provider；内核 ModelRunner 对 opencode 家族加 `x-opencode-session` 头 | `archive/epoch-1-trae/documents/20261215_模块0_opencode内置provider接入.md` |
| 35 | 2026-12-15 | opencode 连接失败 aiCore 请求头修复 | Cherry 渲染层 aiCore 请求头缺 `x-opencode-session` → 400；在 `providerConfig.ts` 统一补头 | `archive/epoch-1-trae/documents/20261215_模块0_opencode连接失败_aiCore请求头修复.md` |
| 36 | 2026-12-18 | 首次正式打包成功（1.0.0-a） | 1.0.0-a 安装包首次正式打包成功（安装 / 首启 / 干净机未验证） | `archive/epoch-1-trae/documents/20261218_模块0_首次打包版本号1.0.0-a.md` |
| 37 | 2026-12-19 | 1.0.0-b：资源门分级 + 安装器视觉 | 资源门 <3GB 阻断 / 3–6GB 允许+warning / ≥6GB 正常；安装器欢迎/说明页视觉重做 | `archive/epoch-1-trae/documents/20261219_模块0_版本号1.0.0-b.md` |
| 38 | 2026-12-19 | 1.0.0-c：打包首启预热阻断修复 | 修复随包 Python `_pth` 忽略 PYTHONPATH、`bridge_guardian.py` staging、AEP shard、安装器视觉与失败态 UX/诊断包 | `archive/epoch-1-trae/documents/20261219_模块0_版本号1.0.0-c.md` |
| 39 | 2026-12-19 | 1.0.0-d：内核看护资源门 6144→3072 | 目标机 8GB/可用 3.6–4.1GB 被 6144 硬门拒 spawn；改为 3072 硬底/6144 警告并替换跨重启旧 guardian | `archive/epoch-1-trae/documents/20261219_模块0_版本号1.0.0-d.md` |
| 40 | 2026-12-19 | 全支线闭合补齐 + 锚点净化（激进档） | 除打包编译 + 黄金基线外全部支线闭合；current-note/ANCHORSHISTORY 历史下沉归档 | `archive/epoch-1-trae/documents/20261219_模块0_全支线闭合补齐与锚点净化.md`；`ANCHORSHISTORY.md` §七-11 |
| 41 | 2026-12-20 | 1.0.0-e：免费搜索 / DeepSeek 搜索可选 | 免费搜索对齐 OpenCode（公共 Exa/Parallel MCP + FNV 会话选路）；设置页显式选搜索方案；webfetch 加固 | `archive/epoch-1-trae/documents/20261219_模块0_版本号1.0.0-e.md` |
| 42 | 2026-12-20 | 1.0.0-f：DeepSeek 搜索 Key 解析与回退 | 主进程主动同步所有官方 DeepSeek provider 契约+key；显式 DeepSeek 缺 Key 透明回退免费（带 `content.fallback`） | `archive/epoch-1-trae/documents/20261220_模块0_版本号1.0.0-f.md` |
| 43 | 2026-12-20 | 1.0.0-g：打包态浅隔离多开 | 打包 regular 用 `process.execPath` 新窗口、child userData/API 偏移、共享 kernel/bridge/provider/anchors | `archive/epoch-1-trae/documents/20261220_模块0_版本号1.0.0-g.md` |
| 44 | 2026-12-20 | 1.0.0-h：打包态深隔离 self-iteration + aux 修复 | HSG/CUI 守护 cwd 从 Windows 保留名 `aux` 改 `auxiliary`；打包深隔离多开；blackbox 诊断增强 | `archive/epoch-1-trae/documents/20261220_模块0_版本号1.0.0-h.md` |
| 45 | 2026-12-21 | 1.0.0-i 定稿：About 页与搜索默认免费 | About 小字/内测提醒三语同步；搜索默认免费核对锁定；环境受限打包回退 `-mx=5` | `archive/epoch-1-trae/documents/20261221_模块0_版本号1.0.0-i.md`；`archive/epoch-1-trae/documents/20261221_模块0_关于我们页定稿文案.md` |
| 46 | 2026-12-21 | 三锚点 0 字节事故修复 + W4 开仓卫生衔接 | 三锚点 0 字节事故修复留痕；紧随其后 2026-12-22 W4 将过程档案物理迁入 `archive/` 并保留活性面 | `archive/epoch-1-trae/documents/20261221_模块0_三锚点0字节事故修复.md`；`archive/README.md` |
