#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""Generate / check a SHA-256 evidence manifest for the committed evidence.

The reproducibility lock (REPRO.yaml) pins the EXTERNAL inputs (upstream commits,
HF weight revisions, GT sha, scorer commit). This manifest pins the COMMITTED
evidence — the result bundles, model cards, lock, and eval config that live in
this repo — so any drift in a load-bearing artifact is detectable.

Design rules (per the upstream-readiness hardening brief):
  - no host-specific paths (no /root/...); paths are repo-relative;
  - files are sorted before hashing so the manifest is stable across runs and
    machines for identical inputs;
  - missing critical files are an error (exit 1), never silently skipped;
  - the algorithm, tool, git commit, and generation time are recorded.

Usage:
  python scripts/generate_evidence_manifest.py            # write evidence/evidence-manifest.json
  python scripts/generate_evidence_manifest.py --check    # exit 1 on any drift
  python scripts/generate_evidence_manifest.py --dir results/omnidocbench/v16 --out /tmp/m.json
  python scripts/generate_evidence_manifest.py --file REPRO.yaml --file model_card.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml  # PyYAML is a core dep

REPO = Path(__file__).resolve().parents[1]
ALGORITHM = "sha256"
TOOL = "scripts/generate_evidence_manifest.py"
TOOL_VERSION = "1.0"

# Curated canonical evidence set: the committed artifacts that back the
# published scores. Globs are used so newly committed evidence is picked up
# automatically (nothing is silently skipped).
CANONICAL_GLOBS = [
    "REPRO.yaml",
    "model_card*.json",
    "eval/configs/omnidocbench_v16.yaml",
    "results/omnidocbench/v16/**/*.json",
    "results/omnidocbench/v16/**/*.yaml",
    "results/omnidocbench/v16/**/*.yml",
    "results/omnidocbench/v1.6/pipeline/metric_result.json",
    "results/omnidocbench/v1.6/pipeline/run_manifest.json",
    "results/omnidocbench/v1.6/pipeline/predict.log.tail",
    "results/omnidocbench/v1.6/pipeline/_errors.jsonl",
    "results/omnidocbench/v1.6/pipeline/sample_predictions/manifest.json",
    "results/omnidocbench/v1.6/vlm-vllm/metric_result.json",
    "results/omnidocbench/v1.6/vlm-vllm/run_manifest.json",
    "results/omnidocbench/v1.6/vlm-vllm/predict.log.tail",
    "results/omnidocbench/v1.6/vlm-vllm/_errors.jsonl",
    "results/omnidocbench/v1.6/vlm-vllm/sample_predictions/manifest.json",
]
SKIP_NAMES = {".gitignore", ".gitkeep"}


def _git_commit(repo: Path) -> str | None:
    try:
        cp = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return None
    return cp.stdout.strip() if cp.returncode == 0 else None


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_paths(args) -> list[Path]:
    """Resolve the file set from --canonical / --file / --dir. Sorted, deduped, repo-relative."""
    rel: set[str] = set()
    if args.canonical or (not args.file and not args.dir):
        for pat in CANONICAL_GLOBS:
            for p in sorted(REPO.glob(pat)):
                if p.is_file() and p.name not in SKIP_NAMES:
                    rel.add(p.relative_to(REPO).as_posix())
    for f in args.file or []:
        p = (REPO / f).resolve() if not Path(f).is_absolute() else Path(f).resolve()
        try:
            rel.add(p.relative_to(REPO).as_posix())
        except ValueError:
            rel.add(str(p))
    for d in args.dir or []:
        base = (REPO / d).resolve() if not Path(d).is_absolute() else Path(d).resolve()
        for p in sorted(base.rglob("*")):
            if p.is_file() and p.name not in SKIP_NAMES and ".git" not in p.parts:
                try:
                    rel.add(p.relative_to(REPO).as_posix())
                except ValueError:
                    rel.add(str(p))
    return sorted((REPO / r) for r in rel)


def build_manifest(paths: list[Path], missing_ok: bool) -> tuple[dict, list[str]]:
    entries: list[dict] = []
    errors: list[str] = []
    for p in paths:
        if not p.is_file():
            rel = _rel(p)
            if missing_ok:
                continue
            errors.append(f"missing critical evidence file: {rel}")
            continue
        entries.append(
            {
                "path": _rel(p),
                "sha256": _sha256(p),
                "size": p.stat().st_size,
            }
        )
    manifest = {
        "algorithm": ALGORITHM,
        "tool": TOOL,
        "tool_version": TOOL_VERSION,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit": _git_commit(REPO),
        "file_count": len(entries),
        "entries": entries,
    }
    return manifest, errors


def _rel(p: Path) -> str:
    try:
        return p.relative_to(REPO).as_posix()
    except ValueError:
        return str(p)


def _serialize(manifest: dict, fmt: str) -> str:
    if fmt == "yaml":
        return yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True)
    return json.dumps(manifest, indent=2, sort_keys=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--canonical",
        action="store_true",
        help="hash the curated canonical evidence set (default)",
    )
    ap.add_argument(
        "--file", action="append", help="repo-relative file to hash (repeatable)"
    )
    ap.add_argument(
        "--dir", action="append", help="directory to hash recursively (repeatable)"
    )
    ap.add_argument(
        "--out",
        default="evidence/evidence-manifest.json",
        help="output path (default evidence/evidence-manifest.json)",
    )
    ap.add_argument(
        "--format",
        choices=("json", "yaml"),
        default=None,
        help="output format (inferred from --out suffix by default)",
    )
    ap.add_argument(
        "--check",
        action="store_true",
        help="compare against the existing manifest; exit 1 on drift",
    )
    ap.add_argument(
        "--allow-missing",
        action="store_true",
        help="do not fail on missing files (default: fail)",
    )
    args = ap.parse_args(argv)

    paths = collect_paths(args)
    manifest, errors = build_manifest(paths, missing_ok=args.allow_missing)
    if errors:
        print(
            "generate_evidence_manifest: " + str(len(errors)) + " error(s):",
            file=sys.stderr,
        )
        for e in errors:
            print("  - " + e, file=sys.stderr)
        return 1
    if not manifest["entries"]:
        print("generate_evidence_manifest: no files selected", file=sys.stderr)
        return 1

    out = Path(args.out)
    fmt = args.format or ("yaml" if out.suffix.lower() in (".yaml", ".yml") else "json")

    if args.check:
        if not out.is_file():
            print(
                f"generate_evidence_manifest: --check but {out} does not exist",
                file=sys.stderr,
            )
            return 1
        existing_text = out.read_text(encoding="utf-8")
        existing = (
            yaml.safe_load(existing_text)
            if out.suffix.lower() in (".yaml", ".yml")
            else json.loads(existing_text)
        )
        cur = {e["path"]: e["sha256"] for e in manifest["entries"]}
        old = {e["path"]: e["sha256"] for e in existing.get("entries", [])}
        drift = []
        for p, sha in cur.items():
            if p not in old:
                drift.append(f"new evidence file not in manifest: {p}")
            elif old[p] != sha:
                drift.append(f"{p}: manifest {old[p]} != current {sha}")
        for p in old:
            if p not in cur:
                drift.append(f"manifest lists {p} but it is no longer present")
        if drift:
            print(
                f"generate_evidence_manifest: {len(drift)} drift finding(s):",
                file=sys.stderr,
            )
            for d in drift:
                print("  - " + d, file=sys.stderr)
            return 1
        print(f"generate_evidence_manifest: {len(cur)} files match the manifest")
        return 0

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(_serialize(manifest, fmt), encoding="utf-8")
    print(
        f"generate_evidence_manifest: wrote {len(manifest['entries'])} entries to {out} ({ALGORITHM})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
