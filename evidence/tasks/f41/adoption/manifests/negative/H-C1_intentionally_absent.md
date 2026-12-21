# H-C1 · manifest_missing 负例材料（意图性缺失声明）

> 用途：F41 WP-2.3 / FC9 结构闸门负例。**本文件不是 manifest**，而是「缺失案」的材料记录：
> 闸门必须因 `--manifest` 指向一个**不存在**的路径而拒绝，且**不 spawn**。

```json
{
  "case_id": "H-C1",
  "expect_reason": "manifest_missing",
  "expect_exit_code": 2,
  "intentionally_absent": true,
  "manifest_path_passed": "test_reports/f41/adoption/manifests/negative/H-C1_does_not_exist.json",
  "note": "path is deliberately never created; absence is the fixture"
}
```

## 复算

```text
python test_reports/_harness/test_entry_adapter.py --mdlt-gate hard \
  --manifest test_reports/f41/adoption/manifests/negative/H-C1_does_not_exist.json \
  --script python --script-arg -c --script-arg "print('should-not-run')" \
  --case-id H-C1 --evidence-dir <run-scoped dir> \
  --case-timeout-s 60 --whole-timeout-s 120
# 期望：rc=2、result.status=BLOCKED、reason=manifest_missing、exit_code=null、wall_actual=0.0
```
