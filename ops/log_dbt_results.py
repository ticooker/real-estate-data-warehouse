"""Ghi kết quả dbt (target/run_results.json) vào ops.etl_run_log.

Dùng: python ops/log_dbt_results.py --stage dbt_run|dbt_snapshot|dbt_test
Không bao giờ làm fail pipeline: lỗi khi ghi log chỉ được in ra.
"""
import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()
from sqlalchemy import create_engine, text

BAD_STATUSES = {"error", "fail", "runtime error"}
OK_STATUSES = {"success", "pass"}


def get_database_url() -> str:
    url = os.environ["DATABASE_URL"]
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


def build_record(data: dict, stage: str) -> dict:
    results = data.get("results", [])
    counts = Counter(r.get("status") for r in results)
    issues = [
        {
            "id": r.get("unique_id"),
            "status": r.get("status"),
            "failures": r.get("failures"),
            "message": (r.get("message") or "")[:200],
        }
        for r in results
        if r.get("status") not in OK_STATUSES
    ][:50]

    bad = [i for i in issues if i["status"] in BAD_STATUSES]
    failed = bool(bad)
    elapsed = float(data.get("elapsed_time") or 0)

    finished = datetime.now()
    return {
        "stage": stage,
        "status": "failed" if failed else "success",
        "started_at": finished - timedelta(seconds=elapsed),
        "finished_at": finished,
        "duration_s": elapsed,
        "error_message": (bad[0]["message"] or bad[0]["id"] or "")[:500] if failed else None,
        "gh": os.environ.get("GITHUB_RUN_ID"),
        "details": json.dumps(
            {
                "command": data.get("args", {}).get("which"),
                "dbt_version": data.get("metadata", {}).get("dbt_version"),
                "total": len(results),
                "counts": dict(counts),
                "issues": issues,
            },
            ensure_ascii=False,
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", required=True, choices=["dbt_run", "dbt_snapshot", "dbt_test"])
    parser.add_argument("--results", default="target/run_results.json")
    parser.add_argument("--max-age-min", type=float, default=15)
    args = parser.parse_args()

    try:
        path = Path(args.results)
        if not path.exists():
            print(f"[log_dbt] Không thấy {path}, bỏ qua ghi log")
            return 0

        data = json.loads(path.read_text(encoding="utf-8"))

        # Chống ghi nhầm file kết quả cũ của lệnh khác
        expected = args.stage.removeprefix("dbt_")
        if data.get("args", {}).get("which") != expected:
            print(f"[log_dbt] run_results.json không phải của lệnh '{expected}', bỏ qua")
            return 0
        generated = datetime.fromisoformat(data["metadata"]["generated_at"].replace("Z", "+00:00"))
        age_min = (datetime.now(timezone.utc) - generated).total_seconds() / 60
        if age_min > args.max_age_min:
            print(f"[log_dbt] run_results.json cũ {age_min:.0f} phút, bỏ qua")
            return 0

        rec = build_record(data, args.stage)
        engine = create_engine(get_database_url())
        with engine.begin() as conn:
            conn.execute(text("""
                INSERT INTO ops.etl_run_log
                  (stage, status, started_at, finished_at, duration_s,
                   error_message, github_run_id, details)
                VALUES (:stage, :status, :started_at, :finished_at, :duration_s,
                        :error_message, :gh, CAST(:details AS jsonb))
            """), rec)
        print(f"[log_dbt] Đã ghi {args.stage}: {rec['status']}")
    except Exception as e:  # không để việc ghi log làm hỏng pipeline
        print(f"[log_dbt] Không ghi được nhật ký: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())