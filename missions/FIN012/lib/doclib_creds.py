"""FIN012 secure Doclib credential injection (AS00).

The Doclib bearer token is NEVER hardcoded in repository scripts. Resolution
order (first hit wins, fail-closed otherwise):

1. ``FIN012_DOCLIB_TOKEN`` environment variable.
2. ``FIN012_DOCLIB_HOME/config.yaml`` (service home, gitignored runtime).
3. Default service home ``Inclusive-JobBot/.runtime/mineru/home/config.yaml``.

The token is never printed, logged, or written to evidence artifacts by this
module. Scripts must only use it to build ``Authorization`` headers.
"""
from __future__ import annotations

import os
import pathlib
import re

_ENV_VAR = "FIN012_DOCLIB_TOKEN"
_HOME_ENV = "FIN012_DOCLIB_HOME"
_DEFAULT_HOME = pathlib.Path(
    r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\home")
_TOKEN_RE = re.compile(r"^\s*token:\s*([A-Za-z0-9._~+/=-]{32,})\s*$", re.M)


class MissingDoclibCredential(RuntimeError):
    """Raised when no credential source is available. Never carries the token."""


def load_doclib_token() -> str:
    """Return the Doclib bearer token from a secure source (never hardcode)."""
    env = os.environ.get(_ENV_VAR)
    if env and re.fullmatch(r"[A-Za-z0-9._~+/=-]{32,}", env):
        return env
    home = pathlib.Path(os.environ.get(_HOME_ENV) or _DEFAULT_HOME)
    cfg = home / "config.yaml"
    if cfg.is_file():
        m = _TOKEN_RE.search(cfg.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    raise MissingDoclibCredential(
        f"No Doclib credential: set {_ENV_VAR} or point {_HOME_ENV} at a "
        "service home containing config.yaml with doclib.auth.token.")


def auth_headers(content_type: str = "application/json") -> dict[str, str]:
    """Authorization headers with the securely injected token."""
    return {"Authorization": f"Bearer {load_doclib_token()}",
            "Content-Type": content_type}
