# invalid_L01_top_missing_claims（顶层缺必填 → L-01）

- 期望判定：`L-01` @ `/claims`
- 说明：顶层 `additionalProperties:false` + required `claims`；缺 `claims[]` 即 L-01。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun"
}
```
