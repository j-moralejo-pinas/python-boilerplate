"""Load the SOPS agent section without printing its values."""

# This helper is imported by standalone executables, not a Python package.
# ruff: noqa: INP001

import json
import re
import subprocess
from pathlib import Path


def load_agent_secrets(path: Path) -> dict[str, str]:
    """Decrypt and validate environment variables from the agent section."""
    if path.is_symlink() or not path.is_file():
        msg = "the structured encrypted secrets file is missing or a symlink"
        raise ValueError(msg)
    # SOPS is the intended executable on the user's development PATH.
    result = subprocess.run(  # noqa: S603
        [  # noqa: S607
            "sops",
            "decrypt",
            "--extract",
            '["agent"]',
            "--output-type",
            "json",
            str(path),
        ],
        capture_output=True,
        check=False,
    )
    if result.returncode:
        msg = "could not decrypt the agent section; check the SOPS age identity"
        raise ValueError(msg)
    secrets = json.loads(result.stdout)
    if not isinstance(secrets, dict):
        msg = "the agent section must map environment variable names to strings"
        raise ValueError(msg)  # noqa: TRY004
    for name, value in secrets.items():
        if not re.fullmatch(r"[A-Z_][A-Z0-9_]*", name):
            msg = f"invalid environment variable name: {name!r}"
            raise ValueError(msg)
        if not isinstance(value, str) or not value or "\x00" in value:
            msg = (
                f"the selected secret for {name} must be a nonempty string without NUL"
            )
            raise ValueError(msg)
    return secrets
