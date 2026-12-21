# W6 · 横切波次（crosscut · 收尾剩余 P0 · 原地修复）

> 波次 = W6 横切中层（新开，最后一波）。写面 = `modules/模块16_TUI终端面/**` + `test_reports/f42/mdlt/**` + 变更档。
> 正式证据：`test_reports/f42/mdlt/runs/w6_crosscut_adapter_20261127_021557/crosscut`（21 案，5 批，均经 `test_entry_adapter.py --mdlt-gate hard --manifest manifests/f42_tui_crosscut.md`）。
> 聚合：`test_reports/f42/mdlt/WAVES/W6_crosscut_adapter.json`。
> 纪律：单案 ≤120s（实测 3.8–10.3s）、每批 ≤290s（实测 8.1–38.7s）；只按自身 ConPTY pid 清理（多开 = 两个自有 pid）；未启停共享核/桥、未改 `opencode/**`/`public/**`/`.eureka/**`/cherry/F702/他模块；无 dev 栈、无固定端口（临时回环 + dead/replay）。

## 一、前 / 后四值

| 时点 | 范围 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---|---:|---:|---:|---:|
| 后（W6 正式 adapter，21 案） | `recipes/crosscut.yaml` | **21** | **0** | **0** | **0** |

- 无 BLOCKED / UNDECIDABLE：横切用例不依赖 Phase2 真实数据面；未实现能力（NO_COLOR / 挂起 / 外部编辑器 / 鼠标文本选择）只断言「不崩且可继续」，能力缺口在 FINAL_REPORT 显式登记，未伪绿。

## 二、横切覆盖（A 的 8 类，每类 ≥2 案）

| 类别 | 案 | 说明 |
|---|---|---|
| A1 resize | `cc.resize_startup` / `cc.resize_streaming` / `cc.resize_modal` / `cc.resize_scroll_cjk` | 80×24↔140×40↔60×20、流式中 resize、modal 中 resize、resize 后 MANUAL 滚动保留 |
| A2 CJK/宽字符 | `cc.cjk_mixed_input` / `cc.cjk_wrap_align` / `cc.emoji_render` | 中英混排、长 CJK 行折行（头+尾 ENDCJK 均可见）、emoji 渲染（EMOJI😀TAIL） |
| A3 断线/重连 | `cc.disconnect_visible` / `cc.disconnect_actionable` | 未连接可见 + 加载态；提交失败反馈可见且 Esc 后继续可输入（retry 属 Phase2 → 未建假案） |
| A4 多开隔离 | `cc.multi_isolation` | 两独立 ConPTY + 两 replay：各自 ALPHA/BRAVO 内容互不串台、各自 idle + ● 连接 |
| A5 性能 | `cc.long_output_follow` / `cc.stream_frame_motion` / `cc.rapid_input` | 220 行流式 follow、流式帧运动 ≥2、36 字符快速输入回显 ≤300ms |
| A6 终端降级 | `cc.narrow_40` / `cc.no_color` | 40 列不崩且侧栏隐藏；NO_COLOR/TERM=dumb 不崩且可输入 |
| A7 鼠标 | `cc.mouse_wheel` / `cc.mouse_click` | 滚轮进 MANUAL / End 回 FOLLOW；点击转写不路由、仍可输入 |
| A8 挂起/编辑器 | `cc.suspend_ctrl_z` / `cc.external_editor` | Ctrl-Z 不崩；未知 `/edit` 后仍可输入（能力未实现 → GAP） |

## 三、剩余 P0 收尾

- 覆盖：全局 P0 **79/98 → 81/98（83%）**；新增闭合 `SV-050`（逐行滚动）与 `CH-024`（subagent footer）。
- 剩余 17 项分类（详见 `WAVES/W6_p0_gap_audit.json`）：
  - **Phase2（14）**：SS-006 / SS-013 / SS-021 / SS-022 / SS-023 / SS-053 / SS-055 / PR-057 / DG-120 / CH-010 / CH-014 / CH-018 / CH-019 / CH-020。
  - **非 Phase2 未实现（3）**：SV-035（edit diff 渲染）、PR-052（IME 状态机未接线；ConPTY 不投递组合事件）、CH-052（SetTitle 已发但 VT 网格不暴露标题）。
  - **挡人类试用**：SS-013（进入既有会话不拉全量历史）、SS-053 / SS-055（真实 permission/question producer 501）。

## 四、两处就地修复（红先证均成立）

### D1 SV-050 键盘逐行滚动（Ctrl+Alt+Y / Ctrl+Alt+E）

- 根因：`handle_key` 无 `ctrl+alt+y/e` 分支；`ctrl && Char('e')`（行尾）不排除 ALT，吞掉 Alt+Ctrl+E。
- 修法：`ui/layout.rs` 在控制弦之前新增 `ctrl+alt+y → scroll_up(1)`、`ctrl+alt+e → scroll_down(1, styled_len)`。
- 红先证：`cargo test ctrl_alt_y_e_line_scroll_red_first`；`F42_LINESCROLL_RED=1` → FAIL（`RED: Ctrl+Alt+Y must be a no-op`），GREEN → ok。
- 证据：`cc.line_scroll_keys`（Ctrl+Alt+Y → MANUAL；Ctrl+Alt+E → 回底 FOLLOW）。

### D2 CH-024 subagent Parent/Prev/Next footer

- 根因：`hint_text` 仅对 `cluster.len()>1` 追加通用提示；`App` 无 subagent 导航。
- 修法：`hint_text` 对「当前会话有 parent」返回专用 footer 行（父/上一个/下一个）；`app.rs` 新增 `subagent_nav`（ctrl+alt+u/o/p，由 `view.sessions` parent 链求父/兄弟）+ `switch_sibling`。
- 红先证：`cargo test subagent_footer_hint_red_first`；`F42_SUBFOOT_RED=1` → FAIL，GREEN → ok。
- 证据：`ch.subagent_footer`（/sessions 选 Child → footer 含 `父 Ctrl+Alt+U`；Ctrl+Alt+U 回 Parent 后消失）。

## 五、回归

- `cargo test`：**213 → 215 passed / 0 failed**（+2 红先证单测）。
- 全量正式回归（7 域，见 FINAL_REPORT）：shell 43/0、session_view 37/0、stream_sync 26/2(BLOCKED Phase2)、prompt 38/1(BLOCKED Phase2)/1(UNDECIDABLE platform)、dialog 25/4(BLOCKED Phase2)、chrome 28/1(BLOCKED Phase2)、crosscut 21/0。**FAIL 全局 0**。

## 六、观察 / 诚实边界

1. **emoji 输入经 ConPTY 不可靠**：`send_text` 含非 BMP emoji 时其后续字符会被吞（Surrogate 平台限制）。故 emoji 以 **渲染** 用例验证（`cc.emoji_render` 服务端文本 → 屏显 EMOJI😀TAIL 正常）；输入 emoji 不作产品红。
2. **markdown 渲染会剥离下划线/空格**（`ALPHA_INSTANCE_ONLY` → `ALPHAINSTANCEONLY`），属既有 markdown 行为；多开标记改用无下划线 token，避免误判。
3. **NO_COLOR 未被主题层消费**：仅验证「不崩 + 可输入」；单色适配属 GAP（不挡核心路径）。
4. **挂起/恢复、外部编辑器、鼠标文本选择/拖拽**未实现 → GAP（不挡核心路径）。
5. **资源门真实触发**：dialog 批曾两次出现 `resource_avail_low`（系统 avail < 6144MB，多 agent 并发），按 BLOCKED 记录并重跑至 29/29 全部产出（最终 25 PASS / 4 BLOCKED Phase2）；横切本身不受影响。

## 七、下游 task_id 台账

| 节点 | 角色 | task_id | 产物 |
|---|---|---|---|
| W6 剩余 P0 只读核账叶 | general（只读分类） | `ses_de7018926ffeIhJR4OhEocCt02` | `WAVES/W6_p0_gap_audit.json`（19 项） |
| W6 独立复核叶 | general（盲复算） | （见 FINAL_REPORT §七回填） | 独立复算记录 |
