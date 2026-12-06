"""Pytest configuration anchoring temporary directories to the repository root."""

from __future__ import annotations


def pytest_configure(config) -> None:
    """Keep pytest's default basetemp under rootpath regardless of caller CWD."""
    if not getattr(config.option, "basetemp", None):
        config.option.basetemp = str(config.rootpath / ".pytest_tmp")
