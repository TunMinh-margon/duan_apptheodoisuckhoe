# Kiểm định bộ dữ liệu cũ: Health & Lifestyle Dataset

- **Nguồn:** Kaggle `chik0di/health-and-lifestyle-dataset`, file `data/raw/health_lifestyle_dataset.csv`.
- **Quy mô:** 100.000 dòng × 16 cột. Nhãn `disease_risk` có 24,82% dương tính.
- **Ngày kiểm tra:** 26/10/2026.

## Kết luận

Nhãn `disease_risk` độc lập với mọi cột. Không mô hình nào, tuyến tính hay phi tuyến, dự đoán tốt hơn đoán ngẫu nhiên. Vì vậy bộ dữ liệu này không được dùng để huấn luyện mô hình cho app.

## Bằng chứng

| Kiểm tra | Kết quả |
|---|---|
| AUC đơn biến của 14 đặc trưng | 0,497 – 0,504 |
| Tỷ lệ bệnh: hút thuốc / không hút | 24,92% / 24,80% (χ² = 0,13, p ≈ 0,72) |
| Tỷ lệ bệnh: có / không tiền sử gia đình | 25,03% / 24,73% (χ² = 1,04, p ≈ 0,31) |
| Tỷ lệ bệnh theo số yếu tố nguy cơ cổ điển (0–8) | khoảng 24–25% ở mọi nhóm đủ lớn (p = 0,92) |
| 91 cặp tương tác (chia 5 khoảng × 5 khoảng) | 3 cặp có p < 0,05 (ngẫu nhiên kỳ vọng khoảng 4,5); 0 cặp còn ý nghĩa sau hiệu chỉnh Bonferroni |
| Hồi quy logistic / HistGradientBoosting / Random Forest (5-fold) | AUC 0,4994 / 0,4984 / 0,5036 |
| HistGradientBoosting với nhãn bị xáo trộn ngẫu nhiên | AUC 0,5010 |
| Random Forest cây sâu | AUC tập huấn luyện 1,0000, tập kiểm tra 0,4963 (học thuộc nhiễu) |

## Dấu hiệu dữ liệu sinh ngẫu nhiên

- **Phân phối:** mọi biến số phân phối đều trong khoảng số tròn. Tuổi 18–79, BMI 18–40, bước chân 1.000–19.999, giờ ngủ 3–10, nước 0,5–5 lít, calo 1.200–3.999, nhịp tim nghỉ 50–99, huyết áp tâm thu 90–179, tâm trương 60–119, cholesterol 150–299.
- **Tương quan:** không cặp biến nào có |r| > 0,05. Ngay cả huyết áp tâm thu và tâm trương cũng có r = −0,002, trong khi ngoài thực tế hai chỉ số này luôn tương quan mạnh.
- **Giá trị phi sinh lý:** 8.693 dòng có huyết áp tâm trương ≥ tâm thu (8.152 dòng nhỏ hơn hẳn, 541 dòng bằng nhau).
- **Tỷ lệ nhị phân tròn:** hút thuốc 20,1%, rượu 30,0%, tiền sử gia đình 29,9%, nhãn 24,8%.

## Sai sót trong báo cáo cũ (`docs/reference/Nhom22_BTL.pdf`)

- Các nhận định "hút thuốc, tiền sử gia đình, BMI, huyết áp làm tăng nguy cơ rõ rệt" không đúng với dữ liệu. Biểu đồ cột chồng đang so số lượng chứ không so tỷ lệ. Ví dụ nhóm huyết áp High S2 chiếm 72% mẫu nên cột cao nhất, nhưng tỷ lệ bệnh chỉ 24,7%, thấp hơn nhóm Normal (24,9%).
- Số liệu mục 3.3.2.4 bị gõ sai. Số đúng: tuổi < 30 có 19.146 dòng; tuổi > 70 có 14.663 dòng; huyết áp tâm thu ≤ tâm trương có 8.693 dòng; còn lại 60.493 dòng sau khi lọc.
- Độ lệch chuẩn của calo là 807, không phải 1.393. BMI phân phối đều, không "lệch phải".
- "Precision 62,67%" là precision có trọng số: một bộ phân loại tung đồng xu 50/50 cũng đạt 0,627. Precision thật của lớp bệnh khoảng 0,248, bằng đúng tỷ lệ bệnh.
- Mô hình dùng trọng số lớp cân bằng trả xác suất 0,475–0,526 cho mọi người. Với ngưỡng 35–40%, website báo 100% người dùng "nguy cơ cao".

## Cách dùng trong dự án mới

Đưa vào báo cáo thành một mục "kiểm định chất lượng dữ liệu" để minh họa vì sao phải kiểm tra tín hiệu trước khi mô hình hóa. Các phép kiểm tra này sẽ được viết lại bằng PySpark trong notebook của dự án.
