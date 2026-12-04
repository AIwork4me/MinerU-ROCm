"""F04.1/F04.2 — cache lifecycle manifests + independent integrity verification
for the F02 policy-namespaced caches.

Writes CACHE_LIFECYCLE_MANIFEST.json per namespace (atomic) and verifies
integrity read-only (never repairs, never absorbs new files).
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from mineru_rocm.radeon_ep_perf import CacheManager  # noqa: E402

CR = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\fin001\f02_caches")
OUT = REPO / "missions/FIN012/evidence/f04"
IDENTITY = {
    "gpu_arch": "gfx1100 (48CU)", "driver": "32.0.32029.2010",
    "ep_package": "2.2611.67.0", "ep_dll": "7.15.2611.126",
    "precision": "fp32", "mission": "FIN01.2 v1.8 F02",
}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    cm = CacheManager(CR, IDENTITY)
    OUT.mkdir(parents=True, exist_ok=True)
    reports = {}
    for ns_dir in sorted(CR.glob("C_*")):
        if not ns_dir.is_dir():
            continue
        man_p = OUT / f"CACHE_MANIFEST_{ns_dir.name}.json"
        man = cm.write_manifest(ns_dir, man_p)
        rep = cm.verify_integrity(ns_dir, man_p)
        snap = cm.snapshot(ns_dir)
        reports[ns_dir.name] = {
            "manifest_entries": len(man["entries"]),
            "on_disk_files": rep.on_disk_files,
            "intact": rep.intact,
            "integrity_pass": rep.integrity_pass,
            "total_bytes": snap["bytes"],
            "manifest_path": str(man_p),
        }
        print(ns_dir.name, reports[ns_dir.name])

    doc = {
        "schema_version": 1,
        "artifact_id": "FIN012_CACHE_LIFECYCLE_MANIFEST",
        "generated_utc": utc_now(),
        "identity": IDENTITY,
        "namespaces": reports,
        "discipline": "verify is read-only; integrity = sha256 digest match vs atomic manifest; no repair, no absorption of new artifacts",
    }
    p = OUT / "CACHE_LIFECYCLE_MANIFEST.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    tmp.replace(p)
    print("wrote", p.name)
    all_ok = all(r["integrity_pass"] for r in reports.values())
    print("ALL_INTEGRITY_PASS:", all_ok)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
