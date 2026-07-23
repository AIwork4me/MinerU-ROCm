# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AIwork4me
"""Create the deterministic 150-page Windows VLM quality canary.

Allocation is proportional by ``data_source`` using Hamilton's largest
remainder method (minimum one page per source). Within each source, pages are
ranked by SHA256(seed + image_path). This keeps the canary representative while
covering all ten document sources, and makes regeneration byte-stable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from collections import Counter, defaultdict
from pathlib import Path

SEED = "windows-vlm-canary150-v1:"
COUNT = 150


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def select(pages: list[dict], count: int = COUNT) -> tuple[list[dict], dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for page in pages:
        source = page["page_info"]["page_attribute"]["data_source"]
        groups[source].append(page)

    raw = {name: count * len(items) / len(pages) for name, items in groups.items()}
    quotas = {name: max(1, math.floor(value)) for name, value in raw.items()}
    remaining = count - sum(quotas.values())
    remainder_order = sorted(
        groups,
        key=lambda name: (-(raw[name] - math.floor(raw[name])), name),
    )
    for name in remainder_order[:remaining]:
        quotas[name] += 1

    chosen = []
    for name in sorted(groups):
        ranked = sorted(
            groups[name],
            key=lambda page: hashlib.sha256(
                (SEED + page["page_info"]["image_path"]).encode("utf-8")
            ).digest(),
        )
        chosen.extend(ranked[:quotas[name]])
    chosen.sort(key=lambda page: page["page_info"]["image_path"])
    return chosen, quotas


def distributions(pages: list[dict]) -> dict:
    attrs = [page["page_info"]["page_attribute"] for page in pages]
    result = {}
    for key in ("data_source", "language", "layout", "subset"):
        result[key] = dict(sorted(Counter(a[key] for a in attrs).items()))
    result["special_issue"] = dict(
        sorted(Counter(issue for a in attrs for issue in a["special_issue"]).items())
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full-gt", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--subset-json", required=True)
    parser.add_argument("--images-source")
    parser.add_argument("--images-out")
    args = parser.parse_args()

    full_path = Path(args.full_gt)
    full_bytes = full_path.read_bytes()
    pages = json.loads(full_bytes.decode("utf-8-sig"))
    selected, quotas = select(pages)
    subset_bytes = json.dumps(selected, ensure_ascii=False).encode("utf-8")
    subset_path = Path(args.subset_json)
    subset_path.parent.mkdir(parents=True, exist_ok=True)
    subset_path.write_bytes(subset_bytes)

    manifest = {
        "schema_version": 1,
        "name": "windows-vlm-canary150",
        "selection_algorithm": "proportional-data-source-hamilton-sha256-v1",
        "selection_seed": SEED,
        "expected_count": len(selected),
        "full_gt_sha256": sha256_bytes(full_bytes),
        "source_json_sha256": sha256_bytes(subset_bytes),
        "data_source_quotas": dict(sorted(quotas.items())),
        "distributions": distributions(selected),
        "pages": [
            {
                "image_path": page["page_info"]["image_path"],
                "stem": Path(page["page_info"]["image_path"]).stem,
                "sample_id": page["page_info"].get("sample_id"),
            }
            for page in selected
        ],
    }
    manifest_path = Path(args.manifest)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if bool(args.images_source) != bool(args.images_out):
        parser.error("--images-source and --images-out must be supplied together")
    if args.images_source:
        source_dir = Path(args.images_source)
        image_out = Path(args.images_out)
        image_out.mkdir(parents=True, exist_ok=True)
        for page in selected:
            name = page["page_info"]["image_path"]
            source = source_dir / name
            if not source.is_file():
                raise FileNotFoundError(f"canary image missing: {source}")
            shutil.copy2(source, image_out / name)
    print(
        f"selected={len(selected)} subset_sha256={manifest['source_json_sha256']} "
        f"manifest={manifest_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
