# f34 root semantics live (dev-41)

| check | ok | actual | expected |
|---|---|---|---|
| preflight_gate | PASS | `true` | `true` |
| root_mapping_parent_null | PASS | `null` | `null` |
| terminated_by_main_action | PASS | `"cherry_main_action"` | `"cherry_main_action"` |
| termination_path_main_action | PASS | `"main_action"` | `"main_action"` |
| no_main_action_fallback | PASS | `0` | `0` |
| main_action_ok_count | PASS | `1` | `1` |
| record_present | PASS | `true` | `true` |
| record_scope_root | PASS | `"root"` | `"root"` |
| record_parent_null | PASS | `null` | `null` |
| record_actor_guard | PASS | `"guard"` | `"guard"` |
| record_state_failed | PASS | `"failed"` | `"failed"` |
| record_cause_arbitrated | PASS | `"arbitrated"` | `"arbitrated"` |
| record_target_root_mapping | PASS | `"session_1793799645746_colbae8fe"` | `"session_1793799645746_colbae8fe"` |
| evidence_distinct_sources | PASS | `true` | `true` |
| three_way_same_frame | PASS | `true` | `true` |
| attribution_mismatch_false | PASS | `false` | `false` |
| kernel_anchor_native_terminal_absent | PASS | `false` | `false` |
| kernel_anchor_origin | PASS | `"guard_projection_attached"` | `"guard_projection_attached"` |
| kernel_anchor_parent_task_part_na | PASS | `"N/A"` | `"N/A"` |
| kernel_cancel_reason_session | PASS | `"ses_e59358a71ffe9uvJNcmJbeLlYX"` | `"ses_e59358a71ffe9uvJNcmJbeLlYX"` |
| kernel_cancel_reason_hung | PASS | `"hung"` | `"hung"` |
| kernel_cancel_reason_source | PASS | `"arbiter"` | `"arbiter"` |
| root_strict_met | PASS | `true` | `true` |
| no_in_flight_part | PASS | `false` | `false` |
| busy_observed | PASS | `true` | `true` |
| repacing_delivered | PASS | `true` | `true` |
| root_recovered | PASS | `true` | `true` |
| no_foreign_parent_user_delta | PASS | `0` | `0` |
| no_fabricated_kernel_part | PASS | `0` | `0` |
| kernel_session_exists | PASS | `true` | `true` |

| red-first | red_ok |
|---|---|
| parentSessionId must not be self | PASS |
| actor must not be human | PASS |
| scope must not be subtree | PASS |
| frame2 must not differ | PASS |
| nativeTerminalPresent must not be true | PASS |
| mismatch must not be true | PASS |
