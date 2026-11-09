# Tiến độ (cập nhật theo bộ nhớ đến 08/11/2026)

Mốc: bắt đầu 28/09/2026, bảo vệ 04/01/2027.

## Đã hoàn thành [XÁC NHẬN, chưa đối chiếu code/DB]
- Giai đoạn 1: Extract, upload Storage, load staging, workflow tự động trên self-hosted runner (Windows Service)
- Giai đoạn 2: dbt (staging + mart), tích hợp vào workflow
- Star schema OLAP (fact + 3 dim) và kiểm chứng JOIN 3 chiều
- Kết nối Power BI Desktop với Supabase (tài khoản chỉ đọc, Import)
- Sửa khóa `property_type_key` (hết trùng khóa)
- Data Quality: schema.yml + 2 test đối soát, kết quả PASS=20 WARN=4 ERROR=0
- Đổi mật khẩu và khóa Supabase; hoàn thiện báo cáo Power BI (người dùng báo xong; nội dung báo cáo [CHƯA XÁC MINH])
- Đã tạo cột row_hash/first_seen_at/updated_at và bảng `ops.etl_run_log`

## Đang thực hiện
- Incremental Loading trong `script_load.py` (viết lại, đang kiểm chứng)
- Chuẩn hóa `house_type` bằng CASE trong `stg_listings.sql` (đã quyết định, chưa chắc đã chạy lại dbt run)
- Xác nhận cron tự chạy trên runner mới và lịch 12h trưa [CHƯA XÁC MINH]

## Chưa thực hiện (đã chọn làm)
1. Historical Snapshot bằng dbt snapshot (SCD2) — bước tiếp theo
2. ETL Logging & Monitoring
3. dbt Incremental Model
4. CI
5. Gói nộp có dữ liệu mẫu
6. Xóa `.venv` thừa

## Chưa có thông tin
- Báo cáo/luận văn Word: tiến độ [CHƯA XÁC MINH]
- Slide bảo vệ: [CHƯA XÁC MINH]
- Lịch cụ thể từng tuần: [CHƯA XÁC MINH]