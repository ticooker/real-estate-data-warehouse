# dbt project: real_estate_dwh

Lớp biến đổi (Transform) của hệ thống Data Warehouse bất động sản. dbt đọc bảng `staging.listings` trong Supabase PostgreSQL, dựng star schema phục vụ phân tích OLAP trên Power BI, lưu lịch sử thay đổi của tin đăng và kiểm thử chất lượng dữ liệu.

## Cấu trúc

| Lớp | Model | Kiểu | Ghi chú |
|-----|-------|------|---------|
| Staging | `stg_listings` | view | Nguồn `source('staging','listings')`; chuẩn hóa nhãn loại hình nhà ở bằng CASE |
| Marts (star schema) | `fact_listings` | table | Khóa `list_id`; có cờ `is_valid_price`, `is_valid_coord` đánh dấu ngoại lai |
| | `dim_location` | table | Khóa sinh từ (region_name, area_name, ward_name) |
| | `dim_property_type` | table | Khóa sinh từ 6 cột: property_group, property_subtype, house_type, category_name, legal_document, furnishing |
| | `dim_date` | table | Dựa trên `posted_at_estimated`: năm, tháng, quý, thứ trong tuần |
| Marts (tổng hợp) | `mart_price_by_district`, `mart_listing_by_type`, `mart_daily_summary` | table | Bảng phẳng tiện dụng |
| Snapshot | `snap_listing_history` | snapshot | SCD Type 2, chiến lược `timestamp` theo `updated_at`, khóa `list_id` |

Khóa surrogate được sinh bằng `dbt_utils.generate_surrogate_key` (package khai báo trong `packages.yml`).

## Kiểm thử

- Test khai báo trong `models/staging/schema.yml` và `models/marts/schema.yml`: `unique`, `not_null`, `relationships` (fact tới dim), `accepted_values`, khoảng giá và tọa độ.
- Hai test SQL đối soát trong `tests/`: `fact_khop_staging.sql`, `mart_khop_staging.sql`.
- Các test khoảng giá, tọa độ và nhãn đặt mức `warn` nên cảnh báo không làm dừng pipeline.
- Test đọc các bảng đã dựng sẵn, nên luôn chạy `dbt run` ngay trước `dbt test`.

## Kết nối

`profiles.yml` đọc thông tin kết nối từ biến môi trường, không lưu mật khẩu trong repo:

| Biến | Ý nghĩa |
|------|---------|
| `DBT_HOST` | Host của Supabase pooler |
| `DBT_USER` | Tài khoản kết nối |
| `DBT_PASSWORD` | Mật khẩu |
| `DBT_PROFILES_DIR` | Đường dẫn tới thư mục chứa `profiles.yml` (thư mục này) |

Schema đầu ra là `marts`; snapshot được ghi vào `marts_snapshots`.

## Cách chạy

Chạy trong thư mục `transform/real_estate_dwh`, sau khi đã đặt các biến môi trường ở trên:

```bash
dbt deps        # cài dbt_utils
dbt run         # dựng staging và marts
dbt snapshot    # cập nhật lịch sử thay đổi
dbt test        # kiểm thử
```

Trong pipeline tự động, các lệnh này chạy theo thứ tự trên ở bước cuối của `.github/workflows/daily_pipeline.yml`, sau khi Extract và Load hoàn tất.
