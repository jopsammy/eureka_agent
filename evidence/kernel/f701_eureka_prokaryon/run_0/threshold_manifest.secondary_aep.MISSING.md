# E0 threshold_manifest（secondary_aep）：**无法派生（MISSING）**

- 契约要求：`secondary_aep` scope 由 `treatment_fixed` 派生（`AEP_DESIGN §7` / `spec §4.2`），覆盖
  `aep_scale_events` / `aep_migration` / `aep_oom` / `aep_split_brain`。
- 实际：`run_0` 下这四类证据**文件数 = 0**（`probe_aep.py` 本轮未接入 `arms/run_case.py`，未跑 live）。
- 因此：`secondary_aep` manifest **不能派生**；对应 AEP 门 = **UNDECIDABLE/BLOCKED**（不是通过）。
- 已具备的 AEP 证据（**单元级，不替代实验轴**）：A0-EXEC 的跨进程 AEP-1..5 测试（`modules/模块i_EurekaProkaryon/aep/test_aep.py`，24 passed 含反例）。
- 影响：`G-ROUND-GO` 的 AEP 门不成立。
- 解阻（AR0 项）：把 `probe_aep` 接入 run_case（`--allow-mutations`、`--session-ids`、drain/scale 触发），
  在 fixed 臂后派生 `secondary_aep`，再跑 adaptive；属**下一轮**动作（本轮不追加，避免无 manifest 的二次违反时序门）。
