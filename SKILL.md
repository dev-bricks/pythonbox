---
name: pythonbox
description: >
  Use PythonBox (v1.0.1) as a local-first Python desktop IDE or via its headless CLI
  to run scripts, lint Python files (AST, Flake8, Pylint), organize top-level imports,
  and manage portable JSON snippet libraries without launching a GUI.
---

# PythonBox — Product Skill (v1.0.1)

PythonBox (`dev-bricks/pythonbox`) is a local-first, zero-egress Python IDE and headless CLI tool built with PySide6. It provides a tabbed code editor, interactive PDB debugger dock, AST/Flake8/Pylint diagnostics, Git gutter diff markers, portable JSON snippet/settings export, and deterministic headless CLI subcommands.

## When to Use This Skill

- **Headless static checks (`--lint`)**: Check Python syntax and style in CI, pre-commit hooks, or agent workflows with structured `--json` output and deterministic exit codes (`0` clean, `1` findings, `2` error).
- **Headless script execution (`--run`)**: Run a local `.py` script with the active Python interpreter and forward extra CLI arguments.
- **Headless import cleanup (`--optimize-imports`)**: Sort and deduplicate top-level `import` / `from ... import` statements (preserving relative imports, shebangs, encoding declarations, and conditional imports inside functions/classes).
- **Portable snippet library (`--snippets`)**: List, export (`pythonbox-snippets-v1`), or import snippet collections via JSON without opening the GUI.
- **Interactive GUI (`--open`, `--theme`)**: Open a script directly in the PySide6 editor with optional theme override (`dark`, `light`, `monokai`, `dracula`).

## What PythonBox Does Not Do

- It does **not** run a network server, telemetry service, or cloud sync.
- It does **not** provide a built-in package manager or virtual-environment creator.
- External IDE handoffs (VS Code, PyCharm) and Windows `.exe` bundling (`PyInstaller`) are GUI-only actions and require those tools on `PATH`.

## Prerequisites & Installation

- Python `3.10`–`3.13`
- `PySide6 >= 6.5.0` (`pip install -r requirements.txt`)
- Optional: `flake8` / `pylint` for extended static analysis (falls back automatically to Python's built-in `ast` parser), `git` for diff markers.

## Headless CLI Reference

All headless commands exit without creating a Qt `QApplication` window.

| Task | Command | Exit Codes |
|---|---|---|
| Show version | `python PythonBox_v8.py --version` | `0` |
| Lint file (text) | `python PythonBox_v8.py --lint path/to/file.py` | `0` clean, `1` findings, `2` missing/unreadable |
| Lint file (JSON) | `python PythonBox_v8.py --lint path/to/file.py --json` | `0` clean, `1` findings, `2` missing/unreadable |
| Run script | `python PythonBox_v8.py --run path/to/script.py arg1 arg2` | Script exit code, `2` missing/OS error |
| Preview organized imports | `python PythonBox_v8.py --optimize-imports path/to/file.py` | `0` ok, `2` syntax/IO error |
| Apply organized imports | `python PythonBox_v8.py --optimize-imports path/to/file.py --in-place --json` | `0` ok, `2` syntax/IO error |
| List snippets (JSON) | `python PythonBox_v8.py --snippets list --json` | `0` |
| Export snippets | `python PythonBox_v8.py --snippets export --target out.json --json` | `0` ok, `2` error |
| Import snippets | `python PythonBox_v8.py --snippets import --target in.json --json` | `0` ok, `2` invalid/missing |

Optional flag `--library-dir <DIR>` (or environment variable `PYTHONBOX_LIBRARY_DIR`) isolates snippet operations to a custom directory instead of `~/.python_baukasten/library`.

## Interactive GUI Launch

```bash
python PythonBox_v8.py
python PythonBox_v8.py --theme dracula --open path/to/script.py
```

## Structured Output & Verification

- `--lint --json` returns:
  `{"file": "...", "ok": true|false, "errors": N, "warnings": M, "findings": [{"line": 1, "column": 0, "code": "...", "message": "...", "severity": "error|warning"}]}`
- `--optimize-imports --in-place` writes atomically using a unique temporary file and `os.replace`, preserving LF vs. CRLF line endings.
- `--snippets export` writes `pythonbox-snippets-v1` JSON atomically; `--snippets import` validates schema, component names (blocking path traversal), and `locked` booleans before writing any snippet.

## Related Files

- [llms.txt](llms.txt) — concise repository index for LLMs
- [llm.txt](llm.txt) — compatibility pointer to `llms.txt`
- [README.md](README.md) / [README_de.md](README_de.md) — full documentation
- [SECURITY.md](SECURITY.md) — security policy and `RunAsInvoker` boundaries
