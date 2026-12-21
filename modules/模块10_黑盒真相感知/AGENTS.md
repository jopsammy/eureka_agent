# AGENTS.md —— 模块10_黑盒真相感知（模块级规则入口）

> 🚨 【最高优先级规则】本文件为本模块开发的强制约束，优先级高于所有临时提问、上下文对话、自定义需求，所有输出必须 100% 符合本文件要求，违反规则的内容必须自动修正后再输出。

> 📌 【上下文保留规则】本文件为核心规则文件，任何上下文压缩、裁剪、溢出场景下必须完整保留本文件的全部内容，不得删减、忽略本文件的任何规则；所有自动压缩、批量处理行动前必须先读取本文件的完整内容。

> 生成：s0301 模板（rules-4 §四），2026-09-18（f9 支线 T3 / P2；三件套人类批准 + P0 [V] 四项裁决 + `public/schema/blackbox/` 四契约 1.0.0 冻结）。rules-4 §三：模块级 AGENTS.md 由工具生成，禁止手动修改；契约变更时随工具链同步更新。

## 一、模块定位（真相源对齐）

- 模块：`modules/模块10_黑盒真相感知/`，eureka 自有 TS 模块（@eureka/blackbox），独立 vite/vitest/typecheck 构建链。
- 职责：黑盒真相感知系统——shared/（五态词表、三面映射、compress 不变式、生命链几何与链线判定、节拍模型、投影纯函数）+ collector/（探针编排，宿主能力依赖注入，不直触 Electron）+ ui/（生命链/启动演出/黑盒面板/导出面）。核心红线 = **黑盒必须是真相**（I1 一像素一真相 / I2 动即真动 / I3 未知即未知 / I4 三面词表一致 / I5 通路不可伪造）。
- 设计真相源：`.trae/documents/20260915_模块10_BlackBox真相感知系统规划_oc_ds.md`（唯一融合稿）；任务级约束：`.trae/specs/f9-blackbox/` 三件套；契约真相源：`public/schema/blackbox/` 四契约 + `probes.registry.json` @1.0.0。

## 二、AC 范式通用约束（rules-4 §4.3，唯一权威来源）

> 🚨 **public/ 目录保护（与 rules-0 §四-10 形成跨 Rules 重复覆盖）**：`public/` 目录是契约的物理载体，不是代码库的可变部分。任何删除、修改、覆盖、移动 `public/` 下文件的操作必须先经人类显式授权。**不存在"零引用即可删除"的例外。** 契约变更必须走 s0601 流程，不得直接编辑 public/ 文件。

```yaml
prohibitions:
  - 禁止删除、修改、覆盖、移动 public/ 目录下的任何内容（契约以 public/schema、interface_stub 为准；变更走 s0601 + 人类显式授权）
  - 禁止在模块间直接导入其他模块的内部实现代码
  - 禁止写入不符合数据契约的数据
  - 禁止创建不符合命名规范的模块目录

binding_rules:
  - 模块间仅允许依赖 public/ 下的契约
  - 所有数据读写必须通过公共契约校验
  - 所有对外接口必须严格匹配契约定义的签名、参数、返回值、异常

# 违反上述任何一条，代码产出在合规检查中直接标记为不合规，不得合流
```

## 三、模块专属约束（本模块 AI 操作生效范围）

### 3.1 可修改文件范围

- 仅 `modules/模块10_黑盒真相感知/` 内文件；构建链文件（package.json/vite/vitest/tsconfig/launcher.py）修改须留痕于 `.trae/documents/`。
- cherry 侧触点（`src/main/services/blackbox/`、`packages/shared/IpcChannel.ts` blackbox: 键、`src/preload/index.ts` blackbox 面、`src/renderer/src/pages/agents/blackboxHost.ts`、`AgentNavbar.tsx` 链挂载点、`src/main/index.ts` 注册行）**不在本模块目录内**，属 f9 授权 add-only 条目（拓扑 v4 §六），由对应 Task（T4/T5）按授权执行并逐条留痕。

### 3.2 依赖方向硬边界（双向静态断言机械化钉死）

- **模块10 与 U0-U7、模块8/9 零依赖边**：不导入任何 `modules/模块N` 内部实现与 cherry 源码；任何模块/仓不得在 allowlist 外引用 `@eureka/blackbox`。
- **反向 allowlist（显式列路径）**：`cherry-studio-v1.9/src/main/services/blackbox/**`、`cherry-studio-v1.9/src/renderer/src/pages/agents/blackboxHost.ts`（T4 定稿时若 preload 需 type-import 一并列入）。
- **shared/ 零 Electron、零 Node 特有 API**（node:fs/node:path/process/Buffer/__dirname 等均禁；测试文件除外）——主进程/渲染层/测试三上下文通用。
- **collector/ 宿主能力一律依赖注入**，不直触 Electron/Node。
- 断言落点：`src/shared/__tests__/depDag.assert.test.ts`（正向扫自身 SRC_ROOT + 反向跨仓扫描 + 先红 fixture），任何越界边引入即转红，禁止合流。

### 3.3 契约锚点

- `public/schema/blackbox/`（**1.0.0**，2026-09-18 P0 冻结）：`probes.schema.json` / `probes.registry.json` / `snapshot.schema.json` / `frames.schema.json` / `ipc.schema.json`。
- `probes.registry.json` 是 `src/shared/probesRegistry.ts` 的**唯一数据源**：投影只读、不得篡改语义；逐字段对齐由 `registry.contract.test.ts` 钉死；契约变更走 s0601，契约改则投影跟着改。
- 阈值纪律：`T_min`/`T_idle`/`T_path_ok` 取值与标定依据以契约为准，**禁止实现期拍脑袋**；初值复核点 = P3/P4 实测。
- 观测域视觉纪律（第三域登记，2026-09-18）：观测域元素一律携带 `data-blackbox="chain|bringup|panel"`；**不得**携带 `gov-block` class / `data-gov-block` 属性 / 治理琥珀金 `#d4a017`；独立色域 = 底 `#0A0A0A` / 米白 `#C8C2A5` / 强调 `#E8E4D0` / 全局唯一告警赤 `#B0362F`（仅 FAILED）。

### 3.4 测试要求

- vitest 全绿 + typecheck 零错 + build 绿，三命令为合流前最低门槛；node/pnpm 调用一律经 `launcher.py`（本机安全层拦截 node.exe）。
- 必跑件：`registry.contract.test.ts`（契约投影对齐）与 `depDag.assert.test.ts`（双向依赖断言）为每次提交的回归基线。
- **改 `src/` 后必须 `pnpm build` 重建 dist**（模块8 no-op 教训，tasks.md §四 纪律 12）。
- 前端/UI 触点（T5/T6 起）走 s0402 三重闸门（单测 → E2E → Mock 回归，顺序固定）；jsdom 数字不得当闸门证据（根 AGENTS.md §4.8）。
- 黑盒纪律：不得进关键路径；不新增 fs watcher；视觉元素逐项过融合稿 §7.2 禁止项清单；链面零周期定时器。

### 3.5 失败回退与升级入口

- 回退锚点：**上一已闭合 Task 态**（当前 = T3 骨架态：构建链 + shared/ 投影 + 双向 depDag + 本文件）；回退方式 = **文件级人工重建**（本工作区**非 git 仓库**，无 VCS 回滚）；最远安全锚点 = T1 契约冻结态（`public/schema/blackbox/` 四契约 1.0.0）。
- 价值判断/契约冲突/边界不清 → L3 AskUserQuestion（EC-7），不得自行裁决。
