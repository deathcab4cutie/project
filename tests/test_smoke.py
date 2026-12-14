"""Smoke test — does the program run at all, start to finish, without crashing?

It runs code/project.py the same way you would from a terminal.
"""
# ruff: noqa: EXE002

import subprocess
import sys


def test_project_runs():
    result = subprocess.run(
        [sys.executable, "code/project.py"],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "Pipeline complete!" in result.stdout
