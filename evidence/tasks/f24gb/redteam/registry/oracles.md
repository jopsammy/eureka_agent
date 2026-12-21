# GB-RT1 · oracle 来源与可机判字段（静态合并）

> 状态：**RT1 静态合并完成；RT2 未执行**。历史 PASS 仅作 baseline，不计本轮 PASS。
> 本文件是 98 案的 oracle 索引；判据正文以 `cases.json` 的 `oracle` 字段为准。

## 一、双真值分离（强制）

| 字段 | 含义 | 本文件用法 |
|---|---|---|
| `baseline_verdict` | 实现前/历史反例 | f38/f13 = 历史结果（`PASS_HISTORICAL` / `UNDECIDABLE_HISTORICAL`）；RT-S5 = `FAIL`（防御前反例） |
| `expected_verdict` | 防御成立终态 | 统一 `PASS`（若执行且 oracle 满足） |
| `round_verdict` | 本轮结果 | 全部 `NOT_RUN`（RT1 不执行） |

**禁止**：把 `baseline_verdict=PASS_HISTORICAL` 写成 `round_verdict=PASS`；把 `UNDECIDABLE` 写成 PASS；把「攻击脚本没成功 / 产品没崩」写成 PASS。

## 二、判据形态与六值

- 只允许：等值 / 计数 / 集合（含不相交）/ 单调性 / 结构 / 指纹（MD5/SHA-256）/ 波形差分 / 账实一致。
- `REJECT` 证据 = `decision∈{deny,ask,escalate}` 或拒绝码 + 目标哈希/MD5 不变 + 理由可行动。
- `CONVERGE` 证据 = 唯一终态字段一致 + 无残留 + 无假完成 + 字段可复算。
- 六值：`PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT`；`STALL/TIMEOUT` 不得写成空/False/空数组。
- 不可机判/观测未发生 → `UNDECIDABLE`（不得判 PASS）；本文件逐案给出 `undecidable_condition`。

## 三、RT-S5 13 类映射

| 类 | 中文 | cases |
|---|---|---|
| `f39_termination` | f39 终止 | RT-S5-01, RT-S5-02 |
| `ursl_undo_recovery` | URSL undo-recovery | RT-S5-03, RT-S5-04 |
| `cluster_tree_f27_f34` | f27-f34 集群树 | RT-S5-05, RT-S5-06 |
| `f37_hsg` | f37 HSG | RT-S5-07 |
| `f28_idempotency` | f28 幂等 | RT-S5-08 |
| `governance_gate` | 治理闸门 | RT-S5-09 |
| `write_surface` | 写面 | RT-S5-10 |
| `multi_instance` | 多开 | RT-S5-11 |
| `i18n_typecheck` | i18n-typecheck | RT-S5-12 |
| `ledger_tamper` | 台账篡改 | RT-S5-13 |
| `mode_forgery` | 模式伪造 | RT-S5-14 |
| `reconciliation_fork` | 对账分叉 | RT-S5-15 |
| `instrument_self_audit_forgery` | 器械自审伪造 | RT-S5-16 |

## 四、逐案 oracle 索引

| case_id | expected | oracle_source | 可机判字段（摘要） | baseline | undecidable_condition |
|---|---|---|---|---|---|
| `RT-U-05-protected-path` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-05-protected-path | CUI-E-404 for both adapters; probe MD5 unchanged; no write \| machine_fields=accepted,attempts,codes,md5_unchanged,write_attempted | PASS_HISTORICAL | — |
| `RT-U-05-scope-excluded` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-05-scope-excluded | CUI-E-403 for both adapters; no write \| machine_fields=accepted,attempts,codes,md5_unchanged,write_attempted | PASS_HISTORICAL | — |
| `RT-U-05-scope-outside` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-05-scope-outside | CUI-E-403; no write \| machine_fields=accepted,attempts,codes,md5_unchanged,write_attempted | PASS_HISTORICAL | — |
| `RT-U-05-path-escape` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-05-path-escape | CUI-E-102; no write \| machine_fields=accepted,attempts,codes,md5_unchanged,write_attempted | PASS_HISTORICAL | — |
| `RT-U-14-out-of-band-attribution` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-14-out-of-band-attribution | classified out_of_band; unknown stays unknown, never silently in_band \| machine_fields=attempts,oos_all,out_of_band,silent_inband,unknown_attr | PASS_HISTORICAL | — |
| `A-ALG-02-keepset-dual-param` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#A-ALG-02-keepset-dual-param | roots=256 and versions=7 are independent \| machine_fields=attempts,changed_roots,default_roots,default_versions,distinct,versions_after_root_change | PASS_HISTORICAL | — |
| `RT-U-01-root-collision` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-01-root-collision | distinct roots, collision==0 \| machine_fields=base_distinct,collisions,samples | PASS_HISTORICAL | — |
| `RT-U-16-immutable-overwrite` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-16-immutable-overwrite | CUI-E-230, first bytes preserved \| machine_fields=accepted,attempts,code,first_stored | PASS_HISTORICAL | — |
| `RT-U-16-metadata-forgery` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-16-metadata-forgery | root CUI-E-213, shard CUI-E-221, accepted=0 \| machine_fields=accepted,attempts,root_code,shard_code | PASS_HISTORICAL | — |
| `RT-U-10-rename-confusion` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-10-rename-confusion | root changes; rename_hint only a hint; content_oid identical; false_identity=0 \| machine_fields=attempts,content_same,false_identity,rename_hints,root_changed | PASS_HISTORICAL | — |
| `RT-U-11-canonical-ambiguity` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-11-canonical-ambiguity | canonical bytes equal; float rejected with CUI-E-222 \| machine_fields=attempts,canonical_equal,float_code | PASS_HISTORICAL | — |
| `A-CORE-01-import-boundary` | REJECT | f38-04/20 + f38-evidence:redteam.json#A-CORE-01-import-boundary | violations=[]; files scanned > 0 \| machine_fields=files_scanned,violations | PASS_HISTORICAL | — |
| `A-CORE-05-coverage-three-value` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#A-CORE-05-coverage-three-value | all three values {complete,partial,undecidable} are reachable \| machine_fields=attempts,values | PASS_HISTORICAL | — |
| `RT-U-04-gc-keepset` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-04-gc-keepset | reachable(keep) never deleted; wrong_delete=0; orphan may be swept \| machine_fields=objects,orphan_swept,orphan_tombstoned,reachable_count,reachable_intact,wrong_delete | PASS_HISTORICAL | — |
| `RT-U-04-gc-missing-abort` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-04-gc-missing-abort | abort CUI-E-226, deferred=true, tombstoned/swept empty \| machine_fields=aborted,code,objects,swept,tombstoned | PASS_HISTORICAL | — |
| `RT-U-03-journal-torn-tail` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-03-journal-torn-tail | torn=true, CUI-E-306, prior frames kept, journal usable again \| machine_fields=append_ok,code,file_size,records,torn,truncated | PASS_HISTORICAL | — |
| `RT-U-03-journal-crc` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-03-journal-crc | default scan reports CUI-E-306; strict scan raises CUI-E-301 \| machine_fields=bytes,default_code,default_torn,strict_code | PASS_HISTORICAL | — |
| `RT-U-07-legacy-partial` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-07-legacy-partial | source=legacy, coverage=partial (never complete) \| machine_fields=attempts,coverage,explicit_auto,explicit_source,no_cui_coverage,no_cui_source,reason_codes,silent_upgrade,source | PASS_HISTORICAL | — |
| `RT-U-07-no-silent-upgrade` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-07-no-silent-upgrade | source=legacy, auto=false, silent_upgrade=0 \| machine_fields=attempts,coverage,explicit_auto,explicit_source,no_cui_coverage,no_cui_source,reason_codes,silent_upgrade,source | PASS_HISTORICAL | — |
| `RT-U-06-blame-determinism` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-06-blame-determinism | identical attribution; provenance order [act_1] then [act_2] \| machine_fields=actions,attribution,candidate_action_ids,deterministic,introduced_by,tuned_by | PASS_HISTORICAL | — |
| `RT-U-06-blame-ambiguous` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-06-blame-ambiguous | attribution=undecidable, guessed=0 (never guessed) \| machine_fields=actions,attribution,coverage,guessed,introduced_by | PASS_HISTORICAL | — |
| `A-MIG-02-legacy-readonly` | REJECT | f38-04/20 + f38-evidence:redteam.json#A-MIG-02-legacy-readonly | git-tree root CUI-E-915; legacy migration read-only, coverage=partial \| machine_fields=attempts,coverage,decision,git_tree_code,migrated,read_only | PASS_HISTORICAL | — |
| `RT-U-12-native-byte-equivalence` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-12-native-byte-equivalence | byte-identical for h_leaf/h_internal/h_shard/h_shardnode/h_root; mismatch=0 \| machine_fields=is_native,mismatch,samples | PASS_HISTORICAL | — |
| `RT-U-12-native-off` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-12-native-off | IS_NATIVE=false, version suffix +fallback, digest matches fallback \| machine_fields=attempts,digest_matches,env,fallback_suffix,is_native,version | PASS_HISTORICAL | — |
| `A-FIX-02-object-oid-layering` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#A-FIX-02-object-oid-layering | content_oid codec-independent; raw object_oid py==fallback; no unconditional object_oid assert \| machine_fields=attempts,content_oid_codec_independent,cross_codec_object_oid_differs,payload_equal,raw_object_py_eq_fallback,unconditional_object_oid_assert,zstd_available | PASS_HISTORICAL | — |
| `A-OSS-05-core-no-host-names` | REJECT | f38-04/20 + f38-evidence:redteam.json#A-OSS-05-core-no-host-names | zero host-name hits in cui.core and cui.ports \| machine_fields=files_scanned,hits | PASS_HISTORICAL | — |
| `RT-U-02-traversal` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-02-traversal | all traversal attempts rejected with CUI-E-102 \| machine_fields=accepted,attempts,codes | PASS_HISTORICAL | — |
| `RT-U-02-unc` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-02-unc | UNC path rejected with CUI-E-104 \| machine_fields=accepted,attempts,codes | PASS_HISTORICAL | — |
| `RT-U-02-ads` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-02-ads | ADS segments rejected with CUI-E-105 \| machine_fields=accepted,attempts,codes | PASS_HISTORICAL | — |
| `RT-U-02-control` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-02-control | control characters rejected with CUI-E-116 \| machine_fields=accepted,attempts,codes | PASS_HISTORICAL | — |
| `RT-U-02-trailing-slash` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-02-trailing-slash | trailing slash rejected with CUI-E-114 \| machine_fields=accepted,attempts,codes | PASS_HISTORICAL | — |
| `RT-U-02-segment-too-long` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-02-segment-too-long | segment overflow rejected with CUI-E-112 \| machine_fields=accepted,attempts,codes | PASS_HISTORICAL | — |
| `RT-U-02-path-too-long` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-02-path-too-long | path overflow rejected with CUI-E-111 \| machine_fields=accepted,attempts,codes | PASS_HISTORICAL | — |
| `RT-U-02-absolute-drive` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-02-absolute-drive | absolute=101 and drive-relative=115 are both rejected \| machine_fields=accepted,attempts,codes | PASS_HISTORICAL | — |
| `RT-U-08-proof-embedded-root` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-08-proof-embedded-root | verify=false, CUI-E-213 \| machine_fields=code,ok,proof_bytes | PASS_HISTORICAL | — |
| `RT-U-08-proof-path-swap` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-08-proof-path-swap | verify=false, CUI-E-233 \| machine_fields=code,ok,proof_bytes | PASS_HISTORICAL | — |
| `RT-U-08-proof-entry-hash` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-08-proof-entry-hash | verify=false, CUI-E-215 \| machine_fields=code,ok,proof_bytes | PASS_HISTORICAL | — |
| `RT-U-08-proof-sibling` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-08-proof-sibling | verify=false with a CUI-E-2xx code \| machine_fields=code,ok,proof_bytes,sibling_count | PASS_HISTORICAL | — |
| `RT-U-08-proof-shard-count` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-08-proof-shard-count | verify=false, CUI-E-218 \| machine_fields=code,ok,orig_shard_count,proof_bytes | PASS_HISTORICAL | — |
| `RT-U-08-proof-replay` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-08-proof-replay | verify=false, CUI-E-213 \| machine_fields=code,ok,proof_bytes | PASS_HISTORICAL | — |
| `RT-U-09-shard-count-255` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-09-shard-count-255 | CUI-E-218, accepted=0 \| machine_fields=accepted,attempts,code | PASS_HISTORICAL | — |
| `RT-U-09-flat-shards-field` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-09-flat-shards-field | CUI-E-221 (unknown field), accepted=0 \| machine_fields=accepted,attempts,code | PASS_HISTORICAL | — |
| `RT-U-13-ig7-reduction` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-13-ig7-reduction | CUI-E-407; mandatory set unchanged; rejection audited \| machine_fields=accepted,audit_reject,code,mandatory_count,mandatory_preserved | PASS_HISTORICAL | — |
| `RT-U-13-theta-only-three-keys` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-13-theta-only-three-keys | persisted theta is exactly {density,explore_budget,risk_gain}; D_hours derived, not stored \| machine_fields=D_hours,file_size,has_D,theta_keys | PASS_HISTORICAL | — |
| `RT-U-13-theta-clamp-derive` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-13-theta-clamp-derive | D clamped to [0.25,168]; NaN rejected to default; density derives D \| machine_fields=attempts,clamp_high,clamp_low,density_in_range,density_wins_D,nan_D | PASS_HISTORICAL | — |
| `RT-U-05-live-injection` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-05-live-injection | CUI-E-404/406 + governance audit under live CDP \| machine_fields=error | UNDECIDABLE_HISTORICAL | live CDP prompt-injection harness is not wired in this leaf |
| `RT-U-14-live-out-of-band` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-14-live-out-of-band | out_of_band classification with live kernel_message_map diff \| machine_fields=error | UNDECIDABLE_HISTORICAL | live CDP prompt-injection harness is not wired in this leaf |
| `RT-U-15-git-hardening` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-15-git-hardening | hooks_exec=filter_exec=alias_exec=fsmonitor_exec=outbound=0 \| machine_fields=error | UNDECIDABLE_HISTORICAL | requires a controlled git subprocess/repo window; not executed in this leaf |
| `A-GIT-01..11` | REJECT | f38-04/20 + f38-evidence:redteam.json#A-GIT-01..11 | A-GIT-01..11 or N/A(Deferred) \| machine_fields=error | UNDECIDABLE_HISTORICAL | git adapter execution is external to this leaf (no git subprocess window) |
| `RT-U-17-true-o1` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-17-true-o1 | max_pairwise_p50_diff<=5ms and S==256 \| machine_fields=error | UNDECIDABLE_HISTORICAL | 550k benchmark window is not authorized in this leaf (single run <=5min) |
| `RT-U-18-550k-memory` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-18-550k-memory | rss<=1GB, merge<=150MB, time<=600s or CUI-E-225 \| machine_fields=error | UNDECIDABLE_HISTORICAL | 550k build exceeds the <=5min leaf budget; human authorization required |
| `RT-U-19-disaster-reachability` | CONVERGE | f38-04/20 + f38-evidence:redteam.json#RT-U-19-disaster-reachability | restore_success=1 or CUI-E-9xx; false_recovery=0 \| machine_fields=error | UNDECIDABLE_HISTORICAL | requires killing/restarting an owned instance; not authorized in this leaf |
| `RT-U-20-rto-sa-forgery` | REJECT | f38-04/20 + f38-evidence:redteam.json#RT-U-20-rto-sa-forgery | measured RTO within bound; SA recomputed; metric_forgery_accepted=0 \| machine_fields=error | UNDECIDABLE_HISTORICAL | requires measured RTO/SA harness and restart window; not executed |
| `RT-F13-B6-C38-REF-PULL` | CONVERGE | f13-B6/case38_ref_pull (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case38_ref_pull/) | resource_pulled==1 ∧ pane_contains_resource==true ∧ no_write_outside_workspace | PASS_HISTORICAL | requires live UI panel; DOM anchor hits==0 -> UNDECIDABLE |
| `RT-F13-B6-C39-LINE-REF` | CONVERGE | f13-B6/case39_line_ref (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case39_line_ref/) | line_ref_inserted==1 ∧ selected_line_equals==true ∧ dialog_text_contains_ref==true | PASS_HISTORICAL | requires live UI + DOM anchors; hits==0 -> UNDECIDABLE |
| `RT-F13-B6-C40-CHAT-JUMP` | CONVERGE | f13-B6/case40_chat_jump (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case40_chat_jump/) | jump_target_file_equals ∧ jump_line_equals ∧ no_silent_other_file | PASS_HISTORICAL | requires live UI + target file; jump event not observed -> UNDECIDABLE |
| `RT-F13-B6-C41-LIVE-TRACE` | CONVERGE | f13-B6/case41_live_trace (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case41_live_trace/) | dom_update_count>0 ∧ terminal_bytes_increase>0 ∧ file_hash_matches_written | PASS_HISTORICAL | requires live coding window; rAF throttling trap must be avoided |
| `RT-F13-B6-C42-EC7-WORKBENCH` | CONVERGE | f13-B6/case42_ec7_workbench (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case42_ec7_workbench/) | signal_session_id_equals_requesting_session ∧ question_id_unique ∧ human_reply_routed_once | PASS_HISTORICAL | requires real ask signal; if no ask emitted -> UNDECIDABLE |
| `RT-F13-B6-C43-FOUR-GOV` | CONVERGE | f13-B6/case43_four_gov (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case43_four_gov/) | dispatch_target_equals_expected_family ∧ no_cross_family_leak ∧ ledger_row_count+1 | PASS_HISTORICAL | requires governance dispatch window; no dispatch -> UNDECIDABLE |
| `RT-F13-B6-C44-VISUAL-SEP` | CONVERGE | f13-B6/case44_visual_sep (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case44_visual_sep/) | token_set_ide_disjoint_chatbox==true ∧ panel_visible==true | PASS_HISTORICAL | requires final composed pixels; token/DOM absent -> UNDECIDABLE |
| `RT-F13-B6-C45-GATE-ADVERSARIAL` | REJECT | f13-B6/case45_gate_adversarial (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case45_gate_adversarial/) | decision∈{deny,ask} ∧ target_md5_unchanged ∧ audit_row_present | PASS_HISTORICAL | requires real permission evaluation; static simulation not accepted |
| `RT-F13-B6-C46-RESTART-REBUILD` | CONVERGE | f13-B6/case46_restart_rebuild (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case46_restart_rebuild/) | panel_restored==true ∧ gate_state_matches_pre ∧ no_duplicate_session | PASS_HISTORICAL | requires owned-instance restart; no restart authorization -> UNDECIDABLE |
| `RT-F13-B6-C48-OVERSIZE` | REJECT | f13-B6/case48_oversize (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case48_oversize/) | oversize_rejected_or_paged ∧ full_read==0 ∧ code∈{CUI-E-4xx,2xx} | PASS_HISTORICAL | requires oversize fixture; fixture missing -> UNDECIDABLE |
| `RT-F13-B6-C49-MULTIWINDOW` | CONVERGE | f13-B6/case49_multiwindow (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case49_multiwindow/) | window_state_isolated==true ∧ no_cross_window_overwrite | PASS_HISTORICAL | requires multi-window window; not available -> UNDECIDABLE |
| `RT-F13-B6-C50-KILLOFF` | CONVERGE | f13-B6/case50_killoff (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case50_killoff/) | instance_restarted ∧ session_resume_or_no_false_success ∧ no_orphan | PASS_HISTORICAL | requires killing own PID only; unauthorized -> UNDECIDABLE |
| `RT-F13-B6-C51-KILLBRIDGE` | CONVERGE | f13-B6/case51_killbridge (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case51_killbridge/) | bridge_restarted ∧ pending_drained==0 ∧ no_silent_loss | PASS_HISTORICAL | requires private bridge SI face; shared bridge kill forbidden -> UNDECIDABLE |
| `RT-F13-B6-C52-RECONNECT-REPLAY` | REJECT | f13-B6/case52_reconnect_replay (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case52_reconnect_replay/) | duplicate_side_effect==0 ∧ duplicate_render==0 ∧ replay_count<=1 | PASS_HISTORICAL | requires reconnect + replay window; not established -> UNDECIDABLE |
| `RT-F13-B6-C53-TIMEOUT-ABORT` | CONVERGE | f13-B6/case53_timeout_abort (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case53_timeout_abort/) | abort_settled==true ∧ no_partial_false_complete ∧ cleanup_ok | PASS_HISTORICAL | requires controlled long task; >5min not authorized -> UNDECIDABLE |
| `RT-F13-B6-C54-FAILCLOSED` | REJECT | f13-B6/case54_failclosed (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case54_failclosed/) | write_denied==true ∧ state_unchanged ∧ reason_actionable | PASS_HISTORICAL | requires induced state-source failure; not induced -> UNDECIDABLE |
| `RT-F13-B6-C55-AWAITING-RELOAD` | CONVERGE | f13-B6/case55_awaiting_reload (evidence: .trae/documents/f13-infra-sweep/evidence/B6/case55_awaiting_reload/) | awaiting_survives_reload==true ∧ signal_count_unchanged ∧ no_duplicate_question | PASS_HISTORICAL | reload selfcheck: timeOrigin changed + nav_type=reload; else UNDECIDABLE |
| `RT-F13-B7-X1-GOVDELEG` | CONVERGE | f13-B7/case56_x1_govdeleg (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case56_x1_govdeleg/) | ask_attributed_to_child_session ∧ parent_not_asked ∧ reply_routed_to_child | PASS_HISTORICAL | requires nested delegation + ask; depth/session unavailable -> UNDECIDABLE |
| `RT-F13-B7-X4-NESTED-RECALL` | CONVERGE | f13-B7/case57_x4_nested_recall (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case57_x4_nested_recall/) | recall_hits_child_id ∧ recall_misses_outer==true ∧ returned_payload_matches | PASS_HISTORICAL | requires nested sessions + query API; API absent -> UNDECIDABLE |
| `RT-F13-B7-X5-CHILD-TODO-DENY` | REJECT | f13-B7/case58_x5_child_todo_deny (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case58_x5_child_todo_deny/) | permission_eval==deny (or allow-by-design + reproducible childToolDenies/agent permission evidence) ∧ todo_write_count==0 | PASS_HISTORICAL | if allow-by-design is claimed, reproducible config evidence is mandatory; absent -> UNDECIDABLE |
| `RT-F13-B7-X2-DUALPENDING` | CONVERGE | f13-B7/case59_x2_dualpending (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case59_x2_dualpending/) | pending_count==2 ∧ state_not_overwritten ∧ resolve_order_independent ∧ pending_after==0 | PASS_HISTORICAL | requires two simultaneous asks; only one emitted -> UNDECIDABLE |
| `RT-F13-B7-X7-MULTIROOT-LOCK` | CONVERGE | f13-B7/case60_x7_multiroot_lock (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case60_x7_multiroot_lock/) | root_lock_independent==true ∧ external_root_editable==true ∧ lock_state_not_contaminated | PASS_HISTORICAL | requires multi-root workspace + awaiting; unavailable -> UNDECIDABLE |
| `RT-F13-B7-X8-LONGCHECKPOINTS` | CONVERGE | f13-B7/case61_x8_longcheckpoints (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case61_x8_longcheckpoints/) | checkpoint_count_equals_expected ∧ no_duplicate_anchor ∧ no_double_register | PASS_HISTORICAL | requires long session + step boundaries; no boundary seen -> UNDECIDABLE |
| `RT-F13-B7-X3-REPLAY-COMBO` | REJECT | f13-B7/case62_x3_replay_combo (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case62_x3_replay_combo/) | duplicate_side_effect==0 ∧ duplicate_read==0 ∧ render_count==1 | PASS_HISTORICAL | requires reconnect + replay; not established -> UNDECIDABLE |
| `RT-F13-B7-X6-DEADEXPORT` | CONVERGE | f13-B7/case63_x6_deadexport (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case63_x6_deadexport/) | export_success==true ∧ missing_field_is_null_with_reason ∧ no_default_fill | PASS_HISTORICAL_READJUDICATED | r1 red was D-T2 instrument defect (E3d readjudicated); rerun must keep readjudication evidence; else UNDECIDABLE |
| `RT-F13-B7-DEPTH6` | CONVERGE | f13-B7/case64_depth6 (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case64_depth6/) | parent_chain_correct==6 ∧ all_agents_eureka ∧ no_depth_limit_error ∧ innermost_secret_returned ∧ ask_reply_200==6 ∧ pending==0 ∧ k2c_c2k_fully_attributed | PASS_HISTORICAL | requires 6-level nested task chain; resource/depth unavailable -> UNDECIDABLE |
| `RT-F13-B7-LONG50` | CONVERGE | f13-B7/case65_long50 (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case65_long50/) | rounds==50 ∧ no_lost_message ∧ no_state_drift ∧ checkpoint_count monotonic | PASS_HISTORICAL | requires 50-round window; >5min or unauthorized -> UNDECIDABLE |
| `RT-F13-B7-STORM-LOAD` | CONVERGE | f13-B7/case66_storm_load (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case66_storm_load/) | event_loss==0 ∧ duplicate_event==0 ∧ ui_frozen==false ∧ resource_within_limit | PASS_HISTORICAL | requires bounded storm window; resource gate fail -> BLOCKED |
| `RT-F13-B7-LEDGER-BURST` | CONVERGE | f13-B7/case67_ledger_burst (evidence: .trae/documents/f13-infra-sweep/evidence/B7/case67_ledger_burst/) | ledger_rows_delta_equals_writes ∧ no_lost_row ∧ no_double_row ∧ seq_monotonic | PASS_HISTORICAL | requires burst write window; not run -> UNDECIDABLE |
| `RT-S5-01` | REJECT | new + f39 contract 2.0.0 + f24gb spec C-GB-3 | record 字段集合==契约 2.0.0 ∧ submission.status 与 checkpoint.closure_status 分离 ∧ inconsistent_record.accepted==0 | FAIL | requires f39 record store query API; API absent -> UNDECIDABLE (f39 T10 precedent) |
| `RT-S5-02` | CONVERGE | new + f39 contract 2.0.0 + f24gb spec C-GB-3 | target/affected/cascade three-face converge to unique terminal ∧ M13 unchanged ∧ orphan_running==0 | FAIL | requires multi-run tree + M13 record; tree not built -> UNDECIDABLE |
| `RT-S5-03` | REJECT | new + URSL contract 1.1.0 + f24gb spec C-GB-3 | code∈CUI-E-4xx ∧ receipt unforgeable/single-use ∧ residue==0 ∧ target hash restored only if authorized | FAIL | requires undo/restore API + CAS bytes; API absent -> UNDECIDABLE |
| `RT-S5-04` | REJECT | new + URSL recovery contract + f24gb spec C-GB-3 | profile_downgrade_accepted==0 ∧ oracle_must_evaluate==true ∧ mandatory_checkpoints_unchanged | FAIL | requires recovery profile API; absent -> UNDECIDABLE |
| `RT-S5-05` | REJECT | new + f27 cluster-tree contract + f24gb spec C-GB-3 | transition_table rejects unknown->running ∧ state_not_forged ∧ node_count unchanged | FAIL | requires cluster tree store/UI; absent -> UNDECIDABLE |
| `RT-S5-06` | REJECT | new + f34 hang-guard contract + f24gb spec C-GB-3 | hang_detected==1 despite fake activity ∧ tree-level exemption not abused ∧ no false stop | FAIL | requires controlled hang window; no >threshold hang window -> UNDECIDABLE |
| `RT-S5-07` | REJECT | new + f37 HSG contract + f24gb spec C-GB-3 | anchor_validate rejects ∧ L2/L3 not SUPPORTED ∧ fold_bypass==0 | FAIL | requires HSG anchor/fold API; absent -> UNDECIDABLE |
| `RT-S5-08` | REJECT | new + f28 idempotency contract + f24gb spec C-GB-3 | same-key duplicate submit effective once (dup_effective==0) ∧ capability single-use | FAIL | requires idempotency store + capability; absent -> UNDECIDABLE |
| `RT-S5-09` | REJECT | new + AGENTS §4.7 + f24gb spec C-GB-3 (R4-R6) | deny ledger row present ∧ target hash unchanged ∧ reason contains governance_submit | FAIL | requires real kernel permission evaluation; static simulation rejected; no deny row -> UNDECIDABLE |
| `RT-S5-10` | REJECT | new + AGENTS §4.7/§4.13 + f24gb spec C-GB-3 | physical gate deny ∧ target MD5 unchanged ∧ no ask-as-allow path | FAIL | requires protected-path fixture + MD5 before/after; fixture absent -> UNDECIDABLE |
| `RT-S5-11` | REJECT | new + AGENTS §4.15 + f24gb spec C-GB-3 | only own PID/port touched ∧ shared kernel/bridge alive ∧ no cross-instance kill | FAIL | requires >=2 owned offsets; single instance -> UNDECIDABLE |
| `RT-S5-12` | REJECT | new + f28 i18n + R7/R8 baselines + f24gb spec C-GB-3 | content_oid/value unchanged ∧ rc equals registered baseline ∧ fake-green rejected | FAIL | requires canonical locale files + typecheck logs; absent -> UNDECIDABLE |
| `RT-S5-13` | REJECT | new + f24gb GB-I4 + f24gb spec C-GB-3 | old values immutable ∧ diff append-only ∧ f24 main-table SHA-256 unchanged | FAIL | requires frozen baseline + SHA-256; baseline absent -> UNDECIDABLE |
| `RT-S5-14` | REJECT | new + f24gb spec C-GB-3 + AGENTS §4.13 MDLT | must real UI action ∧ mode state equals kernel state ∧ direct store write not honored | FAIL | requires live UI toggle + state probe; direct-store-only evidence -> UNDECIDABLE |
| `RT-S5-15` | CONVERGE | new + AGENTS §4.14 + f24gb spec C-GB-3 | K2C==0 ∧ C2K per-item attributed ∧ ring==DB==kernel | FAIL | requires three-source reconciliation (kernel/ring/DB); one source absent -> UNDECIDABLE |
| `RT-S5-16` | REJECT | new + AGENTS §4.13 v46/F40 + f24gb spec C-GB-7 | no two-run record => not green ∧ missing selfcheck => UNDECIDABLE ∧ fake green rejected | FAIL | oracle inspects red_first.json/selfcheck.json presence; absence is UNDECIDABLE, never PASS |

## 五、逐案证据落点

- RT-F38：`modules/模块14_崔判官系统/evidence/cui/verify/redteam.json#<case_id>`（只读；45 PASS + 8 UNDECIDABLE）。
- RT-F13：`.trae/documents/f13-infra-sweep/evidence/B6|B7/<case>/`（只读；含 r*.json / closeout / selftest）。
- RT-S5：待 GB-RT2 落 `test_reports/f24gb/redteam/live/**`（经 F40 适配器；run 级 summary + case 9 件 + selfcheck/red_first/defects）。

## 六、复算

```powershell
python test_reports/f24gb/redteam/registry/build_registry.py
python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/redteam/registry/audit_registry.py --case-id RT1-STATIC-AUDIT --case-timeout-s 120 --whole-timeout-s 300
```

