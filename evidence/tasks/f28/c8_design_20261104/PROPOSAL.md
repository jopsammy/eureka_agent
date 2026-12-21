# f28 C8 design proposal (machine-readable companion)

> Status: design proposal only. Not executed evidence. Does not close C8.
> Source of narrative: `.trae/documents/20261104_模块0_f28C8裁决说明.md` §六/§七/§八.
> Read-only inputs: F38 specs `11/12/14` + `modules/模块14_崔判官系统/cui/**`; f28 evidence `test_reports/f28/w1/c7c8_20261104/**`.

```jsonc
{
  "schema": "f28.c8.design_proposal/1",
  "generated_at": "2026-11-04",
  "scope": ["i18n_key_order", "rollback_drill"],
  "recommendation": {
    "i18n": "D1_canonical_projection",
    "rollback": "D_C_plus_P1_P4",
    "tombstone": "T3_projection_plus_archive"
  },
  "decisions": [
    {"id": "D1", "topic": "i18n", "options": ["A_patch", "B_handoff_f8", "C_set_equivalence", "D_canonical_projection"], "recommended": "D1_canonical_projection", "needs_human": true},
    {"id": "D2", "topic": "tooling_write_owner", "options": ["f28_one_time_only", "authorize_scripts", "new_tool_leaf"], "recommended": "authorize_scripts", "needs_human": true},
    {"id": "D3", "topic": "order_semantics", "options": ["D1_lexical", "D2_base_order"], "recommended": "D1_now_D2_later", "needs_human": true},
    {"id": "D4", "topic": "canonical_form_contract", "options": ["none", "register_dev_contract"], "recommended": "register_dev_contract", "s0601": false, "needs_human": true},
    {"id": "D5", "topic": "rollback", "options": ["A_sandbox", "B_live", "C_f38_mirror", "D_C_plus_probes"], "recommended": "D_C_plus_P1_P4", "needs_human": true},
    {"id": "D6", "topic": "real_worktree_vs_mirror", "options": ["real_worktree", "mirror_plus_P4", "mirror_plus_P4_plus_P5"], "recommended": "mirror_plus_P4_P5_on_demand", "needs_human": true},
    {"id": "D7", "topic": "tombstone_policy", "options": ["T1_restore_pre", "T2_shim", "T3_projection_archive", "T4_replay_list"], "recommended": "T3_projection_archive", "needs_human": true},
    {"id": "D8", "topic": "f38_increment", "options": ["none_harness_bypass", "backlog_G1_G2_G4_G5"], "recommended": "backlog_G1_G2_G4_G5_G3_optional", "needs_human": true},
    {"id": "D9", "topic": "renderer_proof_strength", "options": ["P3_static", "P4_browser", "P5_cdp_mdlt"], "recommended": "P4_minimum_P5_if_app_level", "needs_human": true},
    {"id": "D10", "topic": "c8_closure_scope", "options": ["sandbox_minimum", "C_plus_P1_P4", "must_P5"], "recommended": "C_plus_P1_P4_with_P5_residual", "needs_human": true},
    {"id": "D11", "topic": "typecheck_baseline", "options": ["c8_residual", "separate_lane", "accept_baseline"], "recommended": "separate_lane", "needs_human": true},
    {"id": "D12", "topic": "f38_v1_2_naming", "options": ["this_backlog", "other_batch"], "recommended": "human_confirm", "needs_human": true}
  ],
  "i18n": {
    "finding": "order is not runtime semantics; it is engineering semantics (diff/merge/determinism/content-addressing)",
    "defect": "checker enforces global canonical form on hand-authored per-lane files without a canonicalizer or repair path",
    "canonical_form_v1": {
      "key_comparator": "utf16_code_unit_ascending",
      "indent": 2,
      "newline": "LF",
      "trailing_newline": true,
      "ensure_ascii": false,
      "floats": "forbidden",
      "duplicate_keys": "reject",
      "arrays": "semantic_order_preserved"
    },
    "check_invariant": "raw_bytes == canonicalize(parse(raw_bytes)) && structural_equal(parse(raw_bytes), parse(base)) && no_duplicate_keys",
    "one_time_migration": ["zh-cn.json", "en-us.json", "zh-tw.json"],
    "value_zero_change_proof": "deepEqual(parse(pre), parse(post)) && canonicalize(parse(pre)) == post",
    "red_first": [
      "unsorted fixture -> check must fail",
      "canonical fixture -> check must pass",
      "missing key fixture -> structural check must fail"
    ],
    "ownership": {
      "tooling": "unassigned; needs human owner (suggest f30/f29/new tool leaf)",
      "one_time_write": "canonicalizer tool, not f28",
      "acks": ["f8", "f26", "f29"],
      "s0601": false
    }
  },
  "rollback": {
    "findings": [
      "sandbox proves byte restore + compile + contract tests + red-first, not capability/ledger/residue",
      "capability_ledger.jsonl tombstone data is absent from the rollback manifest",
      "pre-code _load treats invalidated:true as an active row -> resurrection risk",
      "declared post hashes drifted after drill; content-addressed post would fail verify instead of leaving a stale declaration",
      "F38 rollback coverage ignores skipped (coverage=complete possible when all paths skipped)"
    ],
    "proof_obligations": {
      "R1": "scope complete",
      "R2": "content_oid equality",
      "R3": "non-interference (neighbors/excluded unchanged; unexpected_writes=0)",
      "R4": "coverage honesty (applied==requested; skipped==0; conflict==0)",
      "R5": "idempotency + tombstone not lost",
      "R6": "capability restored (native present, fused absent)",
      "R7": "journal/checkpoint/ROOT consistent; watermarks monotonic",
      "R8": "recomputable from content-addressed evidence"
    },
    "recommended_mode": {
      "core": "f38_mirror_checkpoint_CAS_journal_guarded_rollback",
      "probes": {
        "P1": "py_compile/import/module0+module3 contract tests/red-first",
        "P2": "ledger tombstone projection probe (pre_lookup(invalidated)==None; active preserved; archive hash)",
        "P3": "i18n canonical + f28 key absence + base structural equality",
        "P4": "Vitest Browser Mode pre-state: native present / fused absent / no import error",
        "P5": "optional CDP/MDLT one golden path in a resource window"
      }
    },
    "f38_gaps": {
      "G1": "reverse deltas are in-memory only; journal _json_safe loses before bytes; fresh-process rollback -> no_delta",
      "G2": "RollbackExecutor.is_protected hardcodes PROTECTED_PREFIXES incl. cherry-studio-v1.9/",
      "G3": "no baseline scan/seed_root API (optional; synthetic events work)",
      "G4": "coverage does not downgrade on skipped",
      "G5": "hash representation mismatch (bare hex vs sha256: prefix)",
      "G6": "no post-restore capability matrix port (f28 custom probe is fine)"
    },
    "tombstone_T3": {
      "steps": [
        "read post ledger",
        "compute active set and invalidated set",
        "write pre-compatible JSONL containing only active rows",
        "archive full post JSONL as content-addressed evidence",
        "rollback code",
        "probe pre_lookup(invalidated)==None and pre_lookup(active) preserved"
      ],
      "rationale": "preserve logical invalidation across schema rollback without resurrecting stale keys and without losing audit"
    },
    "evidence_schema": "f28.c8.rollback_drill/1",
    "four_values": ["PASS", "FAIL", "BLOCKED", "UNDECIDABLE"]
  },
  "residuals_not_closed_by_this_proposal": [
    "C8 typecheck baseline (web 2 / node 1)",
    "f28 C1/C2/C5/C6/C7 existing residuals",
    "P5 CDP/MDLT if D10 chooses C+P1-P4",
    "F38 G1/G2 productization if D8 defers"
  ]
}
```

## Minimal execution order (if approved)

1. i18n D1: canonicalizer + checker + one-time canonicalization + `content_oid` evidence.
2. Rollback C: mirror builder + S0/S1 + guarded rollback + P1-P4 + `drill.json` + red-first + selfcheck.
3. Tombstone T3: projection + archive + P2 probe.
4. Optional P5: one CDP/MDLT golden path in a resource window.
5. Update f28 checklist/spec C8 wording and rerun GN-004 review.

## Hard boundaries

- No product/public/cherry/current-note writes in this proposal.
- No dev instance, no shared kernel/bridge restart.
- Not a GN-004 verdict, not a human `[V]`.
