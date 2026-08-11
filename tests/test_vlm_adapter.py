# tests/test_vlm_adapter.py
import sys
from types import SimpleNamespace

from mineru_rocm.backends.vlm import (
    MineruVLRunner,
    _llamacpp_base_url,
    _parse_prometheus_metrics,
    normalize_vlm_markdown,
)


def test_strips_md_start_end_markers():
    md = "<|md_start|>\n# Title\n\nbody\n<|md_end|>"
    assert normalize_vlm_markdown(md) == "\n# Title\n\nbody\n"

def test_stips_txt_contd_and_paratext_markers():
    md = "para1<|txt_contd|>para2<|paratext|>"
    out = normalize_vlm_markdown(md)
    assert "<|txt_contd|>" not in out and "<|paratext|>" not in out

def test_keeps_latex_and_html_tables():
    md = "inline $x$ and $$E=mc^2$$\n<table><tr><td>a</td></tr></table>"
    assert normalize_vlm_markdown(md) == md


def test_llamacpp_url_and_metrics_are_normalized():
    assert _llamacpp_base_url("http://127.0.0.1:8266/v1") == (
        "http://127.0.0.1:8266"
    )
    metrics = _parse_prometheus_metrics(
        "# HELP ignored\n"
        "llamacpp:prompt_tokens_total 120\n"
        "llamacpp:predicted_tokens_seconds 55.5\n"
        "unrelated 9\n"
    )
    assert metrics == {
        "prompt_tokens_total": 120.0,
        "predicted_tokens_seconds": 55.5,
    }


def test_transformers_runtime_records_gpu_parameter_placement(
    tmp_path, monkeypatch
):
    class Parameter:
        def __init__(self, count, device):
            self._count = count
            self.device = device

        def numel(self):
            return self._count

    model = SimpleNamespace(
        parameters=lambda: iter([
            Parameter(100, "cuda:0"),
            Parameter(20, "cpu"),
        ]),
        hf_device_map={"": 0},
    )
    fake_torch = SimpleNamespace(
        __version__="2.9.1+rocm7.2.1",
        version=SimpleNamespace(hip="7.2"),
        cuda=SimpleNamespace(
            is_available=lambda: True,
            get_device_name=lambda index: "AMD test GPU",
        ),
    )
    monkeypatch.setitem(sys.modules, "torch", fake_torch)

    revision = "bff20d4ae2bf202df9f45284b4d43681555a97ed"
    cfg = {"backend": "vlm-transformers"}
    runner = MineruVLRunner("windows-hip", cfg)
    runner._client = SimpleNamespace(client=SimpleNamespace(model=model))
    runner._record_transformers_runtime(str(tmp_path / revision))

    assert cfg["pytorch_hip_version"] == "7.2"
    assert cfg["pytorch_gpu_name"] == "AMD test GPU"
    assert cfg["vlm_model_revision"] == revision
    assert cfg["vlm_parameter_count"] == 120
    assert cfg["vlm_parameter_devices"] == {"cuda:0": 100, "cpu": 20}
    assert cfg["vlm_non_gpu_parameter_count"] == 20
    assert cfg["vlm_hf_device_map"] == {"": "0"}
