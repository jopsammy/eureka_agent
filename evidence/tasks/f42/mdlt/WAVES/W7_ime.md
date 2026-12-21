# W7 · IME 判据拆分（PR-052 · C1 机测可判 + C2 组合态人类试用）

> 波次 = f42 支线 7C-3 叶（MDLT 判据拆分）。人类裁决：PR-052 拆两条——**机测可判子集** + **组合态人类试用观感**。
> 写面 = `test_reports/f42/mdlt/**`（新 recipe / 新 manifest / 驱动 / 证据 / 本档）。**不改 TUI 源码**（`modules/模块16_TUI终端面/**` 零改动）、**不改旧 recipe**（`recipes/prompt.yaml` 原样，含旧 `pr.ime_platform`）、**不改 recipes 注册表**。
> 单轮：adapter 整轮 36.3s（≤290s）；单案 4.3–5.3s（≤120s）；单步 ≤30s；只按本实例 ConPTY pid 清理（orphans=[]）；无 dev 栈、无固定端口（dead bridge `127.0.0.1:1` + replay `127.0.0.1:0`）。

## 一、拆分口径（为什么拆）

- `PR-052` 语义 = **「IME 组合字符在提交前落盘」**（`semantics/domains/PR.md:83`；场景「组合中（如韩文）按 Enter → 双延迟提交 + 先以 plainText 同步 store」）。
- 现状根因（`semantics/GAP_ANALYSIS.md:103`）：**IME 状态机存在（`composer.rs:100-136`）但事件循环未喂**。
- **ConPTY 不投递 IME 组合事件**（W1 旧案实测 → 整条 `UNDECIDABLE(platform)`）；但**已提交的多字节/宽字符上屏文本**经 ConPTY 是**真实可观测**的（W6 `cc.cjk_mixed_input` / `cc.emoji_render` PASS 已证）。
- 故拆为：
  - **C1 机测可判**＝「已提交文本落盘结果」：不丢、不误当命令、缓冲不破坏、光标/回显正确；
  - **C2 组合态**＝实时预编辑 / 候选窗 / 组合中按键行为 → ConPTY 不可观测，机测显式 `UNDECIDABLE(platform)`，交人类真终端试用。

## 二、四值结果（正式 adapter，`--mdlt-gate hard`）

证据：`test_reports/f42/mdlt/runs/w7_ime_adapter_20261127_130427/prompt`（7 案，逐案 run-scoped 目录：preflight/time_wall/phases/orphans/result/manifest_validation 齐）。聚合：`WAVES/W7_ime_adapter.json`。

| 半边 | 案数 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---:|---:|---:|---:|---:|
| **C1 机测可判** | 6 | **6** | 0 | 0 | 0 |
| **C2 组合态** | 1 | 0 | 0 | 0 | **1**（`UNDECIDABLE(platform): ConPTY has no IME composition`） |
| **合计** | **7** | 6 | 0 | 0 | 1 |

- adapter `rc=4`（四值中最严重 = UNDECIDABLE，符合 C2 设计；非 FAIL）。
- 7/7 `manifest_ok=true`（recipe_id `f42_tui_prompt` v1.0.0，注册版本一致，problems=[]）。
- 资源门：avail_min 12996.2MB（≥6144）、`instrument_consistent=true`、adapter RSS ≤35.7MB（<1024）；orphans=[]。

## 三、C1 逐案断言（机测可判）

| case | 语义 | 断言（功能/显示/反馈） | 结果 |
|---|---|---|---|
| `ime.c1_cjk_typed` | PR-052/002/099 | `› 你好世界` 上屏 + `Enter 发送` + 无 U+FFFD + 无 `建会话失败`（不误提交） | PASS (4/4) |
| `ime.c1_multibyte_mixed` | PR-052/099 | `中文`+`ABC`+`テスト` 均上屏 + 无 U+FFFD + `Enter 发送`（中英日混排不丢） | PASS (5/5) |
| `ime.c1_cjk_not_command` | PR-052/008/011 | 中文停留 composer `› 你好` + `Enter 发送` + 无 `建会话失败` + 无 `命令:`（不被误当命令、无自动提交） | PASS (4/4) |
| `ime.c1_cjk_cursor_edit` | PR-052/003/099 | `你好` + Left + `X` → `› 你X好` + `Enter 发送`（多字节/宽字符光标与回显正确） | PASS (2/2) |
| `ime.c1_cjk_backspace_buffer` | PR-052/005/099 | `你好世界` + Backspace → `› 你好世` 且不再是 `› 你好世界` + 无 U+FFFD（缓冲不破坏，逐宽字符删除） | PASS (3/3) |
| `ime.c1_emoji_wide_render` | PR-052/099 | 宽字/emoji 上屏文本 `EMOJI`+`TAIL` 完整 + 无 U+FFFD（replay 提交，不丢） | PASS (3/3) |

> emoji **输入**经 ConPTY 不可靠（W6 实证：surrogate 平台限制），故 emoji 以**上屏渲染**验证（契约 = 宽字上屏文本不丢、无替换符、光标不失位），**不以输入路径造伪红**。

## 四、C2 显式平台不可判（不写红/绿）

- case `ime.c2_composition_platform`：`expected.status: UNDECIDABLE(platform)`、`undecidable_if: {contains: "›"}`、`undecidable_reason: "UNDECIDABLE(platform): ConPTY has no IME composition"`。
- `undecidable_if` 只作**器械自检**（TUI 存活、composer 渲染 `›`）；**不声称观测到组合态**。
- 结果：`UNDECIDABLE`，reason 逐字命中 `ConPTY has no IME composition`。**不得当 PASS / FAIL**。

## 五、红先证（新断言非恒真）

`runs/w7_ime_adapter_20261127_130427/redfirst/red_first.json`（`w7_ime_adapter.py` 内跑，runner 直跑作校准、非正式证据）：

| RED 反事实断言 | 期望 | 实测 |
|---|---|---|
| 把 `› 你好世界` 改为缺席的 `› 你好世界__RED__` | FAIL | **FAIL** (`assertions_failed`) |
| 断言在场 token `你` 为 `not_contains` | FAIL | **FAIL** (`assertions_failed`) |

⇒ `contains_at` / `not_contains` 均可红；GREEN = 上述 6 C1 全 PASS。判据非恒真。

## 六、残余与诚实边界

1. **C1 绿 ≠ IME 状态机已接线**：C1 只证「已提交文本落盘路径」正确（plain keys 直接插入）；**不证** `composer.rs:100-136` 组合态状态机已喂事件——这正是 C2 人类试用的对象。若真终端组合态仍异常，属**待排期真缺陷**（记录，不在本叶修）。
2. **emoji 输入**非本波目标（平台限制）；只测渲染上屏。
3. 本叶**未发现 C1 真缺陷**（6/6 PASS，red 先证成立）；C2 无产品红绿结论（平台不可判）。

## 七、需人类试用确认的观感点（C2 清单）

> 真终端（非 ConPTY）开系统 IME，逐项观察 `modules/模块16_TUI终端面`：

1. **预编辑可见**：拼音/日文/韩文组合串是否在 composer 内正确显示并随候选刷新（不闪烁/不丢字）。
2. **组合中按 Enter（PR-052 核心）**：应先落盘组合结果、再**一次**提交；不得丢字、不得重复提交、不得只提交半成品。
3. **组合态编辑键**：组合中 Backspace / ←→ 应在组合态内编辑，不误删已提交缓冲。
4. **取消候选（Esc）**：不应把半成品提交或残留为脏缓冲。
5. **宽字符/emoji 观感**：对齐、显示宽度、光标位置是否自然（与 C1 机测的「文本在」互补）。
6. **不误判命令**：组合提交的中文不得被当成命令/自动执行。

## 八、产物与台账

| 项 | 路径 |
|---|---|
| 新 recipe（7 案，仅新增） | `test_reports/f42/mdlt/recipes/prompt_w7_ime.yaml` |
| 新 manifest（recipe_id `f42_tui_prompt` v1.0.0） | `test_reports/f42/mdlt/manifests/f42_tui_prompt_w7_ime.md` |
| 驱动 | `test_reports/f42/mdlt/w7_ime_adapter.py` |
| 正式证据（7 案） | `test_reports/f42/mdlt/runs/w7_ime_adapter_20261127_130427/prompt` |
| 聚合 | `test_reports/f42/mdlt/WAVES/W7_ime_adapter.json` |
| 红先证 | `test_reports/f42/mdlt/runs/w7_ime_adapter_20261127_130427/redfirst/red_first.json` |
| 拆分口径留痕 | `test_reports/f42/mdlt/DEFECT_TRIAGE.md` §十四（append） |

- 旧 `pr.ime_platform`（prompt.yaml）**保留不动**；新旧并存，W1 全量回归不受影响。
- 本叶闭合：C1 6/6 PASS（可复算证据齐）；C2 显式 UNDECIDABLE(platform) + 人类试用清单就绪。**不越级宣称全局闭合**。
