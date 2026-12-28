# Real Estate Data Warehouse

**Đề tài:** Xây dựng hệ thống Data Warehouse và tự động hóa quy trình ETL nhằm hỗ trợ phân tích đa chiều (OLAP) trong lĩnh vực kinh doanh bất động sản.

Hệ thống thu thập tin đăng bất động sản tại TP.HCM từ nhatot.com mỗi ngày (ba nhóm: Nhà ở, Chung cư, Đất), lưu dữ liệu thô dạng Parquet, nạp vào Data Warehouse trên Supabase PostgreSQL, biến đổi thành star schema bằng dbt và phục vụ phân tích trên Power BI. Toàn bộ quy trình chạy tự động bằng GitHub Actions.

## Kiến trúc

```mermaid
flowchart LR
    A["nhatot.com<br/>Nhà ở, Chung cư, Đất"] --> B["Python extract<br/>curl_cffi"]
    B --> C[("Parquet<br/>Supabase Storage")]
    C --> D["Python load<br/>Polars, row_hash"]
    D --> E[("staging.listings")]
    E --> F["dbt<br/>stg_listings, star schema"]
    F --> G[("schema marts")]
    G --> H["Power BI"]
    F --> I[("marts_snapshots<br/>lịch sử SCD2")]
```

| Công nghệ | Vai trò |
|-----------|---------|
| Python (curl_cffi, Polars) | Thu thập và làm sạch dữ liệu |
| Parquet + Supabase Storage | Lưu dữ liệu thô (bucket `raw-listings`, private) |
| Supabase PostgreSQL | Data Warehouse (schema `staging`, `marts`, `marts_snapshots`, `ops`) |
| dbt (dbt-postgres) | Biến đổi, kiểm thử, snapshot |
| GitHub Actions (self-hosted runner) | Tự động hóa pipeline hằng ngày |
| Power BI Desktop | Phân tích OLAP và trực quan hóa |

## Mô hình dữ liệu

Star schema trong schema `marts`:

| Bảng | Vai trò |
|------|---------|
| `fact_listings` | Mỗi dòng một tin đăng; giá, diện tích, tọa độ, cờ chất lượng `is_valid_price`, `is_valid_coord` |
| `dim_location` | Tỉnh/thành, quận/huyện, phường/xã |
| `dim_property_type` | Nhóm tin, loại chi tiết, loại nhà, pháp lý, nội thất |
| `dim_date` | Ngày đăng (ước tính): năm, tháng, quý, thứ trong tuần |

Ngoài ra có 3 mart tổng hợp (`mart_price_by_district`, `mart_listing_by_type`, `mart_daily_summary`) và bảng lịch sử thay đổi `marts_snapshots.snap_listing_history` (SCD Type 2). Chi tiết các model và test: [transform/real_estate_dwh/README.md](transform/real_estate_dwh/README.md).

## Quy trình tự động

Workflow `.github/workflows/daily_pipeline.yml` chạy theo lịch lúc 10:23 giờ Việt Nam mỗi ngày (cron `23 3 * * *` UTC) và có thể chạy tay (`workflow_dispatch`). Thời điểm chạy thực tế có thể trễ, do GitHub kích hoạt lịch muộn hoặc máy runner chưa bật. Các bước thực hiện:

1. **Extract** (`extract/script_extract.py`): cào tin đăng, ghi file `raw_listings_YYYY-MM-DD.parquet` và tải lên Supabase Storage.
2. **Load** (`load/script_load.py`): tải file Parquet mới nhất, làm sạch (bỏ trùng `list_id`, giữ tin có giá và diện tích hợp lệ) và nạp vào `staging.listings`.
3. **dbt**: `dbt deps`, `dbt run`, `dbt snapshot`, `dbt test`.

**Nạp gia tăng.** Mỗi dòng có `row_hash` (md5 của 9 cột nghiệp vụ: giá, tiêu đề, diện tích, số phòng, số toilet, số tầng, pháp lý, nội thất, hướng). Chỉ tin mới hoặc tin có hash thay đổi mới được ghi vào staging, nên chạy lại nhiều lần trong ngày không tạo dữ liệu trùng.

**Lịch sử thay đổi.** `dbt snapshot` lưu từng phiên bản của tin đăng khi nội dung đổi (ví dụ đổi giá), phục vụ phân tích biến động theo thời gian.

**Giám sát.** Mỗi giai đoạn (`extract`, `load`, `dbt_run`, `dbt_snapshot`, `dbt_test`) ghi một dòng vào `ops.etl_run_log` cùng mã lần chạy của GitHub Actions. View `ops.v_pipeline_health` cho biết lần chạy gần nhất của từng giai đoạn.

**Runner.** Job chạy trên self-hosted runner (Windows) vì runner do GitHub cung cấp nhận lỗi 403 khi truy cập nguồn dữ liệu. Hệ quả là pipeline phụ thuộc máy chạy runner phải bật và có mạng.

GitHub Secrets cần có: `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `DATABASE_URL`, `DBT_HOST`, `DBT_USER`, `DBT_PASSWORD`.

## Tích hợp liên tục (CI)

Workflow `.github/workflows/ci.yml` chạy khi có Pull Request hoặc khi kích hoạt tay, trên runner `ubuntu-latest`:

- `python-checks`: biên dịch mã Python, chạy unit test bằng pytest và quét chuỗi nhạy cảm.
- `dbt-build`: chạy `dbt build` trên schema `ci` (bỏ qua snapshot) và kiểm tra số dòng của `ci.fact_listings`.

CI cần các GitHub Secrets `DBT_HOST`, `CI_DBT_USER`, `CI_DBT_PASSWORD`. Tài khoản CI phải đọc được `staging.listings` và ghi được vào schema `ci`.

## Cấu trúc thư mục

```
.github/workflows/daily_pipeline.yml   Pipeline hằng ngày
.github/workflows/ci.yml               Kiểm tra mã nguồn khi có Pull Request
.github/dbt/profiles.yml               Cấu hình dbt cho CI (schema ci)
tests/                                 Unit test Python
extract/script_extract.py              Thu thập dữ liệu, tải Parquet lên Storage
load/script_load.py                    Làm sạch và nạp gia tăng vào staging
ops/log_dbt_results.py                 Ghi kết quả dbt vào ops.etl_run_log
transform/real_estate_dwh/             Project dbt (models, tests, snapshots)
sql/ddl.sql                            Tạo schema, bảng và view nguồn cần có sẵn
sample_data/                           Dữ liệu mẫu của star schema (CSV)
.env.example                           Danh sách biến môi trường (không có giá trị thật)
requirements.txt                       Thư viện Python
```

## Chạy lại hệ thống

Yêu cầu: Python 3.12, một project Supabase và quyền truy cập nhatot.com từ máy chạy.

1. **Cài thư viện**

   ```bash
   python -m venv venv
   venv\Scripts\activate          # Windows PowerShell
   pip install -r requirements.txt
   ```

2. **Chuẩn bị Supabase.** Tạo bucket `raw-listings` (private) trong Storage, rồi chạy toàn bộ [sql/ddl.sql](sql/ddl.sql) trong SQL Editor.

3. **Cấu hình.** Sao chép `.env.example` thành `.env` và điền giá trị thật. Không commit file `.env`. Các script Python tự đọc file này.

4. **Extract và Load**

   ```bash
   python extract/script_extract.py
   python load/script_load.py
   ```

5. **dbt.** dbt không đọc `.env`, nên cần đặt `DBT_HOST`, `DBT_USER`, `DBT_PASSWORD` trong terminal (ví dụ `$env:DBT_HOST = "..."` trên PowerShell), rồi chạy trong thư mục dbt:

   ```bash
   cd transform/real_estate_dwh
   dbt deps
   dbt run
   dbt snapshot
   dbt test
   ```

Luôn chạy `dbt run` ngay trước `dbt test`, vì test đọc các bảng đã dựng sẵn.

6. **Unit test (không bắt buộc)**

   ```bash
   pip install pytest
   pytest -q tests
   ```

## Dữ liệu mẫu

Thư mục [sample_data](sample_data/README.md) chứa mẫu nhỏ của star schema (626 tin đăng và các dimension tương ứng) để xem cấu trúc dữ liệu và chạy thử truy vấn mà không cần dựng hệ thống.

## Giới hạn

- Dữ liệu là mẫu theo cách thu thập của hệ thống (số trang cố định cho mỗi khoảng giá), không đại diện cho toàn thị trường. Số tin của từng nhóm không phải thị phần.
- Ngày đăng (`posted_at_estimated`) được ước tính từ thông tin "x ngày trước", nên phân tích theo quý chỉ có giá trị tương đối.
- Chưa phát hiện được tin đã bị gỡ, vì hệ thống chưa lưu thời điểm lần cuối thấy tin.
- Chưa có cảnh báo chủ động khi pipeline lỗi; việc theo dõi dựa trên `ops.etl_run_log` và `ops.v_pipeline_health`.
- Các trường pháp lý và nội thất thường để trống vì người đăng không điền.
