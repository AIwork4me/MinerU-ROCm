# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""CacheManager — namespaced MXR cache roots + independent verification (F04.1/F04.2).

Discipline frozen in the order:
  CACHE_INTEGRITY_PASS  — manifest digests match on-disk artifacts
  CACHE_REUSE_PASS      — warm loads genuinely reuse (cache-delta evidence)
  CACHE_LATENCY_PASS    — warm first-inference <= gate (T2: 1.5s)
  Verification NEVER mutates the cache under test: if the runtime cannot be
  barred from compiling on miss, verification runs against an isolated copy
  and any new/changed artifact is recorded (never merged back).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import datetime as dt
import hashlib
import json
import pathlib
import shutil
from typing import Optional


def _utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class CacheIntegrityReport:
    root: str
    manifest_entries: int
    on_disk_files: int
    intact: int
    mismatched: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    unmanifested: list = field(default_factory=list)
    total_bytes: int = 0

    @property
    def integrity_pass(self) -> bool:
        return not self.mismatched and not self.missing

    def as_dict(self) -> dict:
        return {
            "root": self.root,
            "manifest_entries": self.manifest_entries,
            "on_disk_files": self.on_disk_files,
            "intact": self.intact,
            "mismatched": self.mismatched,
            "missing": self.missing,
            "unmanifested_count": len(self.unmanifested),
            "total_bytes": self.total_bytes,
            "CACHE_INTEGRITY_PASS": self.integrity_pass,
        }


class CacheManager:
    """Versioned, policy-namespaced cache roots with lifecycle operations."""

    def __init__(self, base_dir: str | pathlib.Path,
                 identity: dict):
        self.base = pathlib.Path(base_dir)
        self.identity = identity  # gpu/driver/ep/model/policy binding tuple

    # -- namespaces --------------------------------------------------------
    def namespace(self, model: str, policy: str, version: str = "v1") -> pathlib.Path:
        """Cache roots are namespaced per (model, tuning policy, version).

        Order F02.5: the AMDGPU EP cache key is NOT known to encode the tuning
        policy, so Full and Skip caches must never share a directory."""
        ns = self.base / f"{model}__{policy}__{version}"
        ns.mkdir(parents=True, exist_ok=True)
        return ns

    def snapshot(self, ns: pathlib.Path) -> dict:
        files = sorted(p for p in ns.rglob("*.mxr") if p.is_file())
        return {"files": len(files),
                "bytes": sum(p.stat().st_size for p in files),
                "names": [p.name for p in files]}

    def delta(self, before: dict, after: dict) -> dict:
        b, a = set(before["names"]), set(after["names"])
        return {"new_files": sorted(a - b), "gone_files": sorted(b - a),
                "bytes_delta": after["bytes"] - before["bytes"]}

    # -- manifest ----------------------------------------------------------
    def write_manifest(self, ns: pathlib.Path, out_path: pathlib.Path) -> dict:
        files = sorted(p for p in ns.rglob("*.mxr") if p.is_file())
        entries = [{"mxr_file": p.name, "bytes": p.stat().st_size,
                    "mxr_sha256": _sha256_file(p),
                    "generated_utc": _utc()} for p in files]
        man = {"schema_version": 1,
               "artifact_id": "FIN012_CACHE_LIFECYCLE_MANIFEST",
               "cache_dir": str(ns), "identity": self.identity,
               "entries": entries, "generated_utc": _utc()}
        tmp = out_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(man, indent=1), encoding="utf-8")
        tmp.replace(out_path)   # atomic
        return man

    # -- independent verification (F04.1) -----------------------------------
    def verify_integrity(self, ns: pathlib.Path,
                         manifest_path: pathlib.Path) -> CacheIntegrityReport:
        """Read-only integrity check: digest-compare manifest vs disk.
        NEVER repairs, NEVER rewrites the manifest, NEVER absorbs new files."""
        man = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = {e["mxr_file"]: e for e in man.get("entries", [])}
        disk = {p.name: p for p in ns.rglob("*.mxr") if p.is_file()}
        rep = CacheIntegrityReport(root=str(ns), manifest_entries=len(entries),
                                   on_disk_files=len(disk), intact=0)
        rep.unmanifested = sorted(set(disk) - set(entries))
        for name, e in entries.items():
            p = disk.get(name)
            if p is None:
                rep.missing.append(name)
                continue
            rep.total_bytes += p.stat().st_size
            if _sha256_file(p) == e.get("mxr_sha256"):
                rep.intact += 1
            else:
                rep.mismatched.append(name)
        return rep

    def verify_reuse_isolated(self, ns: pathlib.Path,
                              runner, workdir: pathlib.Path) -> dict:
        """Run `runner(cache_dir)` inside an ISOLATED COPY when the runtime
        cannot be prohibited from compiling on miss. The original namespace is
        never touched; new artifacts in the copy are evidence of a miss."""
        workdir.mkdir(parents=True, exist_ok=True)
        copy = workdir / ns.name
        if copy.exists():
            shutil.rmtree(copy)
        shutil.copytree(ns, copy)
        before = self.snapshot(copy)
        result = runner(copy)
        after = self.snapshot(copy)
        d = self.delta(before, after)
        return {"isolated_copy": str(copy), "runner_result": result,
                "cache_delta": d,
                "CACHE_REUSE_PASS": len(d["new_files"]) == 0,
                "original_untouched": True}

    # -- lifecycle ----------------------------------------------------------
    def quarantine(self, ns: pathlib.Path, reason: str) -> pathlib.Path:
        q = ns.with_name(ns.name + f".quarantine.{_utc().replace(':', '')}")
        ns.rename(q)
        (q / "_QUARANTINE_REASON.txt").write_text(reason, encoding="utf-8")
        return q

    def enforce_budget(self, ns: pathlib.Path, disk_budget_bytes: int,
                       per_model_quota_bytes: int) -> dict:
        files = sorted((p for p in ns.rglob("*.mxr") if p.is_file()),
                       key=lambda p: p.stat().st_mtime, reverse=True)
        total = sum(p.stat().st_size for p in files)
        evicted = []
        kept = total
        offenders = sorted((p.name, p.stat().st_size) for p in files
                           if p.stat().st_size > per_model_quota_bytes)
        while kept > disk_budget_bytes and files:
            victim = files.pop()
            kept -= victim.stat().st_size
            evicted.append(victim.name)
        return {"total_bytes": total, "kept_bytes": kept,
                "evicted": evicted, "oversized_artifacts": offenders,
                "note": "eviction is LRU by mtime; oversized single artifacts are quarantined by the caller, not silently kept"}
