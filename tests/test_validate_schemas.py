# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""Tests for the schema validation gate (scripts/validate_schemas.py)."""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _validator():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "validate_schemas", REPO / "scripts" / "validate_schemas.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_validate_schemas_clean_on_repo():
    """REPRO.yaml + all model cards pass schema + cross-field checks on the real repo."""
    assert _validator().main() == 0


def test_bad_sha256_flagged(tmp_path, monkeypatch):
    """A *_sha256 value that is neither 64-hex nor 'not_recorded' is flagged."""
    vs = _validator()
    errs: list[str] = []
    vs._walk_sha256({"k_sha256": "deadbeef"}, "", errs, "REPRO.yaml")  # too short
    assert any("k_sha256" in e for e in errs), errs


def test_not_recorded_sha256_accepted(tmp_path):
    """'not_recorded' is an explicit, accepted placeholder for a missing digest."""
    vs = _validator()
    errs: list[str] = []
    vs._walk_sha256({"k_sha256": "not_recorded"}, "", errs, "REPRO.yaml")
    assert errs == [], errs


def test_valid_sha256_accepted():
    """A real 64-hex digest passes the SHA-256 walker."""
    vs = _validator()
    errs: list[str] = []
    vs._walk_sha256({"k_sha256": "a" * 64}, "", errs, "REPRO.yaml")
    assert errs == [], errs


def test_model_card_rejects_undefined_status(tmp_path, monkeypatch):
    """A model card with an undefined badge status is flagged by the schema."""
    from jsonschema import Draft202012Validator as Validator

    schema = json.loads(
        (REPO / "schemas" / "model-card.schema.json").read_text(encoding="utf-8")
    )
    bad_card = {
        "schema_version": 1,
        "model_id": "mineru2.5",
        "platforms": ["linux-rocm"],
        # 'community-tested' was a legacy non-central badge value; the central
        # enum is now {verified, community, community-wanted}, so this is rejected.
        "badge": {"linux-rocm": "community-tested"},
        "omnidocbench_version": "v1.6",
        "overall": 95.56,
        "artifacts": {"x": "y"},
    }
    errs = list(Validator(schema).iter_errors(bad_card))
    assert errs, "legacy badge 'community-tested' must be rejected (not in central enum)"
    assert "community-tested" in errs[0].message


def test_repro_rejects_unknown_reproducibility_level():
    """REPRO.yaml schema rejects a reproducibility.level outside the documented enum."""
    import json
    from jsonschema import Draft202012Validator as Validator

    schema = json.loads(
        (REPO / "schemas" / "repro.schema.json").read_text(encoding="utf-8")
    )
    errs = list(
        Validator(schema).iter_errors(
            {"reproducibility": {"level": "totally-reproducible"}}
        )
    )
    # The minimal dict is missing other required keys, but the bad enum must be
    # among the reported errors.
    assert any("totally-reproducible" in e.message for e in errs), [
        e.message for e in errs
    ]
