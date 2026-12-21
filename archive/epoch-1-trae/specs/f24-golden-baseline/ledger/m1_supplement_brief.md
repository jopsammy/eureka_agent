# f24-golden-baseline · GB-M1 补充映射简报（m1_supplement_brief.md）

> **锚位**：GB-M1 补充映射叶（append-only）交接简报。人类 2026-11-07 裁决「全部 S5 支线 + F40 全部纳入」。
> **性质**：**静态登记与建议**。本文件**不宣称 M1 / GB1 / 任何支线闭合**，**不宣称任何产品 PASS**，**不跑 live**。
> **边界**：只追加 `semantic_map.delta.md §九/§十`；不覆写 f24 冻结表（153/136）；不覆写既有 37 条；不写四锚 / current-note / public / 产品码 / 规则 / f24 旧目录。
> **配套**：`semantic_map.delta.md §九（43 条主表）/ §十（7 条在飞回查）`；`test_reports/f24gb/m1/supplement/{audit.py,counts.json,evidence/**}`。

---

## 一、结论摘要

| 项 | 值 |
|---|---:|
| 补充主表条目 | **43** |
| f25 / f26 在飞回查项 | **7**（全部 `待回查`） |
| 登记合计 | **50** |
| 覆盖域 | **14**（f23 / f24 / f24-β / f25 / f26 / f27 / f29 / f30 / f31 / f32 / f33 / f35 / f36 / f40） |
| 状态分布（已实现 / 待实现 / 仅规划） | **30 / 10 / 3** |
| 类型分布（语义 / 动作 / 坑） | **23 / 18 / 2** |
| 通道分布（A / B / A+B） | **14 / 3 / 26** |
| 显式未闭合项 | **32**（逐条登记于 `counts.json.open_items`） |
| 未归因开放项 | **0** |
| f24 主表哈希 | `5D26E63D…C4B0A`（匹配） |
| 既有 37 条口径 | 不变（`M1S-` 前缀不被旧审计解析） |

> **状态口径**：主表三值 = `已实现` / `待实现` / `仅规划`；`待回查` 仅用于 §十 的 f25/f26 在飞项，**不写已实现**，不进入主表状态计数。

---

## 二、域覆盖

| 域 | 条目数 | 状态（已实现/待实现/仅规划） | 代表语义 |
|---|---:|---|---|
| f23 AC 迁移 | 4 | 4 / 0 / 0 | D1-D7 融汇判定、rules 双本、skill 落地、三族 prompt 融汇 |
| f24 双通道基线 | 3 | 3 / 0 / 0 | 153/136 条件闭合口径、局部/全局分工、R-00 基线快照 |
| f24-β 预留冻结 | 1 | 0 / 0 / 1 | 分发前最终复跑与再冻结（不作为功能条目） |
| f25 规划体系 | 6 | 3 / 3 / 0 | K1 skill、K2 四锚模板、K3 三问钩子、K4/K7 按钮、K5/K6 T1、K8 装配 |
| f26 模式启闭 | 5 | 5 / 0 / 0 | madoka 启闭、三档/U7、疯狂档治理权委托、指挥档纪律、误读坑 |
| f27 集群树 | 3 | 0 / 3 / 0 | V10.3 整树可视、点进/真实导航、终止原子记录+零父 user |
| f29 运行时配置 | 3 | 1 / 2 / 0 | .eureka 探测/init/迁移、FC6a/FC6b 热加载、命名打通 |
| f30 品牌表现 | 2 | 1 / 0 / 1 | 品牌身份/i18n canonical、全局视觉收敛 |
| f31 架构审计 | 2 | 2 / 0 / 0 | 六域落位审计、无用功能清点+s0602 |
| f32 规则整改 | 2 | 2 / 0 / 0 | canonical K1-K10、lint/sync/认知探针 |
| f33 技能清收 | 1 | 1 / 0 / 0 | 3 件转化 + B2-B4 切净 |
| f35 音效 | 1 | 0 / 0 / 1 | 关键行为音效清单/触发/开关 |
| f36 核独立 | 2 | 0 / 2 / 0 | 共享核独立看护、D15 端口单源 |
| f40 测试入口 | 8 | 8 / 0 / 0 | 唯一入口、三层墙/六值、10 件证据、审批门、1536 例外、self-test、trial、违规坑 |

---

## 三、F40 独立组（强制组件）

> **定位**：F40 是黄金基线的**内置组件**（唯一入口 + 墙/证据闸门），不是外部工具，也不是 oracle。A/B/RT 的正式执行、复跑、取证、闭合证据全部经 `test_reports/_harness/test_entry_adapter.py`。

| ID | 要点 | 状态 |
|---|---|---|
| M1S-F40-01 | **唯一入口**：禁止直跑 vitest/playwright/probe 产生闭合、委派或审查证据；适配器不产 oracle | 已实现 |
| M1S-F40-02 | **代码级三层墙 + stall + 六值**：case/whole/step/stall；watchdog + time.monotonic；禁 subprocess.run(timeout=) 作唯一墙 | 已实现 |
| M1S-F40-03 | **证据契约 10 件**：run 级 summary + case 级 9 件（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）+ selfcheck/red_first/defects；缺一不得 PASS | 已实现 |
| M1S-F40-04 | **审批门**：>120s≤300s 须 --approved-overrun + ref；>300s 须 --human-approved + ref；缺审批拒绝且不 spawn；参数不替代 >5min 人类跑前授权 | 已实现 |
| M1S-F40-05 | **1536 例外**：默认 1024；仅 cherry renderer-browser/web typecheck 经人类审批可 1536；仍须 avail≥6144；不得再高；不得把 BLOCKED 改写 PASS | 已实现 |
| M1S-F40-06 | **self-test 15/15 PASS**（S1-S12，9.567s，orphans=[]） | 已实现 |
| M1S-F40-07 | **trial 4 case PASS** + GN-004 R1/R1b/R2 CAUTION-PASS（HARD=0 / SOFT=0） | 已实现 |
| M1S-F40-08 | **坑**：绕过唯一入口 / 缺 10 件证据报 PASS / 只校 4 件即 PASS / 按名杀进程 / 无墙或超墙 = P0 | 已实现 |

> **F40 仍不闭合**：全局闭合待主线程 AGENTS 强化后的人类签收；既有脚本迁移另批；适配器永不作为 oracle。

---

## 四、f25 / f26 在飞回查项（全部 `待回查`）

> 按 `coverage_matrix.md §三` 登记；**不改变支线状态**；每波开场与收口各查一次。

| ID | 在飞项 | 状态 | 回查判据 |
|---|---|---|---|
| F26-MAD-01 | 疯狂档 Geass 免裁决机制 | 待回查 | 真实 dev 疯狂档 contract 自动批准并派发 Geass；U1 source=规则引擎+前缀；常规/指挥档不变 |
| F26-MAD-02 | 疯狂档提示词 + G0 角色纪律 | 待回查 | 真实 dev 注入：疯狂档无 question、不暂停；指挥档关键分叉请示；G0 可复核 |
| F26-CMD-01 | 指挥档行为纪律（WP9/f26-C9） | 待回查 | 真实回合中间不请示、关键节点汇报；preset 字段可机械核 |
| F25-PLAN-01 | H3 真实回合 MDLT（通道 B） | 待回查 | 端到端逐环机判 + 墙钟合规 |
| F25-PLAN-02 | C4 规划体系实际拉起 | 待回查 | 真实拉起→产出四锚→T1 审查 |
| F25-PLAN-03 | K6 runtime 自动命名 / 会话命名 | 待回查 | dev/renderer 真命名生效；核/DB/UI 三方一致 |
| F25-PLAN-04 | V4 产品侧规划体系语义冻结 | 待回查 | 人类显式批准 + 四锚/`.eureka` 约定冻结留痕 |

---

## 五、显式未闭合项（32 条，按域归组）

| 组 | 未闭合项摘录 |
|---|---|
| f24 / f24-β | B-07b、G2 UI、P5 R3/R5/R9 残余；108 缺口；65 路径仅 7 有证据；RT 未纳入；F24-β 未启动 |
| f25 | FC10/V4 未闭；K4/K7 通道 B；K6 整体/共享桥新码；FC9/C1；K8 对账 |
| f26 | eureka 独有能力面不可达（WP7 部分）；C7 双通道未全绿；疯狂档/指挥档行为级 live |
| f27 | 生产未改；R1-R5 未启动；CP-V-Design/Value 未闭；live 未执行 |
| f29 | WP4 核侧 mask；WP2 迁移转换执行；WP7/WP8/WP9；CP2/CP3/CP4 |
| f30 | 残余 ⑨ 法律文本 / ⑪ 转 f26 W2；V1-V3 未启动 |
| f31 | 执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 正式替换 |
| f33 | G6 24 件 / D1 / D2 / D7 残余登记（不阻塞闭合） |
| f35 | B0 普查 / 人类确认 / 实现 / 听感验收全未开始 |
| f36 | W6 集成 / W7 收口；C-f36-1 人类批准；共享核/桥重启协同；W6 合规窗口新证据 |
| f40 | 全局闭合待签收；既有脚本未迁移；wall/** 汇总脚本未产；Windows-only / detached 孙进程残余；>5min 人类跑前授权 |

> **未归因开放项 = 0**：每条未闭合项均显式挂在具体条目；无空白、无「待定」、无沉默搁置。

---

## 六、证据与复算

```powershell
# f24 主表哈希（必须等于 5D26E63D…C4B0A；变化即 BLOCKED）
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

# 既有 37 条口径（M1S- 前缀不被旧审计解析；保持不变）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/m1/audit_delta.py `
  --case-id gb-m1-frozen-37 `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f24gb/m1/supplement/evidence/gb_m1_frozen37

# 补充 43 条 + 7 在飞回查（静态审计；正式执行经 F40 适配器）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/m1/supplement/audit.py `
  --case-id gb-m1-supplement-static `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f24gb/m1/supplement/evidence/gb_m1_supplement_r2

# 单条复算
python test_reports/f24gb/m1/supplement/audit.py --id M1S-F40-01
```

**本批正式证据（经 F40 适配器）**：

| run | case | 结果 | 墙钟 |
|---|---|---|---|
| `20261107T001222Z_25388` | `gb-m1-supplement-static` | **PASS**（exit 0） | 0.563s |
| `20261107T001227Z_408` | `gb-m1-frozen-37` | **PASS**（exit 0） | 0.554s |

> 首次运行 `gb_m1_supplement` 为 **FAIL**（仅控制台 GBK 编码打印崩溃；`counts.json` 已正确写入、`issues=[]`）；已修复为 UTF-8 字节输出后复跑 PASS。保留该 FAIL 证据，不静默删除。

---

## 七、三段交接

- **(1) 工程过程**：读 `coverage_matrix.md` / `coverage_brief.md` / `f40_inclusion.md` / 既有 `semantic_map.delta.md` 37 条 / f24 主表 153-136-65 / f23~f40 各 spec 关键状态 → 按 14 域补 43 条主表 + 7 条在飞回查 → 写 `supplement/audit.py` 静态审计 → 经 F40 适配器跑 PASS → 写本简报。
- **(2) 交接状态**：补充映射**已落盘**；主表 43 + 回查 7 = 50 条登记；静态审计 `issues=[]`；**M1 / GB1 未闭合**；f25/f26 在飞项 `待回查`；f40 全局闭合未做。
- **(3) 最终结果**：`semantic_map.delta.md §九/§十`（append-only）；`test_reports/f24gb/m1/supplement/{audit.py,counts.json,evidence/**}`；本简报。**无闭合声明、无代签、无 live**。

> **不宣称**：M1 闭合、GB1 闭合、任何支线闭合、任何产品 PASS、F40 全局闭合。下一次序 = GB-M2 / GN-004 复核补充映射；f25/f26 在飞项按波次回查。
