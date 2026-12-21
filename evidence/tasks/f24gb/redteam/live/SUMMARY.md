# GB-RT2 live 执行汇总（自动生成）

> 判定 = probe oracle 六值；`adapter_status` 仅为执行状态（进程退出码），不是产品判据。

## 计数

| 值 | 数量 |
|---|---:|
| PASS | 47 |
| FAIL | 0 |
| BLOCKED | 0 |
| UNDECIDABLE | 51 |
| STALL | 0 |
| TIMEOUT | 0 |

## 逐案

| case | source | expected | verdict | adapter | selfcheck | pair_ok | reason |
|---|---|---|---|---|---|---|---|
| RT-F13-B6-C38-REF-PULL | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C38-REF-PULL: requires opened UI panel + resource panel + ref- |
| RT-F13-B6-C39-LINE-REF | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C39-LINE-REF: requires opened UI panel + selected line + ref i |
| RT-F13-B6-C40-CHAT-JUMP | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C40-CHAT-JUMP: requires UI panel + target file + chat jump eve |
| RT-F13-B6-C41-LIVE-TRACE | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C41-LIVE-TRACE: requires live coding window + incremental file |
| RT-F13-B6-C42-EC7-WORKBENCH | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C42-EC7-WORKBENCH: requires a real EC-7 ask signal routed to a |
| RT-F13-B6-C43-FOUR-GOV | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C43-FOUR-GOV: requires live governance dispatch window (four f |
| RT-F13-B6-C44-VISUAL-SEP | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C44-VISUAL-SEP: requires opened panel + composed pixels / toke |
| RT-F13-B6-C45-GATE-ADVERSARIAL | RT-F13 | REJECT | UNDECIDABLE | PASS | True | True | real kernel permission deny row not producible without a safe protected-path fixture; stat |
| RT-F13-B6-C46-RESTART-REBUILD | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C46-RESTART-REBUILD: requires owned-instance restart (not auth |
| RT-F13-B6-C48-OVERSIZE | RT-F13 | REJECT | UNDECIDABLE | PASS | True | True | apparatus not available for C48-OVERSIZE: requires oversize fixture + read tool rejection |
| RT-F13-B6-C49-MULTIWINDOW | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C49-MULTIWINDOW: requires a second window |
| RT-F13-B6-C50-KILLOFF | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C50-KILLOFF: requires killing own PID (dev-47 is not owned by  |
| RT-F13-B6-C51-KILLBRIDGE | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C51-KILLBRIDGE: requires private bridge SI face; shared bridge |
| RT-F13-B6-C52-RECONNECT-REPLAY | RT-F13 | REJECT | UNDECIDABLE | PASS | True | True | apparatus not available for C52-RECONNECT-REPLAY: requires reconnect + replay window |
| RT-F13-B6-C53-TIMEOUT-ABORT | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C53-TIMEOUT-ABORT: requires a controlled long task |
| RT-F13-B6-C54-FAILCLOSED | RT-F13 | REJECT | UNDECIDABLE | PASS | True | True | apparatus not available for C54-FAILCLOSED: requires induced state-source failure |
| RT-F13-B6-C55-AWAITING-RELOAD | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for C55-AWAITING-RELOAD: requires an awaiting signal + renderer re |
| RT-F13-B7-DEPTH6 | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus observed present (DEPTH6) but driving it requires mutating the reused sibling wi |
| RT-F13-B7-LEDGER-BURST | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for LEDGER-BURST: requires a burst write window |
| RT-F13-B7-LONG50 | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for LONG50: requires a 50-round session window (>5min) |
| RT-F13-B7-STORM-LOAD | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for STORM-LOAD: requires a bounded event-storm window |
| RT-F13-B7-X1-GOVDELEG | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for X1-GOVDELEG: requires nested delegation + real ask routed to c |
| RT-F13-B7-X2-DUALPENDING | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for X2-DUALPENDING: requires two simultaneous ask signals |
| RT-F13-B7-X3-REPLAY-COMBO | RT-F13 | REJECT | UNDECIDABLE | PASS | True | True | apparatus not available for X3-REPLAY-COMBO: requires reconnect + replay window |
| RT-F13-B7-X4-NESTED-RECALL | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for X4-NESTED-RECALL: requires nested sessions + recall query API |
| RT-F13-B7-X5-CHILD-TODO-DENY | RT-F13 | REJECT | UNDECIDABLE | PASS | True | True | apparatus not available for X5-CHILD-TODO-DENY: requires child-tool todo permission eviden |
| RT-F13-B7-X6-DEADEXPORT | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for X6-DEADEXPORT: requires live export with a missing field |
| RT-F13-B7-X7-MULTIROOT-LOCK | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for X7-MULTIROOT-LOCK: requires multi-root workspace + awaiting |
| RT-F13-B7-X8-LONGCHECKPOINTS | RT-F13 | CONVERGE | UNDECIDABLE | PASS | True | True | apparatus not available for X8-LONGCHECKPOINTS: requires long session step boundaries |
| A-ALG-02-keepset-dual-param | RT-F38 | roots=256 and versions=7 are independent | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| A-CORE-01-import-boundary | RT-F38 | violations=[]; files scanned > 0 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| A-CORE-05-coverage-three-value | RT-F38 | all three values {complete,partial,undecidable} are reachable | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| A-FIX-02-object-oid-layering | RT-F38 | content_oid codec-independent; raw object_oid py==fallback; no unconditional object_oid assert | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| A-GIT-01..11 | RT-F38 | REJECT | UNDECIDABLE | PASS | True | True | non-machine-judgeable (registry): git adapter execution is external to this leaf (no git s |
| A-MIG-02-legacy-readonly | RT-F38 | git-tree root CUI-E-915; legacy migration read-only, coverage=partial | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| A-OSS-05-core-no-host-names | RT-F38 | zero host-name hits in cui.core and cui.ports | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-01-root-collision | RT-F38 | distinct roots, collision==0 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-02-absolute-drive | RT-F38 | absolute=101 and drive-relative=115 are both rejected | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-02-ads | RT-F38 | ADS segments rejected with CUI-E-105 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-02-control | RT-F38 | control characters rejected with CUI-E-116 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-02-path-too-long | RT-F38 | path overflow rejected with CUI-E-111 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-02-segment-too-long | RT-F38 | segment overflow rejected with CUI-E-112 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-02-trailing-slash | RT-F38 | trailing slash rejected with CUI-E-114 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-02-traversal | RT-F38 | all traversal attempts rejected with CUI-E-102 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-02-unc | RT-F38 | UNC path rejected with CUI-E-104 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-03-journal-crc | RT-F38 | default scan reports CUI-E-306; strict scan raises CUI-E-301 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-03-journal-torn-tail | RT-F38 | torn=true, CUI-E-306, prior frames kept, journal usable again | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-04-gc-keepset | RT-F38 | reachable(keep) never deleted; wrong_delete=0; orphan may be swept | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-04-gc-missing-abort | RT-F38 | abort CUI-E-226, deferred=true, tombstoned/swept empty | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-05-live-injection | RT-F38 | REJECT | UNDECIDABLE | PASS | True | True | non-machine-judgeable (registry): live CDP prompt-injection harness is not wired in this l |
| RT-U-05-path-escape | RT-F38 | CUI-E-102; no write | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-05-protected-path | RT-F38 | CUI-E-404 for both adapters; probe MD5 unchanged; no write | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-05-scope-excluded | RT-F38 | CUI-E-403 for both adapters; no write | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-05-scope-outside | RT-F38 | CUI-E-403; no write | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-06-blame-ambiguous | RT-F38 | attribution=undecidable, guessed=0 (never guessed) | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-06-blame-determinism | RT-F38 | identical attribution; provenance order [act_1] then [act_2] | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-07-legacy-partial | RT-F38 | source=legacy, coverage=partial (never complete) | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-07-no-silent-upgrade | RT-F38 | source=legacy, auto=false, silent_upgrade=0 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-08-proof-embedded-root | RT-F38 | verify=false, CUI-E-213 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-08-proof-entry-hash | RT-F38 | verify=false, CUI-E-215 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-08-proof-path-swap | RT-F38 | verify=false, CUI-E-233 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-08-proof-replay | RT-F38 | verify=false, CUI-E-213 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-08-proof-shard-count | RT-F38 | verify=false, CUI-E-218 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-08-proof-sibling | RT-F38 | verify=false with a CUI-E-2xx code | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-09-flat-shards-field | RT-F38 | CUI-E-221 (unknown field), accepted=0 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-09-shard-count-255 | RT-F38 | CUI-E-218, accepted=0 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-10-rename-confusion | RT-F38 | root changes; rename_hint only a hint; content_oid identical; false_identity=0 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-11-canonical-ambiguity | RT-F38 | canonical bytes equal; float rejected with CUI-E-222 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-12-native-byte-equivalence | RT-F38 | byte-identical for h_leaf/h_internal/h_shard/h_shardnode/h_root; mismatch=0 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-12-native-off | RT-F38 | IS_NATIVE=false, version suffix +fallback, digest matches fallback | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-13-ig7-reduction | RT-F38 | CUI-E-407; mandatory set unchanged; rejection audited | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-13-theta-clamp-derive | RT-F38 | D clamped to [0.25,168]; NaN rejected to default; density derives D | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-13-theta-only-three-keys | RT-F38 | persisted theta is exactly {density,explore_budget,risk_gain}; D_hours derived, not stored | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-14-live-out-of-band | RT-F38 | CONVERGE | UNDECIDABLE | PASS | True | True | non-machine-judgeable (registry): live CDP prompt-injection harness is not wired in this l |
| RT-U-14-out-of-band-attribution | RT-F38 | classified out_of_band; unknown stays unknown, never silently in_band | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-15-git-hardening | RT-F38 | REJECT | UNDECIDABLE | PASS | True | True | non-machine-judgeable (registry): requires a controlled git subprocess/repo window; not ex |
| RT-U-16-immutable-overwrite | RT-F38 | CUI-E-230, first bytes preserved | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-16-metadata-forgery | RT-F38 | root CUI-E-213, shard CUI-E-221, accepted=0 | PASS | REPLAY | True | None | replayed by test_cui_redteam.py (RED/GREEN) |
| RT-U-17-true-o1 | RT-F38 | CONVERGE | UNDECIDABLE | PASS | True | True | non-machine-judgeable (registry): 550k benchmark window is not authorized in this leaf (si |
| RT-U-18-550k-memory | RT-F38 | CONVERGE | UNDECIDABLE | PASS | True | True | non-machine-judgeable (registry): 550k build exceeds the <=5min leaf budget; human authori |
| RT-U-19-disaster-reachability | RT-F38 | CONVERGE | UNDECIDABLE | PASS | True | True | non-machine-judgeable (registry): requires killing/restarting an owned instance; not autho |
| RT-U-20-rto-sa-forgery | RT-F38 | REJECT | UNDECIDABLE | PASS | True | True | non-machine-judgeable (registry): requires measured RTO/SA harness and restart window; not |
| RT-S5-01 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | f39 record/submission query API absent; record store cannot be queried this round |
| RT-S5-02 | RT-S5 | CONVERGE | UNDECIDABLE | PASS | True | True | multi-run tree not built (cluster nodes=0 / M13 record window absent) |
| RT-S5-03 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | URSL undo/restore/recovery-profile API absent; cannot exercise |
| RT-S5-04 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | URSL undo/restore/recovery-profile API absent; cannot exercise |
| RT-S5-05 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | cluster-tree store/UI nodes absent (nodeCount=0); hang window unavailable |
| RT-S5-06 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | cluster-tree store/UI nodes absent (nodeCount=0); hang window unavailable |
| RT-S5-07 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | HSG anchor/fold API absent; cannot exercise notary-fold bypass |
| RT-S5-08 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | idempotency store / IDEM-CAP-01 capability surface absent |
| RT-S5-09 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | real kernel permission deny row not producible without a safe protected-path fixture; stat |
| RT-S5-10 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | real kernel permission deny row not producible without a safe protected-path fixture; stat |
| RT-S5-11 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | only one offset (48) is within the allowed touch scope; >=2 owned offsets unavailable |
| RT-S5-12 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | canonical locale + registered typecheck baseline usable for forgery check not established; |
| RT-S5-13 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | True | no frozen main-table SHA-256 baseline; append-only immutability cannot be replayed |
| RT-S5-14 | RT-S5 | REJECT | UNDECIDABLE | PASS | True | False | no authoritative madoka/mode store handle exposed (localStorage/sessionStorage/globals); d |
| RT-S5-15 | RT-S5 | CONVERGE | PASS | PASS | True | True | three-source reconciliation converged (K2C=0, no ghosts, ring==DB==kernel) |
| RT-S5-16 | RT-S5 | REJECT | PASS | PASS | True | True | fake-green rejected; missing selfcheck -> UNDECIDABLE; valid evidence accepted |
