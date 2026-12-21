import json, os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cmp6_recompute_v14.json")
d = json.load(open(p, encoding="utf-8"))
fields = ['attempts','valid_n_gate5_only','valid_n_gate5_and_not_natural','valid_n_flag',
          'valid_flag_vs_indep_diff','trusted_ge2_but_not_valid','invalid_by_class','invalid_raw_by_reason',
          'natural_n','natural_cases','natural_terminal_reasons','natural_in_valid_set',
          'D_total_ms','identity_ms','max_node','case_seconds_all_attempts','adapter_case_seconds_all_attempts',
          'pointer_audit_all','pointer_audit_valid','terminal_reason_all','terminal_reason_valid',
          'dom_succeeded_vs_interrupted_n','tree_short_n','valid_case_ids']
for k, v in d["runs"].items():
    print("="*20, k, "="*20)
    for f in fields:
        print(f, ":", json.dumps(v.get(f), ensure_ascii=False))
print("="*20, "AUTHENTICITY", "="*20)
print(json.dumps(d["authenticity"], ensure_ascii=False, indent=1))
