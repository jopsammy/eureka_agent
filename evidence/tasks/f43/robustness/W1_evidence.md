# f43 首波（start_dev.py 单写者组）证据摘要

- 日期：2026-12-02
- 范围：端口鲁棒性（fail-fast / api 外占非 fatal / owner 闸门）+ baselines 解耦 + 日志有界 + bringup 事件发射器。
- 变更档：`.trae/documents/20261202_模块0_f43启动端口鲁棒性与bringup事件.md`
- 执行入口：`test_reports/_harness/test_entry_adapter.py`（run-scoped 证据）。

## 通道 A（红先证两跑制 + 正向绿）

| 用例 | GREEN（正向） | RED（反事实回归注入） |
|---|---|---|
| `test_reports/f43/robustness/test_f43_ports_unit.py` | `test_reports/f43/_runs/w1_20261202_144057/01_test_f43_ports_unit.py/` PASS | `test_reports/f43/_runs/w1red_20261202_144057/01_test_f43_ports_unit.py/` RED-CONFIRMED（T3 api fatal / T7 200MB / T8 同步 3s 均被检出） |
| `test_reports/f43/robustness/test_f43_adversarial_ports.py` | `.../w1_20261202_144057/02_.../` PASS（dummy 外部 listener） | `.../w1red_20261202_144057/02_.../` RED-CONFIRMED（A1 api fatal / A3 误杀外部） |
| `test_reports/f43/bringup/test_f43_bringup.py` | `.../w1_20261202_144057/03_.../` PASS（emitter 单测 + start_dev 接线） | `.../w1red_20261202_144057/03_.../` RED-CONFIRMED（U1 序列 / U5c 接线无事件） |

适配器汇总（两轮 `exit_code=0`，`counts={'PASS':3,...}`）。

## 对抗集成（dummy listener，不碰真实外部 Cherry 23333）

- api 外占 → `decision=proceed` + `nonfatal(external_api_fallback)`；`--force` 清场 `reason=external_owner`，dummy 存活。
- vite 外占 → `decision=fail` + `fatal(external_vite_cdp_fail_fast)`。
- 本实例已核验 PID → `cleanup(allowed_pids=...)` 精确终止（`reason=self_owned`）。
- 器械自检：dummy 端口 owner == 子进程 PID（观测确实发生）。

## 真实环境核对（只读）

默认谱 `api=23333` 由外部 Cherry（pid 22768）占用：
`decide_preflight_ports(...)` → `decision=proceed`，`fatal=[]`，`nonfatal=[{api, owner=22768, external_api_fallback}]`。
即：外部 Cherry 占 23333 不再阻断启动（交 Cherry +1..+20 顺延 + runtime_ports 实口）。

## 未闭合 / 遗留风险

- **通道 B（真机提示词注入 + 全 13 阶段真实到达）未执行**：本波只证明代码级接线（preflight-stop 路径）+ 事件契约/序列；完整 dev 启动链路的真实阶段到达属后续波（与 U3 验证器一并对齐）。
- `preflight` 阶段事件覆盖 provider/ports 两类；失败时以 run terminal 兜底收口，未细化每阶段 fail 语义。
- 日志按上限轮转（20MB×5）；「按 run 命名 + 保留 N 份」的全量命名策略未做（当前 `_latest + .1..5` 已有界）。
- 三源对账（port owner vs runtime_ports vs state）未接入本波；GN-004 独立观察未发起（本摘要为执行者自证）。
