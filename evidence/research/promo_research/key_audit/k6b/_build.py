import json, io, sys, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

entries = [
 {
  "id":"K6B-01","date":"2026-11-10","area":"核架构/落点命名",
  "decision":"新核落点名裁定 = modules/模块i_EurekaProkaryon（i = 虚数 i / 独立族 / 正交轴，明确不是顺延 16、也不是占位符），新增工作包须更新工程目录拓扑并含模块i独立族例外说明。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/README.md","line":5,
    "quote":"F701 支线的 clean-room 新核落点（`i` = 虚数 i / 独立族，人类裁决 2026-11-10）"},
  "why_key":"落点命名与族归属为不可逆结构决策，决定后续所有路径/拓扑登记；41 未含该命名裁决。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"关键","confidence":"high"
 },
 {
  "id":"K6B-02","date":"2026-11-10","area":"核架构/隔离层边界",
  "decision":"process-per-agent 不是红线、不是默认执行面；默认执行面 = AEP（session-affine lease/fencing），process-per-agent 仅作 V4 门后的有界隔离层（需资源-收益证明）。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/contracts/permanent_bill.md","line":43,
    "quote":"**`process-per-agent` 不在禁区**：默认执行面 = AEP；它只作**有界隔离层**（V4 门 + 资源-收益证明）"},
  "why_key":"推翻『process-per-agent 红线/默认』的常见误读，属架构分叉边界裁决；41 无此显式口径。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"关键","confidence":"high"
 },
 {
  "id":"K6B-03","date":"2026-11-10","area":"契约/改名映射",
  "decision":"命名总原则（10 面改名映射分级）：产品面零 opencode 名词、内核面最小改名、不可逆面双写、破坏性变更分期；面 2/8/9/10（事件信封 id→event_id、配置键、DB 文件/列、外部客户端）为 MAJOR 不可逆，须双写/兼容窗口/回滚三件套；工具名/表名/Context Epoch 一律不改（demand-first：改名改变模型行为、收益为零）。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/contracts/compat_proposal@0.md","line":56,
    "quote":"`task` / `bash` / `edit` / `write` / `read` / `grep` / `glob` | **不变** … **不改名**：①名称不含 `opencode`；②模型可见标识改名会改变行为语义，收益为零"},
  "why_key":"10 面映射 + 不可逆面分级 + 工具名不改是核契约冻结核心取舍；41 仅记 fork+rename 方向，无分级映射。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"关键","confidence":"high"
 },
 {
  "id":"K6B-04","date":"2026-11-10","area":"治理约束/永久账单",
  "decision":"FC-06 冻结：永久账单 13 项（承认这些税项不会因本轮实现消失，禁止把『已缓解』写成『已消除』）+ 禁区 14 项（逐条可机判）；process-per-agent 不在禁区。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/contracts/permanent_bill.md","line":9,
    "quote":"## 一、永久账单（13 项） … 这些税项**不会因本轮实现而消失**；本文件只记录\"承认它、限定它、谁在还\""},
  "why_key":"确立『永久约束/禁区』治理基线，是后续所有核支线的合规判据；41 未登记该约束冻结。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"关键","confidence":"high"
 },
 {
  "id":"K6B-05","date":"2026-11-18","area":"核执行语义/终态作用域",
  "decision":"execution_contract 0.2.0：终态作用域由 session 级改为 run 级——terminal 只关闭当前 run（run 键=(aggregate_id, run_start_seq)），终态后新 prompt 开启新 run、旧 run 的 session.terminal 行只读不改写；/prompt 不再返回 EUREKA_SESSION_TERMINAL。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/contracts/execution_contract@0.md","line":295,
    "quote":"0.2.0 | 2026-11-18 | MINOR | 执行面终态作用域 session 级 → run 级 … E2（prompt）不再返回 `EUREKA_SESSION_TERMINAL`"},
  "why_key":"核心执行语义 MINOR 变更，影响状态机/事件形状/可续接性；41 无该 run 级终态裁决（K2-12 为核终止事务，非执行 run 语义）。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"关键","confidence":"high"
 },
 {
  "id":"K6B-06","date":"2026-11-10","area":"核模型执行面",
  "decision":"A1 模型执行面：新核自己调用 provider（OpenAI 兼容 /chat/completions，默认 stream），不经 opencode；默认 base deepseek.com、默认模型 deepseek-flash；凭据仅读 env DEEPSEEK_API_KEY（禁读写 auth.json、禁入事件/日志/healthz），缺失 → BLOCKED(model_credential_missing) fail-closed。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/contracts/architecture_contract@1.md","line":66,
    "quote":"**凭据**：只从 env `DEEPSEEK_API_KEY` 读取。禁止读取/写入/复制 `auth.json` … 缺失 → `BLOCKED(model_credential_missing)`"},
  "why_key":"新核『自调模型』是架构级能力裁决（脱离 opencode 执行路径）；41 无 model_runner 自调 provider 决策。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"关键","confidence":"high"
 },
 {
  "id":"K6B-07","date":"2026-12-07","area":"工具权限矩阵",
  "decision":"G-TOOL-1：read 所有 agent 全仓可读；write/edit/patch 所有 agent 可写；唯一工具级硬约束 = 非 Geass 写/编辑/打补丁 public/** 被拒绝并引导 Geass(s0601)；.anchors/.eureka/AGENTS.md/current-note 不设工具级路径限制；bash 为完整开放 shell（无命令白名单）；无 tool 轮次硬上限（DEFAULT_MAX_TOOL_ROUNDS=None）。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/contracts/architecture_contract@1.md","line":76,
    "quote":"**权限（G-TOOL-1 / 2026-12-07）**：`read` 所有 agent 全仓可读；`write` / `edit` / `patch` 所有 agent 可写，**唯一工具级硬约束 = 非 Geass 写/编辑/打补丁 `public/` 被拒绝**"},
  "why_key":"工具级权限边界的最终矩阵（远晚于 41 cutoff 2026-12-04），是运行期治理的核心判据；41 无此 G-TOOL-1。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"关键","confidence":"high"
 },
 {
  "id":"K6B-08","date":"2026-11-10","area":"度量判据",
  "decision":"四指标验收方向：M1/M2 必须超越基线、M3/M4 不劣化（不得用不劣化替代 M1/M2）；n_min_design=40（每指标每臂观测数下限，只许上调不许下调；CV=0.30 为[推断]待噪声底校准）。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/contracts/metrics_contract@0.md","line":13,
    "quote":"**方向**：M1/M2 **必须超越**；M3/M4 **不劣化**；不得用「不劣化」替代 M1/M2"},
  "why_key":"确立核验收的方向不对称 + 样本量下限，防『不劣化即通过』；41 有 V3 基线先行，但无该方向/样本裁决。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"重要","confidence":"high"
 },
 {
  "id":"K6B-09","date":"2026-11-10","area":"权威层级/四本账",
  "decision":"权威层级=维度分权威（技术事实→V2 事实源；治理→Eukaryon；legacy V1 只读；读模型非权威），四本账 B1–B5（legacy V1 / V2 事实源 / 治理账 / 提交账 / 锚点区）；差异归因闭集 9 类（A-MIG/A-FILTER/A-LAG/A-DEAD/A-DUAL/A-PROJ/A-REG/A-BRG/A-TEST）；跨维度不作等值对账，只做引用完整性。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/contracts/authority_layers.md","line":30,
    "quote":"B1–B5 **不是同一件事的五个副本**，而是**不同维度的账** … 跨维度引用不得互相冒充"},
  "why_key":"『维度分权威』核心已在 K5(K2-04)，但四本账定义 + 9 类归因闭集 + 跨维度不作等值对账为该设计文档的细化裁决。",
  "in_41":"partial","gap":"partial","source_class":"module_design_doc","tier_k6b":"重要","confidence":"high"
 },
 {
  "id":"K6B-10","date":"2026-11-12","area":"核冷面/outbox",
  "decision":"真相冷面 cold_plane_status 由 N/A 改为 IMPLEMENTED（FULL-BUILD 组 B：cold/** + reconcile 三方对账，阻塞断言=0、仍异步旁路）；事务性 outbox 同事务落地（至少一次/幂等/断点续发/死信），但 truth_hot 契约仍写 outbox=否（属 s0601 未同步）。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/reconcile/COLD_NA_DECLARATION.md","line":3,
    "quote":"`cold_plane_status` 由 `N/A` 改为 `IMPLEMENTED`。冷面实现 = `cold/**` … + `reconcile/reconcile.py` 三方对账"},
  "why_key":"冷面从 N/A 到实现的阶段推进 + outbox 落地（契约未同步）是架构完成度关键节点；41 无此。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"重要","confidence":"high"
 },
 {
  "id":"K6B-11","date":"2026-10-25","area":"集群树/模块12 迁移",
  "decision":"模块12 R0 冻结（2026-10-25 人类批准）：P0 = 迁移 + 端口化 + 行为中性拆分；迁移三分表（纯 TS 迁移进 domain / 全局状态保留+port / hooks 宿主适配）；VM v2 无源字段=null，禁 0/『—』伪造；治理族 subagent 一律 governance-continuation 不产生新 origin。",
  "evidence":{"path":"modules/模块12_集群树可视化/R0_CONTRACT.md","line":3,
    "quote":"2026-10-25 人类批准：P0 = 迁移 + 端口化 + 行为中性拆分；R5-01..R5-26 唯一编号。"},
  "why_key":"行为中性迁移+端口化是模块12 架构落地裁决（防 cherry 反向依赖）；41 的 K1-03 记 f27 语义，无 R0 迁移结构裁决。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"重要","confidence":"high"
 },
 {
  "id":"K6B-12","date":"2026-10-30","area":"HSG/模块13 W4 契约",
  "decision":"HSG W4 addendum（GL-0 定口径 2026-10-30）：anchor root 的 Merkle root 单一来源（H-08/H-09 必须复用 H-07a MerkleDAG，不得另立根算法）；from_leaves 接收活跃叶子集（旧世代 superseded/archived，仅 S 应用 I6 唯一性）；signal 权限求值必须调 check_with_evidence + quorum 绑定 capability/scope 域。",
  "evidence":{"path":"modules/模块13_Homura-s-gun锚点契约/core/INTERFACES.md","line":55,
    "quote":"**P2-6 Merkle root（单一来源）**：`anchor root` … H-08/H-09 必须复用 H-07a `core.merkle.MerkleDAG` 的规范化/排序/root 算法，**不得另立根算法**"},
  "why_key":"HSG 契约级一致性裁决（单一 root 来源防双真相）；41 仅记 K1-07 HSG 立项，无 W4 契约细化。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"重要","confidence":"high"
 },
 {
  "id":"K6B-13","date":"2026-10-18","area":"品牌/logo 定稿",
  "decision":"logo 定稿：人类选定配色 03 · Ember 暖橙 + 造型 A · Sliced E（几何不变）；定稿 token primary #C2410C / accent #F5A623 / wordmark_sub #5C6472 / mono #000000。",
  "evidence":{"path":"modules/模块11_品牌资产/FINAL_README.md","line":3,
    "quote":"人类选定配色 **03 · Ember 暖橙**；本目录 = 定稿资产"},
  "why_key":"品牌身份最终定稿（不可逆观感/资产）；41 的 Q3W2-202610b-02 仅记『logo B2 先出候选』，未含定稿选型。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"关键","confidence":"high"
 },
 {
  "id":"K6B-14","date":"2026-10-18","area":"品牌/字体法务",
  "decision":"字体换源：人类批复『现在换开源字体』→ Segoe UI v5.71 → Inter 4.001（SIL OFL-1.1），消除系统字体授权不确定性；lockup 重转曲，旧 Segoe 版仅留证据。",
  "evidence":{"path":"modules/模块11_品牌资产/FINAL_README.md","line":105,
    "quote":"人类批复「**现在换开源字体**」→ 消除系统字体（Segoe UI）授权不确定性；Inter 为 OFL-1.1"},
  "why_key":"法务/分发许可裁决（消除授权风险），属不可逆素材换源；41 无。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"重要","confidence":"high"
 },
 {
  "id":"K6B-15","date":"2026-10-21","area":"品牌/归档归属",
  "decision":"品牌资产独立归档为模块11（纯资产模块：不含运行时代码、不参与构建、不被其他模块导入；只读消费，变更须人类显式授权 + MANIFEST 字节/SHA256 校验）。",
  "evidence":{"path":"modules/模块11_品牌资产/README.md","line":4,
    "quote":"**状态**：f30 收口归档（2026-10-21，人类批准 f30 闭合）"},
  "why_key":"确立品牌资产为独立只读归档模块（资产/证据分离、消费边界）；41 无该模块归属裁决。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"重要","confidence":"high"
 },
 {
  "id":"K6B-16","date":"2026-12-07","area":"公共契约/schema",
  "decision":"W3 question 运行时 v2 控制事件入契约：prokaryon event_envelope 1.1.0 → 1.2.0（MINOR），type.enum 新增 question.v2.asked / replied / rejected（EC-7 选择题发起/答复）；经 s0601、人类直接授权 Geass 落盘。",
  "evidence":{"path":"public/schema/CHANGELOG.md","line":5,
    "quote":"## 2026-12-07 —— W3 question 运行时 v2 控制事件入契约：`schema/prokaryon/event_envelope` 1.1.0 → **1.2.0（MINOR）**（经 s0601，**人类直接授权 Geass**）"},
  "why_key":"公共契约冻结/版本推进（EC-7 机向人信号的事件化），晚于 41 cutoff(2026-12-04)；属不可逆契约面。",
  "in_41":False,"gap":True,"source_class":"public_schema_doc","tier_k6b":"关键","confidence":"high"
 },
 {
  "id":"K6B-17","date":"2026-11-26","area":"公共契约/schema",
  "decision":"F702-A6 SSE 传输层错误帧首发：sse_error_frame 1.0.0（NEW），人类裁决 B + 直接授权 Geass 写入 public 契约。",
  "evidence":{"path":"public/schema/prokaryon/CHANGELOG.md","line":26,
    "quote":"## 2026-11-26 —— F702-A6 SSE 传输层错误帧首发：`sse_error_frame` **1.0.0（NEW）**（人类裁决 B + 直接授权 Geass）"},
  "why_key":"新增公共契约（SSE 错误帧纳入权威契约），属契约冻结决策；41 无。",
  "in_41":False,"gap":True,"source_class":"public_schema_doc","tier_k6b":"重要","confidence":"high"
 },
 {
  "id":"K6B-18","date":"2026-09-11","area":"watcher/模块9 依赖边界",
  "decision":"模块9 依赖硬边界：模块9 ↔ 模块8 零依赖边；host ↔ client 仅经 MessagePort（host_protocol 契约消息），禁共享内存/直接函数调用跨层；host_protocol.schema.json 1.1.0（16 消息类型，1.0.0 V0.5 冻结 → 2026-09-11 s0601 MINOR 补口）。",
  "evidence":{"path":"modules/模块9_IDE监视宿主/AGENTS.md","line":44,
    "quote":"**host ↔ client 仅经 MessagePort**（host_protocol 契约消息），禁止共享内存/直接函数调用跨层。"},
  "why_key":"模块间零依赖 + 进程间协议边界，是 watcher 架构硬约束；41 无该模块级边界裁决（AGENTS §4.12 仅提 1.1.0 存在）。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"重要","confidence":"high"
 },
 {
  "id":"K6B-19","date":"2026-09-18","area":"blackbox/模块10 视觉纪律",
  "decision":"观测域视觉纪律第三域登记（2026-09-18）：观测域元素一律携带 data-blackbox=\"chain|bringup|panel\"；不得携带 gov-block/治理琥珀金 #d4a017；独立色域 底 #0A0A0A / 米白 #C8C2A5 / 强调 #E8E4D0 / 全局唯一告警赤 #B0362F（仅 FAILED）。",
  "evidence":{"path":"modules/模块10_黑盒真相感知/AGENTS.md","line":54,
    "quote":"观测域视觉纪律（第三域登记，2026-09-18）：观测域元素一律携带 `data-blackbox=\"chain|bringup|panel\"`；**不得**携带 `gov-block` class … 独立色域"},
  "why_key":"第三视觉域与治理域隔离的硬约束（防视觉语义串台）；41 有 f9 五不变量，无此视觉域裁决。",
  "in_41":False,"gap":True,"source_class":"module_design_doc","tier_k6b":"常规","confidence":"high"
 },
 {
  "id":"K6B-20","date":"2026-11-10","area":"核执行契约/单写",
  "decision":"单一执行契约：opencode V1(prompt.ts) 与 V2(session.ts) 在 A0 收敛为同一实现，禁两条可独立写入的执行路径；分片不持有 DB 写句柄（SQLite 写连接归 gateway，分片内出现 sqlite3.connect(db) 写句柄即拒绝启动）。",
  "evidence":{"path":"modules/模块i_EurekaProkaryon/contracts/execution_contract@0.md","line":12,
    "quote":"**执行入口只有一套**：opencode 的 V1（`prompt.ts` 路径）与 V2（`session.ts` 路径）在 A0 **收敛为同一实现**；不得保留两条可独立写入的执行路径。"},
  "why_key":"双执行路径收敛 + 单写者连接归属为核架构硬裁决；K5(K2-03) 覆盖单写账本，但『V1/V2 收敛 + 分片无写句柄』细化面为 gap。",
  "in_41":"partial","gap":"partial","source_class":"module_design_doc","tier_k6b":"重要","confidence":"high"
 },
]

# summary
def cnt(pred): return sum(1 for e in entries if pred(e))
dom = collections.OrderedDict()
for e in entries:
    a=e["area"].split("/")[0]
    dom[a]=dom.get(a,0)+1
summary={
 "total_entries":len(entries),
 "new_gap_true":cnt(lambda e:e["gap"] is True),
 "gap_partial":cnt(lambda e:e["gap"]=="partial"),
 "tier_关键":cnt(lambda e:e["tier_k6b"]=="关键"),
 "tier_重要":cnt(lambda e:e["tier_k6b"]=="重要"),
 "tier_常规":cnt(lambda e:e["tier_k6b"]=="常规"),
 "by_area":dom,
}

doc={
 "phase":"promo_research/key_audit/K6b",
 "as_of":"2026-12-08",
 "scanner":"泛化缺口扫描叶 K6b（设计文档源类别）",
 "source_class_scope":[
   "modules/*/README.md","modules/*/AGENTS.md","modules/*/contracts/*.md",
   "modules/模块i_EurekaProkaryon/A0_ARCH_PACKAGE.md",
   ".trae/specs/*/STRATEGY.md","public/schema/**/CHANGELOG.md（public schema 说明文档）",
   "modules/模块i_EurekaProkaryon 子 README（event/session/reconcile/compat/cold 等）",
   "模块11/12/13/14/15 README / R0_CONTRACT / INTERFACES / DESIGN_PHILOSOPHY / FINAL_README"
 ],
 "judgment_criterion":"决策承载：批准/否决/授权/裁决/立项/冻结/闭合/明确取舍/架构分叉/契约冻结/不可逆",
 "sources_scanned":[
   "modules/模块i_EurekaProkaryon/README.md","modules/模块i_EurekaProkaryon/A0_ARCH_PACKAGE.md",
   "modules/模块i_EurekaProkaryon/contracts/{architecture_contract@1,authority_layers,permanent_bill,redlines,execution_contract@0,metrics_contract@0,readmodel_contract@0,compat_proposal@0}.md",
   "modules/模块i_EurekaProkaryon/{event,session,reconcile,compat}/README|COLD_NA_DECLARATION|s0601_materials.md",
   ".trae/specs/eureka-prokaryon/STRATEGY.md",".trae/specs/F701_eureka-prokaryon/STRATEGY.md",
   "modules/模块11_品牌资产/{README,AGENTS,FINAL_README}.md","modules/模块10_黑盒真相感知/AGENTS.md",
   "modules/模块9_IDE监视宿主/AGENTS.md","modules/模块12_集群树可视化/R0_CONTRACT.md",
   "modules/模块13_Homura-s-gun锚点契约/{core/INTERFACES,validators/README}.md",
   "modules/模块14_崔判官系统/README.md","modules/模块15_音景资产/{README,DESIGN_PHILOSOPHY}.md",
   "public/schema/CHANGELOG.md","public/schema/prokaryon/CHANGELOG.md"
 ],
 "old_41_reference":"test_reports/promo_research/q3_decisions/decisions_final.json + test_reports/promo_research/key_audit/KEY_DECISIONS_FINAL.json (41 retained + 31 new + 5 upgraded + 2 partial + 7 exp_adv)",
 "k6a_reference":"test_reports/promo_research/key_audit/k6a/decisions_k6a.json（人类备忘/愿景类，19 条，17 gap）",
 "entries":entries,
 "summary":summary,
 "omission_characteristics":[
   "设计文档承载『架构基线契约』（@0/@1 契约：四平面/AEP/五不变量/权威层级/永久账单/禁区/10 面改名映射），变更档通常只引用不重述——41 抽取自变更档，故整类架构基线契约缺失。",
   "模块级『所有权/依赖边界/迁移结构』裁决（模块12 R0 行为中性迁移+端口化、模块9 零依赖+MessagePort、模块10 第三视觉域）只写在模块 AGENTS/R0，不进变更档。",
   "资产定稿类裁决（logo 03 Ember、字体换源 Inter）落在资产 README/FINAL_README，而非变更档；41 仅到『先出候选』。",
   "契约冻结/版本推进的授权链内嵌在 public/schema CHANGELOG（含晚于 41 cutoff 的 2026-12-07 question.v2 1.2.0、2026-11-26 SSE 错误帧），41 未覆盖。",
   "运行期权限矩阵（G-TOOL-1 2026-12-07）与模型执行面（A1 model_runner 自调 provider）属『实现即架构』的较晚裁决，变更档尚未回抽。"
 ]
}

open('test_reports/promo_research/key_audit/k6b/decisions_k6b.json','w',encoding='utf-8').write(json.dumps(doc,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False,indent=2))
print('JSON written, entries=',len(entries))
