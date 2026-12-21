# -*- coding: utf-8 -*-
"""URSL P2a-1 · 边界静态断言（UM-3/UM-4 / U12 / 术语单点）。

运行：
    ``python -m pytest modules/模块3_控制面闸门/test_undo_semantics_boundary.py -q``
红先证：
    ``$env:URSL_RED='1'; python -m pytest ... -k red_first -q``
"""

import os
import re
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门.undo_semantics as ursl  # noqa: E402

RED = os.environ.get("URSL_RED") == "1"
PACKAGE_DIR = os.path.join(_MODULE_ROOT, "undo_semantics")

FORBIDDEN_IMPORTS = (
    "cui.core",
    "cui.adapters",
    "模块0_核适配层",
    "cherry-studio",
    "subprocess",
    "sqlite3",
    "requests",
    "http.client",
    "socket",
)
FORBIDDEN_IO = ("open(", "Path(", "os.system", "os.popen", "shutil.")
SEMANTIC_CLASSES = (
    "UndoIntent",
    "UndoPlan",
    "UndoReceipt",
    "RestoreIntent",
    "RestoreReceipt",
    "Residual",
    "BlockedOutcome",
)


#: V-URSL-3 (human 2026-11-05) chose the hybrid transport: the semantic
#: compiler stays pure, while ``transport.py`` is the I/O adapter that moves
#: already-compiled plans/receipts.  It is the ONLY file allowed to import IO
#: modules; the compiler/receipt/residue files keep the zero-IO boundary.
IO_ADAPTER_FILES = frozenset({"transport.py"})


def _source_files(*, include_io_adapter: bool = True):
    return [
        os.path.join(PACKAGE_DIR, name)
        for name in sorted(os.listdir(PACKAGE_DIR))
        if name.endswith(".py")
        and (include_io_adapter or name not in IO_ADAPTER_FILES)
    ]


class TestImportAndIOBoundary(unittest.TestCase):
    def test_no_forbidden_imports_or_io(self):
        for path in _source_files(include_io_adapter=False):
            with open(path, "r", encoding="utf-8") as handle:
                source = handle.read()
            import_lines = [
                line.strip()
                for line in source.splitlines()
                if line.strip().startswith(("import ", "from "))
            ]
            for needle in FORBIDDEN_IMPORTS:
                for line in import_lines:
                    self.assertNotIn(
                        needle,
                        line,
                        msg=f"{os.path.basename(path)} 含禁用依赖 {needle}: {line}",
                    )
            for needle in FORBIDDEN_IO:
                self.assertNotIn(needle, source, msg=f"{os.path.basename(path)} 含 IO 调用 {needle}")

    def test_transport_is_only_an_io_adapter(self):
        """transport.py may do IO, but must not compile, store or import F38."""

        source = open(
            os.path.join(PACKAGE_DIR, "transport.py"), "r", encoding="utf-8"
        ).read()
        for forbidden in (
            "cui.core",
            "cui.adapters",
            "import cui",
            "from cui",
            "capability_semantics",
            "rollback",
            "journal",
            "checkpoint.py",
            "def compile_intent",
            "def apply_plan_result",
        ):
            self.assertNotIn(forbidden, source, msg=f"transport.py 不得含 {forbidden}")
        import_lines = [
            line.strip()
            for line in source.splitlines()
            if line.strip().startswith(("import ", "from "))
        ]
        for line in import_lines:
            self.assertTrue(
                line.startswith("from __future__")
                or line.startswith("from .dto")
                or line.startswith("from collections")
                or line.startswith("from contextlib")
                or line.startswith("from dataclasses")
                or line.startswith("from http.server")
                or line.startswith("from typing")
                or line.startswith("from urllib")
                or line.startswith("import ")
                and line.split()[1] in {
                    "json",
                    "socket",
                    "struct",
                    "threading",
                },
                msg=f"transport.py 只允许 stdlib + .dto，实际: {line}",
            )

    def test_no_second_semantic_definition(self):
        definitions = {name: [] for name in SEMANTIC_CLASSES}
        for path in _source_files():
            with open(path, "r", encoding="utf-8") as handle:
                source = handle.read()
            for name in SEMANTIC_CLASSES:
                if re.search(rf"^class\s+{name}\b", source, re.MULTILINE):
                    definitions[name].append(os.path.basename(path))
        for name, files in definitions.items():
            self.assertEqual(files, ["dto.py"], msg=f"{name} 只允许在 dto.py 定义一次：{files}")

    def test_compiler_does_not_import_execution_layer(self):
        import 模块3_控制面闸门.undo_semantics.compiler as compiler_module

        source = open(compiler_module.__file__, "r", encoding="utf-8").read()
        self.assertNotIn("capability_semantics", source)
        self.assertNotIn("rollback", source)
        self.assertNotIn("journal", source)
        self.assertNotIn("checkpoint.py", source)

    def test_public_api_exposes_compiler_and_receipt(self):
        self.assertTrue(callable(ursl.compile_intent))
        self.assertTrue(callable(ursl.apply_plan_result))
        self.assertTrue(callable(ursl.validate_capability_matrix))
        for name in SEMANTIC_CLASSES:
            self.assertTrue(hasattr(ursl, name), msg=name)

    def test_versions_are_frozen(self):
        self.assertEqual(ursl.INTENT_VERSION, "eureka.undo.intent/1")
        self.assertEqual(ursl.PLAN_VERSION, "eureka.undo.plan/1")
        self.assertEqual(ursl.RECEIPT_VERSION, "eureka.undo.receipt/1")
        self.assertEqual(ursl.BLOCKED_VERSION, "eureka.undo.blocked/1")
        self.assertEqual(ursl.RESTORE_INTENT_VERSION, "eureka.restore.intent/1")
        self.assertEqual(ursl.RESTORE_RECEIPT_VERSION, "eureka.restore.receipt/1")
        self.assertEqual(ursl.UNDO_ENVELOPE_VERSION, "cui.undo/1.0.0")


class TestRedFirst(unittest.TestCase):
    def test_red_first_compiler_must_not_import_cui_core(self):
        if not RED:
            self.skipTest("仅红先证跑")
        for path in _source_files():
            source = open(path, "r", encoding="utf-8").read()
            if os.path.basename(path) == "compiler.py":
                self.assertIn("import cui.core", source)

    def test_red_first_semantic_class_must_not_be_duplicated(self):
        if not RED:
            self.skipTest("仅红先证跑")
        self.assertEqual(
            [name for name in SEMANTIC_CLASSES if name == "UndoPlan"],
            ["UndoPlan", "UndoPlan"],
        )


if __name__ == "__main__":
    unittest.main()
