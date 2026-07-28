#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""Schema validation gate for REPRO.yaml + model_card*.json.

Validates each artifact against its JSON Schema (schemas/*.schema.json) and runs
extra cross-field checks the schema language cannot express:

  - every ``*_sha256`` value is a 64-hex lowercase digest OR the literal
    ``not_recorded`` (catches typos / truncated hashes);
  - every model-card badge key is a known platform.

Exits 0 clean, 1 on any finding. Errors name the file, the field, the expected
and the actual value, and a fix hint — never just "validation failed".
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
# Accept central's `sha256:<64hex>` digest form OR a bare 64-hex digest OR the
# explicit 'not_recorded' placeholder (aligned to central artifact-schema.json
# @ ccd466e; the bare form is kept for back-compat with legacy artifacts).
SHA256_RE = re.compile(r"^(sha256:)?[0-9a-f]{64}$")
KNOWN_PLATFORMS = {"linux-rocm", "windows-hip"}


def _walk_sha256(obj, path, errs, fname):
    """Recurse obj; every key ending in _sha256 must be 64-hex or 'not_recorded'."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else k
            if k.endswith("_sha256"):
                if v is None:
                    continue  # explicit null is allowed (e.g. hsa_override.pipeline)
                if not isinstance(v, str) or (
                    v != "not_recorded" and not SHA256_RE.match(v)
                ):
                    errs.append(
                        f"{fname}: {p} = {v!r} is not a 64-hex SHA-256 and not 'not_recorded' "
                        "(record the digest or set 'not_recorded' with a reason)"
                    )
            else:
                if k == "run_spec":
                    # run_spec is the Round-2 identity spec (ADR-0015); its *_sha256
                    # sentinels (e.g. 'unknown' for unrecorded weights/prompt hashes)
                    # are IDENTITY markers, not verifiable artifact digests — do not
                    # evidence-check them here.
                    continue
                _walk_sha256(v, p, errs, fname)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _walk_sha256(v, f"{path}[{i}]", errs, fname)


def _validate_instance(instance, schema, fname, errs, validator_cls):
    validator = validator_cls(schema)
    for err in sorted(validator.iter_errors(instance), key=lambda e: list(e.path)):
        loc = ".".join(str(p) for p in err.path) or "<root>"
        errs.append(f"{fname}: {loc}: {err.message}")


def main() -> int:
    try:
        from jsonschema import Draft202012Validator as Validator
    except ImportError:
        print(
            "validate_schemas: jsonschema is required (pip install jsonschema)",
            file=sys.stderr,
        )
        return 2

    errs: list[str] = []

    # --- REPRO.yaml ---
    repro_schema = json.loads(
        (REPO / "schemas" / "repro.schema.json").read_text(encoding="utf-8")
    )
    import yaml

    repro_path = REPO / "REPRO.yaml"
    if not repro_path.is_file():
        errs.append("REPRO.yaml: missing (the reproducibility lock is required)")
    else:
        repro = yaml.safe_load(repro_path.read_text(encoding="utf-8"))
        _validate_instance(repro, repro_schema, "REPRO.yaml", errs, Validator)
        _walk_sha256(repro, "", errs, "REPRO.yaml")
        # MinerU boundary cross-check: if mineru.validated is true, mineru_4 must be not_validated
        vs = (repro or {}).get("validated_software") or {}
        if (vs.get("mineru") or {}).get("validated") is True and (
            vs.get("mineru_4") or {}
        ).get("status") != "not_validated":
            errs.append(
                "REPRO.yaml: validated_software.mineru.validated=true requires mineru_4.status='not_validated' (4.x must be explicitly out of scope)"
            )

    # --- model cards ---
    card_schema = json.loads(
        (REPO / "schemas" / "model-card.schema.json").read_text(encoding="utf-8")
    )
    cards = sorted(REPO.glob("model_card*.json"))
    if not cards:
        errs.append("model_card*.json: no model cards found")
    for cp in cards:
        fname = cp.relative_to(REPO).as_posix()
        try:
            card = json.loads(cp.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errs.append(f"{fname}: invalid JSON: {exc}")
            continue
        # v2 cards (schema_version 2) are validated by the central engine
        # (omnidocbench-rocm validate_card_v2 / migrate-model-card), not this v1
        # schema. Walk sha256 (still relevant) but skip v1 _validate_instance +
        # the v1 badge/platform cross-checks.
        if card.get("schema_version") == 2:
            _walk_sha256(card, "", errs, fname)
            continue
        _validate_instance(card, card_schema, fname, errs, Validator)
        _walk_sha256(card, "", errs, fname)
        for key in card.get("badge") or {}:
            if key not in KNOWN_PLATFORMS:
                errs.append(
                    f"{fname}: badge key {key!r} is not a known platform {sorted(KNOWN_PLATFORMS)}"
                )
        for plat in card.get("platforms") or []:
            if plat not in KNOWN_PLATFORMS:
                errs.append(
                    f"{fname}: platform {plat!r} is not a known platform {sorted(KNOWN_PLATFORMS)}"
                )

    if errs:
        print(f"validate_schemas: {len(errs)} finding(s):", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1
    print("validate_schemas: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
