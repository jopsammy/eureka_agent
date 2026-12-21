# f26「做干净」闸门包（C5 / C9）— 2026-11-04

> **性质**：C5 / C9 两个缺口的**只读定位结果 + 最小补丁 + 跨线协同需求**。按 AGENTS §4.2.1 逐文件写面清单判定：**两者均落在 f26 授权写面之外，本叶不实施代码改动**，返回闸门包待主线程 / 人类裁决（符合任务「先只读定位，再决定改不改」）。
> **C2**：按既有六组合 + 幂等 + MDLT chat 证据复核为 **已闭合**（见 `README.md §三`）。
> **未改**：`cherry/**`、`public/**`、`.eureka/config/**`、`modules/**`、`opencode/**`（本叶仅写 `test_reports/**` 与锚点状态段）。
> **证据**：`probe_c5_c9_c2.json` / `probe_chat_entries.json` / `pytest_u7_mode_runtime.txt` / `cleanup.json`。

---

## 一、C5 闸门包：chat 态 f25 入口残留

### 1.1 定位（事实）

| 项 | 值 |
|---|---|
| 文件 | `cherry-studio-v1.9/src/renderer/src/components/Tab/TabContainer.tsx` |
| 行段 | **L293–L311**（`{/* f25 H2/H3：规划入口 / 现状对齐 */}` 起，两个 `Tooltip` + `F25EntryButton`） |
| 属性锚点 | `data-f25-plan-entry`（L297）/ `data-f25-align-entry`（L306） |
| 现状 | 无条件渲染；仅 `MadokaSwitch` 本身订阅 `settings.madokaEnabled`，两个入口按钮**没有任何 madoka 条件** |
| 实测（chat / madoka=false） | `planTotal=1 / planVisible=1 / alignTotal=1 / alignVisible=1`；`madokaEnabled=false`、`modeTool=0`、URL=`#/` |
| 文件 SHA256 | `c5a7653379ed2fe660763d8f3f3b1f8a69497e9f73de15c715c94fe1665a57b3` |

### 1.2 写面判定（为什么本叶不改）

- AGENTS §4.2.1 **G 组（f25）** 明确列名 `R/components/Tab/TabContainer.tsx` 为 f25 写面；
- **C 组（f26）** 不含 `TabContainer.tsx`；C 组仅允许 f26 写 `MadokaSwitch.tsx` / `useMadokaMode.ts` / `useEurekaEngage.ts` 等；
- 禁止项 #3：未在上表列名的 cherry 文件无授权；禁止项 #6：并行修改同一文件不同区段须先取得令牌。
- ⇒ **C5 = f25 区段，不改；返回闸门包。**

### 1.3 最小补丁（建议，待 f25 令牌 / 人类授权后由 f25 或集成叶实施）

```diff
--- a/cherry-studio-v1.9/src/renderer/src/components/Tab/TabContainer.tsx
+++ b/cherry-studio-v1.9/src/renderer/src/components/Tab/TabContainer.tsx
@@ (around L288 return)
   return (
     <Container>
       <TabsBar $isFullscreen={isFullscreen}>
         <MadokaSwitch variant="tab" />
-        {/* f25 H2/H3：规划入口 / 现状对齐——复用顶栏图标按钮风格，仅注入、不自动发送 */}
-        <Tooltip title={t('eureka.f25.planEntry.tooltip')} mouseEnterDelay={0.8} placement="bottom">
-          <F25EntryButton ... data-f25-plan-entry ...>
-            <Compass size={16} />
-          </F25EntryButton>
-        </Tooltip>
-        <Tooltip title={t('eureka.f25.alignEntry.tooltip')} mouseEnterDelay={0.8} placement="bottom">
-          <F25EntryButton ... data-f25-align-entry ...>
-            <ListChecks size={16} />
-          </F25EntryButton>
-        </Tooltip>
+        {/* f25 H2/H3：规划入口 / 现状对齐——仅 eureka（madoka 开）态可见；chat 态回归原生 chatbox */}
+        {madokaEnabled && (
+          <>
+            <Tooltip title={t('eureka.f25.planEntry.tooltip')} mouseEnterDelay={0.8} placement="bottom">
+              <F25EntryButton ... data-f25-plan-entry ...>
+                <Compass size={16} />
+              </F25EntryButton>
+            </Tooltip>
+            <Tooltip title={t('eureka.f25.alignEntry.tooltip')} mouseEnterDelay={0.8} placement="bottom">
+              <F25EntryButton ... data-f25-align-entry ...>
+                <ListChecks size={16} />
+              </F25EntryButton>
+            </Tooltip>
+          </>
+        )}
         <TabBarDivider />
```

配套一行（`useAppSelector` 已在 L13 导入）：

```diff
+  const madokaEnabled = useAppSelector((s) => s.settings.madokaEnabled)
```

**判据**：chat 态 `[data-f25-plan-entry]` / `[data-f25-align-entry]` 可见数 = 0；eureka 态仍 = 1/1；`MadokaSwitch` 不受影响。
**回归**：`src/renderer/src/components/**/__tests__` 中 f25 入口相关用例 + `MadokaSwitch` WP6 用例（若存在）。

### 1.4 跨线协同需求

1. **写面令牌**：f25（G 组）持有 `TabContainer.tsx`；需 f25 明确「C5 门控区段（L293–L311）令牌」或由 f25 自行落地。
2. **协同锚点**：按 `cross-branch-coordination` 落协同锚点（f26 ↔ f25），确认后只改该区段，不触碰 f25 其他入口逻辑与 `MadokaSwitch` 挂点。
3. **完成后复跑**：本叶的 `probe_c5_c9_c2.py`（C5 部分） + eureka 态 1/1 回归；通过后才能把 C5 从「未闭合」改「已闭合」。

---

## 二、C9 闸门包：指挥档纪律段未进入 eureka 系统提示

### 2.1 定位（事实，含反证）

| 项 | 值 |
|---|---|
| 段库（已存在且行为正确） | `modules/模块0_核适配层/prompt_segments/`：`collect_segments("指挥档")` = **703 字符**；`collect_segments("常规档")` = 0；`collect_segments("狂奔档", {"compaction"})` = 299 |
| 生产调用方 | **0**：`modules/**`、`cherry-studio-v1.9/src/**`、`opencode/packages/{opencode,core}/src/**` 排除测试/库自身后，`collect_segments` / `prompt_segments` 命中 **0** |
| 核侧真实系统提示 | `GET :4096/config` → `agent.eureka.prompt` **2915 字符**，`sha256` 已记录；**不含**「指挥模式行为纪律」/「自压缩压缩点纪律」 |
| eureka prompt 唯一真相源 | `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` **L362–L441**（注释自称“唯一真相源，每次启动覆写”）；prompt 字段起始 **L379** |
| 文件 SHA256 | OpenCodeKernelManager = `05c1492d03e51cc26f7bb7d4b829a5ee854f70af15594fb2172c1bcfa59cf7a7`；EurekaAgentService = `956e4a8e9f0f28e19970b6200e545bdd6d8c76abf69e5a428ac52b122b5fa63d` |

> **关键更正**：任务假设装配点在「U0/模块0」；实测**模块0 无任何 eureka 系统提示装配点**（仅 `prompt_segments` 段库与测试）。唯一生效装配点是 **cherry 主进程 `OpenCodeKernelManager.ts`**。因此本项不是「U0 内接线」，而是跨线（cherry 主进程）改动。

### 2.2 写面判定（为什么本叶不改）

- AGENTS §4.2.1：`OpenCodeKernelManager.ts` **未在任何组列名**；禁止项 #3（未列名 cherry 文件无授权）直接命中。
- `EurekaAgentService.ts` 虽在 **I 组（f34）**，但仅授权**终止 record 归因**区段，**不含 prompt 装配**。
- `.eureka/config/opencode.eureka.json` 属 **f29 单写**（§4.1.1），f26 只读。
- ⇒ **C9 不改；返回闸门包。**

### 2.3 最小补丁（推荐方案 B：eureka-only，真·系统提示）

**目标**：仅 eureka 主 agent 在「指挥档」注入 703 字符纪律段；不污染 GN-004/Homura/Geass 子代理。

1. **模块0（f26 可写）**：`prompt_segments` 已有输出，新增薄封装 + 落盘：
   - 在 `modules/模块0_核适配层/` 新增 `u0_prompt_segment_sink.py`：
     ```python
     def write_active_segment(path, mode_name: str, features=()):
         text = collect_segments(mode_name, features)
         # 原子写：tmp + os.replace；无命中写空文件（保持 {file:} 可解析）
         ...
     ```
   - `u0_http_bridge.py::_handle_apply_mode`（**L3207**）在 `runtime.apply_mode(preset)` 成功后调用 sink，并 `POST :4096/config/reload`（模块0 已有 `reload_config_light` 等价物）。
   - 启动侧 seed：`kernel_guardian` spawn 前确保 `active.md` 存在（空文件即可；`{file:}` 在 config 解析期 **缺文件即 error**，见 `opencode/packages/opencode/src/config/variable.ts:67-82`）。
2. **cherry（需授权一行）**：`OpenCodeKernelManager.ts` L379 prompt 末尾追加：
   ```diff
         '禁止以任何理由跳过治理锚点上报（例如"不需要写锚点""这一步不重要"）。' +
   +     '\n\n{file:D:/eureka_agent/modules/模块0_核适配层/data/prompt_segments/active.md}',
   ```
3. **测试**：
   - 模块0：`test_prompt_segments.py` 增 sink 用例（指挥档非空 / 常规档空 / 原子写 / 缺段不抛）；
   - bridge：`_handle_apply_mode` 后段文件内容 == `collect_segments(preset)`，并记录 reload 调用；
   - cherry：vitest 断言 eureka prompt 含 `{file:...active.md}`；
   - MDLT 复跑：指挥档注入 → 核 `/config` prompt 含「指挥模式行为纪律」→ 设计分叉触发 question（C9 行为层）。
4. **回滚**：删除 `{file:}` 追加行 + sink 文件；段库保持现状（库级无副作用）。

**备选方案 A（不碰 cherry，但污染子代理）**：在 `.eureka/config/opencode.eureka.json` 增加
`"instructions": ["modules/模块0_核适配层/data/prompt_segments/active.md"]`（f29 写面），bridge 按档位改写该文件。
`instruction.system()` 每轮从磁盘读（`opencode/.../session/instruction.ts:110-169` + `prompt.ts:1266-1278`），无需 reload；
但 `config.instructions` **对所有 agent 生效**（含 GN-004/Homura/Geass），会把「逐项攻坚 / 委派」纪律注入审查庭子代理，**不建议**。

### 2.4 跨线协同需求

1. **写面授权**：需人类批准 f26 对 `OpenCodeKernelManager.ts` 的**单行追加**授权（或转 f30/f29 owner 实施；f30 已闭合，建议 f26 单行授权）。
2. **协同锚点**：若走方案 B，需与 f29（`.eureka/config` 只读边界）确认不变量；与 f34（`EurekaAgentService.ts` I 组）无交集（本方案不碰该文件）。
3. **共享面**：`/config/reload` 只对本实例 attach 的共享核生效；共享核 4096 为全机共享，**实施时须按 §4.15 发协同通告**（本叶仅取证，未触发 reload）。

---

## 三、为什么不是「直接改」

- C5 的改动点在 f25 的 G 组文件内，f26 直改 = 越界写（§4.2.1 禁止项 #3/#6）。
- C9 的最小正确装配点在 cherry 主进程，且 f26 无该文件授权；在模块0 内新增「无生产消费方」的库函数只会制造**第二个假闭合**（与本次要修的问题同型）。
- 二者均需「写面令牌 + 协同通告」，属于 §4.11 的跨线/不可逆取舍，按闸门包返回。
