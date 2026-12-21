# GN-004 证据包 · F41 U1 eureka agent model 回填

> 目的：对 `f41-u1-backfill-20261121-01` 的 HARD_BLOCK（“仅有路径、无可核验内容”）提供**可内联读取**的代码片段、单测/类型输出与活测证据摘要。原始文件路径仍保留在文末。

## 1. 代码（AgentService.ts，改后真值）

### 1.1 模块级状态（`AgentService.ts:33-37`）

```ts
const logger = loggerService.withContext('AgentService')

// U1（2026-11-21，变更档 20261121_模块0_dev实例seed与历史加载.md §2.2）：eureka 行
// 空绑定的后台回填——有界重试阶梯（模块级单一 timer + active 标志防重入）。
const EUREKA_BACKFILL_DELAYS_MS = [3000, 6000, 12000, 24000]
let eurekaBackfillTimer: NodeJS.Timeout | null = null
let eurekaBackfillActive = false
```

### 1.2 `initEurekaAgent`（`AgentService.ts:401-435`）

```ts
async initEurekaAgent(): Promise<BuiltinAgentInitResult> {
  try {
    const database = await this.getDatabase()
    const existing = await database
      .select({ id: agentsTable.id, model: agentsTable.model })
      .from(agentsTable)
      .where(and(eq(agentsTable.type, 'eureka'), isNull(agentsTable.deleted_at)))
      .limit(1)
    if (existing[0]) {
      // U1（2026-11-21）：既有行同样可能为空绑定（建行早于渲染层 seed 导入）——
      // 仅当 model === '' 时挂后台有界回填；非空一律不动（不覆盖用户/历史绑定）。
      this.scheduleEurekaModelBackfill(existing[0].id, existing[0].model)
      return { agentId: existing[0].id }
    }
    const projectRoot = process.env.EUREKA_PROJECT_ROOT || getProjectRoot()
    const model = await this.resolveEurekaDefaultModel()
    const agent = await this.createAgent({
      type: 'eureka',
      name: 'eureka',
      description: `Eureka Agent (Eukaryon-governed) - 工作目录 ${projectRoot}`,
      instructions:
        "You are Eureka, an assistant governed by the Eukaryon governance layer. Answer in the user's language. 能力由 opencode 内核 eureka agent 提供",
      model,
      accessible_paths: [projectRoot],
      configuration: { permission_mode: 'default', max_turns: 100, env_vars: {} }
    })
    logger.info('Created built-in eureka agent', { id: agent.id, projectRoot, model })
    // U1（2026-11-21）：首次启动同样存在「建行早于 seed 导入」竞态（实测 ~7s）——
    // 空绑定行挂后台有界回填，不阻塞 bootstrap。
    this.scheduleEurekaModelBackfill(agent.id, model)
    return { agentId: agent.id }
  } catch (error) {
    logger.error('Failed to init eureka agent', error as Error)
    return { agentId: null, skippedReason: 'error' }
  }
}
```

### 1.3 回填三方法（`AgentService.ts:454-518`）

```ts
  /**
   * U1（2026-11-21，变更档 20261121_模块0_dev实例seed与历史加载.md §2.2）：
   * eureka 行 `model=''` 时的后台有界回填。
   * 语义：仅回填 `''`（建行降级值）；非空（含桩行的 undefined/null）一律不碰，
   * 不覆盖用户/历史绑定；不阻塞 initEurekaAgent / bootstrap；单链防重入。
   */
  private scheduleEurekaModelBackfill(agentId: string, currentModel: string | null | undefined): void {
    if (currentModel !== '') return
    if (eurekaBackfillActive || eurekaBackfillTimer) return
    eurekaBackfillActive = true
    this.armEurekaModelBackfill(agentId, 0)
  }

  private armEurekaModelBackfill(agentId: string, attempt: number): void {
    const delay = EUREKA_BACKFILL_DELAYS_MS[attempt]
    if (delay === undefined) {
      eurekaBackfillActive = false
      eurekaBackfillTimer = null
      return
    }
    const timer = setTimeout(() => {
      eurekaBackfillTimer = null
      void this.tryBackfillEurekaModel(agentId, attempt)
    }, delay)
    timer.unref?.()
    eurekaBackfillTimer = timer
  }

  /**
   * 单次回填尝试：拿到非空默认模型 → 条件 UPDATE（仅当该行仍为空绑定）。
   * 0 行 = 他人已回填 / 用户已选 → 静默放弃；异常 / 仍无模型 → 静默进入下一档。
   */
  private async tryBackfillEurekaModel(agentId: string, attempt: number): Promise<void> {
    try {
      const model = await this.resolveEurekaDefaultModel()
      if (model !== '') {
        const database = await this.getDatabase()
        const updated = await database
          .update(agentsTable)
          .set({ model, updated_at: new Date().toISOString() })
          .where(and(eq(agentsTable.id, agentId), eq(agentsTable.model, '')))
          .returning({ id: agentsTable.id })
        if (updated.length > 0) {
          logger.info('Backfilled built-in eureka agent model', {
            agentId,
            model,
            source: 'modelsService.getModels'
          })
        }
        eurekaBackfillActive = false
        return
      }
    } catch (error) {
      // 后台链不得抛 unhandled rejection；静默（debug 级，不刷屏）。
      logger.debug('Eureka model backfill attempt failed', {
        agentId,
        attempt,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    if (attempt + 1 >= EUREKA_BACKFILL_DELAYS_MS.length) {
      eurekaBackfillActive = false
      return
    }
    this.armEurekaModelBackfill(agentId, attempt + 1)
  }
```

### 1.4 diff（U1 delta 节选；注意：同目录 `AgentService.git.diff.txt` 是**旧 HEAD 全量 diff**，含约 170 行非本任务历史未提交改动，不得当作 U1 delta）

U1 精确落点：`:33-37`（模块级状态）、`:404-412`（既有行分支）、`:428-429`（新建行分支）、`:454-518`（三方法）。以下仅列 U1 delta：

```diff
 const logger = loggerService.withContext('AgentService')
+const EUREKA_BACKFILL_DELAYS_MS = [3000, 6000, 12000, 24000]
+let eurekaBackfillTimer: NodeJS.Timeout | null = null
+let eurekaBackfillActive = false
@@ initEurekaAgent
-        .select({ id: agentsTable.id })
+        .select({ id: agentsTable.id, model: agentsTable.model })
       if (existing[0]) {
+        this.scheduleEurekaModelBackfill(existing[0].id, existing[0].model)
         return { agentId: existing[0].id }
       }
@@ 新建行
       logger.info('Created built-in eureka agent', { id: agent.id, projectRoot, model })
+      this.scheduleEurekaModelBackfill(agent.id, model)
       return { agentId: agent.id }
```

契约影响：**无**。IPC payload / DB schema / `initEurekaAgent` 返回类型均未改；未改 `BuiltinAgentBootstrap.ts` / 测试 / `start_dev.py`。已有非空 model 不覆盖（严格 `currentModel !== ''` 早退 + 条件 UPDATE）。

## 2. 单元测试输出原文（`test_reports/f41/seed_fix/impl/vitest.out.txt`）

```
CMD: node.exe ...\vitest.mjs run --project main
  src/main/services/agents/services/builtin/__tests__/BuiltinAgentBootstrap.test.ts (5 tests) 92ms
  src/main/services/agents/services/__tests__/AgentService.test.ts (6 tests) 14ms
  src/main/services/agents/services/__tests__/AgentService.w9model.test.ts (4 tests) 7ms

 Test Files  3 passed (3)
      Tests  15 passed (15)
   Duration  1.72s
RC=0 ELAPSED=3.2s
```

（口径修正：`undefined` 不触发由代码 `currentModel !== ''` 早退**直接保证**；既有用例的 `mockGetModels` 断言是同步断言，对延后 arm 的 timer 无鉴别力。新建空 model 的两个用例会 arm 一个 3s timer，因 vitest 1.7s 结束而未触发；模块级 `active/timer` 无 `beforeEach` 复位——属**测试卫生**缺口，非产品缺陷，见变更档 §十一 U11。）

## 3. 类型检查输出原文（`test_reports/f41/seed_fix/impl/tsgo.final.txt`）

```
FINAL RC=0 ELAPSED=2.7s
```

**红先证原始落盘（2026-11-21 主线程执行，非自述）**：`tsgo.red.txt` / `tsgo.green_after_restore.txt`
- RED：临时在 `AgentService.ts` 末尾追加 `const __redProofBadge: string = 1` → `RC=2`，原始两行：
  `AgentService.ts(763,7): error TS2322: Type 'number' is not assignable to type 'string'.`
  `AgentService.ts(763,7): error TS6133: '__redProofBadge' is declared but its value is never read.`
- 还原：按原始字节写回，`SHA256` 前后一致（`d8f6d93309489c8e…`），再跑 → `GREEN_RC=0`（2.9s）。


## 4. 独立活测（dev-99）关键证据

来源：`test_reports/f41/seed_fix/e2e/run-20261121T064423Z/verification_summary.json`（含 9.4KB 全量）+ 主线程 `mode=ro` 复核。

```text
offset=99 tag=dev-99 isolation=shared
ports: vite 5272 / cdp 9432 / api 23432 / api1 23433 / kernel 23435 / bridge 8869 / hsg 8878 (bind all OK)

DB (agents.db, mode=ro):
agent_1795243599366_3u9l6a165 | eureka | eureka | deepseek:deepseek-v4-flash
created_at=2026-11-21T06:46:39.366Z  updated_at=2026-11-21T06:47:07.547Z

timeline:
14:46:16  配置 seed 已播种（start_dev, pre-spawn; has_key=true）
14:46:39.372  Created built-in eureka agent {"model":""}
14:46:48.589  配置 seed 已读取并删除（单向一次性导入）
14:47:07.553  Backfilled built-in eureka agent model
             {"agentId":"agent_1795243599366_3u9l6a165","model":"deepseek:deepseek-v4-flash","source":"modelsService.getModels"}

store: providersTotal=1, enabled=1, enabledWithKey=1, defaultModel=deepseek:deepseek-v4-flash,
       localStorage['onboarding-completed']='true'   (只报计数，无 key)

UI (#/agents, DB 非空后重载):
{"url":"http://127.0.0.1:5272/#/agents","textLen":551,"has_unbound_model":false,"alerts":[]}
（挂载面有效：agent-messages-scroll + navbar 在场；screenshot_agents.png）

交叉核验（渲染层带 auth GET /v1/agents）: 200, eureka.model=deepseek:deepseek-v4-flash

ensure-binding:
  pre-spawn (seed 落盘后 281ms): stdout "binding ok: action=seed_present seed=...\eureka_config_seed.json";
                                 stderr "argument error: no --script provided"; rc=2
  post-start: stderr "BLOCKED(seed_missing): ..."; rc=2（seed 单次消费即删）

shared surfaces: 23336=25104 / 8770=23496 / 8779=18164 before == after（未重启）
stop: rc=0, killed start_dev child 22756 / dev(owned) 16404（只按自有 PID 树）；
      own 5272/9432/23432/23433 无 LISTEN；runtime_ports_dev-99.json removed；residue=[]
```

## 5. 已知边界（非隐蔽）

- `--ensure-binding` 只查 seed 文件（`mdlt_lib.ensure_provider_binding`），启动后必 `seed_missing`；binding ok 无独立 exit-0 路径 → 已登记 U6（工具链，不属本修复）。
- 既有空行（老实例重启）路径与新建空行共用同一调度函数，本轮**未单独二次启动活测**（见变更档 §十「范围说明」）。
- 回填后 navbar「选择模型」占位 / SWR 不即时刷新 → 已登记 U7 / R1。
- **阶梯耗尽**：4 档（约 45s）内 provider 仍不可得 → 本次运行不再回填，需下次启动（`initEurekaAgent` 再次调用）才重试；属 §2.2-5「保持现状」语义，已登记 U9。
- `limit(1)`：既有 eureka 行查询取首行；多 eureka 行场景只回填首行，已登记 U10。
- **测试卫生**：新建空 model 用例会 arm 3s timer；模块级 `active/timer` 无 `beforeEach` 复位 → 已登记 U11（建议补 3 条回填单测 + 复位；本任务写面禁改测试）。
- **U1 回滚**：回退 `AgentService.ts` 上述 4 处 delta 即可（无迁移、无契约、无新依赖）。

## 7. GN-004 独立观察（2026-11-21）

- 事务 `f41-u1-backfill-20261121-01`：**HARD_BLOCK**（原因：仅提交路径、无可内联核验内容）。
- 事务 `f41-u1-backfill-20261121-02`：**execution_failed**（治理层未取得子会话原始反馈文本；无产品结论）。
- `task(subagent_type='GN-004')` 直接入口（等价入口）结果：**SOFT_BLOCK（警示放行）**。要点：
  - 代码层独立验证通过：仅空 model 触发、条件 UPDATE 防覆盖、单链有界、无 unhandled rejection、无契约/依赖变更、无 key。
  - dev-99 四方互证成立（DB / 日志时间序 / API / DOM）。
  - SB-1（需人类裁定）：活测未经 `test_entry_adapter.py` + recipe/manifest，与本支线「直跑脚本不构成正式证据」口径冲突；GN-004 明言「适用性无权裁定」。**本任务未重跑适配器版活测**，如实上报。
  - SB-2（已补救）：`AgentService.git.diff.txt` 为旧 HEAD 全量 diff（已在 §1.4 修正口径）；「测试证明 undefined 不触发」表述已按实际鉴别力修正（§2）；tsgo 红先证已补**原始 RED 落盘**（§3，含 SHA 校验还原）。
  - 另指 3 处未登记边界 → 已补 U9/U10/U11 与 U1 回滚口径（§5）。


## 6. 原文路径

- 代码：`d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/AgentService.ts`
- 变更档：`d:/eureka_agent/.trae/documents/20261121_模块0_dev实例seed与历史加载.md`（§2.2 / §九 / §十 / §十一）
- 单测：`d:/eureka_agent/test_reports/f41/seed_fix/impl/vitest.out.txt`
- 类型：`d:/eureka_agent/test_reports/f41/seed_fix/impl/tsgo.final.txt`
- 活测：`d:/eureka_agent/test_reports/f41/seed_fix/e2e/run-20261121T064423Z/verification_summary.json`
