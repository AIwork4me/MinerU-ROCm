# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""Tests for the portable smoke test (scripts/smoke_test.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "smoke_test", REPO / "scripts" / "smoke_test.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_check_only_exits_zero():
    """--check-only is green on the real repo (no GPU / no inference required)."""
    st = _load()
    assert st.main(["--check-only"]) == 0


def test_help_exits_zero(capsys):
    st = _load()
    try:
        st.main(["--help"])
    except SystemExit as exc:
        assert exc.code == 0


def test_level0_env_is_ok_and_informational():
    st = _load()
    status, name, detail = st.level0_env()
    assert status == "OK" and name == "env"
    import json

    info = json.loads(detail)
    for key in ("os", "python", "mineru_rocm", "torch"):
        assert key in info


def test_level4_skips_without_url():
    st = _load()
    status, name, _ = st.level4_vlm(None)
    assert status == "SKIP" and name == "vlm"


def test_level3_check_only_skips_inference(tmp_path):
    """In --check-only, Level 3 verifies the adapter + images exist but does not infer."""
    st = _load()
    status, name, detail = st.level3_inference(
        check_only=True, img_dir=REPO / "examples", out_dir=None
    )
    assert status == "SKIP" and "dry-run" in detail
