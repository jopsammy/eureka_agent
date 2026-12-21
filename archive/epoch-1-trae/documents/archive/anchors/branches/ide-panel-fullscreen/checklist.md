# checklist · IDE 面板编辑器/终端全屏按钮（fs1）

> 证据面：闭合判据 → 独立证据映射 / 双通道 / 硬闸门 / 盲审 / 停手条件。
> 判据原文以本文件为准；spec.md 给边界。

## 一、通道 A（过饱和机械化测试）

- [ ] 新测试文件 `modules/模块8_IDE协同面/src/__tests__/fs1Fullscreen.test.tsx`（fs1 前缀）存在。
- [ ] **红先证**：改前代码跑出 RED，证据落 `test_reports/ide_panel_fullscreen/red_first/`，RED 可归因（缺按钮/缺 data 属性，非编译错误）。
- [ ] 实现后 GREEN：全部新测试通过。
- [ ] 必测覆盖：默认态 / 编辑器全屏进入 / 退出回全布局 / 终端全屏进入 / 终端全屏退出 / 五轴互斥 / 全屏态点 maximize/还原无脏组合 / remount 复位 / 按钮无回调不渲染。
- [ ] 回归：`m4aDiffMaximize`、`e12Zoom`、`r1aTerminalFold`、`b1TerminalTabs`、`w3TerminalScope.ui` 通过（或全量 `python run_tests.py run`）。
- [ ] 模块8 typecheck 零新增错误。
- [ ] `pnpm build` 成功，`dist/` 更新（记 mtime/sha256）。
- [ ] 叶 B 独立验收：独立重跑新测试 + 关键回归 + typecheck + 构建核对；独立核红先证真实性；给 PASS/FAIL/BLOCKED/UNDECIDABLE。

**证据映射**：
- 测试文件 + 运行输出 → `test_reports/ide_panel_fullscreen/A/**`
- red_first RED/GREEN → `test_reports/ide_panel_fullscreen/red_first/**`
- dist sha256/mtime → 变更档 §实际结果
- B 独立结论 → `test_reports/ide_panel_fullscreen/verify_B/**`

## 二、通道 B（MDLT）

- [ ] 显式加载 `mdlt-machinery`。
- [ ] `recipes.yaml` 追加 `ide_panel_fullscreen@1.0.0`（只追加，不改旧条目）。
- [ ] manifest 落 `references/manifests/ide_panel_fullscreen.md`，含字段 `recipe_id/version/applies_to/phases{P0,P1,P2,P3}/evidence` 与 P0–P3 三件套（通过条件/失败分类/产物路径）、判据、红先证、证据清单。
- [ ] 真实 CDP driver（指针事件，不 API 直连代替 UI）+ 代码级时间墙 + `--red-control` 红对照。
- [ ] 隔离实例 `EUREKA_SPECTRUM_OFFSET=322`（BIND_OK 实测 + OFFSET_REGISTRY 登记）；不 touch dev-default；共享核/桥不动。
- [ ] P0 preflight：实例 tag/offset、端口三源对账、CDP target、agent API、eureka 状态、路由、provider/model（`deepseek-flash`，密钥只读不落盘）、输入口、资源门（avail≥6144MB）。任一不满足 → BLOCKED。
- [ ] P1 drive：真实点击编辑器/终端全屏按钮，动作后紧接读回。
- [ ] P2 judge：编辑器全屏 / 退出 / 终端全屏 / 互斥脏组合 / 器械自检 / 红对照，逐环判定。
- [ ] P3 closeout：四值归并、run-scoped 证据、精确清理（offset 322 --stop）、owner 核对、OFFSET_REGISTRY 释放行、残差登记。
- [ ] 判据：rect 覆盖 window（±2 CSS px + deviceScaleFactor 说明）、computed position=fixed、z-index≥1000、data 属性、tabs 保留、编辑器隐藏仍在 DOM。
- [ ] 器械自检：CDP trusted 点击 + DOM 锚点命中>0 + rect 读回 + screenshot；任一不成立 → UNDECIDABLE。
- [ ] `--red-control` 不点击时同一断言必须失败（`red_first.json`）。
- [ ] 证据路径：`test_reports/ide_panel_fullscreen/mdlt/runs/<UTC>/<case>/`（preflight/cmd/selfcheck/result/red_first/resources/orphans/phases/time_wall/screenshots）。
- [ ] 叶 D 独立执行：不改 C driver；独立判四值；清理实例；给结论。

**证据映射**：
- recipe/manifest/driver → `.opencode/skills/mdlt-machinery/references/**` + `test_reports/ide_panel_fullscreen/mdlt/{scripts,manifests}/**`
- run-scoped 证据 → `test_reports/ide_panel_fullscreen/mdlt/runs/**`
- D 结论 → 同上 runs + 四锚 tasks/note

## 三、硬闸门

- [ ] 设计基线未被擅自改变（spec §三）；若改变须有闸门包裁决记录。
- [ ] 未改 cherry `src/**`、`public/**`、`.eureka/rules/**`。
- [ ] 未触碰/重启 dev-default、共享核 23336、共享桥 8770。
- [ ] 未 git commit；未改根 `current-note.md`。
- [ ] 四值未被压扁（PASS/FAIL/BLOCKED/UNDECIDABLE；过程态 STALL/TIMEOUT 归并到四值之一）。

## 四、盲审 / 独立证据

- [ ] 叶 B 独立于叶 A（不同主体重跑与核验；自审不算）。
- [ ] 叶 D 独立于叶 C（不改 driver，独立执行与判值）。
- [ ] 红先证两跑（RED 期望失败 + GREEN 期望通过）且可复算。

## 五、停手条件

- [ ] 单次测试 >5min / RSS>1GB / avail<6144MB → 停手报告。
- [ ] 需 >300s 单轮 → 返回闸门包请主线程向人类请示。
- [ ] 设计分叉 / 需人类裁决 → 返回闸门包（证据+选项+待决问题），不自行裁决。

## 六、闭合判据（组级）

- [ ] A 闭合信号齐；B 给出 PASS 或明确残差。
- [ ] C 装置齐；D 给出 PASS 或明确 BLOCKED/UNDECIDABLE 并登记残差。
- [ ] dist 重建记录；变更档 + MDLT 档填写实际结果；四锚 + note 回填 task_id 台账。
- [ ] 组 lead 给出组级结论（不宣称全局闭合）。

## 七、验收结果（2026-12-05，组 lead 收口）

- [x] 新测试 `fs1Fullscreen.test.tsx` 存在（15 用例）。
- [x] 红先证：`test_reports/ide_panel_fullscreen/red_first/{red.log,red_first.json}`（13 failed/2 passed，可归因，非编译错误）。
- [x] GREEN：`A/green.log` 15/15；叶 B 独立 `verify_B/green_independent.log` 15/15。
- [x] 必测覆盖：默认态/编辑器全屏/退出/终端全屏/退出/五轴互斥/脏组合/remount/无回调不渲染（FS1-I0/D/E/E2/T/X/R/P）。
- [x] 回归：`m4aDiffMaximize`/`e12Zoom`/`r1aTerminalFold`/`b1TerminalTabs`/`w3TerminalScope.ui` 44/44（`A/regression_targeted.log`、`verify_B/regression.log`）；全量 52 files/356 passed（`A/regression.log`）。
- [x] typecheck 零新增错误（`A/typecheck.log`、`verify_B/typecheck.log`）。
- [x] build 成功，dist 更新（sha256 `E9B7DC…295233`，size 532253，mtime 2026-12-04T23:59:33+08:00；`A/build.log`、`A/dist.json`）。
- [x] 叶 B 独立 PASS（`verify_B/`：green_independent / regression / typecheck / build_check / red_first_review / semantic_review）。
- [x] recipe `ide_panel_fullscreen@1.0.0` 追加；manifest 齐且结构门 ok（`manifest_validation.json`）。
- [x] 真实 CDP driver + 代码级时间墙 + `--red-control`（`mdlt/scripts/`）。
- [x] 隔离实例 offset 322 + full 隔离 + OFFSET_REGISTRY 登记；共享核/桥未触碰（owner 前后一致）。
- [x] P0 preflight 6/6（`preflight.json`）；P1 trusted 15；P2 六环 PASS + selfcheck ok；P3 DONE/orphans=[]。
- [x] 主 case 四值 PASS（`runs/20261204T163758Z_main/fs1_main/result.json`）。
- [x] 红先证 red_ok+green_ok（主 case `red_first.json`）；独立 red-control red_ok+green_ok（overall UNDECIDABLE 为装置 selfcheck 模式 artifact，非产品红）。
- [x] 清理：ports_released、自有端口 FREE、共享 owner 不变、OFFSET_REGISTRY RELEASED。
- [x] 未改 cherry `src/**`、`public/**`、`.eureka/**`、四锚（子代理）、根 current-note；未 git commit。
- [x] 变更档 `.trae/documents/20261204_模块8_编辑器终端全屏按钮.md` + MDLT 案卷 `.trae/documents/20261204_模块8_全屏按钮MDLT.md`。
- [x] task_id 台账已回填（A/C/B/D 逐字 `ses_...`）。

**组级结论：已闭合（不宣称全局闭合；全局闭合/人类签收归主线程）。**
**残差**：① 独立 red-control 装置 selfcheck 模式 artifact（建议 C 后续模式感知）；② cherry prebuilt renderer 未重建（下次用户重启加载）；③ 共享桥 8770 / 共享核 23336 外部故障（跨支线，上报主线程）。
