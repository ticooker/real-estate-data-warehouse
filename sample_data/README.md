# Dữ liệu mẫu (star schema)

Bốn file CSV dưới đây là một mẫu nhỏ của star schema trong schema `marts` của Data Warehouse, dùng để xem cấu trúc dữ liệu và chạy thử các truy vấn phân tích đa chiều (OLAP) mà không cần kết nối database hay chạy lại pipeline.

Dữ liệu được xuất từ database thật ngày 30/11/2026. Các bảng không chứa tiêu đề tin, tên người đăng hay tham số thô của tin đăng.

## Các file

| File | Số dòng | Vai trò |
|------|---------|---------|
| `fact_listings.csv` | 626 | Bảng fact, mỗi dòng một tin đăng (khóa `list_id`) |
| `dim_location.csv` | 205 | Dimension vị trí: tỉnh/thành, quận/huyện, phường/xã |
| `dim_property_type.csv` | 63 | Dimension loại hình: nhóm, loại chi tiết, pháp lý, nội thất |
| `dim_date.csv` | 62 | Dimension ngày đăng (ước tính): năm, tháng, quý, thứ trong tuần |

Quan hệ giữa các bảng:

| Fact | Dimension |
|------|-----------|
| `fact_listings.location_key` | `dim_location.location_key` |
| `fact_listings.property_type_key` | `dim_property_type.property_type_key` |
| `fact_listings.date_key` | `dim_date.date_key` |

Mọi khóa trong fact đều có dòng tương ứng trong dimension (đã kiểm tra, không có khóa mồ côi).

Cột trong `fact_listings`: `list_id`, `price`, `price_million_per_m2`, `size`, `rooms`, `toilets`, `floors`, `latitude`, `longitude`, `scraped_at`, `location_key`, `property_type_key`, `date_key`, `is_valid_price`, `is_valid_coord`.
Hai cột `is_valid_price` và `is_valid_coord` là cờ đánh dấu giá hoặc tọa độ nằm ngoài khoảng hợp lý. Dữ liệu ngoại lai được giữ lại và gắn cờ, không bị xóa.

## Cách lấy mẫu

Mẫu được chọn theo quy tắc cố định trên `list_id`, nên có thể tái tạo trên cùng dữ liệu:

| Nhóm tin | Quy tắc | Số tin trong mẫu |
|----------|---------|------------------|
| Nhà ở | `list_id % 100 = 0` | 189 |
| Chung cư | `list_id % 8 = 0` | 246 |
| Đất | `list_id % 10 = 0` | 191 |

Ba dimension chỉ giữ các dòng mà fact trong mẫu tham chiếu tới.

## Giới hạn khi dùng

- Mẫu được cân bằng theo nhóm có chủ đích, nên số tin của từng nhóm không phản ánh tỷ trọng thị trường.
- Mẫu là một phần nhỏ của dữ liệu đã thu thập, không đại diện cho toàn thị trường bất động sản.
- Ngày trong `dim_date` được ước tính từ thông tin "x ngày trước" trên tin đăng, nên chỉ có giá trị tương đối.
- Bộ dữ liệu này không đủ để chạy lại pipeline từ đầu (Extract, Load). Cấu trúc các bảng nguồn nằm trong `sql/ddl.sql`.

## Ví dụ truy vấn

Sau khi nạp 4 file vào một cơ sở dữ liệu bất kỳ (hoặc mở trong Power BI) với tên bảng trùng tên file, ví dụ tính trung vị giá theo nhóm và quận/huyện:

```sql
select p.property_group,
       l.area_name,
       count(*) as so_tin,
       percentile_cont(0.5) within group (order by f.price) as gia_trung_vi
from fact_listings f
join dim_location l      on l.location_key = f.location_key
join dim_property_type p on p.property_type_key = f.property_type_key
where f.is_valid_price
group by p.property_group, l.area_name
order by p.property_group, so_tin desc;
```
