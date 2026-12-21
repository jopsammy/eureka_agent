# f24 · AGENTS.md §4.10/§4.13 变更请求（R-04）

> **请求方**：f24 B4 语义层 group lead｜**日期**：2026-10-21（+08:00）｜**性质**：**只出请求，不修改 AGENTS.md / rules**。
> **目标条文**：`AGENTS.md §4.10`（机械化测试过饱和策略）、`§4.13`（机器活测方法论）。
> **处置状态**：**已批准并落地（V-f24-1，2026-10-21）**——人类批准 R-04 七条；主线程过 s0401 后写入 `AGENTS.md`（v39 §4.10/§4.13）；改前快照 = `.trae/documents/archive/assets/rules/20261021_R04_AGENTS_改前快照/`；变更档 = `.trae/documents/20261021_模块0_R04_AGENTS测试口径落地.md`。本件保留为请求原文。
> **依据**：本批 A-08 L1-g / m9 拆分 / L5 SI / B-07a 实测（`test_reports/f24/b4/**`、`closure/**`）。

## 一、请求变更（建议文本 / 语义）

### R-04-1（§4.10 · L0-e typecheck 列为标准子片）

> 建议在 §4.10 L0 层说明中追加：**L0 静态片含 L0-e typecheck（web/node 两腿）**；命令为 `pnpm run typecheck:web` / `typecheck:node`（cherry cwd），单腿 ≤300s。L0 命名片由 4 扩为 5（L0-a..L0-e），六层定义不变。

**理由**：A-07 原审计判 OB-22/OB-24「无 A 侧承载套件」；本批补口实跑 rc=0（web 15.38s / node 2.67s）。带上类型检查腿后，A 侧覆盖 63/66→66/66。

### R-04-2（§4.10 · 压力测试文件的拆片规则）

> 建议追加：**单文件墙钟 >300s 时，按 `-t` 测试名/测试组拆片；文件级超时不等于产品红**。拆片后各片仍须 ≤300s；全量汇总须标注「分片执行」与「规范化全量」两个口径，禁止把分片重复计数当全量。

**理由**：m9 `concurrency.6a4` 单文件 >300s（红臂 157s + 门控红臂 128s）；按 `-t "面板开闭"` / `-t "门控求值"` 拆两片各 <300s，全绿。整文件 m9 312.68s 超限，拆片后 35 命令全绿。

### R-04-3（§4.10 · renderer-browser 分组执行）

> 建议追加：**renderer-browser 逐文件 BATCH=1；按 15–20 文件分 4–6 组串行，每组 ≤300s；禁一次跑 81 文件**。每文件记录 rc/计数/墙钟；group deadline 300s，超限则剩余文件登记未执行，不得挂跑。

**理由**：本批 81 文件分 5 组（17/17/17/17/13），组墙钟 103.4/100.4/116.3/106.9/72.1s；80 文件通过 + 1 个 FV-2 活账（2 failed）；总 499.1s。若一次跑 81 文件将远超 300s。

### R-04-4（§4.13 · 消息级 K2C 的离轨注入归因）

> 建议追加：消息级 `kernel_message_map` 差集判据须区分 **UI 驱动回合** 与 **直连核注入（out-of-band）**。后者无渲染层映射行属设计内；判据应排除或显式归因，不得把 out-of-band 锚点计为 unexpected/product red。离轨样本须落证据（消息 id/role/created/来源）。

**理由**：B-01 G3 在旧会话 `ses_eb5645…` 初跑判 unexpected=11，逐条归因为 2026-10-19 CG-C1 直连核注入（治理回传/委派），非 UI 驱动；干净会话 `ses_ea75a5b39…` 复跑 PASS（K2C_msg=6 design/unexpected=0）。证据 `b4/live/evidence/old_session_outofband.json`。

### R-04-5（§4.13 · reload 恢复空草稿的前置态校正）

> 建议追加：reload 类判据若应用恢复到**空草稿**而非原会话，允许在执行器内做「重新选中原会话」的**前置态校正**，再断言消息回填；校正须留痕，且不得修改断言本身；若无法恢复原会话，则该轮判「当前不可判定」。

**理由**：F1/F2 在 dev-11 重启后 reload 恢复到空草稿（UI 当前态，非数据丢失）；前置态校正后 F1/F2/F3 全绿。若不校正，会把「草稿恢复」误判为「消息回填失败」。

### R-04-6（§4.13 · 共享面 L5 的 SI 私面替代覆盖）

> 建议追加：共享核/桥禁止单方杀时，L5 的共享面项可**以 SI 私面复跑作替代覆盖**：起 `start_dev.py --self-iteration`（自管核 24096 / 桥 28770），按 SI 语义杀自有核/桥→恢复→对账；**绝不触碰共享 4096/8770**。SI 绿可替代「共享面当前不可判定」，但须在案卷注明「替代覆盖，非共享面执行」。

**理由**：本批 SI L5-a 2 passed、L5-b 6 passed；L5-c 自管核杀→复起 health 200、自管桥杀→PID 变更+health 200（2.0s）、共享 4096/8770 owner 不变。共享面红为 reanchor 环境条件，非产品红。

### R-04-7（§4.13 · 负载敏感时序判据）

> 建议追加：时序/性能类断言（如 m9 `gatingBridgeDead` 的 `firstMs < 52×5ms`）须标注**负载敏感**；全量并发下红、单文件/单案绿时，不得直接判产品红。应做连续 ≥2 次隔离复跑或阈值复核（含串行下界/本机底噪标定），并在判据旁注明「非恒真：红绿随负载变化」。

**理由**：全量 m9 下 `firstMs=302.9 > 260` 红；单案复跑 `firstMs=100` 绿；`gatingBridgeDead.test.ts` 连续两次全文件运行均 5 passed（8.61s / 8.59s）。该判据有区分力但**非恒真**，红是负载敏感而非产品不变量失败。

## 二、非目标

- 本请求**不修改**任何 rules / AGENTS / public / modules；不替代 GN-004 T3 或人类裁决。
- 若批准，落地由主线程过 **s0401** 写前闸门 + 人类确认；本支线不直接写 AGENTS.md。

## 三、证据索引

- `test_reports/f24/b4/closure/l1g/l1g_summary.json`（81 文件 / 80 pass / FV-2 1 fail / 530 pass / 2 fail）
- `test_reports/f24/b4/closure/m9/m9_split_summary.json`（35 命令 / 0 red / gating 2 次全绿）
- `test_reports/f24/b4/live_si/{si_l5_ab.json,si_l5_c.json,si_l5_c_bridge.json}`（首跑 all_ok=false：b-down GREEN-FAIL / b-counterfactual-healthy RED-FAIL，已由 si_l5_c_bridge.json（PID 变 + health 200，2.0s）取代；判据修订=端口 down 太粗，守护自愈 <1s；shared-untouched 仅对 4096 有效，本窗 8770 缺席=不可判定）
- `test_reports/f24/b4/closure/a07_gap_closure.md`（L0-e / OB-15 / F-01 / F-02）
- `test_reports/f24/b4/closure/e2_g2_conclusion.md`（E2 / G2）
- `test_reports/f24/b4/live/evidence/old_session_outofband.json`

*文件：`.trae/specs/f24-dual-channel-suite/ledger/agents_change_request.md`｜R-04｜状态：已批准并落地（AGENTS v39；s0401 + 人类批准 2026-10-21）*
