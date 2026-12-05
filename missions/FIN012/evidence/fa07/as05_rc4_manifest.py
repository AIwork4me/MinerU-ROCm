"""AS05: generate the RC.4 manifest + SBOM for the rc.4 wheel artifact."""
import hashlib
import json
import pathlib
import subprocess
import time

RC = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\rc")
WHEEL = RC / "dist" / "mineru_rocm-1.2.0rc4-py3-none-any.whl"


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def main():
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                          cwd=r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm").stdout.strip()
    ijh = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                         cwd=r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot").stdout.strip()

    manifest = {
        "schema_version": 1,
        "artifact_id": "MINERU_ROCM_RELEASE_CANDIDATE_MANIFEST_RC4",
        "rc_version": "1.2.0-rc.4",
        "rc_date": "2026-12-05 (AS window)",
        "order_ref": "FIN01.2 Final Acceptance Recovery AS02/AS05",
        "candidate_label": (
            "ENGINEERING RC with per-inference policy admission (AS02 guard). "
            "NOT PRODUCTION_QUALIFIED - independent acceptance still pending."),
        "supersedes": "1.2.0-rc.3 (clean-install chain + consumer demo; sealed, not overwritten)",
        "identity": {
            "package": "mineru-rocm",
            "package_version": "1.2.0rc4",
            "wheel": "dist/mineru_rocm-1.2.0rc4-py3-none-any.whl",
            "wheel_sha256": sha(WHEEL),
            "source_repository": "https://github.com/AIwork4me/MinerU-ROCm",
            "source_branch": "mission/mineru-windows-gfx1100-rocm102-production-rc",
            "source_commit_at_manifest": head,
            "consumer_repository_head": ijh,
        },
        "changes_vs_rc3": [
            "radeon_ep_perf.runtime_guard: per-inference admission on (model "
            "sha256, actual tensor shape, precision, pinned policy cell); "
            "fail-closed pin; unknown-shape CPU-isolated; review CPU strict",
            "radeon_ep_perf.guarded_session: per-run dispatch; EP sessions "
            "bind the verdict-OWN cache namespace (Full/Skip disjoint)",
            "tests/radeon_ep_perf/test_runtime_guard_as02.py (8/8)"
        ],
        "policy_locks": {
            "bundled_policy_sha256": "b1c60470df44b65f3dfca58b582a4763e571095a025854111739ec7275627f87",
            "anchor": "RC_SEAL_v2 locks (unchanged from RC.3)"
        },
        "consumer_immutable_deps": "requirements-frozen.txt derived from the "
                                   "qualified service venv (131 pinned entries; "
                                   "captured in AS05_CLEAN_DEPLOYMENT.json)",
        "generated_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    (RC / "RELEASE_CANDIDATE_MANIFEST_RC4.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")

    # SBOM: component inventory (wheel + key runtime deps, versions from the
    # frozen set captured during the AS05 clean install)
    comps = [{
        "type": "application", "name": "mineru-rocm", "version": "1.2.0rc4",
        "wheel_sha256": sha(WHEEL),
        "source": "git+https://github.com/AIwork4me/MinerU-ROCm@"
                  + head[:12],
    }]
    frozen = [
        ("mineru", "4.2.3"), ("onnxruntime-directml", "1.24.4"),
        ("onnx", "1.23.2"), ("numpy", "2.5.5"), ("fastapi", "0.165.0"),
        ("mineru-llama-cpp", "0.2.3"), ("mineru_vl_utils", "2.0.9"),
        ("mineru-magika", "1.0.3"),
    ]
    for name, ver in frozen:
        comps.append({"type": "library", "name": name, "version": ver,
                      "source": "PyPI (frozen; full pin list in AS05 evidence)"})
    sbom = {
        "schema_version": 1,
        "artifact_id": "MINERU_ROCM_RC_SBOM_RC4",
        "rc_version": "1.2.0-rc.4",
        "generated_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "format": "component inventory (CycloneDX conversion still pending)",
        "components": comps,
    }
    (RC / "SBOM_RC4.json").write_text(
        json.dumps(sbom, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wheel_sha256:", manifest["identity"]["wheel_sha256"])
    print("manifest + SBOM RC4 written")


if __name__ == "__main__":
    main()
