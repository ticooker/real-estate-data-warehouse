# Kiến trúc hệ thống

## 3.1 Kiến trúc HIỆN TẠI [XÁC NHẬN]
Luồng dữ liệu theo từng bước:
1. nhatot.com (trang SSR Next.js, dữ liệu trong thẻ __NEXT_DATA__)
2. Python extract (`extract/script_extract.py`, curl_cffi) -> file `raw_listings_YYYY-MM-DD.parquet`
3. Upload lên Supabase Storage, bucket `raw-listings` (private)
4. Python load (`load/script_load.py`): tải Parquet mới nhất, làm sạch bằng Polars, nạp gia tăng vào `staging.listings` qua SQLAlchemy
5. dbt (`transform/real_estate_dwh`): `stg_listings` (view) -> star schema + 3 mart (table) trong schema `marts`
6. Power BI Desktop kết nối schema `marts` (tài khoản chỉ đọc, Session pooler, chế độ Import)

Tự động hóa: GitHub Actions workflow `daily_pipeline.yml` (extract -> load -> dbt run -> dbt test), chạy trên self-hosted runner.

## 3.2 Vai trò từng công nghệ
| Công nghệ | Vai trò | Ghi chú |
|-----------|---------|---------|
| Python + curl_cffi | Cào dữ liệu | impersonate chrome120 để vượt 403 |
| Polars | Làm sạch ở bước load | Nhẹ RAM hơn pandas [CHƯA XÁC MINH lý do chọn] |
| Parquet | Lưu dữ liệu thô | Không commit lên Git (*.parquet trong .gitignore) |
| Supabase Storage | Lưu Parquet | Bucket private |
| Supabase PostgreSQL | Data Warehouse | Qua pooler |
| SQLAlchemy + psycopg2 | Ghi vào Postgres | |
| dbt-postgres (+ dbt_utils) | Transform + test | Staging = view, marts = table |
| GitHub Actions | Điều phối | Cron + workflow_dispatch |
| Self-hosted runner (Windows Service) | Chạy job | Vì runner GitHub bị 403 |
| Power BI | OLAP + trực quan | Nguồn: star schema |

## 3.3 Mô hình phân lớp dữ liệu
- Raw: Parquet trên Storage
- Staging: `staging.listings` (Postgres) + dbt `stg_listings` (view)
- Marts/Gold: star schema + 3 mart tổng hợp
- Ops: `ops.etl_run_log` (log pipeline)

## 3.4 Điểm lệch so với "serverless thuần"
Dùng self-hosted runner trên máy cá nhân (ADMIN-PC) nên pipeline phụ thuộc máy này bật và có mạng. Đã ghi nhận là trade-off để đưa vào báo cáo [XÁC NHẬN].

## 3.5 Kiến trúc ĐỀ XUẤT (chưa triển khai)
- Historical Snapshot (dbt snapshot, SCD Type 2) cho lịch sử giá
- dbt Incremental Model
- ETL Logging & Monitoring đầy đủ
- CI riêng (kiểm thử khi push) [CHƯA XÁC MINH phạm vi]
Các mục này người dùng đã chọn làm nhưng chưa hoàn thành (xem project_status.md).

## 3.6 Đã loại khỏi kiến trúc
- Streamlit dashboard (thay bằng Power BI)
- Airflow local (không phù hợp 8GB RAM)