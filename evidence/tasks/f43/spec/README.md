# f43-startup-runtime · 规划索引（DRAFT）

> 本目录是 f43 的证据域索引；四锚正本在 `.trae/specs/f43-startup-runtime/`。本文件**不复述四锚内容**，只做定位与证据布局。

## 一、四锚指针

| 锚 | 路径 |
|---|---|
| 定形面 | `d:/eureka_agent/.trae/specs/f43-startup-runtime/spec.md` |
| 结构面 | `d:/eureka_agent/.trae/specs/f43-startup-runtime/topology.md` |
| 执行面 | `d:/eureka_agent/.trae/specs/f43-startup-runtime/tasks.md` |
| 证据面 | `d:/eureka_agent/.trae/specs/f43-startup-runtime/checklist.md` |
| 交接 | `d:/eureka_agent/.trae/specs/f43-startup-runtime/note.md` |

状态：**DRAFT / 未闭合**；未执行任何点；V1-V4 待裁决。

## 二、待补 recon 输入（只读叶产出，本索引不替写）

| 文件 | 内容 | 状态 |
|---|---|---|
| `test_reports/f43/recon/R1_port_robustness.md` | 端口鲁棒性 recon | 待补 |
| `test_reports/f43/recon/R2_bringup_ui.md` | bringup 演出 recon | 待补 |

## 三、未来证据布局（执行后落此，run-scoped）

```
test_reports/f43/
├─ spec/            ← 本索引（规划态）
├─ recon/           ← R1/R2 recon（待补）
├─ robustness/      ← FC1/FC2：起始状态矩阵 + 注入记录 + 不误杀前后对照
├─ speed/           ← FC3/FC4：baseline_before/after JSON + 逐点改前后
├─ bringup/         ← FC5：schema 草案 + events_*.jsonl + reader 测试
├─ show/            ← FC6：显示↔事件对账 + verify_truth 两跑
└─ _runs/           ← FC7：test_entry_adapter.py run-scoped 证据
```

## 四、关键事实基线（详见 spec §3.1）

- 失败：23333 被外部 Cherry Studio（pid 22768）占，start_dev 当本实例冲突，在核(23336)+桥(8770)拉起后 +48s 才失败。
- baselines 自清理同步阻塞 30.1s（`start_dev.py:884,913-923`）。
- `start_dev_latest.log` 168MB 无轮转。
- 无实时演出；blackbox BringupRecorder 为参照（非复刻）。

## 五、开放分叉（待人类 [V]）

- OPEN-1 演出载体（A 独立窗口推荐 / B bat ANSI / C Cherry 屏）
- OPEN-2 性能目标口径（基线后）
- OPEN-3 端口占用策略（自动顺延 vs fail-fast）
- OPEN-4 事件帧是否入 public/schema（s0601）
