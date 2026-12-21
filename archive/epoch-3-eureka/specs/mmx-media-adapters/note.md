# note.md — 交接锚点（三段交接 + 诊断草稿）

> 任务：mmx（MiniMax）媒体生成三适配器（`宣传模块/`）。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本任务自建并全程对齐；路径 `.eureka/specs/mmx-media-adapters/`，时间为本轮开始时）。

---

## (1) 工程过程（已完成哪些、什么顺序）

| 序 | 动作 | 结果 |
|---|---|---|
| 1 | 加载 `G0-zero-mask-meta-discipline-ritual`（点名锚定 → 主线程身份） | 完成 |
| 2 | 勘察：定位 `宣传模块/`（仅 `mmxapi.md`）、读 key 文件、探测区域 | key = `sk-cp-…`（M Plan 订阅）；CN 可用、global 2049 |
| 3 | 联网取证：`llms.txt` 索引 + MiniMax CLI/API 文档 | 确认 mmx = MiniMax；本机无 `mmx-cli` |
| 4 | 定档 L2，落四锚（`spec/topology/tasks/checklist`） | 完成 |
| 5 | W1 规格基线：下载 23 份官方原文 → `docs/_raw/`；产 4 份规格 | 完成（W1 lead 首派 600s 超时，共享约定已落盘并被复用；三能力叶直取成功） |
| 6 | W2 底座：`mmx_core.py`（1817 行）+ `mmx_cli.py` | 完成，两自检 `self-check OK`（主线程独立复跑确认） |
| 7 | W2 三适配器 + 三说明书 | 完成（图片 1699 行 / 视频 2540 行 / 音乐 1851 行） |
| 8 | **真机冒烟（串行省配额）** | 图片 ✅ 12.5s / 257775B / ¥0.143；视频 ✅ 33.7s / 225631B / ¥0.64；音乐 ❌ 410/2153 外部停服 |
| 9 | 修真实缺陷：`mmxapi.md` 的 `key:` 换行取值 | 修复 + 3 条回归断言；掩码解析 `sk-cp-…H5Vo` |
| 10 | C4 失败路径取证 + `docs/04_smoke_evidence.md` | 完成（假 key→3、非法参数→2、不存在 task→2） |
| 11 | C2 离线测试 `tests/test_offline.py` | 31 项，`PASS=31 FAIL=0` |
| 12 | W3 三 skill（经 `X2-acp-skill-creator`） | 完成（8 节同序 / 6 步 Action Flow / flag missing 全空） |
| 13 | README + 音乐 skill 文案修正 | 完成（195 行 / 10 节） |
| 14 | C7 独立核对（非实现者） | C1/C2/C4/C6 通过；C3 因音乐无产物按字面不通过（证据缺口≠缺陷） |
| 15 | 处置 4 警示 + 2 提示 | 完成（W1/W2/W3/W4 + P1/P2）；新增测试 → 31 项仍全绿 |
| 16 | G2 收尾：变更档 + current-note + 本台账 | 完成 |

## (2) 交接状态（三值）

| 项 | 状态 |
|---|---|
| 三适配器 + 两底座 | **已闭合**（离线 31/31 + 真机产图/产视频） |
| 参数完整性（C1） | **已闭合**（独立核对三向差分真实缺字段 = 0） |
| 离线测试（C2） | **已闭合** |
| 真机冒烟（C3） | **图片/视频已闭合（program-level）**；**音乐 = 已证实外部不可用（410/2153），非适配器缺陷** ⇒ 该格按「外部阻塞」登记，**不宣称三能力全绿** |
| 失败路径（C4） | **已闭合** |
| skills（C5） | **已闭合** |
| 文档（C6） | **已闭合** |
| 独立核对（C7） | **已闭合**（结论来自非实现者自算） |
| 音乐可用性 | **当前不可判定 → 已证实不可用（永久，对新用户）** |

## (3) 最终结果

- **产物**：`宣传模块/adapters/{mmx_core,mmx_cli,mmx_image,mmx_video,mmx_music}.py`；`宣传模块/docs/00_{shared,image_spec,video_spec,music_spec}.md` + `01/02/03_*_adapter.md` + `04_smoke_evidence.md` + `05_independent_review.md`；`宣传模块/tests/test_offline.py`；`宣传模块/README.md`；`.opencode/skills/mmx-{image,video,music}-adapter/SKILL.md`；证据 `宣传模块/out/evidence/`。
- **证据**：图片 `out/image/h3-generate_20261209_183142.jpg`（257775B，sha256 `5fad83f8…3f4a`）；视频 `out/video/v2-generate_20261209_183233.mp4`（225631B，sha256 `57156fa1…9703`）；音乐 `out/evidence/music_410_2153.txt`（410/2153 原文）。
- **花费**：≈ **¥0.783** 等值（图片 0.143 + 视频 0.64 + 音乐 0 被拒 + 负例 0）。

---

## 诊断草稿（判断与理由，可回溯）

### D1 · 为什么不用 `mmx-cli`
本机无该 CLI，且其 flag 面窄于 HTTP API（OpenAPI 有 71 字段路径，CLI 只暴露子集）⇒ 用 CLI 必然违反「参数零遗漏」。故以 HTTP + OpenAPI 为真相源。

### D2 · 为什么坚持两层底座
三适配器共享「鉴权/区域/两套信封/错误映射/重试幂等/落盘/cost」——若各写一份，只会形成三份漂移。`core`（副作用面）+`cli`（纯参数面）分层后：`cli` 可纯单测、`core` 可假 session 测、适配器只声明数据。

### D3 · 信封族判断为何是硬要求
平台并存 A（`base_resp`，HTTP 200 恒成立）与 B（OAI error + 真 HTTP 码），且**H3 图片走 `/v1/*` 却属 B 族**——按路径判族会整族错判。已在适配器里把 `family` 硬编码进 `COMMANDS` 表，不按路径推断。

### D4 · 生成类 POST 为何禁止自动重试
图片规格明示官方不支持幂等（`max_retries=0`）；视频/音乐「失败是否退额」官方无原文 ⇒ 自动重试 = 可能重复扣费。故生成类 `idempotent=False` + `--retries` 默认 0；只有轮询 GET 与下载（幂等）可重试。

### D5 · `2013` 口径裁决（主线程）
`2013` = 官方「参数错误」⇒ 一律 `EXIT_USAGE(2)`。因此「查询不存在的 task_id」= 2（非 4）。已按「原文保真 + 更正注记」改 `00_shared §3.5`，并在 `00_video_spec` 表5 登记实测。**理由**：退出码应表达「调用方该怎么做」，而非「文档原句怎么写」。

### D6 · 音乐 410/2153 的处置
不重试、不改写成功、不伪装通过。归因 = 平台对新用户停服（永久）；替代路径已写入 README 与 `03_music_adapter.md`。`mmx_music.py` 增 2153 专门提示；退出码维持 `EXIT_API(4)`（**未选 7**：7 语义是「充值/提档可解」，2153 是永久停用，映射 7 会引导错误处置）。

### D7 · 通道 B 的置换理由
正式入口 `test_reports/_harness/test_entry_adapter.py` 服务 eureka 产品测试资产；本任务是宣发工具脚本，非产品 runtime。故通道 B = 真实脚本调用 + 产物 magic/sha256 核验 + `out/evidence/` 原文留档。此置换已在此显式记录，供审查挑战。

### D8 · 遗留（未做 / 不可判定）
1. 视频 v1（Hailuo）真机可用性未冒烟（成本高，规格推断不含于 M Plan 订阅）⇒ `不可判定`。
2. 音乐是否实际扣额度 ⇒ `不可判定`（无 usage 字段）。
3. `content.url` 过期秒数、SSE 帧结构、`audio_setting` 与模型耦合表 ⇒ 官方无原文，`不可判定`（已写入各文档「已知限制」）。
4. 人类裁决项：① `宣传模块/mmxapi.md` 明文存 key，是否迁到 `.mmx_key`/环境变量；② 音乐需换 key 或换方案（MiniMax Audio / 开源模型）。

## 2026-12-19 闭合对齐（人类指令）

> 人类指令（2026-12-19）：「至今所有支线只剩下打包编译，以及黄金基线两条支线未完成，余已经全部完成。令所有除了这两个以外的支线都闭合。包括人类活测座签装修也已经完成」。
> 状态对齐：旧三值 `未闭合`（spec §8 初始化状态；C3 音乐格为外部阻塞）→ `已闭合`；残余按人类 2026-12-10/2026-12-19 口径视为 accepted，不再作为活动支线。
