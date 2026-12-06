"""Pytest configuration ensuring CWD-independent local temporary directory."""


def pytest_configure(config):
    """Pin pytest basetemp to the repository root when not passed explicitly."""
    if config.option.basetemp is None:
        config.option.basetemp = str(config.rootpath / ".pytest_temp")
