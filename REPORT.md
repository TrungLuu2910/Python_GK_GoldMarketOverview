# Báo cáo ngắn: Thu thập và xử lý dữ liệu giá vàng

## 1. Mục tiêu

Xây dựng pipeline lấy dữ liệu giá vàng công khai, chuyển dữ liệu thô thành dữ
liệu có cấu trúc, lưu được dưới hai định dạng và tạo các thống kê mô tả.

## 2. Pipeline

1. Gửi request đến Yahoo Finance Chart API với mã `GC=F`.
2. Đọc timestamp và giá đóng cửa từ JSON response.
3. Bỏ giá rỗng, không phải số, không hữu hạn hoặc không dương; loại ngày trùng.
4. Chuyển thành `GoldPrice` dataclass và sắp xếp theo ngày.
5. Lưu `data/gold_prices.csv` và `data/gold_prices.json`.
6. Đọc lại CSV, tìm kiếm theo ngày và tính thống kê.
7. Vẽ `data/gold_prices_chart.png` từ dữ liệu đã đọc lại, gồm giá đóng cửa,
   giá trung bình và hai điểm cực trị.

## 3. Kết quả phân tích

Chương trình in ra số bản ghi, giá trung bình, thấp nhất, cao nhất, biên độ,
phần trăm thay đổi đầu-cuối kỳ, độ lệch chuẩn và ngày biến động lớn nhất.
Các giá trị thực tế thay đổi theo thời điểm chạy vì nguồn là dữ liệu trực tuyến.

Biểu đồ giúp đánh giá trực quan xu hướng giá theo thời gian, so sánh với mức
trung bình và quan sát nhanh mức thấp nhất/cao nhất.

## 4. Demo đề xuất

Chạy `python gold_pipeline.py` và dùng menu theo thứ tự:

1. Chọn khoảng thời gian `1mo`, `3mo`, `6mo` hoặc `1y` để lấy dữ liệu.
2. Mở các file CSV/JSON và biểu đồ trong thư mục `data/`.
3. Chọn tìm kiếm, nhập một ngày có trong CSV để minh họa.
4. Chọn thống kê để xem kết quả trên màn hình và file
   `data/statistics_report.json`.
5. Giải thích một bản ghi đi từ JSON API qua bước làm sạch đến CSV/JSON.
