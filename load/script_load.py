import os
from dotenv import load_dotenv
load_dotenv()
import io
import polars as pl
from supabase import create_client
from sqlalchemy import create_engine, text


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

    # Bỏ trùng list_id, giữ bản xuất hiện sau cùng
    df = df.unique(subset=["list_id"], keep="last", maintain_order=True)
    print(f"[2] Sau khi bỏ trùng list_id: {df.height}")

    # Chỉ giữ tin có giá và diện tích hợp lệ
    df = df.filter(
        (pl.col("price").is_not_null()) & (pl.col("price") > 0) &
        (pl.col("size").is_not_null()) & (pl.col("size") > 0)
    )
    print(f"[3] Sau khi lọc price/size hợp lệ: {df.height}")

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

    return df


def load_to_postgres(df: pl.DataFrame, table_name: str = "staging.listings"):
    """Ghi DataFrame vào Postgres, upsert theo list_id và báo cáo số dòng thêm mới / cập nhật."""
    database_url = os.environ["DATABASE_URL"]
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)

    engine = create_engine(database_url)

    # Ghi vào bảng tạm rồi upsert sang bảng chính
    df.write_database(
        table_name="listings_temp_upload",
        connection=database_url,
        if_table_exists="replace",
    )

    upsert_sql = """
        INSERT INTO staging.listings (
            list_id, ad_id, subject, price, price_million_per_m2, size,
            region_name, area_name, ward_name, street_name,
            latitude, longitude, rooms, toilets, floors,
            category_name, house_type, legal_document, furnishing, direction,
            raw_params_json, account_name, posted_at_estimated, scraped_at
        )
        SELECT
            list_id, ad_id, subject, price, price_million_per_m2, size,
            region_name, area_name, ward_name, street_name,
            latitude, longitude, rooms, toilets, floors,
            category_name, house_type, legal_document, furnishing, direction,
            raw_params_json::jsonb, account_name,
            posted_at_estimated::timestamp, scraped_at::timestamp
        FROM listings_temp_upload
        ON CONFLICT (list_id) DO UPDATE SET
            price = EXCLUDED.price,
            price_million_per_m2 = EXCLUDED.price_million_per_m2,
            raw_params_json = EXCLUDED.raw_params_json,
            scraped_at = EXCLUDED.scraped_at,
            loaded_at = now()
        RETURNING (xmax = 0) AS inserted;
    """

    with engine.connect() as conn:
        total_before = conn.execute(text("SELECT count(*) FROM staging.listings")).scalar()

        rows = conn.execute(text(upsert_sql)).fetchall()
        inserted = sum(1 for r in rows if r.inserted)
        updated = len(rows) - inserted

        conn.execute(text("DROP TABLE IF EXISTS listings_temp_upload;"))
        conn.commit()

        total_after = conn.execute(text("SELECT count(*) FROM staging.listings")).scalar()

    print("=" * 50)
    print(f"Dòng gửi lên (sau làm sạch): {len(df)}")
    print(f"  Thêm mới             : {inserted}")
    print(f"  Cập nhật (đã tồn tại): {updated}")
    print(f"Tổng dòng {table_name}: {total_before} -> {total_after}")
    print("=" * 50)


if __name__ == "__main__":
    df = download_latest_parquet()
    print(f"Đã tải {len(df)} dòng từ Storage")

    df_clean = clean_data(df)
    print(f"Sau khi làm sạch: {len(df_clean)} dòng")

    load_to_postgres(df_clean)