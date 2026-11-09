# Tổng quan dự án

## Đề tài
Xây dựng hệ thống Data Warehouse và tự động hóa quy trình ETL nhằm hỗ trợ phân tích đa chiều (OLAP)
trong lĩnh vực kinh doanh bất động sản. [XÁC NHẬN: giáo viên yêu cầu đúng tên này]

## Thời gian
- Bắt đầu chính thức: 28/09/2026 [XÁC NHẬN]
- Bảo vệ: 04/01/2027 [XÁC NHẬN]
- Ghi chú: ghi nhận ban đầu là "2 tháng", thực tế ~14 tuần. Dùng mốc ngày cụ thể ở trên.

## Mục tiêu
- Xây dựng Data Warehouse cho dữ liệu tin đăng bất động sản [XÁC NHẬN]
- Tự động hóa ETL/ELT chạy hằng ngày [XÁC NHẬN]
- Hỗ trợ phân tích đa chiều (OLAP) bằng star schema + Power BI [XÁC NHẬN]
- Đảm bảo chất lượng dữ liệu bằng kiểm thử dbt [XÁC NHẬN]

## Phạm vi (đã xác nhận)
- Nguồn dữ liệu: nhatot.com (nhà ở TP.HCM). Cào qua 10 khoảng giá để đa dạng phân khúc.
- Lưu trữ thô: Parquet trên Supabase Storage.
- Kho dữ liệu: Supabase PostgreSQL (staging -> marts).
- Biến đổi/kiểm thử: dbt.
- Đầu ra: Power BI (kết nối star schema trong schema marts).
- Ràng buộc: máy local 8GB RAM.

## Ngoài phạm vi / đã loại bỏ
- Streamlit: từng làm dashboard, sau đó đổi sang Power BI và bỏ khỏi sơ đồ kiến trúc [XÁC NHẬN].
- Dự đoán giá bất động sản: là dự án KHÁC của người dùng, không thuộc đồ án này.

## Chức năng hệ thống
| Chức năng | Trạng thái |
|-----------|-----------|
| Thu thập tin đăng tự động hằng ngày | Có [XÁC NHẬN] |
| Lưu dữ liệu thô dạng Parquet | Có [XÁC NHẬN] |
| Nạp vào staging (làm sạch, upsert) | Có [XÁC NHẬN] |
| Nạp gia tăng bằng row_hash | Đang kiểm chứng [XÁC NHẬN] |
| Star schema phục vụ OLAP | Có, đã kiểm chứng JOIN [XÁC NHẬN] |
| Kiểm thử chất lượng dữ liệu (dbt test) | Có [XÁC NHẬN] |
| Báo cáo OLAP trên Power BI | Người dùng báo đã hoàn thiện; chi tiết [CHƯA XÁC MINH] |
| Lưu lịch sử biến động giá (snapshot) | Chưa làm |
| Logging/monitoring ETL | Mới tạo bảng log; mức sử dụng [CHƯA XÁC MINH] |

## Tiêu chí hoàn thành đồ án
[CHƯA XÁC MINH] — chưa có tiêu chí chấm/yêu cầu nộp chi tiết trong bộ nhớ. Đã biết "gói nộp có dữ liệu mẫu" là hạng mục dự kiến.