# Lỗi đã gặp và hướng xử lý

| # | Vấn đề | Nguyên nhân | Cách xử lý | Trạng thái |
|---|--------|-------------|-----------|-----------|
| 1 | 403 Forbidden khi cào bằng requests | TLS fingerprint | curl_cffi, impersonate chrome120 | Đã xử lý |
| 2 | Workflow trên runner GitHub-hosted bị 403 | Nghi chặn IP datacenter (chưa chứng minh) | Chuyển self-hosted runner | Đã xử lý (có trade-off) |
| 3 | UnicodeEncodeError trên Windows runner | Console không UTF-8 | `PYTHONUTF8=1` trong env job | Đã xử lý |
| 4 | Extract 0 tin nhưng job không fail | Thiếu kiểm tra | `sys.exit(1)` trong script_extract.py | Đã xử lý |
| 5 | Runner Windows Service không khởi động | Cài trong thư mục user | Cài lại ở `C:\actions-runner`, bỏ thư mục cũ | Đã xử lý |
| 6 | Hai virtual env trùng (`venv`, `.venv`) | VS Code tự tạo `.venv` | Dùng `venv`, dự định xóa `.venv` | Chưa xóa |
| 7 | Dữ liệu mart (table) lệch view | Quên chạy `dbt run` sau khi test extract/load riêng | Tạo run_all.ps1 | Đã xử lý |
| 8 | `dim_property_type` trùng khóa | Khóa chỉ sinh từ 2 cột | Sinh từ 4 cột (sửa dim_property_type.sql, fact_listings.sql) | Đã xử lý |
| 9 | Bản đồ Plotly không hiện tile | Mạng người dùng chặn Mapbox/Carto | Dùng `st.map()` (chỉ liên quan thời Streamlit) | Không còn liên quan nếu dùng Power BI |
| 10 | `legal_document`, `furnishing_sell` thường null | Người đăng không điền | Không phải lỗi; giữ `raw_params_json` | Ghi nhận |
| 11 | `house_type` có nhãn viết khác (Nhà hẻm 1447, Nhà mặt tiền 469, Nhà liền kề 94, Biệt thự 40; 2050/14513 tin, ~14,1%) | Nhãn nguồn không đồng nhất | Chuẩn hóa bằng CASE trong stg_listings.sql | Quyết định đã chốt, áp dụng [CHƯA XÁC MINH] |
| 12 | dbt test WARN=4: tọa độ ngoài TP.HCM (lat 4, lon 3), giá ngoài 100 triệu–1000 tỷ (3), house_type ngoài 4 giá trị (4) | Dữ liệu nguồn bất thường | Chưa xử lý; cần quyết định lọc hay giữ | Mở |
| 13 | fact_listings (14260) khác tổng tin staging (14513) | [CHƯA XÁC MINH] | Cần đối chiếu | Mở |
| 14 | Cron tự chạy trên runner mới | Chưa xác nhận | Theo dõi lần chạy theo lịch | [CHƯA XÁC MINH] |

Cách ghi lỗi mới: thêm một dòng với (vấn đề, nguyên nhân đã xác định hay chưa, cách xử lý, trạng thái). Không xóa dòng cũ.