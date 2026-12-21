# WP6 diff 摘要（public/schema/anchor）

## modified · `public/schema/anchor/anchor.schema.json`

- 性质：modified（仅 $comment 追加 @deprecated）
- sha256：`d4af5c6e7829846e6d4db41dae545ba9a3be96b0bd85597468c1e976c5cf528c` → `dbc573f8b6d7666d9a54590d2e153abc18a951c52856e792fa6b1ff755762560`
- 字节：9832 → 10117；变更行数（含上下文外的 +/- 行）：2

```diff
--- pre/anchor.schema.json
+++ public/schema/anchor/anchor.schema.json
@@ -3,5 +3,5 @@
   "$id": "urn:eureka:anchor:v1",
   "title": "Eureka anchor declaration block (anchor/v1)",
-  "$comment": "@version 1.0.0 (CH-HSG-2). Public contract for the document-level anchor declaration block. Structural contract only: it never judges semantics (no SUPPORTED/closure truth), never checks scope membership (L-02 is the H-04 registry duty), and never checks evidence existence/hash (L-03). One markdown document carries at most one fenced ```anchor block (enforced by tooling, not expressible here). Notary-derived fields (basis_key / content_hash / created_at / updated_at / closed_at / anchor root) MUST be rejected inside the block: P1-5=A ruling (spec 4.1/5.2), enforced by additionalProperties:false. Structurally identical to the H-01 draft schema (only $id/title/$comment differ).",
+  "$comment": "@version 1.0.0 (CH-HSG-2). Public contract for the document-level anchor declaration block. Structural contract only: it never judges semantics (no SUPPORTED/closure truth), never checks scope membership (L-02 is the H-04 registry duty), and never checks evidence existence/hash (L-03). One markdown document carries at most one fenced ```anchor block (enforced by tooling, not expressible here). Notary-derived fields (basis_key / content_hash / created_at / updated_at / closed_at / anchor root) MUST be rejected inside the block: P1-5=A ruling (spec 4.1/5.2), enforced by additionalProperties:false. Structurally identical to the H-01 draft schema (only $id/title/$comment differ). @deprecated 2026-11-11（新件禁用；archive 豁免沿用） Carriers: kept in place for archive-exempt documents only; new documents MUST declare via anchor-header/v1 (CH-DRIFT-1/2/3 landed 2026-11-12). Structure, required fields and enums unchanged by the deprecation annotation.",
   "type": "object",
   "additionalProperties": false,
```

## modified · `public/schema/anchor/anchor_adapter.interface.json`

- 性质：modified（$comment @version 1.1.0 + input_kind 新增 1 值）
- sha256：`8ba78fe8dd4b4782d0ff7ac471f897aa04bd48ab2d3fbab65c1917c35505a738` → `7e9122daa1461f6e3bc22630b422ebb5b30fb3ad92664b0bbc0d41f63f84c431`
- 字节：3391 → 3639；变更行数（含上下文外的 +/- 行）：3

```diff
--- pre/anchor_adapter.interface.json
+++ public/schema/anchor/anchor_adapter.interface.json
@@ -3,5 +3,5 @@
   "$id": "urn:eureka:anchor-adapter:v1",
   "title": "Eureka anchor extractor adapter declaration (anchor_adapter/v1)",
-  "$comment": "@version 1.0.0 (CH-HSG-2). Declares one extraction adapter (L0-L3). Invariant: L2/L3 adapters are proposal-only => can_affect_closure MUST be false (spec 5.3). Predicates never judge semantics (spec 5.4).",
+  "$comment": "@version 1.1.0 (CH-HSG-2; CH-DRIFT-3 MINOR 2026-11-12: input_kind += markdown_anchor_header_block, additive/backward-compatible, old enum values retained). Declares one extraction adapter (L0-L3). Invariant: L2/L3 adapters are proposal-only => can_affect_closure MUST be false (spec 5.3). Predicates never judge semantics (spec 5.4). Consumers that do exhaustive enumeration of input_kind must add the new value.",
   "type": "object",
   "additionalProperties": false,
@@ -36,4 +36,5 @@
       "enum": [
         "markdown_anchor_block",
+        "markdown_anchor_header_block",
         "table",
         "json",
```

## added · `public/schema/anchor/anchor_header.schema.json`

- 性质：added（CH-DRIFT-1，1.0.0）
- sha256：`70303af298a258dedace859544d927c01636fad3e04b17e31a396104fc46f293`；字节：10740
- 改前：不存在（无 pre 对照）

## added · `public/schema/anchor/CHANGELOG.md`

- 性质：added（anchor 契约族版本记录）
- sha256：`2d436300b887735f5bb3c1b23a0844554680e1df467adaa399f00216159e2e52`；字节：5464
- 改前：不存在（无 pre 对照）

## untouched（本批零改动）

- `public/schema/anchor/anchor_evidence.schema.json` sha256=`13480147e5db1c126066bfae8a11d7d6ff04dfbbe0db4bd8eb515014a2300ed0`
- `public/schema/anchor/anchor_scope.schema.json` sha256=`2d246aa0641376060426f00a9883e0d4bffc0bb7b607d5ed638a7e69e773014e`
- `public/schema/anchor/inconsistency.schema.json` sha256=`af97baa6ca24646d91725b15ee9880317ffeca793bfe04aba62129231add9fdf`
- `public/schema/anchor/signal.schema.json` sha256=`8c4d93b1ae07a164a6df7ec00ed79fab41cb7b3345b6f0a2038f61bc1992e1a7`
- `public/schema/CHANGELOG.md` sha256=`c065e1c4b68c57abb9fb38d4d94db2dc1fc54746707e9df12af4255b83309b77`

> 全局索引 `public/schema/CHANGELOG.md` sha256 与本批改前基线一致（`c065e1c4b68c57abb9fb38d4d94db2dc1fc54746707e9df12af4255b83309b77`）= 未改（写面限制，索引行留待后续授权批次）。
