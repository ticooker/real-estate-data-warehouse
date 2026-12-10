from datetime import datetime
from types import SimpleNamespace

import polars as pl
import pytest

from script_extract import parse_relative_date, build_page_url
from script_load import clean_data, summarize_by_group
from log_dbt_results import build_record

NOW = datetime(2026, 12, 8, 12, 0)


def test_relative_date_days():
    assert parse_relative_date("2 ngày trước", NOW) == "2026-12-06T12:00:00"


def test_relative_date_hours():
    assert parse_relative_date("3 giờ trước", NOW) == "2026-12-08T09:00:00"


def test_relative_date_fallback():
    assert parse_relative_date(None, NOW) == NOW.isoformat()
    assert parse_relative_date("Hôm nay", NOW) == NOW.isoformat()


def test_build_page_url():
    assert build_page_url("https://x/a", 1) == "https://x/a"
    assert build_page_url("https://x/a", 2) == "https://x/a?page=2"
    assert build_page_url("https://x/a?price=1-", 3) == "https://x/a?price=1-&page=3"


def _df(rows):
    return pl.DataFrame(rows)


def test_clean_data_filters_and_dedupes():
    df = _df({
        "list_id": [1, 1, 2, 3, 4],
        "price": [100, 200, 0, 300, 400],
        "size": [10.0, 10.0, 10.0, None, 20.0],
        "house_type": ["Nhà hẻm"] * 5,
        "posted_at_estimated": ["2026-12-01T10:00:00"] * 5,
        "scraped_at": ["2026-12-08T10:00:00"] * 5,
    })
    out = clean_data(df)
    assert sorted(out["list_id"].to_list()) == [1, 4]
    assert out.filter(pl.col("list_id") == 1)["price"][0] == 200  # giữ bản sau cùng
    assert set(out["property_group"].to_list()) == {"Nhà ở"}


def test_clean_data_empty_raises():
    df = _df({
        "list_id": [1], "price": [0], "size": [10.0], "house_type": ["x"],
        "posted_at_estimated": ["2026-12-01T10:00:00"],
        "scraped_at": ["2026-12-08T10:00:00"],
    })
    with pytest.raises(ValueError):
        clean_data(df)


def test_summarize_by_group():
    rows = (
        [SimpleNamespace(grp="Nhà ở", inserted=True)] * 3
        + [SimpleNamespace(grp="Nhà ở", inserted=False)] * 2
        + [SimpleNamespace(grp="Đất", inserted=True)]
    )
    res = summarize_by_group({"Nhà ở": 10, "Đất": 5}, rows)
    assert res["Nhà ở"] == {"rows_in": 10, "new": 3, "changed": 2, "unchanged": 5}
    assert res["Đất"] == {"rows_in": 5, "new": 1, "changed": 0, "unchanged": 4}


def _run_results(statuses):
    return {
        "results": [{"unique_id": f"t{i}", "status": s, "message": "boom"}
                    for i, s in enumerate(statuses)],
        "elapsed_time": 5.0,
        "args": {"which": "test"},
        "metadata": {"dbt_version": "x"},
    }


def test_build_record_success_with_warn():
    rec = build_record(_run_results(["pass", "warn"]), "dbt_test")
    assert rec["status"] == "success"
    assert rec["error_message"] is None


def test_build_record_failed_on_error():
    rec = build_record(_run_results(["pass", "error"]), "dbt_test")
    assert rec["status"] == "failed"
    assert rec["error_message"] == "boom"