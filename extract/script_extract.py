import json
import re
import time
import polars as pl
import os
import sys
from dotenv import load_dotenv
load_dotenv()
from supabase import create_client
from sqlalchemy import create_engine, text
from datetime import datetime, timedelta
from curl_cffi import requests as cffi_requests

# ---------------------------------------------------------------------------
# Cấu hình nguồn cào theo nhóm bất động sản
# ---------------------------------------------------------------------------

# Nhóm "Nhà ở": giữ nguyên 10 URL cũ.
PRICE_RANGE_URLS = [
    "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh-gia-duoi-1-ty-sdpr1",
    "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh-gia-tu-1-ty-den-2-ty-sdpr2",
    "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh-gia-tu-2-ty-den-3-ty-sdpr3",
    "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh-gia-tu-3-ty-den-5-ty-sdpr4",
    "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh-gia-tu-5-ty-den-7-ty-sdpr5",
    "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh-gia-tu-7-ty-den-10-ty-sdpr6",
    "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh-gia-tu-10-ty-den-15-ty-sdpr7",
    "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh-gia-tu-15-ty-den-20-ty-sdpr8",
    "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh-gia-tu-20-ty-den-30-ty-sdpr9",
    "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh?price=30000000000-",
]

# Nhóm "Chung cư" và "Đất": URL bộ lọc giá chính thức của nhatot.com.
# Mã sdprN khác nhau giữa các danh mục (ví dụ sdpr2 = 1-2 tỷ ở Nhà ở nhưng
# = 500 triệu-1 tỷ ở Đất), nên KHÔNG dùng chung số với Nhà ở.
CHUNG_CU_URLS = [
    "https://www.nhatot.com/mua-ban-can-ho-chung-cu-tp-ho-chi-minh-gia-duoi-1-ty-sdpr1",
    "https://www.nhatot.com/mua-ban-can-ho-chung-cu-tp-ho-chi-minh-gia-tu-1-ty-den-2-ty-sdpr2",
    "https://www.nhatot.com/mua-ban-can-ho-chung-cu-tp-ho-chi-minh-gia-tu-2-ty-den-3-ty-sdpr3",
    "https://www.nhatot.com/mua-ban-can-ho-chung-cu-tp-ho-chi-minh-gia-tu-3-ty-den-5-ty-sdpr4",
    "https://www.nhatot.com/mua-ban-can-ho-chung-cu-tp-ho-chi-minh-gia-tu-5-ty-den-7-ty-sdpr5",
    "https://www.nhatot.com/mua-ban-can-ho-chung-cu-tp-ho-chi-minh-gia-tu-7-ty-den-10-ty-sdpr6",
    "https://www.nhatot.com/mua-ban-can-ho-chung-cu-tp-ho-chi-minh?price=10000000000-",
]

DAT_URLS = [
    "https://www.nhatot.com/mua-ban-dat-tp-ho-chi-minh-gia-duoi-500-trieu-sdpr1",
    "https://www.nhatot.com/mua-ban-dat-tp-ho-chi-minh-gia-tu-500-trieu-den-1-ty-sdpr2",
    "https://www.nhatot.com/mua-ban-dat-tp-ho-chi-minh-gia-tu-1-ty-den-2-ty-sdpr3",
    "https://www.nhatot.com/mua-ban-dat-tp-ho-chi-minh-gia-tu-2-ty-den-3-ty-sdpr4",
    "https://www.nhatot.com/mua-ban-dat-tp-ho-chi-minh-gia-tu-3-ty-den-5-ty-sdpr5",
    "https://www.nhatot.com/mua-ban-dat-tp-ho-chi-minh-gia-tu-5-ty-den-7-ty-sdpr6",
    "https://www.nhatot.com/mua-ban-dat-tp-ho-chi-minh-gia-tu-7-ty-den-10-ty-sdpr7",
    "https://www.nhatot.com/mua-ban-dat-tp-ho-chi-minh?price=10000000000-",
]

# Thứ tự cào: lần lượt từng nhóm, trong nhóm lần lượt từng khoảng giá.
SOURCES = {
    "Nhà ở": PRICE_RANGE_URLS,
    "Chung cư": CHUNG_CU_URLS,
    "Đất": DAT_URLS,
}

# Tên tham số (params[].id) chứa loại hình chi tiết của từng nhóm -> cột property_subtype.
# CHƯA XÁC MINH với "Chung cư" và "Đất": chạy extract/check_params.py để xem id thật
# trước khi dùng cho dữ liệu chính thức.
SUBTYPE_PARAM = {
    "Nhà ở": "house_type",
    "Chung cư": "apartment_type",
    "Đất": "land_type",
}

PAGES_PER_RANGE = 5
DELAY = 2.0


def parse_relative_date(text, scraped_at):
    if not text:
        return scraped_at.isoformat()
    match = re.search(r"(\d+)\s*(phút|giờ|ngày|tuần|tháng)", text)
    if not match:
        return scraped_at.isoformat()
    value, unit = int(match.group(1)), match.group(2)
    delta_map = {
        "phút": timedelta(minutes=value), "giờ": timedelta(hours=value),
        "ngày": timedelta(days=value), "tuần": timedelta(weeks=value),
        "tháng": timedelta(days=value * 30),
    }
    return (scraped_at - delta_map[unit]).isoformat()


def build_page_url(base_url: str, page: int) -> str:
    if page == 1:
        return base_url
    separator = "&" if "?" in base_url else "?"
    return f"{base_url}{separator}page={page}"


def fetch_page(session, base_url: str, page: int) -> list[dict]:
    url = build_page_url(base_url, page)
    resp = session.get(url, timeout=15)
    resp.raise_for_status()

    match = re.search(
        r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
        resp.text,
        re.DOTALL,
    )
    if not match:
        return []

    data = json.loads(match.group(1))
    props = data.get("props", {})
    # nhatot.com đã đưa initialState từ props.pageProps lên thẳng props (quan sát 12/11/2026).
    # Thử vị trí mới trước, rồi vị trí cũ để vẫn chạy được nếu trang trả về cấu trúc cũ.
    candidates = (
        props.get("initialState"),
        props.get("pageProps", {}).get("initialState"),
    )
    for state in candidates:
        ads = ((state or {}).get("adlisting", {}).get("data", {}).get("ads", []))
        if ads:
            return ads
    return []
def fetch_page_with_retry(session, base_url: str, page: int, retries: int = 3) -> list[dict]:
    for attempt in range(1, retries + 1):
        try:
            return fetch_page(session, base_url, page)
        except Exception as e:
            if attempt == retries:
                raise
            wait = attempt * 5
            print(f"  ⚠️ Trang {page} lỗi lần {attempt}, thử lại sau {wait}s")
            time.sleep(wait)

def extract_params_dict(params):
    return {p["id"]: p.get("value") for p in params} if params else {}


def crawl_all_price_ranges() -> tuple[list[dict], dict]:
    """Cào lần lượt từng nhóm và từng khoảng giá.

    Trả về (danh sách tin, thống kê theo nhóm). Mỗi tin được gắn khóa tạm
    `_property_group` để to_dataframe biết tin thuộc nhóm nào.
    """
    all_ads = []
    stats = {}
    session = cffi_requests.Session(impersonate="chrome120")

    try:
        session.get("https://www.nhatot.com/", timeout=15)
        time.sleep(1.0)
    except Exception as e:
        print(f"⚠️ Không vào được trang chủ trước: {e}")

    for group, urls in SOURCES.items():
        g = {"ranges": len(urls), "ads_fetched": 0, "ranges_with_error": 0}
        stats[group] = g

        for idx, base_url in enumerate(urls, 1):
            print(f"\n=== [{group}] Khoảng giá {idx}/{len(urls)}: {base_url} ===")
            for page in range(1, PAGES_PER_RANGE + 1):
                try:
                    ads = fetch_page_with_retry(session, base_url, page)
                except Exception as e:
                    print(f"  ❌ Lỗi ở trang {page}: {e}")
                    g["ranges_with_error"] += 1
                    break

                if not ads:
                    print(f"  Dừng ở trang {page} (hết dữ liệu hoặc không parse được)")
                    break

                for ad in ads:
                    ad["_property_group"] = group
                all_ads.extend(ads)
                g["ads_fetched"] += len(ads)
                print(f"  Trang {page}: +{len(ads)} tin (tổng: {len(all_ads)})")
                time.sleep(DELAY)

        if g["ads_fetched"] == 0:
            print(f"⚠️ Nhóm '{group}' không lấy được tin nào")
    return all_ads, stats


def to_dataframe(ads: list[dict]) -> pl.DataFrame:
    scraped_at = datetime.now()
    rows = []
    for ad in ads:
        params = extract_params_dict(ad.get("params", []))
        group = ad.get("_property_group")
        rows.append({
            "list_id": ad.get("list_id"),
            "ad_id": ad.get("ad_id"),
            "subject": ad.get("subject"),
            "price": ad.get("price"),
            "price_million_per_m2": ad.get("price_million_per_m2"),
            "size": ad.get("size"),
            "region_name": ad.get("region_name"),
            "area_name": ad.get("area_name"),
            "ward_name": ad.get("ward_name"),
            "street_name": ad.get("street_name"),
            "latitude": ad.get("latitude"),
            "longitude": ad.get("longitude"),
            "rooms": ad.get("rooms"),
            "toilets": ad.get("toilets"),
            "floors": ad.get("floors"),
            "category_name": ad.get("category_name"),
            "house_type": params.get("house_type"),
            "legal_document": params.get("property_legal_document"),
            "furnishing": params.get("furnishing_sell"),
            "direction": params.get("direction"),
            "property_group": group,
            "property_subtype": params.get(SUBTYPE_PARAM.get(group)),
            "raw_params_json": json.dumps(ad.get("params", []), ensure_ascii=False),
            "account_name": ad.get("account_name"),
            "posted_at_estimated": parse_relative_date(ad.get("date"), scraped_at),
            "scraped_at": scraped_at.isoformat(),
        })    
    return pl.DataFrame(rows, infer_schema_length=None)

def upload_to_supabase(file_path: str, bucket_name: str = "raw-listings"):
    """Upload file lên Supabase Storage bucket."""
    supabase_url = os.environ.get("SUPABASE_URL")
    supabase_key = os.environ.get("SUPABASE_SERVICE_KEY")

    if not supabase_url or not supabase_key:
        raise ValueError(
            "Thiếu SUPABASE_URL hoặc SUPABASE_SERVICE_KEY trong biến môi trường. "
            "Đặt bằng: $env:SUPABASE_URL='...' (PowerShell) trước khi chạy."
        )

    client = create_client(supabase_url, supabase_key)
    file_name = os.path.basename(file_path)

    with open(file_path, "rb") as f:
        client.storage.from_(bucket_name).upload(
            path=file_name,
            file=f,
            file_options={"content-type": "application/octet-stream", "upsert": "true"},
        )

    print(f"✅ Đã upload {file_name} lên bucket '{bucket_name}'")


def get_database_url() -> str:
    database_url = os.environ["DATABASE_URL"]
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return database_url


def log_run(engine, stage, status, started_at, metrics=None, error=None, details=None):
    """Ghi một dòng nhật ký vào ops.etl_run_log (cùng định dạng với script_load.py).

    `details` (dict, tùy chọn) được lưu vào cột jsonb `details`.
    """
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


def safe_log(stage, status, started_at, metrics=None, error=None, details=None):
    """Ghi log nhưng không bao giờ làm hỏng bước extract nếu việc ghi log bị lỗi."""
    try:
        engine = create_engine(get_database_url())
        log_run(engine, stage, status, started_at, metrics, error, details)
    except Exception as log_error:
        print(f"Không ghi được nhật ký: {log_error}")


if __name__ == "__main__":
    started = datetime.now()
    try:
        ads, crawl_stats = crawl_all_price_ranges()

        if not ads:
            print("\n❌ Không lấy được tin nào — bị chặn hoặc lỗi mạng.")
            safe_log("extract", "failed", started, error="Không lấy được tin nào",
                     details={"crawl": crawl_stats})
            sys.exit(1)   # báo lỗi thật để workflow dừng, không chạy tiếp bước load

        df = to_dataframe(ads)
        df = df.unique(subset=["list_id"])
        print(f"\nTổng số tin (đã loại trùng): {len(df)}")
        rows_by_group = {
            r["property_group"]: r["n"]
            for r in df.group_by("property_group").agg(pl.len().alias("n")).to_dicts()
        }
        print(f"Số tin theo nhóm (đã loại trùng): {rows_by_group}")
        print(df.select(["price", "region_name"]).describe())

        output_file = f"raw_listings_{datetime.now().strftime('%Y-%m-%d')}.parquet"
        df.write_parquet(output_file)
        print(f"Đã lưu: {output_file}")

        upload_to_supabase(output_file)
        safe_log("extract", "success", started, {"rows_in": len(df)},
                 details={"crawl": crawl_stats, "rows_after_dedupe": rows_by_group})
    except Exception as e:
        safe_log("extract", "failed", started, error=str(e)[:500])
        raise