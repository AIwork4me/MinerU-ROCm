import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "create_windows_vlm_canary.py"
SPEC = importlib.util.spec_from_file_location("create_windows_vlm_canary", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def _page(name, source):
    return {
        "page_info": {
            "image_path": f"{name}.png",
            "page_attribute": {
                "data_source": source,
                "language": "english",
                "layout": "single_column",
                "subset": "v1.5",
                "special_issue": ["None"],
            },
        }
    }


def test_selection_is_deterministic_and_covers_each_source():
    pages = (
        [_page(f"book-{i}", "book") for i in range(8)]
        + [_page(f"note-{i}", "note") for i in range(4)]
        + [_page(f"exam-{i}", "exam") for i in range(3)]
    )
    first, quotas = MODULE.select(pages, count=9)
    second, _ = MODULE.select(list(reversed(pages)), count=9)
    assert [p["page_info"]["image_path"] for p in first] == [
        p["page_info"]["image_path"] for p in second
    ]
    assert sum(quotas.values()) == 9
    assert all(value >= 1 for value in quotas.values())
