# f37 HSG live v2 · 四边界接线 live + H-13d v2 复跑（2026-11-04）

> 叶：f37「HSG 四边界 live + H-13d v2」。性质：**只读产品回合 + 桥端点观测定点**；不写 cherry / `public/` / `.anchors` / `current-note.md` / s5 四锚；不重启共享核/桥；不碰人类 Cherry。
> `task_id`：本叶为被拉起叶，**不自报 task_id**（按 rules-7 由拉起方捕获登记）。
> 证据目录：`test_reports/f37/hsg/live_20261104/`。

## 一、环境与装置

| 项 | 值 |
|---|---|
| 共享桥 8770 | PID **23416**（2026-11-04 16:26 受控重启新码，kernelChannel up，已载 f37 `u0_hsg_signal` 接线）；本叶只 attach，不重启/不停 |
| 共享核 4096 | PID **25096**；只 attach |
| 人类 Cherry 23333 | PID **26436**；全程未触碰 |
| offset | 申请 **35**（vite 5208 / cdp 9368 / api 23368）：领用前三口 FREE，但 start_dev 对 api 候选段 23368..23387 做整段占用检查，**23369 属并行 offset 36（f25/f26 MDLT v2 叶，17:09 已起）** → fail-loud；按 §4.15 真阻塞②改用 **offset 37** |
| 实际 offset | **37**：vite **5210** / cdp **9370** / api **23370**（领用前三口 FREE，free 12364MB） |
| 启动 | `python start_dev.py --no-kill`（detached / no-window）；launcher PID 32032；就绪 17:16 |
| 命名说明 | `launch_dev35.py` / `dev35_launcher_stdout.log` 保留初次 offset 35 申请名；实际运行 offset **37**（脚本内 `EUREKA_SPECTRUM_OFFSET=37`、端口 5210/9370/23370） |
| 资源 | 启动前 free 12279MB → 运行最低约 8480MB（≥6144MB）→ 清理后 11784MB |
| 清理 | 按本实例 launcher 后代 + 端口 owner 精确 terminate（未 `/T`、未按名）；5210/9370/23370 FREE；共享 4096/8770/23333 owner 前后不变；offset 36 未触碰（`cleanup.json`） |

## 二、MDLT v2 前置门（全 PASS，未 BLOCKED）

`hsg_live_v2.json.preflight.checks`：

| 门 | 结果 |
|---|---|
| 实例端口 owner（5210/9370/23370） | PASS（node 28948 / electron 25412） |
| 端口三源（`runtime_ports_dev-37.json` ↔ 实际 owner ↔ offset=37） | PASS |
| agent API（`GET :23370/health`=200；`/v1/agents`=401 端点存活） | PASS |
| CDP 目标（`http://127.0.0.1:5210/#/agents`） | PASS |
| eureka 真实 UI 开关（`data-madoka-state=eureka`，经真实 UI 操作达态） | PASS |
| 路由 `#/agents` / trigger=1 / agentRow=1 | PASS |
| 输入口（textarea 可见、未禁用、可注入） | PASS |
| provider/model（kernel config = `Cherry-deepseek/deepseek-flash`；由真实回合成功反证） | PASS |
| 资源（free ≥6144MB；探针 RSS 42MB） | PASS |

## 三、H-13d v2 复跑（真实产品回合）

| 判据 | 结果 |
|---|---|
| 注入 | 原生 textarea setter + `input` + `Enter`；`valueLen=257`，readback 含 nonce；Enter 后 textarea 清空 |
| 核侧 user nonce | ✅ 会话 `ses_e5a2295f2ffeQOmqjd9aEFyfl9`（agent=eureka） |
| 核侧 assistant | ✅ 原始回复回显 prompt nonce |
| 工具行为 | ✅ `read` 命中 `probe_input.txt`，assistant 回显文件 nonce `MDLT-F37-H13D-V2-PROBE-INPUT` |
| DOM 回显 | ✅ `bodyHasNonce=true` |
| HSG overlay | `source=archive`、`anchors=86`、`clusters=1`、`nodes=87` |
| 五视图 | **87 / 88 / 173 / 87 / 88**（constellation/task/evidence/time/responsibility） |
| `.anchors` 当前实际 | **94**（bundled snapshot as-of 2026-10-31 archive=86；漂移如实登记） |
| 受保护面 | `.anchors` / `public` / `ui dist` / `ui snapshot` 本回合前后 digest **完全一致**（`protected_delta` 两侧皆空） |
| 耗时 | 13.54s（≤120s） |
| 三值 | **已闭合（机器面）**；仅剩人类观感/座签 |

> 归因留痕：更早一次运行窗口内，`.anchors` 出现 f25/f26 并行支线写入（`f25_K6_dualprobe_20261104.json` / `S5_state_alignment_20261104.json`，mtime 17:20，非本叶）。最终运行窗口已无 delta；本叶会话工具仅 `read`，resume 探针会话纯文本回复，无受保护写。

## 四、四边界 live（模块0 接线生效）

`hsg_live_v2.json.boundary_log_delta`（本次运行新增，逐条）：

| 边界 | 触发方式（真实路径） | 会话交叉 | 卡片 |
|---|---|---|---|
| `session_start` | 真实 dev 产品回合创建会话（bridge `POST /api/session`，UI 添加会话路径） | `ses_e5a2295f2ffeQOmqjd9aEFyfl9`（= H-13d 会话，核库存在） | ok=true / nominal / meaning+action 齐全 |
| `session_resume` | 产品桥 `POST /api/session/:sid/prompt` 向**本桥进程之前已存在**的 eureka 会话发首轮（真实核回合，模型回显 nonce=`F37-HSG-RESUME-1793784119`） | `ses_e5ccc149dffeKiglk4dBxhruPr`（核库存在；纯文本回复，无工具） | ok=true / nominal / meaning+action 齐全 |
| `pre_closure` | 产品桥 `POST /api/governance/submit`，`submission_type=GN-004`（真实治理端点；observer 校验前触发） | 同一真实产品会话 `ses_e5a2295f...` | ok=true / nominal / meaning+action 齐全 |
| `pre_high_risk` | 产品桥 `POST /api/governance/submit`，`submission_type=contract`（同上） | 同一真实产品会话 `ses_e5a2295f...` | ok=true / nominal / meaning+action 齐全 |

**证据链**：`GET /api/hsg/signal/log?limit=200` 新增 4 条；`GET /api/hsg/signal/latest?session_id=` 逐边界卡片（`meaning`/`action` 非空）；会话 id 均可在核 `opencode-dev.db` 反查。

**诚实边界（必须记录）**：
- 产品当前活跃 `anchor/v1` claim = 0，四卡均为单行 **OK / nominal**（诚实空态）；非 OK 卡的 `items/meaning/action` 注入/回传路径已由 s5_wiring 的 12/12 pytest + 契约测试覆盖。
- `pre_closure` / `pre_high_risk` 用**最小测试信封**触发：observer 在校验前记录边界，随后 governance `validate_submission` 拒绝（响应 `ok=false` + 缺字段清单），**未产生账本/锚点副作用**。这同时证明「observer 位于校验前」的接线顺序。
- 权限询问路径（`permission.*.asked` → `pre_high_risk`）在本产品权限配置下未自然触发（未匹配 denylist 的写默认放行，不产生 ask）；本叶未以高危写/挂起权限请求强行制造该路径。

## 五、红先证 / 器械自检

`redfirst_selfcheck.json`：**11/11 RED 真抛 `AssertionError` + 11/11 GREEN**；`instrument_ok=true`，`all_ok=true`。

- 覆盖：产品回合 / 核 nonce / read+目标文件 / archive 86 / 五视图 / 四边界齐备 / delta 四类 / 卡片 meaning+action / 边界会话核库交叉 / 受保护面对本叶动作不变 / 前置门未 BLOCKED。
- 器械自检：delta=4、cards=4、nonce 在核 part 表可检索、H-13d 与 resume 会话均在核库、两个治理响应都带 `hsg_signal`、CDP 目标正确、端口稳定、H-13d 窗口 `.anchors` delta 为空。

## 六、星座 UI（只读查证）

`ui_check.json`：**部分**。

- 已实现：模块13 `@eureka/hsg-ui` 组件（HsgEntry/HsgOverlay/HsgStage/DetailPanel/Hud/PushBanner/HsgButton）、五视图、archive 86 bundled 投影、cherry `HsgEntry` 挂载 + `madokaEnabled` 门控（默认 false）、vite alias → 模块13 `ui/dist`；模块0 只读端点与四边界 observer **已接线**。
- 未实现：冻结 `new_standard_v2` 风格（单一归档星座 / 折叠展开 / 状态弧 / 家族分层 / 文档直达 / 关系轨迹 / 人因卷宗）；live loader / 实时刷新；真实 h14 活跃语料（44）产品化；产品 UI 未消费模块0端点。
- 漂移：snapshot as-of 2026-10-31 archive=86；当前 `.anchors` json=**94**。
- **未写 cherry**；如需写，闸门包见 `ui_audit/REPORT.md` §四/§五（精确文件/行与授权缺口：E 组只读避让、A 组集成叶 token、`src/renderer/src/assets/**` 未列名、模块0 实时 API 属共享面）。

## 七、三值汇总

| 项 | 三值 |
|---|---|
| 四边界 live（模块0 接线生效） | **已闭合（机器面）**：四边界各 ≥1 次 + 卡片 meaning/action + 真实会话/核事件交叉 |
| H-13d v2 | **已闭合（机器面）**：真实回合 + 核 nonce/assistant/read + archive 86 + 五视图 + 本回合受保护面不变；仅剩人类座签 |
| C-HSG-16 S5（产品自动接线） | **已闭合（模块0 机器面）**；cherry 未写（非本叶授权），产品 UI 未消费端点 |
| 星座 UI | **部分**（基础星座 UI 已挂载；冻结风格/live/真实语料未产品化） |
| F37 最终闭合 | **未闭合**（仍待 H-14f / C-HSG-6 / C-HSG-12 / 人类签收） |

## 八、证据索引

| 文件 | 内容 |
|---|---|
| `launch.json` | 启动、端口 owner、资源、共享面 owner |
| `hsg_live_v2.json` | 全量证据：preflight、注入、核侧、DOM、HSG、四边界 delta+cards、受保护面 delta、verdict、三值 |
| `redfirst_selfcheck.json` / `.py` | 11/11 红先证两跑 + 器械自检 |
| `ui_check.json` / `.py` | 星座 UI 当前只读查证（部分） |
| `cleanup.json` / `.py` | 精确清理与共享面不变 |
| `shots/h13d-v2-product-turn.png` / `h13d-v2-hsg-archive.png` / `h13d-v2-hsg-views.png` | 真实回合 / archive / 五视图截图 |
| `probe_input.txt` | 真实回合读取的探针文件 |
| `dev35_launcher_stdout.log` | dev 启停日志（含 offset 35 撞号证据） |
