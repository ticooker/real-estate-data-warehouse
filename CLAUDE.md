# CLAUDE.md — Real Estate Data Warehouse (Đồ án tốt nghiệp)

> Bộ nhớ làm việc (hot cache). Chi tiết ở thư mục `memory/`.
> Nhãn: [XÁC NHẬN] = người dùng đã báo | [CHƯA XÁC MINH] = chưa rõ | [ĐỀ XUẤT] = chưa triển khai.
> Bộ nhớ KHÔNG thay thế source code hoặc database. Khi mâu thuẫn, source code/DB là nguồn đúng.

## Dự án
**Đề tài (theo yêu cầu giáo viên):** Xây dựng hệ thống Data Warehouse và tự động hóa quy trình ETL
nhằm hỗ trợ phân tích đa chiều (OLAP) trong lĩnh vực kinh doanh bất động sản.
- Bắt đầu: 28/09/2026 | Bảo vệ: 04/01/2027 (~14 tuần)
- Repo: github.com/ticooker/real-estate-data-warehouse
- Local: D:\DATN\real-estate-data-warehouse (Windows, VS Code, PowerShell)
- Nguồn dữ liệu: nhatot.com (tin đăng nhà TP.HCM)

## Công nghệ
| Công nghệ | Vai trò |
|-----------|---------|
| Python (curl_cffi, Polars) | Thu thập + làm sạch dữ liệu |
| Parquet | Định dạng file dữ liệu thô |
| Supabase Storage (bucket `raw-listings`, private) | Lưu file Parquet |
| Supabase PostgreSQL | Data Warehouse (schema `staging`, `marts`, `ops`) |
| GitHub Actions (self-hosted runner) | Tự động hóa pipeline |
| dbt (dbt-postgres) | Biến đổi + kiểm thử |
| Power BI Desktop | Phân tích OLAP + trực quan hóa |

## Luồng dữ liệu hiện tại
nhatot.com -> Python extract -> Parquet -> Supabase Storage -> Python load (Polars, upsert)
-> `staging.listings` -> dbt (`stg_listings` -> star schema + mart) -> schema `marts` -> Power BI

## Thuật ngữ
| Từ | Nghĩa |
|----|-------|
| DATN | Đồ án tốt nghiệp |
| DWH | Data Warehouse (Supabase project `real-estate-dwh`) |
| star schema | `fact_listings` + `dim_location`, `dim_property_type`, `dim_date` |
| mart | 3 bảng tổng hợp phẳng cũ (`mart_*`) |
| runner | GitHub self-hosted runner trên máy Windows cá nhân |
| row_hash | Hash dòng dùng cho nạp gia tăng |

## Tiến độ (tóm tắt, chi tiết: memory/project_status.md)
- Xong: extract, load, dbt, star schema, workflow tự động, kết nối Power BI, Data Quality (test)
- Đang làm: Incremental Loading (kiểm chứng), chuẩn hóa `house_type`
- Chưa làm: Historical Snapshot (SCD2), dbt incremental model, ETL logging & monitoring, CI, gói nộp

## Tài liệu bộ nhớ (đọc khi cần)
| File | Đọc khi |
|------|---------|
| memory/project_overview.md | Cần mục tiêu, phạm vi, chức năng |
| memory/architecture.md | Cần kiến trúc, luồng dữ liệu, vai trò công nghệ |
| memory/database.md | Làm việc với bảng/cột/schema |
| memory/etl_pipeline.md | Sửa extract/load/workflow |
| memory/dbt.md | Sửa model/test dbt |
| memory/project_status.md | Cần biết xong gì, còn gì |
| memory/technical_decisions.md | Trước khi đề xuất đổi kiến trúc |
| memory/known_issues.md | Gặp lỗi, cần tra cách xử lý |

## Quy tắc làm việc
1. Trả lời bằng tiếng Việt, hướng dẫn từng bước, ưu tiên giải pháp an toàn, kiểm chứng được.
2. Không suy đoán; thiếu dữ liệu thì ghi `[CHƯA XÁC MINH]` hoặc hỏi lại.
3. Phân biệt kiến trúc HIỆN TẠI và kiến trúc ĐỀ XUẤT.
4. Không tự ý đổi source code hoặc quyết định kỹ thuật. Khi sửa code, giữ nguyên chức năng không liên quan.
5. Đề xuất đổi kiến trúc phải nêu lý do và tác động.
6. Không lưu API key, mật khẩu, token, DATABASE_URL.
7. Phát hiện thông tin mới -> đề xuất cập nhật bộ nhớ; không ghi đè thông tin cũ khi chưa kiểm tra, giữ lịch sử quyết định.
8. Kết thúc nhiệm vụ lớn -> tổng hợp kiến thức mới cần lưu.

## Ràng buộc môi trường
- Máy local 8GB RAM -> ưu tiên giải pháp nhẹ/serverless, tránh Airflow local.
- Máy người dùng chặn domain tile Mapbox/Carto (ảnh hưởng bản đồ web).