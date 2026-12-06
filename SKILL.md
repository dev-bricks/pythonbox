---
name: pythonbox
description: Local-first Windows Python IDE (PySide6) with headless CLI execution (--run), AST/flake8/pylint headless linting (--lint), theme overrides (--theme), and portable JSON settings/snippet exchange.
---

# PythonBox Skill (`dev-bricks/pythonbox`)

Use this skill when running, linting, configuring, or testing **PythonBox** (`PythonBox_v8.py`) from the command line or agent workflows.

## 1. Entrypoints & CLI Surface

- **Python CLI / GUI entrypoint:** `python PythonBox_v8.py [OPTIONS] [FILE]`
- **Windows GUI launcher:** `START_PythonBox_v8.bat`
- **Windows EXE build:** `build_exe.bat` (outputs `dist/PythonBox.exe`, uses `PythonBox.ico`, runs `RunAsInvoker` without UAC elevation)

### Supported CLI Flags (`parse_cli_args`)

| Flag / Arg | Mode | Behavior & Exit Codes |
|---|---|---|
| `--lint <FILE>` | Headless | Runs AST syntax check plus `flake8`/`pylint` (if available) without launching Qt GUI. Exit `0` = no findings, `1` = findings reported, `2` = missing/unreadable file. |
| `--run <FILE> [ARGS...]` | Headless | Executes `<FILE>` with `sys.executable` and forwards extra arguments without launching Qt GUI. Returns the child script exit code, or `2` if the file is missing/unrunnable. |
| `--open <FILE>` or `<FILE>` | GUI | Opens `<FILE>` in the initial editor tab on startup. |
| `--theme <THEME>` | GUI | Overrides theme at startup (`dark`, `light`, `monokai`, `dracula`, `standard`, or `Dark (Standard)`). |
| `-h`, `--help` | CLI | Prints help and exits `0`. |
| `-m <...>` | Guard | Immediately returns in `main()` so a frozen `PythonBox.exe` cannot self-spawn as a `-m` module runner. |

## 2. Portable JSON Schemas

- **Settings (`pythonbox-settings-v1`):** Exports/imports `font_size` (`int > 0`), `tab_size` (`int > 0`), `word_wrap` (`bool`), `autocomplete` (`bool`), `bracket_matching` (`bool`), `theme` (`str`), `show_minimap` (`bool`), and `line_numbers` (`bool`). Validation is atomic: invalid values raise `ValueError` without partial `QSettings` writes.
- **Snippets (`pythonbox-snippets-v1`):** Exports/imports categorized snippets under `topics[]` (`name`, `code`, `locked`). Path-traversal names and invalid lock flags are skipped safely.

## 3. Verification & Safety Invariants

- Run test suite (CWD-independent via `tests/conftest.py`):
  ```bash
  python -X utf8 -m pytest -ra -v
  ```
- Lint tests and translation helpers:
  ```bash
  ruff check tests manage_translations.py translator.py
  ```
- **Invariants (`THIRD_PARTY_LICENSES.md`):** 100% offline / zero network egress (`INV-LOCAL-01`), zero telemetry (`INV-LOCAL-02`), atomic file writes (`INV-LOCAL-04`), unprivileged `RunAsInvoker` (`INV-LOCAL-05`), UTF-8 preservation (`INV-LOCAL-07`), and screen-reader a11y (`INV-LOCAL-08`).
