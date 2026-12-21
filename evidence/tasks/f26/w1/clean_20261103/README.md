# f26「做干净」叶（C5 / C9 / C2 复核）— 2026-11-04

> **性质**：承 `test_reports/f26/w1/mdlt_20261103/`（C3 已闭合、C2 chat 子句闭合；C5/C9 未闭）的**收口叶**。
> **口径**：先只读定位 → 按 AGENTS §4.2.1 判定写面 → 决定改不改；**不允许假闭合**。
> **结论**：**C5 = 未闭合（闸门包，f25 G 组）**；**C9 = 未闭合（闸门包，装配点在 cherry 主进程，f26 无授权）**；**C2 = 已闭合（六组合 + 幂等 + chat 行为三面复核）**。
> **代码改动**：**零**（本叶只写 `test_reports/**` + 锚点状态段；未触碰 cherry/public/modules/opencode/.eureka/config）。

---

## 一、环境与装置（可复算）

| 项 | 值 |
|---|---|
| offset | `EUREKA_SPECTRUM_OFFSET=26` + `python start_dev.py --no-kill` |
| 本实例端口 | vite **5199** / CDP **9359** / api **23359** |
| 共享面 | 核 **4096** = PID **25096**；桥 **8770** = PID **14112**（**未重启/未停/未替换**） |
| 人类 Cherry | **23333 未启动**（全程未碰） |
| 资源门 | 起前 avail **13,097 MB**（≥8500）；运行期采样最低 **11,337 MB**（>6144 硬门）；清理后 **13,409 MB** |
| 清理 | 按 launcher 24980 后代 + 端口 owner 精确 terminate（未 /T、未按名）；5199/9359/23359 全 **closed**；4096/8770 owner 前后逐字一致；`cleanup.json.verdict=PASS` |
| 装置落盘 | `launch.json`（launcher 24980；electron 2316；vite node 17704；esbuild 24768） |

---

## 二、C5（未闭合 · 闸门包）

| 项 | 结果 |
|---|---|
| 触发路径 | CDP → 等 DOM 就绪 → 确保 eureka 态 → 点 `[data-madoka-switch] [role=switch]` → 等 `data-madoka-state=chatbox` + `phase=idle` |
| chat 态实测 | `madokaEnabled=false`；`modeTool=0`；URL `#/`；**`[data-f25-plan-entry]` total=1 visible=1**；**`[data-f25-align-entry]` total=1 visible=1** |
| eureka 态对照 | `planVisible=1 / alignVisible=1`（证明锚点选择器有区分力，不是恒 0/恒 1） |
| DOM 身份 | `probe_chat_entries.json`：两个按钮均 `visible=true`、矩形 30×30、`aria-label` 为「规划入口」「现状对齐」 |
| 三值 | **未闭合**（`关(chat)=原生 chatbox（eureka 独有能力面不可达）` 被入口残留打破） |
| 归属 | AGENTS §4.2.1 **G 组 f25**：`R/components/Tab/TabContainer.tsx` **L293–L311** |
| 本叶动作 | **不改**；最小补丁 + 跨线需求见 `gate_package.md §一` |

---

## 三、C9（未闭合 · 闸门包）

| 项 | 结果 |
|---|---|
| 段库可用 | `collect_segments("指挥档")` = **703 字符**；`"常规档"` = **0**；`"狂奔档",{"compaction"}` = **299** |
| 生产调用方 | **0**（`modules/**` + `cherry/src/**` + `opencode/{opencode,core}/src/**`，排除测试与库自身） |
| 核侧系统提示 | `GET :4096/config` → `agent.eureka.prompt` **2915 字符**，`sha256` 记录在 `probe_c5_c9_c2.json`；**不含**纪律段 |
| 唯一真相源 | `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` **L362–L441**（prompt 起始 L379） |
| 三值 | **未闭合**（结构根因：段未装配） |
| 本叶动作 | **不改**（装配点不在 f26 授权写面）；最小补丁 + 跨线需求见 `gate_package.md §二` |

> **任务假设更正**：U0/模块0 **没有** eureka 系统提示装配点；实测唯一生效点是 cherry 主进程。故不能以「模块0 内加个调用」收口（那只会造无消费方的库代码）。

---

## 四、C2（已闭合 · 完整三值）

判据原文（`spec.md:104`）：六组合（贤者/指挥/疯狂 × eureka/chat）均可不改代码切换；切换幂等；chat 形态下治理档位不生效且不报错。

| 面 | 证据（本叶复核） | 判定 |
|---|---|---|
| 六组合 | `wp8_matrix/channel_b_wp5_wp8_bridge_new.json`：`matrix` **6/6**（eureka/chat × sage/command/madness），`verdict=green`，`negative_control={bogus_hits:0, positive_hits:1}`；chat 组合 `tier.count=0` = UI 未挂载（设计内），桥回读为配置回显 | 成立 |
| UI ↔ 桥回读 | `ui_live_20261103/f26_live.json`：三档 `ui.tierAttr == want` 且桥 `mode` 非空、`active=true` 逐档一致；leave 相位集合 `{idle,leaving,searching,to-chatbox}`、enter `{engaging,arriving}` | 成立 |
| 幂等 | `pytest modules/模块3_控制面闸门/test_u7_mode_runtime.py -q` → **10 passed / 1 skipped**，含 `TestTierApplication::test_repeated_apply_is_idempotent` | 成立 |
| chat 子句 | `mdlt_20261103/c2_c5_chat.json`：真实 chatbox 回合 `u1_delta=0 / kernel_session_delta=0 / kernel_message_delta=0 / console_errors=[]`，nonce 回显=true；**无 `governance_submit` 痕迹** | 成立 |

**边界（必须随结论引用）**：桥 `/api/governance/mode` 在 chat 态仍返回 `active=true` 与全局档位——这是**模块级配置回显，不进入 chatbox 回合路径**，不得据此写「档位在 chat 生效」；也不得反写「桥未生效」。

**三值 = 已闭合**。闭合口径 = `不改代码可切（6/6）+ 幂等 + chat 行为无治理痕迹且不报错`；不含「chat 态桥字段必须 active=false」（该期望无判据依据）。

---

## 五、红先证 / 器械自检（机算）

`probe_c5_c9_c2.py` → `probe_c5_c9_c2.json`：

| 项 | RED（反事实 → 期望 AssertionError） | GREEN（正向） |
|---|---|---|
| C5 chat 入口 | `assert plan_chat==0 and align_chat==0` → **AssertionError**（事实 1/1） | `plan>=1 & align>=1 & eureka>=1/1` → **ok** |
| C9 段装配 | `assert kernel_prompt.has_command_discipline` → **AssertionError**（事实 False） | 段未装配 + 生产调用方 0 + 库输出 703 → **ok** |
| C2 六组合 | `assert "chat/missing" in matrix_keys` → **AssertionError** | 6/6 + green + UI/桥匹配 + chat delta=0 → **ok** |

**器械自检**（全部 ok=true）：
- **reload 类**：`timeOriginChanged=true` + `navType=reload`（两次实测：`1793730103884.7→1793730159074` 与 `1793730159074→1793730223950.6`）；
- **DOM 类**：`[data-madoka-switch]=1`、可见 textarea=2（修正：首次 reload 后立即取 DOM 得 0，已改为等待应用就绪后再判定——避免「尚未渲染」被误判为「锚点不存在」）；
- **观测对象类**：`GET :4096/config` 真实返回 `agent.eureka.prompt` 2915 字符（不是只读源码猜测）；
- **进程类**：5199/9359/23359 owner = 本实例；4096=25096、8770=14112；23333 无监听。

---

## 六、改了哪些文件

**产品/代码：无。**

本叶写入（仅证据与锚点状态）：
- `test_reports/f26/w1/clean_20261103/**`（本目录）
- `.trae/specs/f26-mode-switch-system/{spec,topology,tasks,checklist,note}.md`（append-only 状态段）
- `current-note.md`（append-only 状态段）
- `test_reports/s5_human_live_registry.md`（H-02 机器侧状态增量）
- `test_reports/instances/OFFSET_REGISTRY.md`（offset 26 领用/释放登记）

---

## 七、资源

| 时点 | avail |
|---|---|
| pre_dev | 13,097 MB |
| dev26_up | 11,892 MB |
| 探针首采样 | 11,757 MB |
| 探针次采样（+20s） | 11,337 MB |
| cleanup 后 | 13,409 MB |

最低 **11,337 MB**（>6144）；无阈值事件；无双实例并存；结束精确清理（`cleanup.json` PASS）。

---

## 八、复算命令

```powershell
# 起 dev-26（资源门 + 端口门内建）
python test_reports/f26/w1/clean_20261103/launch_dev26_clean.py
# 主探针（C5 DOM + C9 结构 + C2 证据复核 + 红先证 + 自检 + 资源采样）
python test_reports/f26/w1/clean_20261103/probe_c5_c9_c2.py
# chat 态入口身份补充取证
python test_reports/f26/w1/clean_20261103/probe_chat_entries.py
# 通道 A：幂等 / 段库
python -m pytest modules/模块3_控制面闸门/test_u7_mode_runtime.py -q
python -m pytest modules/模块0_核适配层/test_prompt_segments.py -q
# 清理（按 PID/端口精确）
python test_reports/f26/w1/clean_20261103/cleanup_dev26.py
```

---

## 九、接续（下一断面）

1. **C5**：主线程向 f25 取 `TabContainer.tsx` L293–L311 区段令牌 → 落最小补丁 → 复跑本叶 C5 探针（chat 0/0、eureka 1/1）。
2. **C9**：人类批准 f26 单行写面（`OpenCodeKernelManager.ts` L379）或转 owner → 落 `gate_package.md §二 方案 B` → 复跑 MDLT C9（核 prompt 命中 + 设计分叉 question）。
3. **C2**：可由主线程/GN-004 直接复核本页 §四三值；无需新增人类活测。
4. **无新增「仅剩人类活测」项**：C5/C9 仍是机器侧工作；H-02 的人类动作仍为 Q1–Q15 + 坐签①。
