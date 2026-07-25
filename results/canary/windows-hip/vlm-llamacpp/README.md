<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Copyright 2026 AIwork4me -->

# Windows-HIP llama.cpp VLM canary150 evidence

Run date: 2026-07-23

The deterministic 150-page stratified canary completed with 150 successes,
zero failures, and zero fallbacks. Strict artifact validation found zero
missing, unexpected, empty, invalid-UTF-8, NUL-containing, or copy-mismatched
Markdown files.

## Metrics

| Metric | Result |
|---|---:|
| Overall | 96.6513 |
| Text EditDist | 0.02643 |
| Formula CDM | 0.97469 |
| Table TEDS | 0.95127 |
| Reading-order EditDist | 0.09954 |

CDM evaluated 285 samples and TEDS evaluated 54 samples. Both had zero
timeouts, errors, and exceptions. Page matching also had zero quick-match or
page timeouts.

The repository's Linux vLLM anchor is a full 1,651-page run, not a paired
150-page run. Its Overall is 95.4636. The canary's +1.1877 pp difference is
therefore descriptive evidence against a gross regression, not a paired
equivalence result. The formal ±0.5 pp gate applies to the Windows 1,651-page
full score.

## Evidence hashes

| File | SHA256 |
|---|---|
| `metric_result.json` | `cb80478a71dc0bf18340f2cbd61b090105dcfec6749684dccbcd26220f5ff8f0` |
| `run_summary.json` | `5831b0c0ce27828bcda77bcd007658a987bf733a107c6df42a11fa747f38cfa2` |
| `stage_execution.json` | `53d24a11496f933095c200a7df61d6a3701b79a3215f2c3cb17919606ee73c14` |
| `runtime_environment.json` | `512d46b564038b84b5d447cab245a0ed663ebf1041a310e87d773d2056a241ac` |
| `run_stats.json` | `5ad3b3239762518b7a721c946cc189aa26f96b835544c3a2a569da7f4431f241` |
