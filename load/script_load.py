import os
from dotenv import load_dotenv
load_dotenv()
import io
import json
from datetime import datetime
import polars as pl
from supabase import create_client
from sqlalchemy import create_engine, text


def get_database_url() -> str:
    database_url = os.environ["DATABASE_URL"]
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return database_url


def download_latest_parquet(bucket_name: str = "raw-listings") -> pl.DataFrame:
    """Tải file Parquet mới nhất từ Supabase Storage."""
    supabase_url = os.environ["SUPABASE_URL"]
    supabase_key = os.environ["SUPABASE_SERVICE_KEY"]
    client = create_client(supabase_url, supabase_key)

    files = client.storage.from_(bucket_name).list()
    parquet_files = sorted(
        [f["name"] for f in files if f["name"].endswith(".parquet")]
    )
    if not parquet_files:
        raise FileNotFoundError("Không tìm thấy file .parquet nào trong bucket")

    latest_file = parquet_files[-1]
    print(f"Đang tải: {latest_file}")

    file_bytes = client.storage.from_(bucket_name).download(latest_file)
    return pl.read_parquet(io.BytesIO(file_bytes))


def clean_data(df: pl.DataFrame) -> pl.DataFrame:
    """Làm sạch dữ liệu trước khi nạp vào Postgres (có log từng bước)."""
    print(f"[1] Dòng thô: {df.height}")

    # Tương thích ngược: file Parquet cũ (trước khi mở rộng nhóm) chưa có 2 cột này
    if "property_group" not in df.columns:
        df = df.with_columns(pl.lit("Nhà ở").alias("property_group"))
    if "property_subtype" not in df.columns:
        df = df.with_columns(pl.col("house_type").alias("property_subtype"))

    # Bỏ trùng list_id, giữ bản xuất hiện sau cùng
    df = df.unique(subset=["list_id"], keep="last", maintain_order=True)
    print(f"[2] Sau khi bỏ trùng list_id: {df.height}")

    # Chỉ giữ tin có giá và diện tích hợp lệ
    df = df.filter(
        (pl.col("price").is_not_null()) & (pl.col("price") > 0) &
        (pl.col("size").is_not_null()) & (pl.col("size") > 0)
    )
    print(f"[3] Sau khi lọc price/size hợp lệ: {df.height}")
    rows_by_group = {
        r["property_group"]: r["n"]
        for r in df.group_by("property_group").agg(pl.len().alias("n")).to_dicts()
    }
    print(f"    Theo nhóm: {rows_by_group}")

    # Chuyển chuỗi thời gian sang datetime (nếu cột đã là datetime thì giữ nguyên)
    def to_dt(col: str) -> pl.Expr:
        if df.schema[col] == pl.String:
            return pl.col(col).str.to_datetime(strict=False)
        return pl.col(col)

    df = df.with_columns([to_dt("posted_at_estimated"), to_dt("scraped_at")])

    print(
        f"[4] Null posted_at_estimated: {df['posted_at_estimated'].null_count()}/{df.height} | "
        f"Null scraped_at: {df['scraped_at'].null_count()}/{df.height}"
    )

    if df.height == 0:
        raise ValueError("Không còn dòng nào sau khi làm sạch, dừng để tránh ghi dữ liệu rỗng")

    return df


def summarize_by_group(rows_in_by_group: dict, returned_rows) -> dict:
    """Tính số dòng mới / đổi / không đổi theo từng nhóm.

    `returned_rows`: các dòng RETURNING của câu upsert (chỉ gồm dòng mới hoặc có thay đổi),
    mỗi dòng có thuộc tính `inserted` và `grp`.
    """
    result = {}
    for group, n_in in rows_in_by_group.items():
        g_new = sum(1 for r in returned_rows if r.grp == group and r.inserted)
        g_changed = sum(1 for r in returned_rows if r.grp == group and not r.inserted)
        result[group] = {
            "rows_in": n_in, "new": g_new, "changed": g_changed,
            "unchanged": n_in - g_new - g_changed,
        }
    return result


def load_to_postgres(df: pl.DataFrame, table_name: str = "staging.listings") -> dict:
    """Nạp gia tăng: chỉ thêm tin mới và cập nhật tin có thay đổi (so bằng row_hash)."""
    database_url = get_database_url()
    engine = create_engine(database_url)

    # Ghi vào bảng tạm rồi upsert sang bảng chính
    df.write_database(
        table_name="listings_temp_upload",
        connection=database_url,
        if_table_exists="replace",
    )

    # Dấu vân tay chỉ tính trên các thuộc tính nghiệp vụ.
    # Cố ý bỏ scraped_at và posted_at_estimated vì hai cột này đổi sau mỗi lần cào.
    hash_sql = """
        UPDATE listings_temp_upload
        SET row_hash = md5(ROW(price, subject, size, rooms, toilets, floors,
                               legal_document, furnishing, direction)::text)
    """

    upsert_sql = """
        INSERT INTO staging.listings AS s (
            list_id, ad_id, subject, price, price_million_per_m2, size,
            region_name, area_name, ward_name, street_name,
            latitude, longitude, rooms, toilets, floors,
            category_name, house_type, legal_document, furnishing, direction,
            property_group, property_subtype,
            raw_params_json, account_name, posted_at_estimated, scraped_at,
            row_hash, first_seen_at, updated_at
        )
        SELECT
            list_id, ad_id, subject, price, price_million_per_m2, size,
            region_name, area_name, ward_name, street_name,
            latitude, longitude, rooms, toilets, floors,
            category_name, house_type, legal_document, furnishing, direction,
            property_group, property_subtype,
            raw_params_json::jsonb, account_name,
            posted_at_estimated::timestamp, scraped_at::timestamp,
            row_hash, now(), now()
        FROM listings_temp_upload
        ON CONFLICT (list_id) DO UPDATE SET
            subject = EXCLUDED.subject,
            price = EXCLUDED.price,
            price_million_per_m2 = EXCLUDED.price_million_per_m2,
            size = EXCLUDED.size,
            rooms = EXCLUDED.rooms,
            toilets = EXCLUDED.toilets,
            floors = EXCLUDED.floors,
            legal_document = EXCLUDED.legal_document,
            furnishing = EXCLUDED.furnishing,
            direction = EXCLUDED.direction,
            raw_params_json = EXCLUDED.raw_params_json,
            scraped_at = EXCLUDED.scraped_at,
            row_hash = EXCLUDED.row_hash,
            updated_at = now(),
            loaded_at = now()
        WHERE s.row_hash IS DISTINCT FROM EXCLUDED.row_hash
        RETURNING (xmax = 0) AS inserted, s.property_group AS grp;
    """

    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE listings_temp_upload ADD COLUMN row_hash TEXT"))
        conn.execute(text(hash_sql))

        total_before = conn.execute(text("SELECT count(*) FROM staging.listings")).scalar()

        # Chỉ các dòng mới hoặc có thay đổi mới được trả về (dòng không đổi bị bỏ qua)
        rows = conn.execute(text(upsert_sql)).fetchall()
        inserted = sum(1 for r in rows if r.inserted)
        changed = len(rows) - inserted
        unchanged = len(df) - len(rows)
        rows_in_by_group = {
            r["property_group"]: r["n"]
            for r in df.group_by("property_group").agg(pl.len().alias("n")).to_dicts()
        }
        by_group = summarize_by_group(rows_in_by_group, rows)

        conn.execute(text("DROP TABLE IF EXISTS listings_temp_upload;"))
        total_after = conn.execute(text("SELECT count(*) FROM staging.listings")).scalar()

    print("=" * 50)
    print(f"Dòng gửi lên (sau làm sạch): {len(df)}")
    print(f"  Thêm mới              : {inserted}")
    print(f"  Cập nhật (có thay đổi): {changed}")
    print(f"  Không đổi (bỏ qua)    : {unchanged}")
    for group, g in by_group.items():
        print(f"  [{group}] gửi {g['rows_in']} | mới {g['new']} | đổi {g['changed']} | không đổi {g['unchanged']}")
    print(f"Tổng dòng {table_name}: {total_before} -> {total_after}")
    print("=" * 50)

    return {
        "rows_in": len(df),
        "rows_new": inserted,
        "rows_changed": changed,
        "rows_unchanged": unchanged,
        "details": {"by_group": by_group},
    }


def log_run(engine, stage, status, started_at, metrics=None, error=None, details=None):
    """Ghi một dòng nhật ký vào ops.etl_run_log. `details` (dict) lưu vào cột jsonb `details`."""
    m = metrics or {}
    finished = datetime.now()
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO ops.etl_run_log
              (stage, status, started_at, finished_at, duration_s,
               rows_in, rows_new, rows_changed, rows_unchanged,
               error_message, github_run_id, details)
            VALUES (:stage, :status, :started_at, :finished_at, :duration_s,
                    :rows_in, :rows_new, :rows_changed, :rows_unchanged,
                    :error, :gh, CAST(:details AS jsonb))
        """), {
            "stage": stage, "status": status,
            "started_at": started_at, "finished_at": finished,
            "duration_s": (finished - started_at).total_seconds(),
            "rows_in": m.get("rows_in"), "rows_new": m.get("rows_new"),
            "rows_changed": m.get("rows_changed"), "rows_unchanged": m.get("rows_unchanged"),
            "error": error, "gh": os.environ.get("GITHUB_RUN_ID"),
            "details": json.dumps(details, ensure_ascii=False) if details else None,
        })


if __name__ == "__main__":
    started = datetime.now()
    log_engine = create_engine(get_database_url())
    try:
        df = download_latest_parquet()
        print(f"Đã tải {len(df)} dòng từ Storage")

        df_clean = clean_data(df)
        print(f"Sau khi làm sạch: {len(df_clean)} dòng")

        stats = load_to_postgres(df_clean)
        log_run(log_engine, "load", "success", started, stats, details=stats.get("details"))
    except Exception as e:
        try:
            log_run(log_engine, "load", "failed", started, error=str(e)[:500])
        except Exception as log_error:
            print(f"Không ghi được nhật ký: {log_error}")
        raise