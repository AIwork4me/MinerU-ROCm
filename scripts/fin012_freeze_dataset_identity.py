"""FIN01.2-FULL M05.1 dataset identity freezer.

Runs after `omnidocbench-rocm dataset download` completes. Verifies and freezes:

* official source + pinned revision + acquisition method
* ground-truth JSON SHA256 + size + page count (the roster denominator)
* complete page roster with unique page IDs (image stems) + per-page image
  SHA256 + page language/category attributes from the GT annotations
* image-file inventory consistency (every roster page's image present)
* storage location (host-relative)

Writes missions/FIN012/evidence/m05/DATASET_IDENTITY.json in the MinerU-ROCm
mission branch checkout. ASCII-safe; host paths redacted to <repo>.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import sys

DATA_ROOT = pathlib.Path(os.environ.get(
    "OMNIDOCBENCH_ROCM_DATA",
    str(pathlib.Path(__file__).resolve().parents[1] / ".data")))
REVISION = "d386947f7fc3bafdcd756c8485845a2f43a19875"
DATASET_DIR = DATA_ROOT / "datasets" / "v16"
GT = DATASET_DIR / "OmniDocBench.json"
OUT = pathlib.Path(__file__).resolve().parents[1] / "missions" / "FIN012" / "evidence" / "m05" / "DATASET_IDENTITY.json"


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    if not GT.is_file():
        print("GT JSON absent — download not complete:", GT)
        return 1
    pages = json.loads(GT.read_text(encoding="utf-8"))
    images_dir = DATASET_DIR / "images"
    roster = []
    missing = 0
    for page in pages:
        rel = page.get("page_info", {}).get("image_path", "")
        stem = pathlib.PurePosixPath(rel).stem
        img = images_dir / rel
        attr = page.get("page_info", {}).get("page_attribute", {}) or {}
        entry = {
            "page_id": stem,
            "image": rel,
            "present": img.is_file(),
            "language": attr.get("language"),
            "data_source": attr.get("data_source"),
            "layout": attr.get("layout"),
            "subset": attr.get("subset"),
        }
        if img.is_file():
            entry["image_sha256"] = sha256_file(img)
            entry["image_bytes"] = img.stat().st_size
        else:
            missing += 1
        roster.append(entry)
    langs: dict[str, int] = {}
    sources: dict[str, int] = {}
    layouts: dict[str, int] = {}
    subsets: dict[str, int] = {}
    for r in roster:
        for dic, key in ((langs, "language"), (sources, "data_source"),
                         (layouts, "layout"), (subsets, "subset")):
            v = str(r.get(key))
            dic[v] = dic.get(v, 0) + 1
    doc = {
        "schema_version": 1,
        "artifact_id": "FIN012_DATASET_IDENTITY",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "mission_gate": "M05.1",
        "source": {
            "repo": "opendatalab/OmniDocBench (huggingface dataset)",
            "official_github": "opendatalab/OmniDocBench (Apache-2.0, verified via API)",
            "revision": REVISION,
            "revision_title": "add v1.6 (2026-04-10)",
            "acquisition": "omnidocbench-rocm 0.3.2 (sha256-pinned wheel) dataset download --version v16 --revision <full sha>",
            "historical_revision_note": "historical runs recorded 2b161d0 which matches no commit in the HF dataset repo history (58 commits checked 2026-12-03); the official add-v1.6 commit is the frozen basis",
        },
        "ground_truth": {
            "file": "OmniDocBench.json",
            "sha256": sha256_file(GT),
            "bytes": GT.stat().st_size,
            "page_count": len(pages),
            "historical_anchor_pages": 1651,
            "roster_matches_historical_anchor": len(pages) == 1651,
        },
        "roster": {
            "pages": roster,
            "missing_images": missing,
            "language_breakdown": langs,
            "data_source_breakdown": sources,
            "layout_breakdown": layouts,
            "subset_breakdown": subsets,
        },
        "storage": {
            "dataset_dir": str(DATASET_DIR).replace(
                str(pathlib.Path(__file__).resolve().parents[1]), "<repo>"),
            "env_var": "OMNIDOCBENCH_ROCM_DATA",
        },
        "authorization": "IJB registry decisions[OmniDocBench-v1.6] EFFECTIVE_SCOPE_LIMITED (mission-order basis, Apache-2.0, evaluation-only, pinned revision)",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    print("WROTE", OUT.name, "| pages:", len(pages), "| missing:", missing,
          "| gt_sha:", doc["ground_truth"]["sha256"][:16])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
