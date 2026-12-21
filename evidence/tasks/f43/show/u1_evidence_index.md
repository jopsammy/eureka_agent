# f43 · U1 启动窗口 · 证据索引

> 角色：f43 启动窗口实现叶 U1。人类裁决 **V1 = A（独立轻量启动窗口）**。
> 状态：**交付（U1 本叶闭合候选）**；真实 `start_dev` emitter 集成由另一组落地后可直接切换（本叶以 MOCK/replay 自足验证，不冒充真实时间线）。
> 召回：`G0-zero-mask-meta-discipline-ritual` / `popper-sword` / `X4-kongming-spec-forge` 已显式加载。

## 0. 交付物（代码）

| 路径 | 职责 |
|---|---|
| `modules/模块0_核适配层/startup_ui/run.py` | 独立入口（`pythonw` 无控制台） |
| `.../startup_ui/app.py` | 参数、单实例、生命周期、tail/replay/mock 驱动 |
| `.../startup_ui/events.py` | JSONL 严格解析 / seq+run_id / TailReader |
| `.../startup_ui/engine.py` | 纯状态机 + Snapshot（进度=终态/phase_order） |
| `.../startup_ui/verify.py` | 独立判据 J1–J7（红先证引擎） |
| `.../startup_ui/render_tk.py` | Tkinter+Canvas 渲染（动画仅视觉，节奏由事件驱动） |
| `.../startup_ui/phases.py` | 13 阶段标签 / 播报 / error hint 唯一映射 |
| `.../startup_ui/observe.py` | `observation.json`（UI 自身投影，不回写产品） |
| `.../startup_ui/single_instance.py` | 每 tag named mutex（不叠加窗口） |
| `.../startup_ui/mock_events.py` | 明确标注 MOCK 的演示/测试事件流 |
| `.../startup_ui/tools/gen_show_evidence.py` | 生成本目录证据 |
| `.../startup_ui/tools/capture_screenshots.py` | 真实窗口截图 |
| `.../startup_ui/tests/**` | 56 条单测 + 红先证用例 |

**未改动**：`start_dev.py`、根级 bat、`public/**`、`.eureka/**`、`.trae/rules/**`、cherry。

## 1. 如何运行

```powershell
# 演示（MOCK，窗口内明确标注“MOCK 演示”）
python  modules\模块0_核适配层\startup_ui\run.py --mock-events ok
pythonw modules\模块0_核适配层\startup_ui\run.py --mock-events ok      # 无控制台

# 跟随真实事件（发射器落地后）
pythonw modules\模块0_核适配层\startup_ui\run.py --tag dev-11
# 或 --events <run.jsonl> / --bringup-dir <dir 含 current.json>

# headless 回放（供机测/对账）
python modules\模块0_核适配层\startup_ui\run.py --replay <run.jsonl> --no-window --observe-out <obs.json>
```

## 2. 通道 A / 唯一入口结果

- 单测：`57 passed`（含事件解析、run started 契约、seq 缺口、状态机、红先证、tail、单实例、lifecycle、observation）。
- 适配器：`test_reports/f43/show/_runs/adapter_u1_final4/summary.json`
  - `f43-u1-channelA` = PASS（wall 2.641s）
  - `f43-u1-redgreen` = PASS（wall 0.547s）
  - counts `PASS=2 FAIL=0 BLOCKED=0`；run_id `20261202T064033Z_27224`。

## 3. 红先证两跑（证明判据能红）

- `u1_redgreen_report.md` / `.json` / `u1_verify_runs.txt`
- 每个判据 RED→FAIL、GREEN→PASS：

| 判据 | RED | GREEN |
|---|---|---|
| J1 事件完整性 | gap / fake_phase | ok |
| J2 UI⇔事件 | fake_phase | ok |
| J3 证据⇔真实（死端口） | dead_port | ok |
| J4 自动关闭前置（无 renderer） | no_renderer | ok |
| J5 失败可见（静默失败） | silent_fail | ok |
| J6 降级诚实（伪装） | degraded_disguised | degraded |
| J7 无假进度（伪造阶段） | fake_phase | ok |

## 4. 显示 ⇔ 事件对账

- `u1_map.md`：13 阶段 ↔ started/terminal seq ↔ 播报（detail 投影），progress = 13/13。
- `u1_state_matrix.md`：9 个场景的状态机决策（关闭许可、终态、异常原因）。
- `_runs/obs_*.json`：每个场景的 `observation.json`（render_epoch / displayed_phases / last_seq）。

## 5. 观感（真实窗口截图，MOCK 标注）

`u1_screens/`：`u1_running.png` / `u1_fail.png` / `u1_degraded.png` / `u1_undecidable.png` / `u1_ready.png`。
截图由 `capture_screenshots.py` 用真实 `TkRenderer` 渲染后 `PIL.ImageGrab` 截取（非手绘假图）。

## 6. 生命周期实测

见 `u1_runtime_lifecycle.md`：`pythonw` 就绪自动关闭 rc=0；失败常驻 3s 仍在；降级停留后关闭 rc=0；重复启动第二实例 rc=2；无残留进程。

## 7. 遗留 / 未冒充项

1. **真实 `start_dev` emitter 未落地**（另一组负责）：本叶只保证消费端在同一 `eureka-bringup-event/v0.1` 契约下可直接切换；未跑真实启动链路（**不宣称通道 B 真实全绿**）。
2. 事件 schema 权威化需走 s0601 落 `public/schema/bringup/`（本叶不写 `public/`）。
3. `renderer_interactive` 超时判 fail/degraded 的产品语义（设计 D3）仍需人类确认；本叶按“缺 renderer ok 不假关闭”实现，未替产品拍板。
4. 观感为 Tk 基线实现；Win32/GDI+ 升级路径保留（Renderer 接口已隔离）。
