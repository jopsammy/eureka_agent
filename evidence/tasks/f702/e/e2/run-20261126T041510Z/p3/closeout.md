# P3 · 收口（E2/G06）

## 实例/资源
- **未启动任何隔离实例**（live 因 `provider_key_absent` 直接 BLOCKED，见 `live/BLOCKED.md`）。
- 无清理需求：无本叶自起的核/桥/dev/CDP/浏览器。适配器各 case 的 PID 树由适配器自身清理（`orphans.json` 为空）。
- 共享核/桥：**未触碰**（未重启、未按名清场）。

## 证据落盘（run-scoped 唯一目录）
- `prereg.json`（15 字段）
- `p0/`：`probe_e2.py`、`p0_baseline.json`、`adapter2/`（P0 基线，改前）
- `p1/`：`p1_verify.json`、`adapter/`（verify 判决）、`adapter_tests/`（53 passed）、`a3_regress/`（A3 green PASS）
- `p2/judge.md`、`p4/verdict.json`、`red_first.json`、`diff_summary.md`
- `before/sha256_before.txt`、`after/sha256_after.txt`
- `live/provider_check.json`、`live/BLOCKED.md`

## 回归
- 通道 A（模块 i，经适配器 / 直跑）：`test_a1_model.py` 35 passed + `test_readmodel.py` 18 passed = **53 passed**（`p1/adapter_tests`）。
- 全模块（忽略 `_freeze`）：**436 passed**（dev 迭代直跑；含 B1 安全阀 / B3 E12 lease / B9 淘汰 / R15 / run_revival）。
- A3：`a3_probe.py --mode green` = **PASS**（当前桥映射仍正确消费 started/delta/ended 生命周期形）。
- 写面守护：`router.py`/`http_api.py` before==after；`u0_http_bridge.py`/`u0_kernel_adapter.py` 的变动归并发 C3-FIX，非本叶（见 `diff_summary.md`）。

## 残余
1. **live p50 未测**（provider key 缺失）——点级 live 面 BLOCKED，待 key 注入后 n=5→21 复测。
2. **读模型骨架行**：流式 part 先于 `message.assistant` 到达时，projector 先建 `rm_message` 骨架（role=assistant），随后 `message.assistant` upsert 覆盖；已用用例验证无重复行。属新增 additive 读模型行为，建议独立复核确认无消费方假设「message 行必须先于 part 行出现」。
3. **AEP `shard.sessions` 第二增长路径**（B9 既有残余，非本叶引入）——不属 E2 范围。
4. 写放大为「短主导工作负载」口径；**纯长回复单回合**新增约 `started+ended+Ndelta-1` 行（Ndelta 由窗口合并封顶，非逐 token），单回合可能超 +10%（这是流式长回复的结构代价，非 per-token churn）。E2 判据按代表性工作负载度量并如实标注口径。
