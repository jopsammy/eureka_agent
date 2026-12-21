# f42 7C-2 · `@` 文件补全设计（AT_COMPLETION_DESIGN）

> 元纪律：本节点已显式召回 `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch / suzaku）；角色 = **f42 支线 7C-2 叶（设计）**。
> 边界：**只读代码**；**只写本文件**；不写产品代码、不新建模块目录（结论待主线程 / 人类确认后实施）。
> 证据：均为 `file:line`（当前工作区）。未重启进程、未跑构建、未改任何产品文件。

---

## 〇、先说结论（一句话 + 五条）

**结论：建 `模块17_文件补全索引`（Rust 库 crate，TUI 进程内消费；协议/契约预留 GUI 复用），不是 inline。**

理由一句话：v1（文件名匹配 + 静态 ignore）核心虽小（~350–600 LOC），但「高性能 + 增量 + ignore 语义 + 模糊排序 + 未来 TS/Electron GUI 复用」使它成为**双消费者、跨语言、性能敏感**的共享语义面——这正是「有解耦价值」而非「小直接做」。模块化收益不在「让 TS 直接跑 Rust」（不可能），而在**把共享语义/协议/golden corpus 收口到一个可独立测试、可被 TUI 与未来 GUI 各自实现对齐的单一真相源**，并阻止已 56KB 的 `app.rs` / 80KB 的 `layout.rs` 继续吸收一个独立的索引子系统。

五条要点：

1. **规模**：v1 core ~350–600 LOC + 测试 200–350；v2 watcher/content 再 +300–600；TUI 接线 250–400；模块脚手架 ~100–150。**v1 合计 ≈ 800–1400 LOC**，属「有点说法、不算小」。
2. **构建形态**：**Rust 库 crate**（`eureka-fileindex`，TUI 进程内，零 IPC）+ **可选 `serve --stdio` bin**（GUI 未来复用兜底）；**非 TS、非双语言同模块**。GUI 复用 = **协议/契约共用 + TS 实现**（以共享 golden corpus 校验），或极端一致性诉求下用 **stdio sidecar**；**v1 明确否决本地 HTTP**（30ms 预算 + 事件循环简单性）。
3. **`public/schema`**：**v1 不需要**（无外部消费者，违反 demand-first）；**v2 / GUI 接线时**新增 `public/schema/filecompletion/`，走 s0601 + 人类批准。
4. **性能**：索引**启动后台预热**（`@` 永不触发冷扫）；首屏 ≤100ms、输入→结果 ≤30ms、冷扫后台 ≤2s（50k/SSD）；一切不阻塞事件循环，超限即截断并标注。
5. **拓扑/审批**：与现有 `modules/` 无冲突；但**新建模块 = 结构性变更**，须人类批准（§4.11 + `工程目录拓扑.md` v9 + 模块级 AGENTS 由 s0301 生成）；v2 schema 另走 s0601。

---

## 一、问题 1：规模判断（LOC / 复杂度 / inline vs 模块17）

### 1.1 需求拆解

| 子能力 | 是否 v1 | 复杂度 | 备注 |
|---|---|---|---|
| 工作区扫描（ignore 语义） | ✅ | 中 | `ignore` crate 覆盖 gitignore/.ignore/.rgignore/global + 并行 walker |
| 静态上限（文件数/深度/单目录条目/hard-skip） | ✅ | 低 | 防大仓卡死 |
| 文件名模糊匹配（fzf 风格 scoring + 排序） | ✅ | 中 | `nucleo`（fzf v2 算法，Helix 在用）或 `fuzzy-matcher` |
| 前缀收窄（incremental narrowing） | ✅ | 低 | 扩前缀时只在上次候选集内收窄 |
| `@` 触发 + 弹窗 + 插入 | ✅ | 中 | 复用现有 Palette 形态，改动集中在 `layout.rs`/`app.rs` |
| 目录监听增量（notify + mtime/size） | v2 | 中高 | 去抖、被拒事件的降级 |
| 内容索引 | v2 | 高 | 大仓内存/CPU 敏感，默认关，按需开 |
| 跨语言协议 + `public/schema` | v2 | 中 | GUI 接线时才需要 |
| GUI 接线（TS port / sidecar） | v2 | 中高 | 跨支线 |

### 1.2 LOC 估计

- v1 core（walk+ignore+index+nucleo+query 收窄+类型）：**350–600 LOC**（用 `ignore`/`nucleo` 后；若离线无 crate、退化为自实现最小 glob + fzy scorer，则 ~+300–500）。
- v1 单测 + golden corpus：**200–350 LOC / 若干 JSON 用例**。
- v1 TUI 接线（触发检测、弹窗复用、键路由、插入、tick 轮询）：**250–400 LOC**（其中对 `layout.rs`/`app.rs` 是增量改动）。
- 模块脚手架（`Cargo.toml`、`lib.rs` 导出面、`API.md`、CI 入口）：**100–150 LOC**。
- → **v1 合计 ≈ 800–1400 LOC**。
- v2：notify 增量 +300–450；内容索引 +150–300（可选）；schema + 两端适配 +150–300。

### 1.3 判定

- 若只看 v1 文件名匹配、且**永不考虑 GUI**：`src/complete/` 子模块（inline）足够，~500–800 LOC，属「小直接做」。
- 但人类硬约束是「**必须高性能 + 必须预留 GUI 复用 + 未来接线不能难**」，且是 **Rust(TUI) × TS(Electron)** 双语言双消费者。⇒ 这是**共享语义面**问题，不是单点功能问题。选 **模块17**。

> 关键澄清：模块17 **不会**让 TS 直接执行 Rust；它提供的是「**语义与协议的单一真相源 + golden corpus + 一个清晰 seam**」。GUI 侧仍然要写代码（TS port 或调 sidecar），但**行为对齐有据可依**，不会各写一版各说各话。

---

## 二、现状证据（为什么必须新层，而不是塞进 composer）

- `Composer` 是**纯逻辑**（buffer/cursor/历史/IME），注释明写 *never touches the terminal, the bridge, or the filesystem*（`src/ui/composer.rs:1-11`）——文件扫描**不能**进 composer。
- 已有可复用的「过滤列表 + 选中」状态机 `Palette`，目前只有 `Command` / `Slash` 两态（`src/ui/palette.rs:11-33`），由 `after_input()` 在输入后同步斜杠补全（`src/app.rs:376-396`）。
- 渲染与键路由集中在 `render_palette()`（`src/ui/layout.rs:768-828`）与 `handle_palette_key()`（`src/ui/layout.rs:1049-1085`）；输入字符分支在 `src/ui/layout.rs:1401-1405`。
- `App` 持有 `client/view/surface/mode/session...`（`src/app.rs:48-58`），**无任何文件索引字段**；`tick()`（`src/app.rs:82-114`）已是后台结果折叠点（`poll_history` 同型）。
- 工作目录来源 = `std::env::current_dir()`（`src/app.rs:1108-1113`）；`@` 补全的扫描根即此。
- 现有依赖只有 `crossterm/ratatui/serde/serde_json/unicode-width/ureq`（`Cargo.toml:17-22`），**无 `ignore`/fuzzy/watcher**。
- GUI 侧已有语义参照：模块8 `refChip.ts` 定义 `@path#L10-20` token 语法（`src/refChip.ts:123-126`）、文件树/搜索经 `hostApi.ts`（`idePanelApi.listTree/search`，`src/hostApi.ts`）；⇒ **TUI 的 `@` 插入形态应与 GUI 对齐**，降低未来互通成本。
- MDLT 用例 `pr.at_completion_blocked`（`test_reports/f42/mdlt/recipes/prompt.yaml:425-438`）；人类 HD5 已裁决 **`@` = TUI 本地扫描**（`WIRING_GAPS.md` HD5 行），覆盖原「桥 `/api/complete`」设想。

> 合规澄清：本地文件扫描**不违反** f42 J1/J4（J1/J4 约束的是「业务走桥、不建第二桥/第二真相」）。文件系统是**工作区本身的真相源**，与 GUI 文件树同源，不是第二套会话/业务真相；也不写桥、不写 F702 面（J5）。

---

## 三、问题 2：模块17 设计

### 3.1 职责边界

**做**：
- 维护工作区文件索引（路径、lowercase、is_dir、depth），带上限与 hard-skip。
- 提供**无 UI 依赖**的模糊查询（fzf 风格 scoring + top-k + 收窄）。
- 增量（v2：目录监听 + mtime/size）。
- 维护 golden corpus（跨语言行为对齐的判据样本）。

**不做**：
- 不碰终端/渲染/tui 事件；不碰桥/核；不读会话/治理数据。
- 不做 `@` 语法解析（token 提取在 TUI 侧，属 UI 语义）；模块17 只接 `prefix`。
- 不读文件内容做语义（v1）；v2 内容索引为可选能力，默认关。

### 3.2 目录与命名

- `modules/模块17_文件补全索引/`（`模块N_中文名`，N=16 之后的下一可用号；当前共 16 模块）。
- 内部形态：
  ```
  模块17_文件补全索引/
    Cargo.toml              # [lib] eureka-fileindex；[[bin]] eureka-fileindex (serve, v2)
    src/lib.rs              # 公开 API 唯一出口（internals 为私有模块）
    src/config.rs
    src/walk.rs             # ignore 扫描 + 上限/hard-skip
    src/index.rs            # 快照 + 收窄查询
    src/matcher.rs          # nucleo/fzy scoring + top-k
    src/event.rs            # IndexEvent / IndexState
    src/bin/serve.rs        # v2: stdio NDJSON sidecar（GUI 兜底）
    API.md                  # 公开 API + 协议（v1 内部；v2 对齐 public/schema）
    corpus/                 # golden corpus（输入前缀 → 期望排序/包含）
    tests/
  ```

### 3.3 对外接口草案（Rust 公开 API = 模块契约）

```rust
// lib.rs —— 模块17 唯一公开面；internals 全部私有/pub(crate)
pub struct IndexConfig {
    pub root: PathBuf,
    pub max_files: usize,        // 默认 50_000
    pub max_depth: usize,        // 默认 12
    pub max_dir_entries: usize,  // 默认 2_000
    pub include_hidden: bool,    // 默认 false
    pub hard_skip: Vec<String>,  // 默认 [".git","node_modules","target","dist",".venv","__pycache__",".next"]
}

pub enum IndexState {
    Building { seen: usize },
    Ready { files: usize, truncated: bool },
    Stale,
    Failed(String),
}

pub struct Candidate { pub path: String, pub is_dir: bool, pub score: u32, pub spans: Vec<(u16, u16)> }
pub struct Query { pub prefix: String, pub limit: usize, pub dirs_only: bool }
pub struct QueryResult { pub items: Vec<Candidate>, pub truncated: bool, pub state: IndexState }

/// 句柄：所有查询同步、O(候选)；扫描/增量在后台线程，事件经 poll 折叠。
pub struct IndexHandle { /* Arc<Snapshot> + mpsc */ }
impl IndexHandle {
    pub fn spawn(cfg: IndexConfig) -> Self;       // 后台线程预热，立即返回
    pub fn state(&self) -> IndexState;
    pub fn query(&self, q: &Query) -> QueryResult; // 永不阻塞、永不扫盘
    pub fn poll_events(&self) -> Vec<IndexEvent>;  // 由 TUI tick() 折叠（Progress/Ready/Stale/Err）
    pub fn request_rebuild(&self);                // 异步、非阻塞
}
```

**DAG / 依赖方向**：
- `模块16 → 模块17`（Rust path 依赖；**只依赖其 `lib.rs` 公开 API**，不触 internals——符合「公开 API 依赖、非内部实现导入」的既有先例，如模块13 只依赖模块0/1/2/3 公开接口）。
- `模块8(未来) → 模块17 协议`（`public/schema` 或 sidecar），**不依赖模块16**。
- `模块17 → 无 eureka 模块`（仅 `ignore`/`nucleo`[/`notify`] 等 crate）。
- 拓扑文档需新增模块17 行 + 声明 `模块16 → 模块17` 边（v9）。

### 3.4 跨语言复用取舍（TUI=Rust / GUI=TS-Electron）

| 方案 | 形态 | 优点 | 缺点 | 结论 |
|---|---|---|---|---|
| **A. 协议/契约共用 + 两实现** | `public/schema` + golden corpus；Rust 与 TS 各实现 | 无新进程/无打包负担；各语言原生快；GUI 可直接复用其主进程已有文件服务 | 语义漂移风险（靠 corpus 钉死） | **推荐（GUI 未来主路径）** |
| B. 本地 stdio sidecar | 同一 Rust crate 出 `serve --stdio`，GUI spawn | 单一实现、一致性最强 | Electron 需打包/签名 Rust 二进制；进程生命周期 | 兜底（强一致诉求时） |
| C. 本地 HTTP 服务 | Rust HTTP | 语言无关 | 延迟抖动/端口/故障面；TUI 30ms 预算与事件循环不容 | **否决** |
| D. WASM / N-API | 编译 Rust 给 GUI | 单实现 | 打包/ABI/工具链复杂 | 否决（过度） |

> **取舍**：TUI 用 **进程内 Rust（A 的 Rust 实现）**；GUI 未来用 **A 的 TS 实现**（以 `public/schema` + golden corpus 对齐），如遇强一致诉求再启用 **B**。**v1 不落 schema/sidecar**，只把协议与 corpus 在模块17 内部定型，避免无消费者的空契约（demand-first）。

### 3.5 `public/schema` 判定

- **v1：不需要**。唯一消费者是 TUI，走 Rust 公开 API；无跨进程/跨语言消费者，落 public schema 属过度前置。
- **v2 / GUI 接线：需要**。`public/schema/filecompletion/`（`completion.request.schema.json` / `completion.response.schema.json`），因 eureka 独有的跨语言载荷契约按 §4.12 必须落 `public/schema/`；**走 s0601 + 人类批准 + Geass 写入**，不得直接编辑。

---

## 四、问题 3：性能设计

### 4.1 工作区扫描（ignore 语义 / 自实现取舍）

- **v1 优先用 `ignore` crate**（ripgrep 同源）：`.gitignore` / `.ignore` / `.rgignore` / `.git/info/exclude` / global gitignore，`build_parallel()` 并行 walk。语义正确性远高于自实现，且是 ripgrep 级性能。
- **叠加硬约束**（无论 ignore 如何）：
  - `hard_skip`：`.git`、`node_modules`、`target`、`dist`、`.venv`、`__pycache__`、`.next`（防止用户 gitignore 缺失时爆量）。
  - `max_depth`（默认 12）、`max_dir_entries`（默认 2000/目录）、`max_files`（默认 50_000）。
  - 不跟随符号链接（避免环）。
  - 路径统一 `\`→`/`；非 UTF-8 文件名 lossy（显式不崩）。
- 索引只存：`path`（相对、`/` 分隔）、`lower`（预小写，省每次 lowercase）、`is_dir`、`depth`。≈ 50k × ~60B ≈ 3MB 量级。

### 4.2 触发与预热（核心：`@` 永不冷扫）

- `App::run()` 构造后**立即 `IndexHandle::spawn`**（后台线程建索引），首屏不被扫描阻塞。
- 用户输入 `@` 时：`state()` 若 `Building` → **展示 partial 结果 +「索引构建中 x%」**；`Ready` → 立即查询。
- `tick()` 折叠 `poll_events()`（与 `poll_history` 同型，`src/app.rs:82-114,798`），就绪后原子替换 `Arc<Snapshot>`。

### 4.3 增量

- **v1**：静态索引 + **显式重建**（工作区变更/命令刷新）+ 打开 `@` 时的 `Stale` 判定（工作区根 mtime 或轻量目录 mtime 检查），stale 则后台重建、当前用旧快照。
- **v2**：`notify` crate 监听根（带同款 ignore/hard-skip 过滤），**去抖 300ms**，事件合并后对 `RwLock<Index>` 做 add/remove/rename/modify；`mtime+size` 指纹跳过无变更；内容索引仅对变更文件增量。
- 资源：单 watcher、去抖、事件队列有界；遵守 §4.16（无界循环/资源阈值禁止）。

### 4.4 模糊匹配（fzf 风格 scoring）

- **v1 优先 `nucleo`**（fzf v2 算法，增量友好、多线程）；备选 `fuzzy-matcher`（skim 系）或自实现 fzy scorer。
- 打分要素（与 fzf 对齐）：连续命中加分、文件名起始命中加分、路径中越靠后分量越重要、大小写一致加分、长度惩罚、路径分隔惩罚。
- **排序** = score 降序 → 路径特异度（浅层/短路径优先）→ 字典序稳定兜底。
- **top-k**：默认 `limit=50`，硬上限 200；返回 `truncated`。

### 4.5 收窄（incremental narrowing）

- 若新前缀**扩展**旧前缀（`new.starts_with(old)`）→ 只在上次候选集内重排（O(候选)），最省。
- 否则 → 全快照重匹配（`nucleo` 多线程，50k 约 1–5ms）。
- 空前缀 → 直接取浅层/常用前缀 top-k（不做全量排序）。

### 4.6 响应预算与降级

| 阶段 | 预算 | 手段 | 降级 |
|---|---|---|---|
| 首屏（索引已热） | **≤100ms** | 预建索引 + 直接取 top-k 渲染 | 未热 → 显示「索引中」+ partial |
| 输入→结果 | **≤30ms** | 收窄 + nucleo top-k（≤200） | 超预算 → 截断 top-k + `truncated` |
| 冷扫（50k/SSD） | 后台 **≤2s** | `ignore` 并行 walk | 超时/超上限 → partial + 标记截断 |
| 内存 | 索引 ~3–10MB 量级 | 只存必要字段 | 超限 → 下调 `max_files` / 丢弃重建 |

> 硬纪律：**`query()` 永不扫盘、永不阻塞**；扫描/监听只在后台线程。这是 ≤30ms 与「不呆滞」的前提。

---

## 五、问题 4：与拓扑 / 可写路径 / 审批的冲突

| 事项 | 判定 | 依据 |
|---|---|---|
| 与现有 `modules/` 拓扑冲突？ | **无冲突**；但需新增模块17 行 + `模块16→模块17` 边 | `工程目录拓扑.md`（当前 16 模块，模块16 行 ~L120） |
| `modules/` 可写？ | **可写**（§4.1 允许 `modules/`） | `AGENTS.md §4.1` |
| 命名合规？ | `模块17_文件补全索引` 符合 `模块N_中文名` | `rules-2 §二` |
| 模块级 AGENTS？ | **由 s0301 在首次启用时生成，禁止手写** | `AGENTS.md §4.6` / 拓扑 §五 |
| 新建模块需人类批准？ | **需要**（结构性/近不可逆，§4.11 奠基性权衡 + 拓扑为真相源） | `AGENTS.md §4.11` |
| `public/schema`？ | v1 不要；v2 要，且走 s0601 + 人类批准 | `§4.12` / `§4.5` |
| 与 f42 J1/J4/J5 冲突？ | **不冲突**（本地文件扫描不建第二桥/第二真相、不写桥/F702） | `AUDIT_NOTE.md:13-15` |
| 写 `test_reports/f42/**`？ | 允许（证据域） | `AUDIT_NOTE.md:16`（J11） |
| 写入 `layout.rs`/`app.rs` 的单写者纪律？ | 必须遵守（S3=layout、S2=app 各单写） | `AUDIT_NOTE.md:83` |

**需人类批准的点（逐条）**：
1. 新建模块17 + `工程目录拓扑.md` v9 登记 + DAG 边（模块16→模块17）。
2. `modules/模块17/` 的第三方依赖（`ignore`/`nucleo`[/`notify`]）。
3. v2：`public/schema/filecompletion/` 走 s0601。
4. v2：GUI 接线（跨支线协同，TSL/§4.15）。

---

## 六、问题 5：v1 / v2 边界

### v1（最小可行，仅 TUI）
- 模块17 crate：扫描 + ignore + 上限/hard-skip + 文件名模糊 + 收窄 + top-k + 状态/事件。
- TUI 接线：输入 `@` 触发 → 弹窗（复用 Palette 形态）；↑↓/Tab/Enter 选择；插入 `@<relpath> `。
- 无 watcher、无内容索引、无 schema、无 GUI。
- 插入形态与 GUI `refChip.ts` 对齐：`@<relpath>`（v1 无行段；未来可扩 `@path#Lx-y`）。

### v2（增量 + 复用）
- `notify` 增量 + mtime/size 指纹；可选内容索引（默认关）。
- `public/schema/filecompletion/`（s0601） + golden corpus 对外化。
- GUI 接线 seam：TS port（推荐）或 stdio sidecar（兜底）；跨支线协同。

### 明确排除
- 原 PR-057 的 **agent / reference / MCP 候选源**：人类裁决限定为「TUI 本地文件扫描」，故 **v1/v2 均不含**；如恢复须人类重新授权（记为 v3 候选）。
- 本地 HTTP 服务：**否决**。

---

## 七、实施波次与写面隔离

| 波次 | 交付 | 写面（文件） | owner / 单写 |
|---|---|---|---|
| W0 前置 | `cargo` 路径依赖可行性验证（中文路径）；crate 可用性（离线 vendor） | 仅临时目录/证据 | 模块17 owner（P0 冒烟） |
| W1 模块17 core | crate 骨架 + walk/index/matcher + 单测 + corpus | `modules/模块17_文件补全索引/**` | 模块17 单写 |
| W1 TUI 接线 | `@` 触发、弹窗（复用 Palette）、键路由、插入、tick 折叠 | `模块16/Cargo.toml`（加 path dep）、`src/app.rs`（S2）、`src/ui/layout.rs`（S3）、`src/ui/palette.rs`（仅 `PaletteKind::FileRef` 1 处，需取 token） | S2/S3 各自单写；palette.rs 共享取 token |
| W1 证据 | 性能冒烟（冷扫/热查/输入延迟）+ 红先证 | `test_reports/f42/**` | 证据域 |
| W2 增量 | notify + mtime/size + 去抖 | 模块17 `src/watch.rs`、`Cargo.toml` | 模块17 单写 |
| W2 契约 | `public/schema/filecompletion/` + corpus 外化 | `public/schema/filecompletion/**`（s0601/Geass） | Geass（人类批准后） |
| W2 GUI seam | TS port 或 sidecar + 契约测试 | 模块8（未来）/ 模块17 `src/bin/serve.rs` | 跨支线协同（TSL） |

**最小侵入实现要点（复用现有 Palette，不新造弹窗栈）**：
- `palette.rs` 仅加 `PaletteKind::FileRef` 一个枚举变体（`src/ui/palette.rs:11-16`）。
- `layout.rs`：`render_palette` 标题分支加 FileRef（`src/ui/layout.rs:789-792`）；`handle_palette_key` 加 FileRef 分支（Tab/Enter 接受，`src/ui/layout.rs:1049-1085`）。
- `app.rs`：`after_input()`（`src/app.rs:376-396`）加「光标前最近 token 以 `@` 起头」判定 → 打开/更新 FileRef 面板并查询；`tick()`（`src/app.rs:82-114`）折叠 `IndexHandle::poll_events()`；接受时 `composer.set_text(insert_token)`。
- token 提取（`@` 起点、遇到空白截止、支持 `@dir/` 收窄）放在 TUI 侧（`app.rs` 或新 `src/ui/file_complete.rs` 纯函数，便于单测）。

---

## 八、风险与回退

| # | 风险 | 影响 | 缓解 / 回退 |
|---|---|---|---|
| R1 | Cargo **中文路径** path 依赖不兼容 | W1 阻塞 | W0 先冒烟；退路：crate 放 ASCII 子目录（`.../fileindex`）+ 在 `modules/` 建 `[workspace]`；仍不行 → 申请顶层 `crates/`（需人类授权） |
| R2 | 离线无 `ignore`/`nucleo`/`notify` | 需自实现 | 先查 registry/vendor；退路：最小 glob + fzy scorer（LOC +300–500，性能仍可接受） |
| R3 | 大仓冷扫卡顿 | 卡首屏 | 后台预热 + 上限 + partial + `truncated`；事件循环零阻塞 |
| R4 | Rust / 未来 TS 行为漂移 | 双端不一致 | golden corpus 钉死输入→期望排序；契约测试两跑 |
| R5 | 模块化属过度前置 | 仪式成本 | 若人类否决模块17：退 **inline `src/complete/` 子模块**（同一 trait/协议），后续再提取；不影响 v1 能力 |
| R6 | `palette.rs` 共享文件写冲突 | 并行冲突 | 仅 1 枚举变体；先取 token；或将 FileRef 状态独立成 `file_palette` 字段（完全绕开 palette.rs） |
| R7 | v2 watcher 资源 | 资源告警 | 单 watcher + 去抖 + 有界队列；守 §4.16 |
| R8 | `@` 语义与 GUI 不一致 | 提示词不可移植 | v1 即对齐 `@relpath` / `@path#Lx-y` 语法（`refChip.ts:123-126`） |

**回退策略（低爆炸半径）**：
- 全程 **add-only**：新增模块17 + 在 `@` 分支插入能力；**不改桥/核/public/其他模块**。
- `@` 能力可用环境开关 `EUREKA_TUI_AT_COMPLETE=0` 关闭（默认开）；关闭时行为回退到「`@` 当普通字符」。
- `IndexHandle` 空闲即零开销；删除依赖 + 去掉触发分支即可完全回退。

---

## 九、待人类裁决清单（选择题）

| # | 事项 | 选项 | 推荐 |
|---|---|---|---|
| A1 | 是否建模块17 | (a) 建模块17（Rust crate + 协议 seam）；(b) v1 inline `src/complete/`，GUI 时再提取 | **(a)**（已论证 GUI 复用/双消费者/性能隔离） |
| A2 | 模块名 | `模块17_文件补全索引` / `模块17_补全索引` / 其他 | 首个 |
| A3 | 是否批准第三方依赖 | `ignore` + `nucleo`（v1）/ `notify`（v2） | 是 |
| A4 | v2 是否加 `public/schema`（s0601） | (a) 到 GUI 接线时再加；(b) 现在加 | **(a)**（demand-first） |
| A5 | GUI 复用路径 | (a) TS port + corpus；(b) stdio sidecar | **(a)**；强一致诉求再 (b) |
| A6 | `@` 范围 | (a) 仅本地文件（人类已裁）；(b) 恢复 agent/reference/MCP | **(a)** |

---

## 十、附：关键 file:line 索引

- `Composer` 纯逻辑边界：`modules/模块16_TUI终端面/src/ui/composer.rs:1-11`
- `Palette` / `PaletteKind`：`src/ui/palette.rs:11-33`
- `after_input()`（斜杠同步点，`@` 触发挂点）：`src/app.rs:376-396`
- `on_char` → `after_input`：`src/app.rs:223-231`
- `tick()`（后台事件折叠点）：`src/app.rs:82-114`；`poll_history`：`src/app.rs:798`
- `run()`（`IndexHandle::spawn` 挂点）：`src/app.rs:1130-1155`
- `render_palette()`：`src/ui/layout.rs:768-828`；`handle_palette_key()`：`src/ui/layout.rs:1049-1085`；`Char` 分支：`src/ui/layout.rs:1401-1405`
- Cargo 依赖：`modules/模块16_TUI终端面/Cargo.toml:17-22`
- 工作目录：`src/app.rs:1108-1113`
- GUI `@` token 语法：`modules/模块8_IDE协同面/src/refChip.ts:123-126`
- 拓扑（16 模块，模块16 行）：`.trae/specs/工程目录拓扑.md:120`
- MDLT 用例：`test_reports/f42/mdlt/recipes/prompt.yaml:425-438`
- HD5 裁决（本地扫描）：`test_reports/f42/wiring/WIRING_GAPS.md`（HD5 行）；`AUDIT_NOTE.md:13-16,83`
