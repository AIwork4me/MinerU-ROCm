"""FA07: generate the RC.3 manifest + SBOM for the rc.3 wheel artifact."""
import hashlib
import json
import pathlib
import subprocess
import time

RC = pathlib.Path(r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\rc")
WHEEL = RC / "dist" / "mineru_rocm-1.2.0rc3-py3-none-any.whl"


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def main():
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                          cwd=r"C:\Users\Rocm\Desktop\Job\MinerU-ROCm").stdout.strip()
    ijh = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                         cwd=r"C:\Users\Rocm\Desktop\Job\Inclusive-JobBot").stdout.strip()

    manifest = {
        "schema_version": 1,
        "artifact_id": "MINERU_ROCM_RELEASE_CANDIDATE_MANIFEST_RC3",
        "rc_version": "1.2.0-rc.3",
        "rc_date": "2026-12-05 (FA window)",
        "order_ref": "FIN01.2 Final Acceptance Recovery FA07",
        "candidate_label": (
            "ENGINEERING RC with REAL BUILD ARTIFACT + policy-gated production route. "
            "NOT PRODUCTION_QUALIFIED - independent acceptance still pending."),
        "supersedes": "1.2.0-rc.2 (engineering source candidate; sealed, not overwritten)",
        "identity": {
            "package": "mineru-rocm",
            "package_version": "1.2.0rc3",
            "wheel": "dist/mineru_rocm-1.2.0rc3-py3-none-any.whl",
            "wheel_sha256": sha(WHEEL),
            "source_repository": "https://github.com/AIwork4me/MinerU-ROCm",
            "source_branch": "mission/mineru-windows-gfx1100-rocm102-production-rc",
            "source_commit_at_manifest": head,
            "consumer_repository_head": ijh,
            "immutable_consumer_pin": (
                "pip install mineru_rocm-1.2.0rc3-py3-none-any.whl "
                "# sha256=" + sha(WHEEL)),
        },
        "reconciliations": {
            "pyproject_version": "1.0.0 -> 1.2.0rc3 (was unreconciled vs RC series)",
            "__version__": "1.0.0 -> 1.2.0rc3",
            "mineru_dependency": "mineru==4.2.3 managed doclib runtime (external contract, documented in pyproject; not a pip dep of this GPU-free core)",
            "amdgpu_ep_dependency": "MSIX Microsoft.WinML.AMD.GPU.EP.Framework.2 2.2611.67.0, dll sha 7045ac18… (ENVIRONMENT_LOCK_V2)",
            "directml_default": "REMOVED for the FIN01.2 profile: pipeline routes ORT to the fin012 AMDGPU-EP hook when FIN012_AMDGPU_ROUTE=1 (DML-first was incompatible with the EP route); DML remains for other profiles",
            "versioned_policy_bundle": (
                "package data/: FA03_FINAL_TUNING_POLICY.json (fa044cd5…) + frozen "
                "TUNING_POLICY_DECISION.json (b1c60470…, RC_SEAL_v2 anchored); "
                "clean-install chain verifies the bundled sha"),
        },
        "runtime_identity": {
            "onnx_execution": "Windows ML AMDGPU EP (direct registration; persistent MIGraphX cache_dir)",
            "onnx_routing": {
                "gpu": ["ocr_det", "seal_det", "table_unet"],
                "cpu_explicit": [
                    "ocr_rec (FA02 policy gate: REVIEW_FLAGGED; semantic evidence FA03 40/40 exact; independent acceptance PENDING)",
                    "table_cls (same gate)",
                    "layout/mfr/slanet (upstream EP admission failed)",
                ],
            },
            "vlm": "llama.cpp b9892 win-hip prebuilt (MODEL_LOCK pin)",
            "driver": "32.0.32029.2010 (PLATFORM_REVISION_2)",
        },
        "deploy_assets": [
            {"role": "wheel", "path": "rc/dist/mineru_rocm-1.2.0rc3-py3-none-any.whl",
             "sha256": sha(WHEEL)},
            {"role": "tuning-policy-final", "path": "evidence/fa03/FA03_FINAL_TUNING_POLICY.json",
             "sha256": sha(RC.parent / "evidence/fa03/FA03_FINAL_TUNING_POLICY.json")},
            {"role": "frozen-decision-artifact", "path": "evidence/f02/TUNING_POLICY_DECISION.json",
             "sha256": sha(RC.parent / "evidence/f02/TUNING_POLICY_DECISION.json")},
            {"role": "production-hook", "path": "IJB src/fin01/mineru_hooks/fin012_amdgpu_hook.py (installed via scripts/fin001/install_fin012_hook.py)"},
        ],
        "clean_install_chain": "evidence/fa07/FA07_CLEAN_INSTALL_CHAIN.json (CLEAN_INSTALL_CHAIN_PASS)",
        "known_limitations": [
            "independent qualification NOT_GRANTED (reviewer NOT_ASSIGNED)",
            "ocr_rec/table_cls GPU admission pending independent acceptance of FA03 semantic evidence",
            "stability gates (1h/8h/24h) deferred to FA08 after host-health decision",
            "OmniDocBench v1.6 FULL blocked on authorization chain (FA06)",
        ],
        "qualification_status": "ENGINEERING_RC_ARTIFACT_REAL; qualifications NOT_GRANTED",
        "rollback": "pip uninstall mineru-rocm; restore prior runtime hook via install_fin012_hook.py --remove; caches namespaced (no destructive rollback)",
        "generated_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    (RC / "RELEASE_CANDIDATE_MANIFEST_RC3.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")

    sbom = {
        "schema_version": 1,
        "artifact_id": "MINERU_ROCM_RC_SBOM_RC3",
        "rc_version": "1.2.0-rc.3",
        "generated_local": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "format": "component inventory (CycloneDX conversion still pending)",
        "components": [
            {"type": "application", "name": "mineru-rocm", "version": "1.2.0rc3",
             "wheel_sha256": sha(WHEEL), "source": f"git+https://github.com/AIwork4me/MinerU-ROCm@{head}"},
            {"type": "library", "name": "python-deps", "items": ["PyYAML>=6.0"]},
            {"type": "application", "name": "mineru runtime", "version": "4.2.3",
             "note": "managed doclib runtime; external contract"},
            {"type": "framework", "name": "Microsoft.WinML.AMD.GPU.EP.Framework.2",
             "version": "2.2611.67.0", "dll_sha256": "7045ac18dd2601beed6a8b04b27d7df323fc1b17c7d3c793320de866890bd640"},
            {"type": "driver", "name": "AMD Adrenalin", "version": "32.0.32029.2010 (26.11.2 WHQL)"},
            {"type": "application", "name": "llama.cpp win-hip prebuilt", "version": "b9892",
             "sha256_prefix": "aaf567c3 (MODEL_LOCK)"},
            {"type": "data", "name": "tuning-policy-bundle",
             "files": ["data/FA03_FINAL_TUNING_POLICY.json (fa044cd5…)",
                        "data/TUNING_POLICY_DECISION.json (b1c60470…)"]},
        ],
    }
    (RC / "SBOM_RC3.json").write_text(json.dumps(sbom, ensure_ascii=False, indent=1), encoding="utf-8")
    print("RC3 manifest + SBOM written; wheel sha", sha(WHEEL)[:16])


if __name__ == "__main__":
    main()
