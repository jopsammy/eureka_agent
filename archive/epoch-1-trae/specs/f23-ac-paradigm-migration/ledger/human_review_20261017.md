# f23 · E5c 审查响应（人类 7 条 · 2026-10-17）

> 状态：方案定稿（裁决已获）→ 执行中。快照 = `test_reports/f23/snapshots/E5c_pre/`（批内同建，按域分档 `A_rules/` `B_skills_s/` `C_skills_gxm/`）。

## 裁决与处置总表

| # | 人类问题 | 裁决（2026-10-17） | 处置 |
|---|---|---|---|
| 1 | rules-1/3/4 旧编码 skill 残留 | 诊断=混合（s0101/2/3 未迁件缺标注；s0201/s0301 更新遗漏；表 B 暂名缺标）| 表 A 直书化（未迁件标「未迁·预留 S0-/S1-」；已融合件改 G1/G2/直书能力承载）；rules-3 §七→G1；rules-4 §六→G2；表 B 加「暂名·未落地」注 |
| 2 | Homura「本代理不承载其方法内容」句 | 按推荐：删句 | 删（前句「执行侧由点名 skill 承担——与……不重复」已表意） |
| 3 | S3 与规划链件（kongming-spec-forge）重合 | 按推荐：加「独立调用面」定位句（不引未落地件名） | S3 description/作用补定位句 |
| 4 | S4 存在性 | **B 吸收删件** | S4 残余行为面逐项对照归 rules（对照表必出）；无承载项最小补句；S4 归档 `.eureka/archive/skills/`（sha256）；活性引用清零 |
| 5 | skills 声明元污染 | 微修；「历史声明与性能无关」理解确认（HISTORY 册/材料引用/领域词/维护代码不动） | S5/S4/S2 等活性声明面迁移痕迹直书化 |
| 6 | S5 无一般性 ref | 补 ref；**人类补充：充分参考本项目 eureka 工程过程的思想——不是照搬，但本工程实践思想与范例值得参考** | 新建 `references/`（布局手法 + 前端实例细则；逐段标「参考思路·不得搬运」）；外指针双写化（自含+本工程实例） |
| 7 | `.trae/` 等旧体系路径声明残留 | **同批全修**（skills + rules-5/7） | 泛化策略：语义优先+本工程现态示例；保留类：HISTORY 册/M4-05 材料/X1 scripts |

## 批划分（域不相交，并行）

- **批 A（rules 系 + S4 吸收）**：rules-1（表 A/B）、rules-3 §七、rules-4 §六、rules-5/7 泛化、rules-6 §八 更新、S4 归档+引用清零。
- **批 B（S 系 skills + Homura）**：S2 元污染、S3 定位句、S5 元污染+补 ref（深度活）、S7×2 路径泛化、Homura 删句。
- **批 C（G/X/M 系）**：G1 卡、X2、M4（03 泛化 / 05 保留）、X1（定位句+正本引用泛化 / scripts+HISTORY 保留）。

## 复检判据（批后统一）

① `.eureka/{rules,agents,skills,README.md}` 内 `s\d{4}` 旧码=0（豁免：HISTORY/ledger 历史留痕、references 材料与原文保真样本〔如 G2 生成戳记实例〕、scripts 维护面、归档登记实名〔README 归档清单行〕、X2 材料例示）；② `S4-safe-file-writing` 活性引用=0（archive 内存档件除外）；③ `.trae/` 残留仅保留类；④ 引用完整性（新名一致）；⑤ GN-004 复审。

## 回滚

逐批文件级快照恢复；S4 归档回滚 = 从 `.eureka/archive/skills/S4-safe-file-writing/` 复制回 `.eureka/skills/`。

## 执行记录（2026-10-17）

- **批 A 完成**（`ses_eb73bcc35ffe7GdNN51t0aiDuV`）：rules-1 表 A/B 直书化 / rules-3 §七→G1 / rules-4 §六→G2 / rules-6 §八 改写 / rules-5·7 泛化；**S4 吸收对照表逐项出**（19 行映射——落盘 `A_rules/s4_absorption_map.md`）；**无承载项补句 1 处**（rules-0 §四-7.2「授权与高危面注」——授权不替代闸门明文 + 入口文件高危面）；S4 归档 sha256 `34d0a5b4…`（原样核验）。证据 = `snapshots/E5c_pre/A_rules/`。
- **批 B 完成**（`ses_eb73bc4f9ffe2QYbfGrnOwoOUW`）：S2/S3/S5/S7×2 + Homura 删句；**S5 新 ref 两册**（`多证据源布局手法.md` 232 行 + `前端实例章-三重闸门细则.md` 127 行；「参考思路·不得搬运」29 处；外指针双写化）。
- **批 C 完成**（`ses_eb73bc048ffeYaftcbr6L7ZTRm`）：G1/X2/M4/X1 泛化（8 文件 18 处）；保留类清单（HISTORY 册 / M4-05 材料 / X1 scripts / 领域词）；活性面 `.trae/` 残留全为「语义+现态示例」。
- **收口完成**（主线程）：`.eureka/README.md` 净化重写（过程态迁 HISTORY；快照 `D_readme/`，改前 sha256 `E3517D4E…`）；G2 两参考件残点修（`S4-safe-file-writing` 引用→rules-0 §四-7.2；「s0301 谱系」→本手册点名链）；S3 残点修（`s402` 旧码去除 / 解锁注记直书化 / 三处 `AGENTS.md §4.16` 双写化）；HISTORY §五 补 E5c 批登记（含 README 迁出与 D3 失效登记）。
- **批后统一复检**：`.eureka/{rules,agents,skills,README.md}` 旧码=0（豁免：HISTORY/ledger/材料/scripts）；`S4-safe-file-writing` 活性引用=0（rules-1 退役指路与 HISTORY 记载为语义性登记）；`.trae/` 残留=仅「语义+现态示例」类。
- **GN-004 复审**：已执行（警示放行 → 处置 → 小复审**通过**；见下行）。
- **残留登记（呈人类/下批）**：G2 `模板宏骨架卡.md` 已有卡内引用更新；X2 references `s` 码 ×13（材料面豁免——批 C 判定）；M4 04「解锁」环境事实句（低风险）；S2/S7 投影标注句等语义性登记（非活性引用）。
- **GN-004 复审（2026-10-17）= 警示放行（无 [SOFT_BLOCK]）**（`ses_eb726fbbfffe8q7Hojtm29ZAfR`）：观察项处置——**O1**（M4 `01_protocol.md` L184 活性引用）已修（→写前闸门·rules-0 §四-7.2）；**O2**（吸收对照表落盘）= 已落 `A_rules/s4_absorption_map.md` + HISTORY 指针修正 + 本档计数更正（19 行）；**O3**（件数）已修（README/HISTORY 均 13 件）；**O4/O5** 口径补全（豁免枚票据下）；**O6**（G2 三查清单案例出处标注）保留登记（下批可泛化）；**O8** 笔误订正（原「S3 L8」→ S2/S7 投影标注句）；O7 接受类无需动作。
