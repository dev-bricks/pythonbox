"""Contract and regression tests for P-022 CLI, SKILL.md, ImportOptimizer, and LibraryManager."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "PythonBox_v8.py"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PythonBox_v8 import (  # noqa: E402
    GitIntegration,
    ImportOptimizer,
    LibraryManager,
    __version__,
    parse_cli_args,
)


def _run_cli(args, env_extra=None, timeout=30) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
        env=env,
    )


class TestCLIVersionAndJsonFlags(unittest.TestCase):
    def test_version_flag(self):
        proc = _run_cli(["--version"])
        self.assertEqual(proc.returncode, 0)
        self.assertIn(__version__, proc.stdout)
        self.assertNotIn("QApplication", proc.stderr)

    def test_lint_json_clean_and_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            clean_file = Path(tmp) / "clean.py"
            clean_file.write_text("x = 1\n", encoding="utf-8")
            proc = _run_cli(["--lint", str(clean_file), "--json"])
            self.assertEqual(proc.returncode, 0)
            data = json.loads(proc.stdout)
            self.assertTrue(data["ok"])
            self.assertEqual(data["errors"], 0)
            self.assertEqual(data["warnings"], 0)
            self.assertEqual(data["findings"], [])

            broken_file = Path(tmp) / "broken.py"
            broken_file.write_text("def broken(\n", encoding="utf-8")
            proc_err = _run_cli(["--lint", str(broken_file), "--json"])
            self.assertEqual(proc_err.returncode, 1)
            data_err = json.loads(proc_err.stdout)
            self.assertFalse(data_err["ok"])
            self.assertGreaterEqual(len(data_err["findings"]), 1)

    def test_lint_json_missing_file(self):
        proc = _run_cli(["--lint", "definitely_missing_file_12345.py", "--json"])
        self.assertEqual(proc.returncode, 2)
        data = json.loads(proc.stdout)
        self.assertFalse(data["ok"])
        self.assertIn("nicht gefunden", data["error"])


class TestImportOptimizerRelativeImportsAndCLI(unittest.TestCase):
    def test_relative_imports_preserve_dots(self):
        code = (
            "from ..pkg import beta\n"
            "from . import alpha\n"
            "from .sub import gamma\n\n"
            "def f():\n"
            "    return alpha, beta, gamma\n"
        )
        organized, msg = ImportOptimizer.organize_imports(code)
        self.assertIsNotNone(organized, msg)
        self.assertIn("from . import alpha", organized)
        self.assertIn("from ..pkg import beta", organized)
        self.assertIn("from .sub import gamma", organized)
        compile(organized, "<test>", "exec")

    def test_optimize_imports_cli_preview_and_in_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample.py"
            target.write_text("import sys\r\nimport os\r\nimport sys\r\n\r\nprint(os.name, sys.version)\r\n", encoding="utf-8", newline="")

            preview = _run_cli(["--optimize-imports", str(target), "--json"])
            self.assertEqual(preview.returncode, 0)
            pdata = json.loads(preview.stdout)
            self.assertTrue(pdata["ok"])
            self.assertTrue(pdata["changed"])
            self.assertIn("import os\nimport sys", pdata["code"])
            # Preview did not modify file
            self.assertEqual(target.read_text(encoding="utf-8").count("import sys"), 2)

            applied = _run_cli(["--optimize-imports", str(target), "--in-place", "--json"])
            self.assertEqual(applied.returncode, 0)
            adata = json.loads(applied.stdout)
            self.assertTrue(adata["ok"])
            self.assertTrue(adata["in_place"])
            raw = target.read_bytes()
            self.assertIn(b"\r\n", raw)
            self.assertEqual(target.read_text(encoding="utf-8").count("import sys"), 1)

    def test_optimize_imports_cli_syntax_error_returns_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.py"
            bad.write_text("def broken(\n", encoding="utf-8")
            proc = _run_cli(["--optimize-imports", str(bad), "--json"])
            self.assertEqual(proc.returncode, 2)
            data = json.loads(proc.stdout)
            self.assertFalse(data["ok"])
            self.assertIn("Syntax", data["error"])


class TestSnippetsCLIAndLibrarySecurity(unittest.TestCase):
    def test_snippets_list_export_import_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib_dir = Path(tmp) / "lib1"
            lib_dir2 = Path(tmp) / "lib2"
            export_path = Path(tmp) / "exported.json"

            proc_list = _run_cli(["--snippets", "list", "--library-dir", str(lib_dir), "--json"])
            self.assertEqual(proc_list.returncode, 0)
            ldata = json.loads(proc_list.stdout)
            self.assertTrue(ldata["ok"])
            self.assertTrue(any(t["name"] == "Beispiele" for t in ldata["topics"]))

            proc_exp = _run_cli(["--snippets", "export", "--target", str(export_path), "--library-dir", str(lib_dir), "--json"])
            self.assertEqual(proc_exp.returncode, 0)
            self.assertTrue(export_path.is_file())

            proc_imp = _run_cli(["--snippets", "import", "--target", str(export_path), "--library-dir", str(lib_dir2), "--json"])
            self.assertEqual(proc_imp.returncode, 0)
            idata = json.loads(proc_imp.stdout)
            self.assertTrue(idata["ok"])
            self.assertGreaterEqual(idata["imported"], 1)

    def test_library_manager_blocks_traversal_in_get_items_and_toggle_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "outside"
            outside.mkdir()
            (outside / "secret.py").write_text("x = 1", encoding="utf-8")
            lib_root = Path(tmp) / "lib"
            lib = LibraryManager(root=lib_root)
            self.assertEqual(lib.get_items("../outside"), [])
            self.assertFalse(lib.toggle_lock("../outside", "secret"))

    def test_git_status_preserves_leading_space_in_porcelain(self):
        git = GitIntegration()
        git.has_git = True
        with mock.patch.object(git, "get_repo_root", return_value="C:/repo"):
            with mock.patch("subprocess.run") as mock_run:
                mock_run.return_value = mock.Mock(stdout=" M PythonBox_v8.py\n")
                status = git.get_file_status("C:/repo/PythonBox_v8.py")
        self.assertEqual(status, "● Modified")

    def test_parse_cli_args_new_flags(self):
        args = parse_cli_args(["--optimize-imports", "a.py", "--in-place", "--json"])
        self.assertEqual(args.optimize_imports, "a.py")
        self.assertTrue(args.in_place)
        self.assertTrue(args.json)
        self.assertIsNone(args.open)


class TestHeadlessCliPreservesCallerData(unittest.TestCase):
    def test_run_forwards_flags_pythonbox_also_knows(self):
        args = parse_cli_args(["--run", "s.py", "--json", "--version", "--target", "x", "--in-place"])
        self.assertEqual(args.run, "s.py")
        self.assertEqual(args._remaining, ["--json", "--version", "--target", "x", "--in-place"])
        self.assertFalse(args.json)
        self.assertIsNone(args.target)

        args = parse_cli_args(["--run=s.py", "--version"])
        self.assertEqual(args.run, "s.py")
        self.assertEqual(args._remaining, ["--version"])

    def test_run_cli_passes_version_flag_to_the_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "echo_args.py"
            script.write_text("import sys\nprint('ARGS', sys.argv[1:])\n", encoding="utf-8")
            proc = _run_cli(["--run", str(script), "--version", "--json"])
        self.assertEqual(proc.returncode, 0)
        self.assertIn("ARGS ['--version', '--json']", proc.stdout)
        self.assertNotIn(f"PythonBox {__version__}", proc.stdout)

    def test_optimize_imports_in_place_keeps_legacy_encoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "legacy.py"
            original = b'# -*- coding: latin-1 -*-\nimport sys\nimport os\nx = "\xe4"\nprint(os.name, sys.argv, x)\n'
            target.write_bytes(original)
            proc = _run_cli(["--optimize-imports", str(target), "--in-place", "--json"])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(json.loads(proc.stdout)["changed"])
            raw = target.read_bytes()
        self.assertIn(b'x = "\xe4"', raw)
        self.assertNotIn(b"\xc3\xa4", raw)

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_optimize_imports_in_place_keeps_permission_bits(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "tool.py"
            target.write_text("import sys\nimport os\nprint(os.name, sys.argv)\n", encoding="utf-8")
            target.chmod(0o755)
            proc = _run_cli(["--optimize-imports", str(target), "--in-place"])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(target.stat().st_mode & 0o777, 0o755)


class TestP022ProductSkillAndLlmEntry(unittest.TestCase):
    def test_skill_md_and_llm_txt_contracts(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        llm = (ROOT / "llm.txt").read_text(encoding="utf-8")
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")

        self.assertIn("pythonbox", skill)
        self.assertIn(__version__, skill)
        self.assertIn("--lint", skill)
        self.assertIn("--optimize-imports", skill)
        self.assertIn("--snippets", skill)
        self.assertNotIn("C:\\Users\\", skill)
        self.assertNotIn("OneDrive", skill)

        self.assertIn("llms.txt", llm)
        self.assertIn("SKILL.md", llm)
        self.assertIn("SKILL.md", llms)
        self.assertIn("llm.txt", llms)


if __name__ == "__main__":
    unittest.main()
