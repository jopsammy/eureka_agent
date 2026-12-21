# invalid_v2 fixture index (single-fault each)

Each document is structurally well-formed (title + one `anchor-header` fence)
and carries exactly one fault. Leaf A's validator must reject every file.

| file | expected rule | pointer | token | why |
|---|---|---|---|---|
| `invalid_v1_with_relations.md` | `AH-SCHEMA` | `/claims/0/relations` | `—` | v1 schema has additionalProperties:false and no relations field |
| `invalid_self_reference.md` | `L-10` | `/claims/0/relations/0/target` | `relation_self_reference` | target equals the enclosing claim id |
| `invalid_target_path.md` | `AH-SCHEMA` | `/claims/0/relations/0/target` | `—` | target pattern rejects '/' path separators |
| `invalid_nine_relations.md` | `AH-SCHEMA` | `/claims/0/relations` | `—` | maxItems=8 |
| `invalid_relation_note.md` | `AH-SCHEMA` | `/claims/0/relations/0/note` | `—` | relation item additionalProperties:false rejects note |

Rule/pointer mapping follows GROUP_CONTRACT.md §1 (v2 structural faults are
all reported under `AH-SCHEMA` with a precise pointer; semantic faults use
`L-10` with the frozen tokens). `invalid_target_path.md` fails the target
pattern structurally; it is not a semantic rule.
