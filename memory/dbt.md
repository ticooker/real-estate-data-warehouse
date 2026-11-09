# dbt

## Cấu trúc [XÁC NHẬN]
- Project: `real_estate_dwh`, thư mục `transform/real_estate_dwh`
- Adapter: dbt-postgres; package `dbt_utils` (dùng `generate_surrogate_key`)
- Kết nối: `profiles.yml` dùng `env_var` (DBT_HOST, DBT_USER, DBT_PASSWORD); qua Supabase pooler cổng 6543
- Schema output: `marts`
- Materialization: staging = view, marts = table

## Model
| Model | Lớp | Ghi chú |
|-------|-----|---------|
| stg_listings | staging (view) | Nguồn: `staging.listings`; có thêm first_seen_at, updated_at cho snapshot |
| fact_listings | marts (table) | Fact của star schema |
| dim_location | marts | |
| dim_property_type | marts | Khóa từ house_type, category_name, legal_document, furnishing |
| dim_date | marts | |
| mart_price_by_district | marts | Mart tổng hợp phẳng (cũ) |
| mart_listing_by_type | marts | Mart tổng hợp phẳng (cũ) |
| mart_daily_summary | marts | Mart tổng hợp phẳng (cũ) |

Mốc kiểm chứng: dbt run PASS=4 (giai đoạn đầu, 1 staging + 3 mart); star schema đã chạy thành công sau đó.

## Phép biến đổi
- Sinh surrogate key bằng `dbt_utils.generate_surrogate_key`
- Chuẩn hóa `house_type` bằng khối CASE trong `stg_listings.sql`: quyết định đã chốt, áp dụng và chạy lại: [CHƯA XÁC MINH]
- Công thức chi tiết từng model (cột tính toán, join): [CHƯA XÁC MINH] (cần đọc file .sql)

## Kiểm thử [XÁC NHẬN]
- `models/marts/schema.yml` (test khóa duy nhất, not null...: nội dung chi tiết [CHƯA XÁC MINH])
- 2 test SQL đối soát: `fact_khop_staging`, `mart_khop_staging`
- Kết quả gần nhất: 24 test, PASS=20 WARN=4 ERROR=0
- 4 cảnh báo:
  - Tọa độ ngoài khung TP.HCM (lat 4, lon 3)
  - Giá ngoài khoảng 100 triệu đến 1000 tỷ (3)
  - `house_type` ngoài danh sách 4 giá trị chuẩn (4)
- Khóa duy nhất đã kiểm tra: dim_location, dim_property_type, dim_date

## Tích hợp pipeline
`dbt run` + `dbt test` nằm trong `daily_pipeline.yml` (xanh trên self-hosted runner).

## Dự kiến (chưa làm)
- dbt snapshot (SCD Type 2) cho lịch sử biến động giá
- dbt incremental model