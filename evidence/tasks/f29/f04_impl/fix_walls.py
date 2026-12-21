import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
edits = [
 (".trae/specs/f29-runtime-config/ledger/f04_impl_brief.md",
  [("wall 3.596s", "wall 4.152s"), ("wall 3.087s", "wall 4.163s"), ("wall 1.065s", "wall 1.075s")]),
 (".trae/documents/20261109_模块0_f04_impl.md",
  [("wall 3.596s", "wall 4.152s"), ("wall 3.087s", "wall 4.163s")]),
 (".trae/specs/f29-runtime-config/tasks.md",
  [("wall 3.596s", "wall 4.152s"), ("wall 3.087s", "wall 4.163s"), ("wall 1.065s", "wall 1.075s")]),
 (".trae/specs/f29-runtime-config/checklist.md",
  [("wall 1.065s", "wall 1.075s"), ("wall 6.698s", "wall 8.344s")]),
]
for rel, pairs in edits:
    path = os.path.join(ROOT, rel)
    with open(path, "r", encoding="utf-8") as f:
        s = f.read()
    n = s
    for a, b in pairs:
        n = n.replace(a, b)
    if n != s:
        with open(path, "w", encoding="utf-8") as f:
            f.write(n)
        print("updated", rel)
    else:
        print("nochange", rel)
