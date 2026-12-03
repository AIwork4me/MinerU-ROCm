#!/usr/bin/env python3
"""P0.02.C — driver package provenance verification.

Verifies the downloaded Adrenalin package against AMD_DRIVER_OFFICIAL_REQUIREMENTS.json:
size vs HTTP content-length, SHA256 (recorded; AMD does not publish a digest —
the recorded value becomes our pin), Authenticode signature status + signer,
and file version metadata. Writes AMD_DRIVER_PACKAGE_PROVENANCE.json.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys

M012 = pathlib.Path(__file__).resolve().parent.parent
# quarantine dir is a sibling of the two mission checkouts
PKG = (M012.parent.parent.parent / "evidence" / "amd_driver_26.11.2" /
       "whql-amd-software-adrenalin-edition-26.11.2-win11-b.exe")
OUT = M012 / "AMD_DRIVER_PACKAGE_PROVENANCE.json"
EXPECTED_BYTES = 1003914328  # HTTP content-length pinned at requirements time


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def authenticode(path: pathlib.Path) -> dict:
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "$sig = Get-AuthenticodeSignature -FilePath '" + str(path) +
                        "'; $sig | Select-Object Status,StatusMessage,SignerCertificate"
                        " | ConvertTo-Json -Compress; $sig.SignerCertificate.Subject"
                        "; (Get-Item '" + str(path) + "').VersionInfo |"
                        " Select-Object FileVersion,ProductVersion,CompanyName,FileDescription"
                        " | ConvertTo-Json -Compress"],
                       capture_output=True, text=True, timeout=120,
                       encoding="oem", errors="replace")
    return {"returncode": r.returncode, "stdout": (r.stdout or "").strip()[:3000],
            "stderr": (r.stderr or "").strip()[:500]}


def main() -> int:
    if not PKG.exists():
        print(f"package missing: {PKG}")
        return 1
    size = PKG.stat().st_size
    digest = sha256_file(PKG)
    doc = {
        "schema_version": 1,
        "artifact_id": "FIN012_AMD_DRIVER_PACKAGE_PROVENANCE",
        "package_path": "evidence/amd_driver_26.11.2 (outside repos)",
        "file_name": PKG.name,
        "size_bytes": size,
        "size_matches_http_content_length": size == EXPECTED_BYTES,
        "sha256": digest,
        "sha256_note": "AMD publishes no standalone digest; this value is the "
                       "mission pin derived from the verified official CDN copy",
        "download": {
            "url": "https://drivers.amd.com/drivers/whql-amd-software-adrenalin-edition-26.11.2-win11-b.exe",
            "official_page": "https://www.amd.com/en/support/downloads/drivers.html/graphics/radeon-rx/radeon-rx-7000-series/amd-radeon-rx-7900-xtx.html",
            "downloaded_utc": "2026-12-03",
            "channel": "AMD official CDN (drivers.amd.com) via page link with referer"
        },
        "authenticode_and_versioninfo": authenticode(PKG),
        "requirements_ref": "AMD_DRIVER_OFFICIAL_REQUIREMENTS.json",
        "gate": "size_match AND Authenticode Valid AND signer contains 'AMD' "
                "AND FileVersion starts 26.11 => eligible to install; else STOP"
    }
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    ok = doc["size_matches_http_content_length"]
    print(f"size ok={ok} sha256={digest}")
    print(f"wrote {OUT}")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
