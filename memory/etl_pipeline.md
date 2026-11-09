# Quy trình ETL/ELT

## 5.1 Thu thập (Extract) — `extract/script_extract.py` [XÁC NHẬN]
- Nguồn: nhatot.com, trang SSR Next.js; dữ liệu ở thẻ `__NEXT_DATA__`, đường dẫn `props.pageProps.initialState.adlisting.data.ads`
- Phải dùng `curl_cffi` với `impersonate="chrome120"` (requests thường bị 403 do TLS fingerprint)
- Cào qua 10 khoảng giá (`PRICE_RANGE_URLS`), phân trang `?page=N` hoặc `&page=N`
- `PAGES_PER_RANGE`: người dùng muốn tăng lên 10; giá trị hiện tại trong code [CHƯA XÁC MINH]
- Giữ `raw_params_json` để không mất dữ liệu
- Có `infer_schema_length=None` và retry theo trang
- `sys.exit(1)` khi không cào được tin nào (để workflow báo lỗi)

## 5.2 Tạo Parquet và lưu trữ
- Output: `raw_listings_YYYY-MM-DD.parquet`; `*.parquet` nằm trong `.gitignore`
- Hàm `upload_to_supabase()` tải lên bucket `raw-listings` (private) [XÁC NHẬN]

## 5.3 Nạp dữ liệu (Load) — `load/script_load.py` [XÁC NHẬN]
1. Tải Parquet mới nhất từ Storage
2. Làm sạch bằng Polars
3. Upsert vào `staging.listings` qua SQLAlchemy
4. Cải tiến gần nhất: viết lại theo hướng NẠP GIA TĂNG bằng `row_hash` (kèm `first_seen_at`, `updated_at`) — đang kiểm chứng; logic chi tiết [CHƯA XÁC MINH]
- Lần nạp đầu: 385 dòng

## 5.4 Biến đổi (Transform)
dbt chạy sau load, xem `memory/dbt.md`.

## 5.5 Tự động hóa — `.github/workflows/daily_pipeline.yml` [XÁC NHẬN]
- Các bước: extract -> load -> Install dbt -> dbt run -> dbt test
- Kích hoạt: cron + `workflow_dispatch`
- Cron ban đầu `0 17 * * *` UTC. Người dùng muốn đổi sang 12h trưa giờ VN (`0 5 * * * UTC`); đã áp dụng hay chưa: [CHƯA XÁC MINH]
- Runner: `runs-on: self-hosted` (Windows Service, delayed auto start, tài khoản NETWORK SERVICE, thư mục `C:\actions-runner`)
- Env job: `PYTHONUTF8=1` để in tiếng Việt không lỗi
- Secrets (chỉ ghi tên, không ghi giá trị): SUPABASE_URL, SUPABASE_SERVICE_KEY, DATABASE_URL, DBT_HOST, DBT_USER, DBT_PASSWORD

## 5.6 Chạy local
- `.env` (python-dotenv) giữ thông tin kết nối, tách khỏi GitHub Secrets
- `run_all.ps1`: gộp extract + load + dbt run + dbt test để tránh lệch dữ liệu
- Môi trường ảo đang dùng: `venv` (đã cài requests, polars, curl_cffi, supabase, sqlalchemy, psycopg2-binary, pandas, pyarrow, python-dotenv). `.venv` rỗng, dự định xóa.

## 5.7 Logging & Monitoring
- Bảng `ops.etl_run_log` đã tạo; việc ghi log từ script và cách giám sát: [CHƯA XÁC MINH]
- Hạng mục đã chọn làm sau Historical Snapshot.