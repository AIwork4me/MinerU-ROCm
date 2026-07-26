# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""Tests for the evidence-manifest generator (scripts/generate_evidence_manifest.py)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "gem", REPO / "scripts" / "generate_evidence_manifest.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_canonical_manifest_is_stable(tmp_path):
    """Regenerating the canonical manifest yields identical entries (ignoring the timestamp)."""
    gem = _load()
    paths = gem.collect_paths(argparse_ns())
    assert paths, "canonical evidence set is empty"
    m1, e1 = gem.build_manifest(paths, missing_ok=False)
    m2, e2 = gem.build_manifest(paths, missing_ok=False)
    assert e1 == [] and e2 == [], e1
    # entries are sorted + stable
    assert m1["entries"] == m2["entries"]
    paths_in_order = [e["path"] for e in m1["entries"]]
    assert paths_in_order == sorted(paths_in_order)


def test_missing_critical_file_fails(tmp_path, monkeypatch):
    """A missing critical file is an error, not silently skipped (without --allow-missing)."""
    gem = _load()
    fake = tmp_path / "does_not_exist.json"
    _, errs = gem.build_manifest([fake], missing_ok=False)
    assert errs and "missing critical evidence file" in errs[0]


def test_check_detects_drift(tmp_path, monkeypatch):
    """--check exits 1 when a committed file's sha no longer matches the manifest."""
    gem = _load()
    monkeypatch.setattr(gem, "REPO", tmp_path)
    (tmp_path / "REPRO.yaml").write_text("a: 1\n", encoding="utf-8")
    (tmp_path / "evidence").mkdir()
    # build a manifest against the current content
    paths = gem.collect_paths(argtype_with(tmp_path))
    manifest, errs = gem.build_manifest(paths, missing_ok=False)
    assert errs == [], errs
    out = tmp_path / "evidence" / "evidence-manifest.json"
    out.write_text(json.dumps(manifest), encoding="utf-8")
    # mutate the file -> drift
    (tmp_path / "REPRO.yaml").write_text("a: 2\n", encoding="utf-8")
    rc = gem.main(["--check", "--out", str(out)])
    assert rc == 1, "drift must fail --check"


class _Ns:
    """Minimal argparse Namespace stub for collect_paths."""

    def __init__(self, **kw):
        self.__dict__.update(kw)


def argparse_ns():
    return _Ns(canonical=True, file=None, dir=None)


def argtype_with(_repo):
    return _Ns(canonical=True, file=None, dir=None)
