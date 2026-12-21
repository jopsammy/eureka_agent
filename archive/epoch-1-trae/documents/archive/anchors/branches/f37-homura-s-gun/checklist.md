# f37 · Homura-s-gun System · 证据面（checklist.md）

> **状态：设计对齐 v1 + W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过；**2026-11-01 风格批准冻结 + legacy 86 文档化 86/86；C-HSG-20/21 追加；H-14a 盘点完成、H-14b/c/d/e/f 未启动**；F37 未最终闭合。**
> 本文件是判据 ↔ 证据双向覆盖表；每条判据至少一条证据；未映射测试不得合入；红先证 + 器械自检全案强制。

---

## 〇、三段交接

### (1) 工程过程

1. 从 spec §十一 C-HSG-1~21 反推通道 A / 通道 B 用例（20/21 为 2026-11-01 追加）。
2. 按“每边界契约最低层钉一次 + 每用户可见流程一条黄金路径 + 每类故障一个注入用例”铺测试。
3. 为每案设计红先证与器械自检；缺一即「当前不可判定」。
4. 设计 GN-004 / 人类门、证据路径、三值状态、停止条件。

### (2) 交接状态

- 设计对齐；**W1 用例已执行并落盘**（H-00/H-01/H-04/H-05），G-HSG-W1 复审 P0/P1=0 → W1 闭合（CAUTION-PASS 级）。
- **W2/W3/W4 已闭合（CAUTION-PASS）**；**W5 机器闭环（G-HSG-W5 r2 P0=0、P1=0）**；**G-HSG-2 T3 接受（警示放行；r3 P0=0、P1=0）**：H-10/H-11/H-12；C-HSG 最终闭合仍待人类签收。

### (3) 最终结果

- 判据/用例/证据路径/三值/门；W1 证据已落盘并闭合（CAUTION-PASS 级）；W2/W3 与 F37 未闭合。

---

## 一、闭合判据 ↔ 证据（双向覆盖）

| 判据 | 内容 | 通道 A | 通道 B | 证据路径 | owner | 当前 |
|---|---|---|---|---|---|---|
| **C-HSG-1** | 四锚 + 价值意图 + 架构经 GN-004 + 人类批准 | — | — | 本目录 + GN 记录 | GL-0 | 部分（G-HSG-0 r4 + H1 已批准；G-HSG-2 T3 r3 接受；H2 最终签收未发生） |
| **C-HSG-2** | 文档级声明块 schema（草案 + 正反 fixture；正式落位由 CH-HSG-2，未批则明示后延） | A-C1-01/02 | — | `test_reports/f37/hsg/h01/**` + `ch2/**` | H-01 | 通过（4/4 + 22/22；W1 闭合）；public 落位未执行（CH-HSG-2） |
| **C-HSG-3** | 校验器 8 规则 / 批量 / <100ms / 必终止 / 精确 pointer | A-C2-01~06 | B-C2-01 | `test_reports/f37/hsg/h02/**` | H-02 | 证据具备（L-01~L-08；4 文件批；p95 in-process <100ms；红先证；legacy 0 violations）；**W2 已闭合，C-HSG-3 待最终签收** |
| **C-HSG-4** | Homura 11 条 + 写后校验 + 补写责任 + 治理族工具能力恢复 | A-C3-01~03 | B-C3-01 | `test_reports/f37/hsg/h03a/**` + `h03b/**` | H-03a/H-03b | 通过（11/11 + 三族 9/9/9、82/0）；P2 残余（四层/§6.3/写后闭环）随 T3/H-11 |
| **C-HSG-5** | scope 注册表 + 跨 scope 覆盖 | A-C4-01/02 | — | `test_reports/f37/hsg/h04/**` | H-04 | 证据具备（28/28 + 13/13；模板 asserted_at 对齐；W1 闭合 CAUTION-PASS；**C-HSG-5 待最终签收**） |
| **C-HSG-6** | legacy 86 分类守恒 + 人类复核 | A-C5-01/02 | B-C5-01 | `test_reports/f37/hsg/h05/**` | H-05 | 分类守恒 62/12/12=86；legacy 草案已合法化（86 claims、0 violations）；W1 闭合 CAUTION-PASS；**人类复核未发生，C-HSG-6 未闭合** |
| **C-HSG-7** | 真相模型：L0 唯一权威；无自指；claim≠fact | A-C6-01/02 | B-C6-01 | `test_reports/f37/hsg/h06/**` + `h07/**` | H-06/H-07 | H-06 证据具备（L0–L3；L2/L3 提案）；H-07 证据具备（106/106 + h07b PASS；可判闭合 CAUTION-PASS）；**C-HSG-7 待最终签收** |
| **C-HSG-8** | 星座折叠：O(1) 卡、关键簇保留、无静默截断 | A-C7-01/02 | B-C7-01 | `test_reports/f37/hsg/h08/**` | H-08 | 证据具备（131/131；fold 60/60；关键簇/预算/authority gate）；W4 已闭合；**待最终签收** |
| **C-HSG-9** | signal push/pull 自描述 + 四视图 API + 边界推送 | A-C8-01~03 | B-C8-01 | `test_reports/f37/hsg/h09/**` | H-09 | 证据具备（119/119；push 4 边界；pull 5 视图；meaning/action；2520 组合 0 例外）；W4 已闭合；**待最终签收** |
| **C-HSG-10** | UI 宝石星座 + 四视图 + 语义缩放 | A-C9-01 | B-C9-01 | `test_reports/f37/hsg/h10/**` + `h13/**` | H-10/H-13 | 未闭合（W6/H-13 产品库+全局入口+真实快照已叶级完成；待主线程重启 dev 后人类观感/产品 live） |
| **C-HSG-11** | 通道 A/B + 红先证 + 器械自检 | 全部 | 全部 | `test_reports/f37/hsg/h11/**` | H-11 | 通过（A 67/67 + 2 declared-only；B 22/22；红先证/自检成立；W5 机器闭环）；**T3 待签收** |
| **C-HSG-12** | GN-004 T3 + 人类签收 + 迁移/回滚演练 | — | B-C10-01 | `test_reports/f37/hsg/h12/**` | H-12 | 未闭合（T3/人类签收/真实迁移窗口未执行；dry-run 已证可恢复） |
| **C-HSG-13** | 信任锚：能力令牌/回滚纪元/证据依赖失效 | A-C6-03/05 | B-C6-01 | `test_reports/f37/hsg/h07/**` | H-07 | 证据具备（令牌 14/14、回滚 8/8、valid_until 24/24）；H-07 可判闭合 CAUTION-PASS；**待最终签收** |
| **C-HSG-14** | 结构：Merkle 包含证明 / refines roll-up / 范围偏序 | A-C6-04 | — | `test_reports/f37/hsg/h07/**` | H-07 | 证据具备（Merkle/范围偏序；范围偏序不写 registry）；**待最终签收** |
| **C-HSG-15** | 提取 L2/L3 永不产生 SUPPORTED | A-C1-03 | — | `test_reports/f37/hsg/h06/**` | H-06 | 证据具备（L2/L3 `proposal_only`；SUPPORTED 机判 []；未知 scope 不影响闭合）；**W2 已闭合，C-HSG-15 待最终签收** |
| **C-HSG-16** | push 四类边界确实发生；零上下文可行动 | A-C8-03 | B-C8-02 | `test_reports/f37/hsg/h09/**` + `.../mdlt_20261103/**` + `.../s5_wiring/**` | H-09 | 库级 + live 已执行；**2026-11-04 S5 模块0 四边界已接线（12/12 + 红先证 + 器械自检）；cherry 未写**；见 §九 + §十 |
| **C-HSG-17** | 迁移 940/995/20/6,480 只读归因；写侧 CH 未批不宣称治愈 | A-C5-03 | B-C5-01 | `test_reports/f37/hsg/h05/**` | H-05 | 通过（只读归因 940=205/394/1/340；1,032=995+37；6,498=6,486+12）；**940/995 未治愈**；写侧 CH 未批 |
| **C-HSG-18** | 模块13 已登记到工程目录拓扑 | A-C0-01 | — | `test_reports/f37/hsg/h00/**` | H-00 | 已登记（总数 15 / 未登记 0；W1 已闭合 CAUTION-PASS；**C-HSG-18 待最终签收**） |
| **C-HSG-19** | 档 A 单 scope 直出卡（不依赖 notary/fold） | A-C8-04 | — | `test_reports/f37/hsg/h03b/**` | H-03b | 证据具备（meaning/action；notary/fold=false）；W3 已闭合；**C-HSG-19 待最终签收** |
| **C-HSG-20** | UI 风格批准/冻结 + 86 独立锚点文档 + 文档直达 | 视觉/交互验证 | 人类观感 | `samples/frozen_new_standard_v2/**` + `new_standard/documents/**` + `verify_new_standard_v2/**` | H-13/GL-0 | 风格已批准冻结；86 文档 H-01/H-02 86/86；v2 样张 140/140；**F37 终态仍未闭合** |
| **C-HSG-21** | H-14 真实 `.trae` 48 task 锚点整体映射 + 真实实践 UI | 进行中（H-14a） | 待执行 | `test_reports/f37/hsg/h14/**` | H-14 | **H-14a 盘点完成 48/48**；四锚完整 16/48；可映射 43（closure 30/evidence 13）/unmappable 5；H-14b/c/d/e/f 未启动；不得把 1,619 documents 全量硬塞为 claim |

---

## 二、通道 A（机械化，受控环境）

### A-C0 拓扑登记

| ID | 用例 | 判据 | 红先证 | 自检 |
|---|---|---|---|---|
| A-C0-01 | 模块13 登记 | 所有权/依赖/启用齐全 | 删除行 → 必红 | 拓扑档解析 |

### A-C1 声明块 schema

| ID | 用例 | 判据 | 红先证（必败） | 器械自检 |
|---|---|---|---|---|
| A-C1-01 | 合法声明块双通过 | schema + 必填 + 枚举 | 删字段/错类型 → 拒绝 | 文件存在；解析成功 |
| A-C1-02 | 非法声明块双拒绝 | 缺 scope/authority/evidence | 改合法值 → 必红 | 规则命中可复算 |
| A-C1-03 | L2/L3 提案 | 永不产生 SUPPORTED | 改成 confirmed → 必红 | provenance 标记 |

### A-C2 校验器

| ID | 用例 | 判据 | 红先证 | 自检 |
|---|---|---|---|---|
| A-C2-01 | L-01~L-08 逐条 | 每条非法 fixture 精确 rule+pointer | 改合法 → 必红 | fixture 计数 |
| A-C2-02 | 批量 4 条同夹 | 一次返回 4 条结果 | 少一条 → 必红 | 批大小 |
| A-C2-03 | 性能 <100ms/批 | 实测 p95 | 注入慢分支 → 超时 | 计时 |
| A-C2-04 | 必终止 | 畸形输入/超大批 | 死循环 fixture 超时 | watchdog |
| A-C2-05 | 输出稳定 | 同输入同输出 | 改顺序 → 不一致 | 双跑对比 |
| A-C2-06 | L-04 闭合权威 | `rule_engine`/`system_auto` 闭合必拒 | 放行 → 必红 | 权威枚举 |

### A-C3 Homura

| ID | 用例 | 判据 | 红先证 | 自检 |
|---|---|---|---|---|
| A-C3-01 | 非法写入被拒绝 | block → 回滚/隔离 | 放行 → 必红 | 文件未变 |
| A-C3-02 | agent 起草 → Homura 修正 | 正式化前后差异可追 | 跳过审 → 必红 | 审记录 |
| A-C3-03 | 治理族工具能力 | 三族工具齐全（Write/exec/时间）；validator 可执行；非法锚点被拒 | 缺工具 → 必红 | config/工具日志 |

### A-C4 Scope

| ID | 用例 | 判据 | 红先证 | 自检 |
|---|---|---|---|---|
| A-C4-01 | 注册表命中 | 合法 scope 通过 | 未知 scope → 拒绝 | 注册表加载 |
| A-C4-02 | 跨 scope claim | 覆盖合法 | 非法覆盖 → 拒绝 | 覆盖表 |

### A-C5 Legacy

| ID | 用例 | 判据 | 红先证 | 自检 |
|---|---|---|---|---|
| A-C5-01 | 86 互斥三桶守恒 | 62 placeholder + 12 unbacked + 12 legacy_open(8+4) = 86；并与 status 74/8/4 相容 | 改一类 → 总数不符 | 分类表复算 |
| A-C5-02 | 不写账本/不删文件 | 指纹不变 | 写入 → 指纹变 | 前后哈希 |
| A-C5-03 | 迁移只读归因 | 940=205/394/1/340；995/1,032/20/6,480 有分类；写侧 CH 未批不宣称治愈 | 宣称治愈 → 必红 | 报告/契约状态 |

### A-C6 真相/自指

| ID | 用例 | 判据 | 红先证 | 自检 |
|---|---|---|---|---|
| A-C6-01 | 自注记不计 support | origin=b7 排除 | 计入 → 必红 | 注入自注记 |
| A-C6-02 | claim≠fact | 锚点变更不改投影事实 | 直接改投影 → 必红 | 状态快照 |
| A-C6-03 | 回滚纪元 | 新 generation + supersedes；依赖 claim 变 UNKNOWN | 只改排名 → 必红 | 事件/状态 |
| A-C6-04 | 结构证明 | Merkle 包含证明/refines roll-up/范围偏序 | 错根 → 必红 | 证明校验 |
| A-C6-05 | 能力令牌 | 委托/撤销/quorum 生效；越权被拒 | 跳过 quorum → 必红 | 令牌日志 |

### A-C7 折叠

| ID | 用例 | 判据 | 红先证 | 自检 |
|---|---|---|---|---|
| A-C7-01 | 簇键确定 | 簇数 = 簇键全集（由 scope×claim_type 推导） | 错键 → 簇数异常 | 簇表 |
| A-C7-02 | 关键簇不丢/超预算明说 | 卡含关键簇 + “还有 K” | 静默截断 → 必红 | 卡解析 |

### A-C8 信号 API

| ID | 用例 | 判据 | 红先证 | 自检 |
|---|---|---|---|---|
| A-C8-01 | push 自描述 | 每非 OK 有 meaning/action；模板生成非自由散文 | 去掉/自由散文 → 必红 | 卡解析 |
| A-C8-02 | pull 五视图 | kind/depth 正确 | 错 kind → 必红 | API 调用 |
| A-C8-03 | 边界推送 | 会话开始/恢复/闭合前/高风险前各触发一次 | 漏一次 → 必红 | 事件时序 |
| A-C8-04 | 档 A 直出卡 | 写后返回单 scope 卡；含 meaning/action；不依赖 notary/fold | 去掉卡 → 必红 | 工具输出 |

### A-C9 UI

| ID | 用例 | 判据 | 红先证 | 自检 |
|---|---|---|---|---|
| A-C9-01 | 默认星座 + 四视图 | 切换/缩放/下钻 | 铺平 → 必红 | DOM/截图 |

---

## 三、通道 B（机械活测 MDLT）

| ID | 触发路径（脚本/资产） | 机判判据 | 陷阱规避 | 红先证（必败） | 器械自检 | 环境/证据 |
|---|---|---|---|---|---|---|
| B-C2-01 | temp 文档 + `anchor_validate` 工具 | 返回精确 rule+pointer；Homura 拒绝 | 不碰共享面；只在 temp | 合法块必须通过 | 校验器调用日志 + 路径 | temp |
| B-C3-01 | temp 文档 agent 起草 + Homura 写锚点（完整工具）+ validator | 正式化链事件/文件完整 | 不碰共享面 | 跳过 Homura → 非法 | 工具/写事件日志 | temp |
| B-C5-01 | 只读副本 + 分类脚本 | 62/12/12 = 86；与 status 74/8/4 相容 | 不写 `.anchors` | 改一类 → 总数不符 | 源文件哈希不变 | 只读 |
| B-C6-01 | temp 账本注入自注记 | support 不计；信号不假绿 | 独立 temp 账本 | 计入 → 假绿 | 注入可见 | temp |
| B-C7-01 | temp 生成大量锚点 | 卡有界；关键簇在 | 不碰共享面 | 截断关键簇 → 必败 | 卡解析 | temp |
| B-C8-01 | API 调用（scope/depth） | 5 kind/depth 精确 | 不绕权限 | 错 kind → 必败 | API 日志 | SI |
| B-C8-02 | 零上下文模型读卡 | 输出必须含 action 动词 + 目标 id；缺失即败 | 不用 Eureka 词汇 | 去掉 meaning/action → 必败 | 模型输出记录 | 离线 |
| B-C9-01 | SI 私面 dev UI | 默认星座（cluster 类）+ 4 tabs + 缩放；目标锚点 `querySelector` 命中数 >0 | 不碰共享 8770 | 平铺列表 → 必败 | 截图 + DOM | SI |
| B-C10-01 | temp/SI 迁移/回滚 | 账本只追加；可恢复 | 不碰共享面 | 重写账本 → 必败 | 前后哈希 | SI/temp |

---

## 四、GN-004 / 人类门

| 门 | 时点 | 内容 |
|---|---|---|
| G-HSG-0 | W0 | 四锚设计审查（价值/架构/写面/边界/风险） |
| G-HSG-W1 | W1 后 | W1 聚焦审查 + P1 清障复审 → **W1 闭合（CAUTION-PASS，P0=0、P1=0）**；`ses_e75cc75d8ffeSn6oazaLmQ1y1p` |
| G-HSG-W2 | W2 后 | P2 清障 + H-02/H-06 审查 + P1 修复复审 → **W2 闭合（CAUTION-PASS，P0=0、P1=0）**；`ses_e7530160dffev3yebArrVRqZDH` |
| G-HSG-1 | W3 后 | 声明/校验/Homura 规则审查 |
| G-HSG-W5 | W5 后 | H-10/H-11 UI/双通道审查 → **W5 机器闭环（CAUTION-PASS，r2 P0=0、P1=0）**；`ses_e737801bbffeZZOFa2S9StcNf9` |
| G-HSG-2 | W5 | 收口 T3：全证据 + 迁移 + 三值 → **T3 接受（警示放行；r3 P0=0、P1=0、P2=7）**；`ses_e734bc5eeffe0V0OkBTnhh4Dk1` |
| 人类门 H1 | W0 后 | 批准设计 + 进入实现 |
| 人类门 H2 | W5 | 迁移分类表批准 + 最终签收 |

---

## 五、三值状态

| 项 | 当前 | 说明 |
|---|---|---|
| 四锚 | **未闭合** | 待 GN-004 + 人类 |
| 设计对齐 | **已闭合（讨论收敛）** | 2026-10-30 |
| 实现 | **W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；F37 未最终闭合** | W1：H-00/H-01/H-04/H-05；W2：P2 + H-02/H-06；W3：H-03a/H-03b/H-07a/H-07b；W4：H-08/H-09；W5：H-10/H-11/H-12 |
| legacy 迁移 | **只读分类完成；迁移/封存未启动** | 62/12/12=86；人类复核与人类窗口未发生 |
| B7 | **未闭合** | 旧门不足以证明“说对了” |
| R9 | **L2-LIVE 暂停** | 不代闭合 |

---

## 六、停止条件

1. 单次测试/复跑 >5min（未获豁免）。
2. 无界循环 / 无 deadline / 可见窗。
3. `avail <6144MB` 或单进程 RSS >1GB。
4. 双写/双活/账本指纹异常。
5. 契约未批先改 `public/` / 规则 / 锚点。
6. live 窗口内产品写面变动 / HMR / 重启。
7. 红先证失败或器械自检不成立 → 当前不可判定。
8. 校验器自身死循环/超时 → 停手修夹具。

---

## 七、修订记录（append-only）

- **v1（2026-10-30）**：Homura-s-gun System 证据面首版。C-HSG-1~19、通道 A/B、GN-004/人类门、三值、停止条件。**未执行、未宣称闭合。**

---

## 八、C-HSG-21 / CP-F37-SYS 落裁后登记（2026-11-02，append-only）

> 本节为 §三 检查项的**落裁后追加**，不修改 C-HSG-21 原登记行。

### 8.1 人类裁决（逐字）

> **「D4=A：R-1/R-2 终态处置视同 closure 并补口径说明；R-3 authority 接受文件级」**（2026-11-02）

- [x] 裁决已落 `h14/d/REPORT.md §五·§九`（逐字引用 + 口径说明）
- [x] 裁决已落 CP 输入 `h14/e/checkpoint/{machine_inputs.json,CP-F37-SYS.md}`
- [x] 裁决已落 f37 四锚（tasks §十八 / spec §十六 / topology §十五 / 本节）
- [x] 物证零改动：44 篇 claim 数值与 closure 计数 30/13/1 不变（复算确认）

### 8.2 CP-F37-SYS 检查项

- [x] 44 文档（30 closure + 13 evidence + 1 deferred）—— 实测 44 / 30 / 13 / 1
- [x] H-01 violations = 0（draft 夹具）—— 实测 0（44 files）
- [x] H-02 violations = 0 —— 实测 0（44 files / 44 claims / 140 次哈希重算）
- [x] coverage ≥43/44 且每 family ≥1 —— 实测 44/44（state 36 / craft 5 / structural 3）
- [x] 0 伪 SUPPORTED —— 实测 0
- [x] 0 伪造 authority —— 实测 0（含文件级标记检查）
- [x] fold == replay —— 口径 A / B 均 true（44 叶，I6 违规 0）
- [x] 反事实红先证 —— 6 组（伪 authority / 无依据 closure / legacy 冒充 / 计数篡改 / 正文变异 / 证据哈希变异）全部判红
- [x] 器械自检 —— 44 读入 / 44 block / 140 refs / fold 2 次 / DOM claim 命中 44
- [x] as-of 记录 —— `2026-11-02T20:13:46+08:00`（复算 `h14/d/recheck_after_ruling.json`）
- [x] 语义面三值 —— **已裁（文件级依据）**（原「当前不可判定」已由 D4=A 解除）
- [ ] **H-14f 人类审阅** —— **未发生**（入口 `h14/f/REVIEW_PACKAGE.md`；人类填写判定）

### 8.3 判词与边界

- **CP-F37-SYS = 绿**（机器 15/15 + 语义已裁）。
- 引用边界：①0 violations 仅对 **H-01 draft** 成立（CH-HSG-2 未落 `public/`）；②as-of 绑定，证据漂移需分发前复跑；③**H-14f 未审** → **H-14 未闭合、F37 未最终闭合**，不得以 UI 完成代替系统正确。

---

## 九、f37 MDLT 补齐批（2026-11-04，append-only）

> 触发：人类 2026-11-03「f37 若过饱和机械化与 MDLT 未都通过，就做干净；若只剩人类座签，登记到集中活测表」。
> 证据总入口 = `test_reports/f37/hsg/mdlt_20261103/README.md`；装置 = dev-25（offset 25，vite 5198 / cdp 9358 / api 23358）；共享核 4096(25096) / 桥 8770(14112) attach 只读，未重启；人类 Cherry 23333 未启动。

### 9.1 H-13d live（真实产品回合）= 已闭合（机器面）

- 注入：原生 textarea setter + input + Enter；`valueLen=245`，注入回读含 nonce。
- 真实回合：`session_messages_sent=1`、`product_turns_run=1`；核侧 user message 含 nonce，assistant 消息非空，`read` 工具命中 `probe_input.txt`。
- H-13d 判据：回合后 HSG overlay 仍 `source=archive`、**86 anchors / 1 cluster / 87 nodes**；五视图 **87/88/173/87/88**；`.anchors` / `public` / `ui dist` / `live snapshot` 前后不变。
- 证据：`h13d_live.json`、`shots/h13d-live-*.png`。

### 9.2 C-HSG-16 live（真实锚点登记 → HSG 信号链 → 零上下文行动）

| 子项 | 三值 | 证据 |
|---|---|---|
| S1 真实锚点登记 | **已闭合** | 当前 `.anchors` **92**（86 legacy + 6 新 handover）；legacy 三桶 **62/12/12=86**；status **74/8/4**；真实账本 10,357 行 |
| S2 真实信号链四边界 | **已闭合** | 当前 `.anchors` 上 `push` 四边界各 1 次（`session_start` / `session_resume` / `pre_closure` / `pre_high_risk`），卡均含 `meaning/action`（活跃集空 → 单行 OK） |
| S3 非 OK 卡 | **已闭合** | 真实锚点内容 + temp active closure 投影（不写 `.anchors`）；四边界均 non-OK、items 含 `f37/b7::closure`、meaning/action 齐全 |
| S4 零上下文模型据卡行动 | **已闭合** | product `task` → `general` 子代理（无 Eureka system prompt，child `ses_e5d3f0267ffecM4hXuRSdSTFE1`）；输出「补齐 f37/b7::closure」= 动作动词 + 目标 id |
| S5 产品四边界自动触发 | **模块0 已接线（2026-11-04）；cherry 未写** | `s5_wiring/mechanism.json`：12/12 pytest；四边界自动触发；生产调用方 1（`u0_hsg_signal.py`）。§九.2 历史扫描已由 §十更新 |

### 9.3 H-11 B 升级

原 H-11 B 为本地静态 harness（DECL-B1 明确真实会话未接线）。本批以 **H-13d 真实产品回合** + **C-HSG-16 真实注册/信号链/零上下文子代理** 取代其作为唯一证据；本地 harness 不再是 f37 MDLT 的唯一来源。

### 9.4 红先证 / 器械自检

- 红先证：**10/10 RED 真抛 `AssertionError` + 10/10 GREEN**（`red_first_selfcheck.json`）。
- 器械自检：注入回读、DOM 锚点（86/87/五视图）、核侧检索（user+assistant+read）、端口 owner 稳定、受保护面不变 → `selfcheck.ok=true`。

### 9.5 边界与漂移

- **as-of 漂移（如实登记）**：H-13c producer 期望 86，当前 `.anchors` 已 92 → `load_inputs()` 正确 fail-closed（`ANCHOR_COUNT_MISMATCH`）；H-05 `integrity_before.json` 对当前 legacy 字节另有 8 文件 hash 漂移、draft evidence hash 亦漂移。本批信号链改用当前注册 + 真实生产代码，不伪造 as-of 基线。
- **未闭合（2026-11-04 更新）**：S5 模块0 接线已闭合（§十）；cherry live loader / 冻结样张未写；H-14f 人类审阅；C-HSG-6 人类复核；C-HSG-12 真实迁移窗口；F37 最终闭合。
- **资源**：启动前 12.71GB / 运行最低 10.64GB（≥6144MB）；结束 12.99GB；dev-25 按 PID 精确清理（三端口 closed；4096/8770 owner 不变）。

---

## 十、f37 S5 模块0 四边界接线（2026-11-04，append-only）

> 证据总入口：`test_reports/f37/hsg/s5_wiring/evidence_index.md`。本批**未写 cherry**、未写 `public/`/`.anchors`、未重启共享核 4096 / 桥 8770、未启 dev/live。

### 10.1 证据

| 项 | 结果 | 证据 |
|---|---|---|
| pytest（单元 + 契约 + 真实桥 mocks） | **12/12** | `junit_u0_hsg_signal.xml`、`mechanism.json` |
| 红先证（两跑制） | **6/6 RED 真抛 + 6/6 GREEN** | `redfirst_selfcheck.json` |
| 器械自检 | **instrument_ok=true**（publisher/log/real import/module file/hooks） | 同上 |
| 生产调用方 | **1**（`modules/模块0_核适配层/u0_hsg_signal.py`） | `production_callers.json` |
| 四边界定义 | `session_start` / `session_resume` / `pre_closure` / `pre_high_risk` | `trigger_definition.md` |
| 真实桥集成 | `POST /api/session` → `/api/hsg/signal/log` 含 `session_start` | `mechanism.json` |
| 星座 UI 查证 | **部分** | `test_reports/f37/hsg/ui_audit/REPORT.md` |

### 10.2 三值

- **C-HSG-16 S5 模块0 面 = 已接线（机器面）**；判据子项（四边界发生 + 零上下文可行动）语义不变。
- **cherry 面 = 未写**：E 组只读避让 / A 组集成叶 token / `assets/**` 未列名 → 闸门包，非缺陷。
- **F37 最终闭合 = 未闭合**（H-14f / C-HSG-6 / C-HSG-12 / 人类签收）。
- **live = 未跑**（本批无 live；不冒充 MDLT v2 绿证）。
- **共享桥 8770 未重启**（人类约束）：当前共享桥进程仍跑旧码；新接线在下次受控重启后生效。机器证据来自私有桥 + mock 核，不等于共享桥已加载。
- **GN-004 独立审查未跑**（非 [V]；如交付前要求，另行拉起）。

---

## 十一、HSG 四边界 live + H-13d v2（2026-11-04，append-only）

| 检查项 | 结果 | 证据 |
|---|---|---|
| MDLT v2 前置门 | **全 PASS（未 BLOCKED）** | `hsg_live_v2.json.preflight.checks` |
| 四边界各 ≥1 | **PASS** | `boundary_log_delta` 四条（session_start/resume/pre_closure/pre_high_risk） |
| 卡片 meaning/action | **PASS** | `boundary_cards` 四卡均非空 |
| 真实会话/核事件交叉 | **PASS** | 边界 session_id 在核库存在；H-13d 核 nonce/assistant/read |
| H-13d v2 archive/五视图 | **PASS** | archive 86 / 87·88·173·87·88 |
| 受保护面（本回合） | **PASS** | `protected_delta` 空；public/ui dist/ui snapshot 不变 |
| 红先证 / 器械自检 | **PASS** | 11/11 RED + 11/11 GREEN；instrument_ok=true |
| 星座 UI | **部分** | `ui_check.json`（未写 cherry） |
| 清理/共享面 | **PASS** | `cleanup.json` shared_unchanged=true |

### 11.1 三值
- **四边界 live = 已闭合（机器面）**。
- **H-13d v2 = 已闭合（机器面）**；仅剩人类座签。
- **C-HSG-16 S5 = 已闭合（模块0 机器面）**；cherry 未写。
- **星座 UI = 部分**。
- **F37 最终闭合 = 未闭合**（H-14f / C-HSG-6 / C-HSG-12 / 人类签收）。
- 边界：四卡为 OK 空态；`pre_closure`/`pre_high_risk` 为最小信封触发（observer 校验前，零账本副作用）；`.anchors` 94 vs snapshot 86（漂移如实登记）。

---

## 十二、2026-11-08 W3-H 裁决证据映射（F37-2..F37-8；append-only）

> **性质**：证据面登记。**本批不新增运行期证据、不跑 live、不跑 T3、不写 `.anchors`**。逐项细则见 `ledger/w3h_f37f40_brief.md`。

| ID | 判据 | 独立证据（可独立读取） | 本批判定 |
|---|---|---|---|
| **F37-2** | 86 id 集 + 8 排除 + as-of | `test_reports/f37/hsg/h05/legacy_classification.json`（62/12/12=86；74/8/4）；`legacy-86.anchor.draft.md`（86 claims / 0 violations）；`ledger/s_b1_h14f_package.md §五.3`（as-of 94；2026-11-08 实测 99/13） | 证据具备；**人类复核未发生** |
| **F37-3** | 新 T3（P0/P1/P2）+ 覆盖后续证据 + H2 签收 | 旧 T3 记录 `ses_e734bc5eeffe0V0OkBTnhh4Dk1`；待新 T3：`h12/**` + `live_20261104/**` + `s5_wiring/**` + `ch1/**` + `ch2/**` | **排 W7-1；未执行** |
| **F37-4** | 窗口 apply 记录 + 前后 integrity + 无 rm/mv + 回退预案 | `h05/ARCHIVE_PLAN.md`、`seal_anchors.py`（dry-run 就绪）、`h12/{migration_dryrun,integrity_before,integrity_after}.json` | **只提案；未执行** |
| **F37-5** | 双源登记在案；无删除动作 | CP-F37-SYS §九 残余；`s_b1 §五.3` | 已接受登记；无删除 |
| **F37-6** | 文档同时写「94 裁决基线 / 86 封存对象」；封存对象=86 | `s_b1 §五.3/§六`（94 JSON = 86 legacy + 8 非 legacy，裁决时点）；**本叶只读实测 2026-11-08 = 99 JSON（86+13，+5 漂移）** | **已落口径（双列）+ 漂移登记** |
| **F37-7** | 活跃窗口 + validate + readback/replay + UI 五视图 + 红先证 | 设计：`topology.md §19.2`；执行后证据：窗口文件 + validate + readback + UI + cleanup | **设计就绪；未执行** |
| **F37-8** | `note.md` 存在 + 三段交接 + 补建者登记 + 不以 current-note 替代 | `note.md`（追加前 10350 B，2026-11-07 10:48，S-E1 补建；追加后 mtime 2026-11-08） | **已确认** |

### 12.1 硬闸门（本批）

- [ ] **不跑 live / 不跑 T3 / 不写 `.anchors`**：成立（本批为静态文档/口径）。
- [ ] **不代签 H2 / 不伪造 T3**：成立（F37-3 只排期）。
- [ ] **不把 94 写成封存数**：成立（双列口径）。
- [ ] **不真删 / 不移 / 不覆盖**：成立（F37-4 只提案）。
- [ ] **不改 current-note / public / DECISION_SHEET**：成立。

### 12.2 三值

- **F37-2/5/6/8 = 已落账/已确认**（不等于支线闭合）。
- **F37-3 / F37-4 / F37-7 = 未执行（排期/设计/提案）**。
- **F37 最终闭合 = 未闭合**（H-14f / C-HSG-6 / C-HSG-12 / 人类签收）。

### 12.3 不宣称

分类证据具备 ≠ 人类复核；授权 ≠ 执行；设计 ≠ 真跑；排期 ≠ 完成。**本批未宣称任何支线/基线/S5 闭合。**

---

## 十三、2026-11-19 B1 证据映射（append-only）

> **本条覆盖旧状态（仅追加）**：§十二 为 2026-11-08 W3-H 证据面；2026-11-19 B1 证据按下表登记。**未宣称新的 C-HSG 闭合**；C-HSG-12/21 明确仍未闭合。

### 13.1 C-HSG ↔ B1 证据映射

| 判据 | B1 / v2 证据 | 判定 | 备注 |
|---|---|---|---|
| C-HSG-2（头 schema + 正反 fixture） | `geass_landing/evidence/{landed_green.json,landed_red_first.json}` | 通过（契约级） | green 60/60 + red-first 60/60 全 `AssertionError` |
| C-HSG-3（validator 8 不变量） | `b1/publish/anchor_validate_published.json` | 通过（发布面） | files=44 / claims=44 / **violations=0** / hash_recomputations=184 |
| C-HSG-7（唯一权威 / generation / supersedes） | `b1/publish/B1_PUBLISH_CHECKS.json` + `B1_PUBLISH_REPORT §3` | 通过 | 44/44 `generation=1` / `supersedes=null` |
| C-HSG-13（回滚 / 证据指纹） | `b1/rollback/20261119_pre_publish/**` + `B1_ORACLE_REPIN.json` | 通过（可回滚） | 44 篇完整字节 + `MANIFEST.json` + 3 preimage |
| C-HSG-14（Merkle / 视图 / 范围） | `b1/publish/B1_SNAPSHOT_BEFORE_AFTER.json` | 通过 | root `874ec35b…`→`3af74ba9…`；counts 30/13/1；constellation 46/47 |
| C-HSG-11（通道 A/B + 独立验证） | `b1/publish/independent_review_run.json`（`ses_e0d13aa88ffeJI6B0jG820DjDj`） | 通过（发布面） | 独立脚本 stdlib-only，diff=0 |
| C-HSG-12（GN-004 T3 + 人类签收） | **未发生**：H-14f 未签 | **未闭合** | 不作签收替代 |
| C-HSG-21（H-14 真实锚点） | 44/44 已发布 v2，但 H-14f 未签 | **未闭合** | 发布 ≠ 闭合 |
| C-HSG-16（push 边界） | 本批不接 UI / 未 live | 未执行 | 不伪造 |
| C-HSG-6（legacy 86 分类） | 本批不涉 | 未执行 | 不伪造 |

### 13.2 oracle / selfcheck / 器械自检

- **oracle**：`publish/oracle_repin_proposal.json` → 独立 **APPROVE**（`ORACLE_REPIN_REVIEW.json`）→ 显式 pin `sha256:3af74ba9…039ba`（pin 记录 `sha256:d1992ce4…57ad`）；旧 pin 保留 immutable preimage。
- **`real_snapshot.py --selfcheck`**：exit 0；oracle match / `audit_crosscheck diff=[]` / red-first 9/9 / green。
- **器械自检（红先证）**：B0 6/6 red 有区分力（无效 UTF-8 / U+FFFD / body 漂移 / relation target / relation self / status 字段漂移）；Geass 60/60 red 全 AssertionError；W1 各叶红先证两跑制；B1 独立复核不复用生产链路（不 import producer/core/extractors/views）。

### 13.3 F40 / 唯一入口

- **UI snapshot probe**：**PASS**（run `20261119T084716Z_14880`；页面 200 / snapshot 200 / schema v2 / 44 members / root 匹配；8779 按自身 PID 树清理）。
- **`probe_v3`**：**FAIL 10/463**（run `20261119T084746Z_18628`）——全部为发布前旧预期（relation 0→3、status open→declared、文案 stale）→ 登记 **D-T5 待重基线**；**不判产品红、不改写为 PASS**。
- **B0 red-green**：`b0/adapter_evidence/b0_redgreen/result.json` status=PASS，wall 1.04s / 120s。
- **Geass landed oracle**：run `20261119T035752Z_29084`，`counts={PASS:2, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`。

### 13.4 回滚与未闭合

- 回滚源见 §13.1 / C-HSG-13；**本批未触发回滚**；回滚不触 `public/` / prompt / Cherry / `.eureka/` / `.anchors/`。
- **未闭合**：H-14f 签收、B2/B3、生产 UI、`probe_v3` 重基线、f31 owner、W1 live/model 三方对账（W1 运行期已 post-restart 加载、prompt 运行时 v2 已确认，二者不再是未闭合项）。

## 补正（2026-11-19 post-restart）

> 仅修正 §13.4 中 W1/prompt 陈旧句；§13 的 B1 校验事实（44/44、root、oracle、selfcheck、0 violations）未改。
> 旧→新：W1 `not_loaded` → **运行期已加载**（桥 PID 29264；`anchorD2.prokaryon_tool.enabled=true`、`hsg.leaf_provider=wired`、`hsg.snapshot`/`pending` 200、`injection/segment` 503〔无 index〕）；prompt「未重启」 → **运行时 v2 已确认**（九节）。
> 未改历史段：§12/§13.1 之前各批（`mdlt_20261103` / `s5_wiring`）「共享核 4096 / 桥 8770 未重启」原文保留。
> 残余：W1 live/model 三方对账未跑（不把 not_loaded 改成 live PASS）。
