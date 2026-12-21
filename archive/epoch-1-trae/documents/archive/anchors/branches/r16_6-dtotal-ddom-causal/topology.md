---
task: r16_6-dtotal-ddom-causal
type: topology（结构面：工作图/点级矩阵/冲突图/独立集/委派/调度/回退）
created: "2026-11-19"
---

# R16.6 · topology

## 1. 工作图（依赖）

```
制度层（group lead 自身，先冻结）
  A0 四锚 + 人类裁决登记 + offset 登记 + 组级口径冻结
        │
        ├──────────────┬─────────────────┬──────────────────┐
        ▼              ▼                 ▼                  ▼
  A1 harness 改造   A2 C2 实现(H-2)  A3 代表树 fixture   （三叶并行，写面不相交）
  (_harness/**)     (cherry 3 文件)   (fixture/**)
        │              │                 │
        └──────┬───────┴────────┬────────┘
               ▼                ▼
        B1a C0-OFF/C0-ON   B1b 代表树 C0-OFF   （同实例串行；代表树 = fixture 产物）
               │                │
               ├── B1c invalid 分层（全部 invalid 样本）
               ├── B1d PAINT-IND（C0-OFF 21 valid）
               ├── B1f INSTR（随 B1a / B1e）
               ▼
        B1e C2 vs C0 paired（7 pilot → 21 clean）
               │
        C0 storm 21（压力复验）
               ▼
        A4 交付物（REPORT/BASELINE/DECOMP/CAUSAL/GATE/arms/实施记录）
               ▼
        A5 独立观察（GN-004，按需；不产 PASS）
```

## 2. 点级矩阵

| 点 | 输入 | 产物 | 消费者 | 写面 |
|---|---|---|---|---|
| A0 | 指导书 §0/§2/§4/§5/§7/§9/§10 | 四锚 + 组级口径 + offset 登记 | 全组 | `.trae/specs/r16_6-*/**` |
| A1 | `r16_5/_harness/**`（copy-modify，零改原） | `r16_6/_harness/**` + redfirst + selftest | B1a/B1b/B1d/B1e/B1f/storm | `test_reports/r16_6/_harness/**` |
| A2 | 3 个 C2 文件 + H-2 授权 | default-OFF 开关 + 单行回滚 + 逐文件登记 + 类型检查 | B1e | cherry 三文件指定区段 |
| A3 | 现有真实多子会话 DB / 真树数据 | 代表树 fixture（`label_count>1 / node_count≥10` + 三元指纹） | B1a/B1b/B1e | `test_reports/r16_6/fixture/**` |
| B1a | A1 + A3 | C0-OFF 21 / C0-ON 21 paired samples | BASELINE/DECOMP | `arms/C0-OFF/**`、`arms/C0-ON/**` |
| B1b | A1 + A3 | 代表树 C0-OFF n≥21 | BASELINE（外推边界） | `arms/C0-OFF-rep/**` |
| B1c | 全部 invalid 样本 | 分层表（reason × 快慢） | BASELINE/REPORT | `h-reports`/`analysis/**` |
| B1d | A1（PAINT-IND 插桩） | 独立 paint vs mark 配对 + H-A/H-B | CAUSAL §B | `arms/PAINT-IND/**` |
| B1e | A1 + A2 + A3 | 7 对 pilot + 21 对 clean paired | CAUSAL §A | `arms/C2/**`、`arms/C0-pair/**` |
| B1f | A1（INSTR 插桩） | root/subtree commit、notify 源、runId/terminalId、commit seq | DECOMP/CAUSAL | 各 case `instr.json` |
| storm | A1 + A3 | C0 storm 21 | BASELINE（压力复验） | `arms/storm_C0/**` |
| A4 | 全部 | 五件交付 + 九件套 + 实施记录 | 人类/R17 | `test_reports/r16_6/**`、`.trae/documents/**` |
| A5 | A4 | 独立观察反馈（输入，非闸门） | group lead / 人类 | note 审查区 |

## 3. 冲突图 / 独立集

- **写面冲突**：A1（`_harness/**`）× A2（cherry 三文件）× A3（`fixture/**`）**互不相交** → 可并行。
- **装置窗口冲突（真阻塞）**：B1a/B1b/B1d/B1e/storm **必须串行**——单 dev 实例、同 CDP、同 kernel/bridge owner；同一时刻只允许一套本支线重实例（§4.16 单一重栈）。
- **共享面（只读）**：kernel 23336(pid 9568) + bridge 8770(pid 19076)；owner 前后一致；漂移 → `BLOCKED`。不重启。
- **独立集**：{A1, A2, A3}。其余全为串行链。
- **采样独立性**：B1c 是分析动作，只读已采样本，可与 B1d 并行（同 leaf 内）。

## 4. 委派（组级契约）

| 叶 | 角色 | 交付物 | 消费者 | 验收 | 失败回退 |
|---|---|---|---|---|---|
| N-harness | 器械叶 | `r16_6/_harness/**`：copy-modify + offset 69 + B1a/e 批次编排 + PAINT-IND/INSTR 插桩 + redfirst + selftest | 全采样批次 | redfirst 全绿（RED=AssertionError / GREEN 通过）+ selftest PASS + `--help` 可跑 smoke | 回 A0；不阻塞 A2/A3 |
| N-c2 | 实现叶 | C2 default-OFF（3 文件）+ 逐文件/逐行登记 + 单行回滚 + 类型检查 | B1e | 开关 OFF 时零语义变化（diff 仅开关分支）；ON 时 root 不订阅终态；typecheck 通过 | 回 A0；C2 降级 trace + `UNDECIDABLE` |
| N-fixture | 数据叶 | 代表树 fixture（真实多子会话树）+ `label_count/node_count/layout_hash` 三元记录 + 2-node 对照数据 | B1a/B1b/B1e | 真实产品树（非合成）；`label_count>1`、`node_count≥10`；可在 dev 实例渲染 | 回 A0；B1b 标 `BLOCKED`/`UNDECIDABLE`（不得合成 10 节点） |

**中层的不可推卸责任**：采样链（B1a→B1e→storm）由 lead 亲自执行与收口（单实例串行，不适合再分拆）；不得把采样的闭合宣称下放给叶。

## 5. 调度与顺序

1. A0（lead）→ 并行 A1 / A2 / A3。
2. A1 完成后：**先用 2-node micro 7+7 pilot 验器**（不打乱主判据）。
3. A3 完成后：B1b 代表树 21（C0-OFF）。
4. B1a：C0-OFF 21 + C0-ON 21（交错，`order_index`）。
5. B1c / B1d：B1d 先于 C2 主判据（H-8 门）。
6. B1e：7 对 pilot → 21 对 clean（仅当 B1a 与 B1d 门禁通过）。
7. storm C0 21（独立池，不混）。
8. A4 → A5（GN-004 按需）→ 复核残差。

## 6. 装置通道

- offset = **69**（vite 5242 / cdp 9402 / api 23402+23403）；避开 f17 1–10、68（R16.5）、dev-58(5231/9391/23391)；登记 `OFFSET_REGISTRY.md`。
- 专用 bridge/kernel：沿用 R16.5 的 per-arm 隔离法（专用 bridge + 隔离 kernel）以保 truth DB 与 F02R9B 插桩隔离；共享 8770/23336 只读 attach、不重启。
- 唯一入口 = `test_reports/_harness/test_entry_adapter.py`；单案 ≤120s / 整轮 ≤300s / stall 30s；cleanup 按自起 PID 树。

## 7. 回退点

| 触发 | 回退 |
|---|---|
| A1 redfirst/selftest 失败 | 回 A0，修 harness；不进入采样 |
| A2 开关 OFF 有语义差 | 停 C2，降级 trace + `UNDECIDABLE`；不得带病进 B1e |
| A3 找不到真实 10 节点树 | B1b `BLOCKED(no_representative_tree)`；2-node 结果标外推边界；不合成 |
| 采样 `STALL`/`TIMEOUT` | 该号 invalid；`--case-start` 续；不 retry 同号 |
| 资源 avail <6144 或 RSS 超 | `BLOCKED(resource)`；清场；不叠加 |
| 共享 owner 漂移 | `BLOCKED(shared_owner_drift)`；不重启、不冒进 |
