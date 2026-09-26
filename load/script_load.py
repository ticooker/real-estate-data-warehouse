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
    """Làm sạch dữ liệu trước khi nạp vào Postgres."""
    df = df.unique(subset=["list_id"])

    df = df.filter(
        (pl.col("price").is_not_null()) & (pl.col("price") > 0) &
        (pl.col("size").is_not_null()) & (pl.col("size") > 0)
    )

    df = df.with_columns([
        pl.col("posted_at_estimated").str.to_datetime(strict=False),
        pl.col("scraped_at").str.to_datetime(strict=False),
    ])

    return df


def load_to_postgres(df: pl.DataFrame, table_name: str = "staging.listings"):
    """Ghi DataFrame vào Postgres, upsert theo list_id để tránh trùng khi chạy lại."""
    database_url = os.environ["DATABASE_URL"]
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)

    engine = create_engine(database_url)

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
            raw_params_json::jsonb, account_name, posted_at_estimated, scraped_at
        FROM listings_temp_upload
        ON CONFLICT (list_id) DO UPDATE SET
            price = EXCLUDED.price,
            price_million_per_m2 = EXCLUDED.price_million_per_m2,
            raw_params_json = EXCLUDED.raw_params_json,
            scraped_at = EXCLUDED.scraped_at,
            loaded_at = now();
    """
    with engine.connect() as conn:
        conn.execute(text(upsert_sql))
        conn.execute(text("DROP TABLE IF EXISTS listings_temp_upload;"))
        conn.commit()

    print(f"✅ Đã nạp {len(df)} dòng vào {table_name}")


if __name__ == "__main__":
    df = download_latest_parquet()
    print(f"Đã tải {len(df)} dòng từ Storage")

    df_clean = clean_data(df)
    print(f"Sau khi làm sạch: {len(df_clean)} dòng")

    load_to_postgres(df_clean)