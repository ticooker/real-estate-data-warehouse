# Quyết định kỹ thuật (giữ lịch sử, không xóa quyết định cũ)

| # | Quyết định | Lý do / bối cảnh | Trạng thái |
|---|------------|------------------|-----------|
| 1 | Dùng serverless/cloud (Supabase, GitHub Actions) thay Airflow local | Máy 8GB RAM, tránh treo máy | Xác nhận |
| 2 | Nguồn dữ liệu: nhatot.com | Trang SSR, dữ liệu nằm trong `__NEXT_DATA__` | Xác nhận |
| 3 | Dùng curl_cffi impersonate chrome120 | requests thường bị 403 (TLS fingerprint) | Xác nhận |
| 4 | Parquet + Supabase Storage (bucket private `raw-listings`) | Lưu dữ liệu thô; không commit lên Git | Xác nhận |
| 5 | Giữ cột `raw_params_json` | Không mất params gốc (legal_document, furnishing thường null) | Xác nhận |
| 6 | Polars cho làm sạch, upsert qua SQLAlchemy | [Lý do chi tiết CHƯA XÁC MINH] | Xác nhận |
| 7 | Self-hosted runner trên máy Windows cá nhân | Runner GitHub bị 403 (nghi chặn IP datacenter); chấp nhận trade-off "không còn serverless thuần" | Xác nhận |
| 8 | Cài runner làm Windows Service tại `C:\actions-runner` | Tự chạy khi máy bật; thư mục cũ trong user profile không khởi động được service | Xác nhận |
| 9 | Đặt `PYTHONUTF8=1`, `sys.exit(1)` khi 0 tin | Tránh lỗi in tiếng Việt; workflow phải báo lỗi đúng | Xác nhận |
| 10 | dbt: staging = view, marts = table; profiles dùng env_var | Không đưa mật khẩu vào repo | Xác nhận |
| 11 | Xây star schema (fact + 3 dim), giữ 3 mart cũ làm view tiện dụng | Giáo viên yêu cầu OLAP thực sự, mart phẳng chưa đủ | Xác nhận |
| 12 | Đổi Streamlit sang Power BI; bỏ Streamlit khỏi sơ đồ kiến trúc | Phù hợp yêu cầu OLAP | Xác nhận |
| 13 | Power BI: tài khoản chỉ đọc, Session pooler 5432, Import | An toàn, chỉ đọc | Xác nhận |
| 14 | Khóa `property_type_key` sinh từ 4 cột | Trước đó 2 cột làm dimension trùng khóa | Xác nhận |
| 15 | Áp dụng Incremental Loading bằng `row_hash` | Tối ưu nạp dữ liệu | Đang kiểm chứng |
| 16 | 5 hạng mục cải tiến: Incremental Loading, Historical Snapshot, dbt Incremental, Data Quality, ETL Logging | Nâng chất lượng đồ án | Xác nhận (làm theo thứ tự) |
| 17 | Historical Snapshot bằng dbt snapshot (SCD Type 2) | Lưu lịch sử biến động giá | Đã chọn, chưa làm |
| 18 | Chuẩn hóa `house_type` bằng CASE trong `stg_listings.sql` | 14,1% tin có nhãn khác chuẩn | Đã quyết định, chưa chắc đã áp dụng |
| 19 | Dùng run_all.ps1 chạy toàn bộ quy trình local | Tránh lệch dữ liệu mart/view | Xác nhận |

Nguyên tắc: không tự đổi các quyết định trên; muốn đổi phải nêu lý do và tác động.