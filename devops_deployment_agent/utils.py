"""Utility functions used throughout the DevOps Deployment Agent.

This module centralizes common operations such as running shell commands,
creating directories, and writing files.  Keeping these helpers in one
place makes the rest of the code easier to test and maintain.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Iterable, List, Optional


def run_command(command: Iterable[str], cwd: Optional[str] = None) -> str:
    """Run a shell command and return its standard output as a string.

    Args:
        command: An iterable of command tokens.  For example,
            ``["git", "init"]``.
        cwd: Working directory in which to run the command.  If
            ``None``, the current working directory is used.

    Returns:
        The standard output of the command.  If the command fails,
        a ``CalledProcessError`` is raised.
    """
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def ensure_dir(path: str | Path) -> None:
    """Ensure that a directory exists, creating it if necessary."""
    Path(path).mkdir(parents=True, exist_ok=True)


def write_file(path: str | Path, content: str) -> None:
    """Write ``content`` to ``path``, creating parent directories as needed."""
    p = Path(path)
    ensure_dir(p.parent)
    with p.open("w", encoding="utf-8") as f:
        f.write(content)