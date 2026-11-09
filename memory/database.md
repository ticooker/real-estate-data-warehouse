# Cấu trúc Data Warehouse (Supabase PostgreSQL)

Supabase project: `real-estate-dwh` (region gần VN). Kết nối qua pooler.
Không lưu chuỗi kết nối hay mật khẩu trong file này.

## Schema
| Schema | Nội dung |
|--------|----------|
| staging | Bảng nạp dữ liệu: `listings` |
| marts | Star schema + mart tổng hợp (dbt tạo) |
| ops | `etl_run_log` (log chạy pipeline) |
[Schema chứa view `stg_listings` của dbt: CHƯA XÁC MINH]

## Staging: `staging.listings`
Cột đã biết [XÁC NHẬN]:
- `raw_params_json`: giữ toàn bộ params gốc của tin đăng
- `row_hash`, `first_seen_at`, `updated_at`: thêm cho nạp gia tăng/snapshot
- Có `house_type`, `legal_document`, `furnishing_sell`, giá, tọa độ (lat/lon)
- `house_type` luôn có giá trị; `legal_document` và `furnishing_sell` thường null (người đăng không điền, không phải lỗi)
Danh sách đầy đủ cột + kiểu dữ liệu + khóa chính: [CHƯA XÁC MINH] (cần đọc từ DB/code)
Quy mô: 385 dòng (lần nạp đầu) -> 733 -> 1129 -> ~14.5 nghìn tin (14513 tại lần kiểm tra gần nhất).

## Marts: star schema [XÁC NHẬN]
| Bảng | Loại | Dòng (kiểm tra gần nhất) |
|------|------|--------------------------|
| fact_listings | Fact | 14260 |
| dim_location | Dimension | 310 |
| dim_property_type | Dimension | 132 |
| dim_date | Dimension | 44 |

- Khóa surrogate sinh bằng `dbt_utils.generate_surrogate_key`.
- `property_type_key` sinh từ 4 cột: house_type, category_name, legal_document, furnishing.
- Đã kiểm chứng JOIN 3 chiều (khu vực x loại nhà x quý) cho kết quả hợp lý.
- Tên cột/measure chi tiết của fact và dim: [CHƯA XÁC MINH]
- Số dòng fact (14260) khác tổng tin staging (14513): nguyên nhân [CHƯA XÁC MINH].

## Marts: bảng tổng hợp phẳng (giữ lại làm view tiện dụng)
- `mart_price_by_district`
- `mart_listing_by_type`
- `mart_daily_summary`
Lúc dựng star schema, schema marts có đủ 8 bảng/view [XÁC NHẬN]. Danh sách 8 đối tượng: [CHƯA XÁC MINH] (có thể gồm `stg_listings`).

## Ops: `ops.etl_run_log`
Đã tạo bằng SQL [XÁC NHẬN]. Cột và việc script ghi log: [CHƯA XÁC MINH].

## Tài khoản truy cập
- Tài khoản chỉ đọc `powerbi_reader` dành cho Power BI (Session pooler, cổng 5432) [XÁC NHẬN]
- Mật khẩu/khóa: KHÔNG lưu. Người dùng báo đã đổi mật khẩu và khóa Supabase.

## Lưu ý chuẩn hóa dữ liệu
`house_type` có nhãn viết khác chuẩn (xem known_issues.md). Quyết định chuẩn hóa bằng CASE trong `stg_listings.sql`, trạng thái áp dụng: [CHƯA XÁC MINH].