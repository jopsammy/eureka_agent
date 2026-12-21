# f23 · R-05 · 判定条目（rules-4 双本收敛）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.trae/rules/rules-4.md` + `.opencode/rules/rules-4.md`（双本，共 2 文件）
- 现状摘要：**SAME**（R-00 §二 第 5 行 + §四 SAME 声明 + §六 第 9/10 行；本次独立复算一致）——双本 sha256 全等 `718E0B1CA755928B01A6447613CE45F5267069F95FA550BEC906774121A97125`（6144 字节 / 96 行，双侧），字节级完全相同、无差异可收敛。对象内容 = AGENTS.md 模板与上下文保留规则（§一 核心载体 / §二 二级架构 / §三 存放规范 / §四 强制内容模板〔4.1~4.4〕/ §五 压缩规则 / §六 Skill 指引）；12 个平台词表 token 扫描全 0。

## 二、判定

- **处置码**：D1（对齐，保留）
- **理由**：
  1. **零差异**：`Compare-Object` 空输出 + sha256 双本全等（Get-FileHash 与 Python hashlib 两法互证）⇒ SAME 对的"最小对齐"即原样保留；不存在需收敛的差异点（与不变量 I6「双本保持」无冲突）。
  2. **语义适配检验（对 eureka 工程）**：rules-4 的规范语义与现行实践逐项咬合——根 `AGENTS.md` §一/§二 即 §4.1/§4.2 模板原文；§三-3.2 即 §4.3 清单（标注"原文引用"）；§四 工程专属约束对应 §4.4 层级专属约束；§三-3.1 规则表标注 rules-4 = "本文件的模板依据"；§4.6 模块级 AGENTS.md 生成/禁改口径与 §二/§三/§六.2（s0301 生成、禁止手动修改）一致。未见与当前生效人类裁决/变更档冲突的语义。
  3. **特有要点对账（topology §3.1 R-05 行）——"合并禁止操作清单唯一权威"与现行根 AGENTS.md 一致性 = 一致**：rules-4 §4.3（L50-70）前置声明 + public/ 保护块引用 + yaml 清单（4 prohibitions + 3 binding_rules + 不合规判定行）与根 `AGENTS.md` §三-3.2（L66-86）**逐字一致**（权威指向同指 rules-4："rules-4 为唯一权威来源" ↔ "本文件为唯一权威来源"）。模块级 AGENTS.md（现行仅 2 件：模块9/模块10）§二 亦以 rules-4 §4.3 为唯一权威，仅第 1 条 prohibition 为缩写转写（措辞级偏差，见 §五）。
  4. **平台词表映射**：本对象无映射词（`AskUserQuestion` / `NotifyUser` / `TodoWrite` / `todowrite` / `notify_user` / `question(` / `parallel-sub-agent` / `general_purpose_task` / `launch(` / `resume` / `task_id` / `Agent ID` 扫描全 0）⇒ **设计内差异清单 = 空**（无需登记，零写）。
  5. 与 R-00 行预期一致（rules-4 = SAME → D1 对齐、保留、零写）。
- **证据**：
  - R-00 ledger §二 第 5 行（双侧 `718E0B1CA755`）+ §四 SAME 声明 + §六 第 9/10 行（sha256 全量 `718E0B1CA755…A97125`，6144 字节 / 96 行）。
  - 本次独立复算 ①：`Compare-Object (Get-Content .trae/rules/rules-4.md) (Get-Content .opencode/rules/rules-4.md)` → 空输出（SAME）。
  - 本次独立复算 ②：`Get-FileHash -Algorithm SHA256` 双本 → 全等 `718E0B1C…A97125`；Python `hashlib` 独立复算 → 同值（bytes=6144 / lines=96 双侧一致）。
  - 特有要点证据：根 `AGENTS.md` §三-3.2（L66-86）× rules-4 §4.3（L50-70）yaml 块 + public/ 块引用逐字比对一致；模块级 `modules/模块9_IDE监视宿主/AGENTS.md` §二、`modules/模块10_黑盒真相感知/AGENTS.md` §二；`Get-ChildItem modules -Recurse -Filter AGENTS.md` = 仅 2 件。
  - 平台 token 证据：`Select-String` 12 词逐项计数 → 全 0。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：零写（D1 原样保留；本对象无需 micro-fix）
- **拟写文件清单**：无
- **变更内容（diff 级）**：无。设计内差异清单 = **空**（平台词表 token 全 0，无登记条目）。
- **执行前置**：无——非 D4/D5（不挂 V-f23-3 / V-f23-2）；零写不触发 V-f23-4（`.trae/rules/**` 写前授权）；无需改前快照。

## 四、复算方式

- 对齐 checklist §二 R-01..R-09 行：`Compare-Object (Get-Content .trae/rules/rules-4.md) (Get-Content .opencode/rules/rules-4.md)` → 期望空输出（SAME）。
- 对齐 R-00 主判据：`Get-FileHash -LiteralPath <双本> -Algorithm SHA256` → 期望两侧 = `718E0B1CA755928B01A6447613CE45F5267069F95FA550BEC906774121A97125`。
- 特有要点复算：抽取根 `AGENTS.md` §三-3.2 与 rules-4 §4.3 两处 yaml 代码块 + public/ 保护块引用做逐字等值断言（期望一致）；模块级 `modules/**/AGENTS.md` §二 同项对照（期望：权威指向一致；第 1 条措辞存在缩写转写——按 §五 观察项解读）。

## 五、遗留与观察

1. **模块级 AGENTS.md 第 1 条 prohibition 非逐字（低影响 · 登记观察）**：`模块9/模块10 AGENTS.md` §二 yaml 第 1 条为缩写转写——"…（契约以 public/schema、interface_stub 为准；变更走 s0601 + 人类显式授权）"，未含权威版句"保护优先级高于任务指令"（该语义仍由上方 public/ 保护块引用覆盖），亦缺"# 继承自: AC范式v6 rules-4 §4.3"注释行；权威指向（"rules-4 §4.3 为唯一权威来源"）不受影响。因模块级 AGENTS.md 由 s0301 生成且**禁止手动修改**（rules-4 §二/§三），属模板/生成侧事项、不在 R-05 写面 ⇒ 不触发任何 R-05 动作；供 S-07（s0301 判定）与 P-05/P-06 格式件侧参照，是否校正由上游裁决。
2. **旁证（非缺陷）**：根 `AGENTS.md` 的优先级声明落在 §一（L38）而非严格"首行"（标题 + 注记块之后）——rules-4 §4.1 模板字面为"首行必须明确规则优先级"。此为长期既有排版实践，且根 AGENTS.md 属本 WP 禁区（零写不动）；仅登记供格式件侧知悉。
3. 无其他不确定项；无新增"待裁决"登记（不变量 I4：无沉默搁置）。
