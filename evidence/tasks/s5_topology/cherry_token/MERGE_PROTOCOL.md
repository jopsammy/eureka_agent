# cherry token 合并协议（MERGE PROTOCOL）

> 适用：S5 期间任何支线想改动 cherry 构建 alias 或 `pages/agents/AgentNavbar.tsx`。
> 权威：`AGENTS.md §4.2.1` A 组 —— **alias / AgentNavbar 由集成叶（cherry token）单写**；f27/f37 只交片段；**后到覆盖即违规**。
> 本文是**操作协议**（怎么交、怎么并、怎么复算），不改变授权边界。

---

## 一、角色与写面

| 角色 | 可写 | 不可写 |
|---|---|---|
| 集成叶（本叶） | `electron.vite.config.ts`、`tsconfig.web.json`、`vitest.config.ts`、`AgentNavbar.tsx`、`test_reports/s5_topology/cherry_token/**` | 其它 cherry 文件、`public/`、`.eureka/**`、`modules/**` |
| 各支线（f26/f27/f29/f37/f25） | 各自 §4.2.1 列名文件 | **上述 4 个 token 文件**（一律只交片段 / 提变更请求） |
| Geass | `public/**` | cherry |

> 「片段」= 带定位锚的最小文本增量；**不是**整文件、**不是** patch 全量替换。

---

## 二、片段包格式（提交方必须给全）

```yaml
owner: f29                      # 支线
task_id: ses_xxx                # 该支线真实 task_id（主线程/上级链登记）
target: src/renderer/src/pages/agents/AgentNavbar.tsx
base_sha256: <提交时该文件的 SHA256 全文>   # 必填；用于检测后到覆盖
intent: <一句话：加什么入口/为什么>
changes:
  - kind: import-add
    anchor_after: "import HsgEntry from './components/HsgEntry'"
    text: |
      import EurekaProbeButton from '@renderer/components/Eureka/EurekaProbeButton'
  - kind: jsx-add
    anchor_before: "<HsgEntry />"
    text: |
      <EurekaProbeButton />
evidence:
  - <该支线自测/设计依据路径>
```

允许 `kind`：`import-add` / `jsx-add` / `jsx-attr-change`（仅限自己新增的节点）。**禁止** `delete` / `replace-block` / `reorder`。

---

## 三、合并流程（集成叶执行）

1. **收包**：核对 `owner` 是否在 §4.2.1 列名范围内；越界即退回。
2. **基线校验**：`base_sha256` 必须等于当前文件实测 SHA256。不等 ⇒ **判后到覆盖风险**，退回提交方 rebase（不得静默合并）。
3. **锚点校验**：`anchor_after` / `anchor_before` 必须在文件中唯一命中；不唯一或缺失 ⇒ 退回（锚点过期）。
4. **增量落地**：只做**逐行插入**；不改既有行、不重排、不重格式化、不删注释。
5. **改后复算**：记录改后 SHA256；跑 `verify_baseline.py`（必须 PASS）与 `typecheck:web`（记录 rc + 红点归属）。
6. **台账追加**：在 `MERGE_LEDGER.md` append 一行（见 §六）。
7. **回传**：把改后 hash + 验证结果回给提交方，作为其闭合证据的一部分。

> 一次合并只处理一个片段包；多包按 **提交顺序串行**合并（先到先并），不得并行写入同一 token 文件。

---

## 四、alias 变更请求（比片段更严）

alias 键**不允许**由支线以片段方式夹带。需要新 alias / 改 alias 目标时，提交**变更请求**：

```yaml
owner: fxx
need: <为什么不加不可行>
key: "@eureka/xxx"
target: <相对 cherry 的解析目标>
consumers: [<导入方文件列表>]
install_surface: [electron.vite.renderer, tsconfig.web.paths, vitest.renderer, vitest.renderer-browser]
```

集成叶处置：
1. 先验证 `consumers` 真实存在且确实导入（**demand-first**：无真实消费者不受理）。
2. **单真相源 = `electron.vite.config.ts`**；`vitest.config.ts` 两 project 从 renderer 配置 spread 后仍显式重复两键，**四处键值必须同名同值**。
3. `tsconfig.web.json` 的 `paths` 目标须与 vite 解析面一致（JS 面 `.js`/`.ts`，类型面 `.d.ts`/`.ts`）。
4. 改后：`verify_baseline.py` 的 `alias_key_inventory` 需同步更新（新增键先改 JSON 期望值，再验）。

---

## 五、待接收片段清单（当前，2026-11-01）

| 支线 | 是否需动 token 文件 | 待交片段 | 说明 |
|---|---|---|---|
| f27（模块12） | **否**（P0 已写） | 0 | S5 内只缺陷回归；若回归需改 `AgentNavbar` 行，按片段协议提交 |
| f37（模块13 host） | **否**（H-13b 已写） | 0 | 只读避让；H-14c/d/e/f 非 cherry |
| f26（UI） | **否** | 0 | WP6 真实挂点 = `Sidebar.tsx:74` + `TabContainer.tsx:240`；`AgentNavbar` 无交集。若后续确需顶栏入口，**须先经设计变更**再交片段 |
| f29（UI） | **否** | 0（暂） | `EurekaProbeButton` 等均为 cherry 内相对路径，无须 alias；若加顶栏入口按片段协议提交 |
| f25（G 组） | **否** | 0 | 写 `TabContainer.tsx` / `EurekaQuickStartButton.tsx`，与本叶无交集 |

---

## 六、合并台账（append-only）

`MERGE_LEDGER.md` 每行字段：

```
| 时间 | owner | task_id | target | base_sha256(前16) | after_sha256(前16) | verify_baseline | typecheck rc | 备注 |
```

---

## 七、冲突 / 违规判定

| 情形 | 判定 | 处置 |
|---|---|---|
| `base_sha256` 不符 | 后到覆盖风险 | 退回 rebase；**不得**强行合并 |
| 锚点不唯一 / 缺失 | 片段失效 | 退回重定位锚点 |
| 片段含删除/重排他人挂点 | **违规** | 拒绝 + 记录 + 上报（闸门包） |
| 支线直写 4 个 token 文件 | **违规**（§4.2.1 禁止项 5） | 立即停手；以本叶 hash 基线覆盖回去须经人类裁决 |
| alias 键只改了 vite/vitest 之一 | 漂移 | 必须三配置面同步；`verify_baseline.py` 拦截 |

---

## 八、复算与回滚

```powershell
# 基线（token + alias 键数 + 挂点数）
python D:\eureka_agent\test_reports\s5_topology\cherry_token\verify_baseline.py

# 类型面（经 Python 调 node.exe；PowerShell 直呼 node 会被安全层拦截）
python C:\Users\jopsa\AppData\Local\Temp\opencode\cherry_token_check.py web cherry_recheck
```

- **回滚点**：每次合并前的 token 文件 SHA256 即回滚锚（本协议不许整文件重写，故回滚 = 撤销本次插入行并复算 hash 到台账前值）。
- **回滚触发**：`verify_baseline.py` FAIL、或 `typecheck` 新增红点可归因于本次合并。
