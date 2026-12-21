# 用户消息撤回 · 结构面（topology.md）

> 承接 `spec.md`；本文件给工作图、依赖、串并行、写面隔离与回退点。三值：**代码已落地 / 通道 A U1–U6 PASS / 通道 B `BLOCKED(no_recipe)` / 未宣称整体闭合**。

---

## 一、工作图（W0–W4）

```text
W0 文档（本叶）
  ├─ 变更档（rules-6）
  ├─ 四锚（spec/topology/tasks/checklist）
  └─ cherry-write-surface.md AM 行追加
        │
        ▼（W0 完成后解锁实现）
W1 内核（模块i_EurekaProkaryon）
  ├─ event/store.py：EventStore.rewind 单事务
  ├─ event/gateway.py：写通道接线
  ├─ session/http_api.py：/session/:sid/rewind 路由
  ├─ session/router.py：shard 转发
  ├─ session/execution.py：模型上下文重建/复位
  └─ event/test_event.py：守卫受控豁免登记
        │
        ▼（内核端点就绪）
W2 桥（模块0_核适配层）
  ├─ u0_http_bridge.py：POST /api/session/:sid/rewind
  └─ u0_cui_producer.py：CUI artifact 腿 best-effort + 收据形状
        │
        ▼（桥端点就绪）
W3 渲染（Cherry AM 组）
  ├─ config/registry/messageMenubar.ts
  ├─ pages/home/Messages/MessageMenubar.tsx
  ├─ hooks/useMessageOperations.ts
  ├─ i18n/locales/{zh-cn,en-us,zh-tw}.json（仅 messageMenubar.eureka.undo.*）
  └─ 测试（如需）：SemGuiMessageMenubar.f702.test.tsx / messageMenubar.f28.test.ts
        │
        ▼
W4 验证（通道 A + 通道 B/MDLT）
```

## 二、依赖 DAG

| 节点 | 依赖 | 说明 |
|---|---|---|
| W0 | 人类裁决（已获） | 文档先行（rules-6） |
| W1 | W0 | 内核受控能力，独立于桥/渲染 |
| W2 | W1 | 桥组合内核端点；CUI 腿可 best-effort |
| W3 | W2（端点形状）+ W0（AM 授权行） | 渲染消费桥端点 |
| W4 | W1 + W2 + W3 | 双通道验证 |

> 关键路径：W0 → W1 → W2 → W3 → W4（串行）。W0 内三件产物可在写面允许下并写，但本叶串行处理以保一致性。

## 三、串并行

- **串行（强制）**：W1 → W2 → W3，因桥形状依赖内核、渲染依赖桥端点形状。
- **可并行（未来实现期评估）**：
  - W1 内部：`store.py` 与 `execution.py` 落不同文件，但同属"撤回原子性"闭合单元，**由同一 W1 叶承载**（共享一致性契约），不拆叶以免事务语义分叉。
  - W3 内部：registry / MessageMenubar / i18n 同属一个 UI 闭合单元，**由同一 W3 叶承载**（共享按钮语义与收据面板契约）。
- **不并行**：W1 的 `store.py` 与 W2 的桥不得同时改（跨面写）；W3 不得直写主进程/核/桥。
- **组级语义层**：W1 是内核闭合单元（组级契约=撤回事务原子性+隐藏耦合一致性）；W3 是 UI 闭合单元（组级契约=user-only 按钮 + 收据诚实）。两者分别由子代理承载，主线程不兼任。

## 四、写面隔离

| 写面 | 允许路径 | 禁止 |
|---|---|---|
| **W0 文档** | `.trae/documents/20261209_模块i_用户消息撤回与内核会话截断.md`、`.trae/specs/ursl-user-message-undo/**`、`.trae/specs/s5-finalization/cherry-write-surface.md`（append-only 一行） | 代码、`public/`、`modules/`、`.eureka/`、`current-note.md`、根 `AGENTS.md`、其它 `.trae/specs` |
| **W1 内核** | `modules/模块i_EurekaProkaryon/event/**`、`session/**`（store/gateway/http_api/router/execution/test_event） | `public/`、桥、cherry、其它模块 |
| **W2 桥** | `modules/模块0_核适配层/u0_http_bridge.py`、`u0_cui_producer.py` | 内核、cherry、`public/` |
| **W3 渲染** | `cherry-write-surface.md` **AM 行列名文件**（registry / MessageMenubar / useMessageOperations / 三语 i18n；测试如需） | 主进程 `src/main/**`、核、桥、`public/`、`vitest.config.ts`（A 组 token） |

> 写面冲突规则：若某写面已在 `cherry-write-surface.md` 被他组列名（如 MessageMenubar 属 H 组 f28），W3 必须先取行区段令牌，只改「user 消息撤销按钮 + 收据接线」区段，不覆盖他组区段。

## 五、回退点

| 回退点 | 触发 | 动作 |
|---|---|---|
| R0 | W0 文档未获接受 | 修订文档；不进入 W1 |
| R1 | W1 事务/一致性断言失败 | 撤销 W1 提交；内核回到既有 revert/fork 路径（无 rewind 端点） |
| R2 | W2 桥缺陷 | 摘除桥 rewind 路由；内核端点可保留但无 UI 入口 |
| R3 | W3 UI 缺陷 | 移除 AM 按钮注册；内核/桥能力不受影响 |
| R4 | 撤裁（回滚 append-only 例外） | 删除 rewind 端点 + 桥路由 + AM 按钮；DB 无新增删除型结构，无需数据迁移 |

## 六、节点状态与三值（2026-12-10 W4 验证后）

> **无结构变更**：依赖 DAG、串并行约束、写面隔离、回退点 R0–R4 均不变（W1 的 `event/rewind.py` 属既有 `event/store.py` 落点补充，不改结构）。仅节点状态推进：

- W0：已完成。
- W1：已完成（U1–U4 PASS；独立复跑 12 passed）。
- W2：已完成（U5 PASS；D1/D2/D5 已修；独立复跑 12 passed）。
- W3：已完成（U6 PASS 残余 D4；f28 15 / f702 12 passed）。
- W4：通道 A 已完成（32/32 + adapter PASS）；通道 B `BLOCKED(no_recipe)`。
- 能力整体：**未宣称闭合**（残余 R1/D3/D4 交主线程/人类；D6 本次更新即闭合）。
