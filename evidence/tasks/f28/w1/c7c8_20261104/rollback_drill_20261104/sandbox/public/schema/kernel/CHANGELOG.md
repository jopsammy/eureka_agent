# kernel 契约 CHANGELOG（public/schema/kernel/）

> 依据 rules-3 §六（契约版本化规则）：每条变更登记四要素 = 版本号 / 变更内容 / 变更原因 / 影响范围。
> 语义版本：MAJOR（字段删除、类型变更、必填性反转）/ MINOR（新增可选字段、新增接口）/ PATCH（描述修正、默认值调整）。
> 任何对冻结契约的修改必须走 s0601 正式流程（经 GN-004 审查与人类批准），不得直接编辑 `public/` 文件。

---

## 2026-10-20 — f36 核独立看护 · `kernel_sidecar` 1.0.0（新增）

> 依据：f36 D9=B（sidecar 契约化，人类 2026-10-20 裁决）；设计 = `.trae/specs/f36-kernel-independence/ledger/B0_design.md` §4 / `ledger/D15_canonical_lease_ports.md`；执行 = Geass contract `f36-kernel-sidecar-1.0.0-20261020`（`execution_succeeded`）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `kernel_sidecar.schema.json` | **1.0.0（新增）** | 核租约/guard 记录契约：`kind`（`kernel_lease` / `kernel_standalone_guard`）、`leaseId`、`guardPid`、`pid`/`kernelPid`、`actualPort`/`canonicalPort`、`state`（ready/degraded/quiesced）、`adopted`、`fallback{used,reason,from}`、`configPath`/`configHash`、`identity`、`anomaly`、`generation`/`guardSeq`、`asOf` 等；约束 `state=ready` 时必须有有效 `actualPort` 与活 pid。 | f36 把共享核从「实例子进程」改为「独立 guardian + lease 唯一权威」；消费方（Cherry/桥/U0/start_dev）必须只读同一份契约，禁止各自扫描/猜口。 | **新增契约面**：`kernel_guardian.py` 写方；`kernel_standalone_guard.json` / `kernel_instance.json` 运行期件；`portSpectrum`/`start_dev`/`u0_http_bridge`/`u0_kernel_standalone` 消费方。 |
| `kernel_instance.json`（运行期 lease） | 同 1.0.0 | 落盘路径 `modules/模块0_核适配层/data/logs/kernel_instance.json`；`kind:"kernel_lease"`；唯一写方 = guardian。 | D15：canonical 4096 优先、升序回退、消费方不扫描。 | 全机共享核寻址；多实例 attach-only。 |

### 配套落盘（本批）

- 文件：`public/schema/kernel/kernel_sidecar.schema.json`，2759B，md5 `e691af0ae0ec6b5e83ed824e7f9be343`。
- 变更档：`.trae/documents/20261021_模块0_f36_W5与核构建部署.md`、`.trae/documents/20261021_模块0_f36_W5b_B2-0与全证据.md`。
- 兼容性：新增契约面，无既有依赖方破坏；消费方不得读取 `runtime_ports` 反向覆盖 lease（C-f36-9）。
