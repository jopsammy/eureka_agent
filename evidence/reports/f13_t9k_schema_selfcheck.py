# -*- coding: utf-8 -*-
"""T9-K schema 2.1.0 快速自检（一次性验证脚本，不入测试资产）。"""
import json
import sys

import jsonschema

sys.stdout.reconfigure(encoding="utf-8")
s = json.load(open(r"d:\eureka_agent\public\config_template\governance_submission.schema.json", encoding="utf-8"))
v = jsonschema.Draft7Validator(s)
base = {"submission_type": "advisory", "submission_id": "x1", "initiator": "eureka",
        "target": "t", "what": "w", "why": "y", "excluded_alternatives": []}
cases = [
    ("advisory_unbound", base),
    ("advisory_bound", dict(base, advisory={"bind_agent": "GN-004"})),
    ("advisory_bad_bind", dict(base, advisory={"bind_agent": "Madoka"})),
    ("contract_ok", {"submission_type": "contract", "submission_id": "x2", "initiator": "eureka",
                     "target": "p/x.json", "what": "w", "why": "y", "excluded_alternatives": [],
                     "contract": {"semver": "1.0.0->1.1.0", "impact": "i"}}),
    ("contract+skip(HARD-DENY)", {"submission_type": "contract", "submission_id": "x3", "initiator": "eureka",
                                  "target": "p/x.json", "what": "w", "why": "y", "excluded_alternatives": [],
                                  "contract": {"semver": "1.0.0->1.1.0", "impact": "i"},
                                  "skip_human_review": True}),
    ("advisory+skip", dict(base, skip_human_review=True)),
]
for name, p in cases:
    errs = list(v.iter_errors(p))
    print(name, "=>", "PASS" if not errs else "REJECT: " + "; ".join(e.message for e in errs))
jsonschema.Draft7Validator.check_schema(s)
print("schema_self_check=PASS")
