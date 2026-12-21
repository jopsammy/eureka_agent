# X-M4 · `M4-ringofamphoreus`（B2-05；别名「翁法罗斯之环」）— 交付 brief

> **性质**：X-M4 独立工作流（B2-05）的 skill 制作 + 60 组召回实验交接锚点。
> **未宣称闭合**：本 brief 只登记"skill 初版落盘 + 召回实验完成"；**B2-05 验收第 3 项（一次真实跨线实践，与 RT-01 共用）未执行**，故 X-M4 未闭合。
> **未写**：`current-note.md` / `public/**` / 产品码 / rules / root AGENTS。skill 双侧落盘已按 §4.1.1 白名单（`.eureka/skills/**`）与开发侧 `.opencode/skills/**` 执行。

## 一、产物

| 项 | 路径 / 值 |
|---|---|
| 开发侧 skill | `.opencode/skills/M4-ringofamphoreus/`（SKILL.md + skill-canvas.md + references/01~06） |
| 产品侧 skill | `.eureka/skills/M4-ringofamphoreus/`（与开发侧 8 文件字节一致） |
| 别名 | description 末逐字：「别名：翁法罗斯之环」 |
| description | 981 字符；`sha256=a9d3f3fb…e35a3631` |
| body | `sha256=5d591e04…27257c5ff`（双侧一致；description 未变，final 召回复算仍以 desc a9d3… 绑定） |
| 召回证据 | `test_reports/m4_ringofamphoreus/**` |
| 变更档 | `.trae/documents/20261108_模块0_M4翁法罗斯之环skill.md` |

## 二、方法要点（skill 本体承载）

- **定位**：协议之上的编排法；TSL（`M4-tenstoneheartslaws` / `cross-branch-coordination`）仍是协议本身，本技能不替代。
- **三角色**：父中层（主协调）/ 下级中层·权威支线代表 / 石心十人（被显式调用的协议）。
- **授权契约七项**：角色边界 / 交付物 / 消费者 / 验收 / 失败回退 / 拓扑依赖 / 成本窗口 + `task_id` 台账。
- **八节点显式召回**：检测 / 备锚+停手 / 路由 / 协商 / 共识 / 任务安排 / 各自调整 / 双条件解冻；口令模板 + 漏召回清单。
- **独立修复拓扑**：协商拓扑 ≠ 修复拓扑；修复单元 / 写面隔离 / 依赖 DAG / [P] / group lead / 回退点；若改 owner/顺序/写面 → 按 I-12 二次逐方确认。
- **反模式/元污染**：12 反模式 + 元污染三问 + 证据外置；明确"写完 ≠ 达标"。

## 三、60 组召回实验（根目录 API key；唯一入口 F40）

- 30 trigger + 30 not；18 类别、跨领域、跨长度；每例 5 次；`deepseek-flash`、`temperature=0`。
- **最终：trigger 30/30 + not 30/30 = 60/60**（desc@981，`adapter_final_v2/`，wall 129.2s）。
- 调优轨迹：基线 53/60（漏召回 5 + 误召回 2）→ cand_v1 58/60（desc@927）→ cand_v2 60/60（desc@966）→ review 后 final 60/60（desc@981）。
- key 未打印、未落盘；评测器只打印 `key=***`。
- 资源事件：`adapter_cand_v1/` preflight BLOCKED（avail 6116.5<6144，未 spawn）；`adapter_cand_v1b/` 运行 103.7s 时 avail 6141 触发 resource abort（202/300 run），断点续跑 `adapter_cand_v1c/` 补完。均非产品红，已如实记录。

## 四、独立审查

- GN-004：`task_id=ses_e47a92156ffebg6TRBregmiq12`，结论 **CAUTION-PASS（无 HARD / 无 SOFT_BLOCK）**，观察项 19（中10/轻9）。
- P1/P2 已处置：R-2（拓扑变更二次确认）、C-1（节点2 停手归属）、B-1（description 增"并载 TSL"）、R-1（子代理闸门包）、G-1/M-2（测试纪律降级为引用）、M-1（编号移出正文）、B-2（直接回复出口排除）。
- 未再跑第二轮 GN-004（CAUTION-PASS 无 SOFT_BLOCK，按协议记录放行）。

## 五、未闭合 / 未落（诚实登记）

1. **一次真实跨线实践（B2-05 验收第 3 项，与 RT-01 共用）未执行** → X-M4 未闭合。
2. 60 实验只测召回，不测执行有效性/一般性；单模型、temp=0×5 非独立样本；部分 trigger 与 description 句式重合（GN-004 G-5/E-4）。
3. `.eureka/config/load-list.json` / f25 登记未做（属 f29/对应 owner）；skill 运行期可索引性未实测。
4. 与 RT-01 的反馈闭环（RT-01 样本回灌增强 skill）未发生。

## 六、接续入口

1. 下一棒：把本 skill 用于 RT-01 的真实跨线实践 → 用 RT-01 样本回灌增强（对齐 B2-05 ↔ RT-01 串接）。
2. 真实跨线实践证据落点：建议 `test_reports/m4_ringofamphoreus/episodes/<episode>/`（锚点、代表台账、召回记录、共识/安排、修复拓扑、复测）。
3. 若需登记加载：由 f29 在 `.eureka/config/load-list.json` 增列（本批未写）。
4. 复核命令：`test_reports/m4_ringofamphoreus/_tools/fingerprint.py` + `final_results.json.summary`；不得只看 adapter PASS。

## 七、三段交接

- **(1) 工程过程**：读 B2-05/TSL/creator 输入 → 写 canvas → 写 SKILL+6 refs → 双侧镜像 → 60 用例 → 基线/两轮调优/final（经 F40）→ GN-004 → 修 P1/P2 → 重跑 final 60/60 → 本 brief + 变更档。
- **(2) 交接状态**：skill 初版已落盘（双侧同文）；召回实验 60/60；GN-004 警示放行；**X-M4 未闭合**（缺真实跨线实践 + RT-01 回灌）。
- **(3) 最终结果**：产物见 §一；证据见 `test_reports/m4_ringofamphoreus/`；结论不把"skill 写完"写成"召回/一般性达标"——召回 60/60 仅指 description 触发表现。
