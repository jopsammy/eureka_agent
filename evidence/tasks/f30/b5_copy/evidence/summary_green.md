# f30 b5_copy 红先证两跑证据（phase=green）

- 生成时间：2026-10-17T17:10:38+08:00
- cherry 根：`D:\eureka_agent\cherry-studio-v1.9`
- 相位语义：绿相（改后门禁）：B1/B5 落地后调用，GREEN-REAL 必须 clean 通过。未落地前本相预期 FAIL——GREEN-REAL 的残留计数即 B1/B5 待清理清单的反向对照（红侧基线），不构成缺陷。
- 器械自检：通过
- 总判：**FAIL**

## 步骤结果

| 步骤 | 期望 exit | 实际 exit | 判 | 关键指标 |
|---|---|---|---|---|
| GREEN-REAL(cherry 改后期望 clean) | [0] | 1 | **FAIL** | reason=unexpected exit, stderr_tail=, check_detail={'files_scanned': 2237, 'total_hits': 821, 'whitelisted_hits': 111, 'unwhitelisted_hits': 710, 'residual_by_pattern': {'name': 57 |
| GREEN-STRUCT(mixed_case 白名单过滤后结构精确断言) | [0] | 0 | PASS | total_hits=3, whitelisted_hits=1, unwhitelisted_hits=2, structure_match=True, actual=[['sample.txt', 2, 'name', False], ['sample.txt', 3, 'name', True], ['sample.txt', 4, 'domain', |
| GREEN-CLEAN(clean_case + expect clean 期望通过) | [0] | 0 | PASS | total_hits=1, whitelisted_hits=1, unwhitelisted_hits=0, exit_code=0 |

## 证据文件哈希

- `scan_brand.py`：sha256:bfccec8d63f3ddb67c44fef850c85f2aa735bc44314bd86a05fd2ff610640d99
- `brand_whitelist.json`：sha256:2e1b559bd226274f46209afa2e6ffc087ce5c9284434e79d7893cd6caa67591f
- `fixtures/mixed_case/sample.txt`：sha256:add1dc673c218bb6079900c333124fab8653ccfc0acfa4b91587eb14457fba83
- `fixtures/mixed_case/whitelist.json`：sha256:f22b5b0ed06fce612ac2d5dc43d65cc736dd89bd19fbf3d5185190ebcffbdaa8
- `fixtures/clean_case/sample.txt`：sha256:21e38cea06874f0d37e0345e38983b58685b6da865a8721b9199b6bc5e32d0db
- `fixtures/clean_case/whitelist.json`：sha256:5b94c397c9e1fafe7cb669e8ee4b029fc6544ef92690c381539f9d0206f3915c
- `run_red_green.py`：sha256:57aa083e376d38fdfe8cd597b87ea5e6070cb33cd6aaf114837b11f42d1feb4a

## 复算命令

```powershell
python run_red_green.py --phase green
```
