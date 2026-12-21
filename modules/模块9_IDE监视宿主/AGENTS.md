# AGENTS.md —— 模块9_IDE监视宿主（模块级规则入口）

> 🚨 【最高优先级规则】本文件为本模块开发的强制约束，优先级高于所有临时提问、上下文对话、自定义需求，所有输出必须 100% 符合本文件要求，违反规则的内容必须自动修正后再输出。

> 📌 【上下文保留规则】本文件为核心规则文件，任何上下文压缩、裁剪、溢出场景下必须完整保留本文件的全部内容，不得删减、忽略本文件的任何规则；所有自动压缩、批量处理行动前必须先读取本文件的完整内容。

> 生成：s0301，2026-09-11（F7 G-0 Task 0.3；Q1 人类裁决立项 + spec 三件套人类批准）。rules-4 §三：模块级 AGENTS.md 由工具生成，禁止手动修改；契约变更时随工具链同步更新。

## 一、模块定位（真相源对齐）

- 模块：`modules/模块9_IDE监视宿主/`，eureka 自有 TS 模块（@eureka/watcher-host），独立 vite/vitest/typecheck 构建链。
- 职责：watcher 子系统宿主——shared/host/client 三层九单元：@parcel/watcher（backend:'windows' 钉死）主引擎 + fs.watch recursive 降级、utilityProcess 隔离 + 看门狗、InterestRevalidator 复验地板、host_protocol 编解码。**G-5 起帧通路已全链接线**（`engine.onFrames → Debouncer → FileViewGuard → FrameEmitter`）+ 复验地板/指纹镜像/recover 差异补帧真身就位（`host/pipeline/hostPipeline.ts` 承载，D-2 同源单例 Guard）。
- 设计真相源：`.trae/documents/20260906_模块0_F7支线融合定稿v3_watcher极致优化.md`（含增强A/B/C 全文生效）；任务级约束：`.trae/specs/f7-watcher-optimization/` 三件套。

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

- 仅 `modules/模块9_IDE监视宿主/` 内文件；构建链文件（package.json/vite/vitest/tsconfig）修改须留痕于 `.trae/documents/`。
- cherry 侧触点（idePanelIpc 瘦身、`watcher/client/` 八件：watcherHost(I2 接口+工厂)/watcherHostClient/hostLifecycle/watchdog/frameReconciler/stateMirror/inProcessHost/utilityProcessHost、gateState 旁路）**已于 G-3b/G-4/G-5 落盘闭合**（G-5 起生产缺省经 `createWatcherHostFromEnv()` 走 `UtilityProcessHost`，kill-switch `WATCHER_HOST_CLIENT=inprocess`）；不在本模块目录内，后续变更仍按对应 Task 授权执行。

### 3.2 依赖方向硬边界（静态断言机械化钉死）

- **模块9 ↔ 模块8 零依赖边**；模块9 不导入任何其他 modules/ 内部实现，任何模块不导入模块9 内部实现（cherry 仅经 client 薄挂点 + dist 消费）。
- **host ↔ client 仅经 MessagePort**（host_protocol 契约消息），禁止共享内存/直接函数调用跨层。
- **shared/ 零 Electron、零 Node 特有 API**（node:fs/node:path/process/Buffer/__dirname 等均禁；测试文件除外）——须在主进程/子进程/测试三上下文通用。
- FsEventFrame 直接投影 `public/schema/ide_panel/frames.schema.json`，**不转引模块8**。
- 断言落点：`src/shared/__tests__/depDag.assert.test.ts`，任何反向边引入即转红，禁止合流。

### 3.3 契约锚点

- `public/schema/ide_panel/host_protocol.schema.json`（**1.1.0**：1.0.0 V0.5 冻结 → 2026-09-11 s0601 MINOR 补口）：protocol.ts 的唯一真相源；**16 消息类型**（主→子 8 / 子→主 8）+ 统一信封 + 3 错误码 + 条件约束四处；契约变更走 s0601。
- 窗口常量集中 `src/shared/clocks.ts` 单点（标定纪律：逐条带设计档依据注释）。**G-5 起已无占位常量**——`FINGERPRINT_MIRROR_SNAPSHOT_INTERVAL_MS` 按 G-1a stat-only 成本实测标定为 30s（占空比 ~0.03%）；若再引入占位常量，须显式标注「禁止作为性能断言依据」。

### 3.4 测试要求

- vitest 全绿 + typecheck 零错 + build 绿，三命令为合流前最低门槛。
- 契约投影测试（protocol.contract.test.ts）与依赖断言（depDag.assert.test.ts）为每次提交的必跑件。
- 前端/UI 触点（V4 QUIESCED 可视若做）走 s0402 三重闸门。

### 3.5 失败回退与升级入口

- 回退锚点：**上一已闭合 Task 态**（当前 = G-6b 后态：帧通路全链 + 复验/镜像/recover + 子→主 seq-gap 发射点就位；G-6a 为模块9 源码最后一次改动，G-6b 为纯测量态、模块9 源码零改动）；回退方式 = **文件级人工重建**（本工作区**非 git 仓库**，无 VCS 回滚；GN-004 OV-5 已登记）；最远安全锚点 = G-0 冻结态（骨架 + shared/ 五件）。
- 价值判断/契约冲突/边界不清 → L3 AskUserQuestion（EC-7），不得自行裁决。
