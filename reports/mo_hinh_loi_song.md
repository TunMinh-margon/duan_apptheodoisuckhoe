# Mô hình lối sống cho mô phỏng "nếu… thì…" (BRFSS 2015)

File này do `scripts/train_logistic.py lifestyle` sinh ra, không sửa tay.

**Mục đích:** Ước tính tổng tác động của thói quen sinh hoạt, dùng cho mô phỏng "nếu… thì…"; không dùng để sàng lọc.

## 1. Dữ liệu

- 353,313 trên 437,514 người (80.8%) trả lời đủ 9 đặc trưng.
- Chia ngẫu nhiên (seed 42): 283,002 người để huấn luyện, 70,311 người để kiểm tra.
- Tỷ lệ bệnh ở tập kiểm tra: 8.9%. Huấn luyện không dùng trọng số lớp, để xác suất giữ đúng nghĩa.

## 2. Kiểm định chéo 3 lần trên tập huấn luyện

| regParam | elasticNetParam | ROC-AUC trung bình |
|---:|---:|---:|
| 0.0 | 0.0 | 0.7780 |
| 0.0 | 1.0 | 0.7780 |
| 0.001 | 0.0 | 0.7780 |
| 0.001 | 1.0 | 0.7777 |
| 0.01 | 0.0 | 0.7777 |
| 0.01 | 1.0 | 0.7688 |

Chọn regParam = 0.001, elasticNetParam = 0.0.

## 3. Kết quả trên tập kiểm tra

![ROC và PR](figures/09_roc_pr_loi_song.png)

| Mô hình | ROC-AUC | PR-AUC |
|---|---:|---:|
| Đoán theo tỷ lệ chung | 0.500 | 0.089 |
| Chỉ tuổi và giới tính | 0.752 | 0.211 |
| Mô hình lối sống | 0.779 | 0.230 |

## 4. Chọn ngưỡng cảnh báo

Ngưỡng sàng lọc là ngưỡng cao nhất vẫn phát hiện được ít nhất 80% người bệnh: **0.081**.

| Ngưỡng | Bị cảnh báo | Recall | Precision | Specificity |
|---:|---:|---:|---:|---:|
| 0.050 | 57.1% | 90.9% | 14.1% | 46.2% |
| 0.081 | 41.8% | 80.2% | 17.0% | 61.9% |
| 0.100 | 34.5% | 72.7% | 18.7% | 69.2% |
| 0.200 | 11.0% | 32.9% | 26.7% | 91.2% |
| 0.300 | 2.8% | 9.8% | 31.1% | 97.9% |
| 0.500 | 0.1% | 0.2% | 22.9% | 99.9% |

Ma trận nhầm lẫn ở ngưỡng 0.081: TP = 5,010, FP = 24,401, FN = 1,233, TN = 39,667.

## 5. Độ hiệu chuẩn

![Hiệu chuẩn](figures/10_hieu_chuan_loi_song.png)

| Nhóm (theo nguy cơ dự đoán) | Số người | Dự đoán trung bình | Tỷ lệ thực tế |
|---:|---:|---:|---:|
| 1 | 7,044 | 0.6% | 0.4% |
| 2 | 7,019 | 1.4% | 1.1% |
| 3 | 7,052 | 2.4% | 1.8% |
| 4 | 7,011 | 3.7% | 3.3% |
| 5 | 7,031 | 5.4% | 5.4% |
| 6 | 7,031 | 7.4% | 7.0% |
| 7 | 7,041 | 9.9% | 9.9% |
| 8 | 7,020 | 13.0% | 13.6% |
| 9 | 7,050 | 17.6% | 19.0% |
| 10 | 7,012 | 27.8% | 27.3% |

## 6. Odds ratio (giữ nguyên các yếu tố khác)

![Odds ratio](figures/08_odds_ratio_loi_song.png)

Tính bằng `GeneralizedLinearRegression` (binomial, logit) trên tập huấn luyện; hệ số lệch mô hình MLlib tối đa 0.0262.

| Yếu tố | Hệ số | Odds ratio | 95% CI | p-value |
|---|---:|---:|---:|---:|
| Đang hút thuốc (so với chưa từng hút) | 0.759 | 2.14 | 2.05–2.23 | < 0.001 |
| Tuổi, mỗi 10 năm | 0.694 | 2.00 | 1.98–2.03 | < 0.001 |
| Nam giới (so với nữ) | 0.620 | 1.86 | 1.81–1.91 | < 0.001 |
| Đã bỏ thuốc (so với chưa từng hút) | 0.462 | 1.59 | 1.54–1.64 | < 0.001 |
| Không tập thể dục | 0.340 | 1.40 | 1.36–1.45 | < 0.001 |
| Mỗi 5 kg/m² BMI vượt quá 25 | 0.185 | 1.20 | 1.19–1.22 | < 0.001 |
| Thiếu cân, BMI < 18,5 (so với 18,5–25) | 0.137 | 1.15 | 1.03–1.28 | 0.015 |
| Không ăn rau mỗi ngày | 0.114 | 1.12 | 1.08–1.16 | < 0.001 |
| Không ăn trái cây mỗi ngày | 0.072 | 1.07 | 1.04–1.11 | < 0.001 |

## 7. So sánh với mô hình sàng lọc

Odds ratio của cùng một thói quen ở hai mô hình (hệ số MLlib). Mô hình sàng lọc đã giữ nguyên huyết áp, mỡ máu, tiểu đường nên chỉ còn tác động *trực tiếp*; mô hình lối sống đo *tổng* tác động.

| Yếu tố | Mô hình sàng lọc | Mô hình lối sống |
|---|---:|---:|
| Tuổi, mỗi 10 năm | 1.65 | 1.96 |
| Nam giới (so với nữ) | 2.04 | 1.84 |
| Thiếu cân, BMI < 18,5 (so với 18,5–25) | không có | 1.15 |
| Mỗi 5 kg/m² BMI vượt quá 25 | không có | 1.20 |
| Đã bỏ thuốc (so với chưa từng hút) | 1.38 | 1.58 |
| Đang hút thuốc (so với chưa từng hút) | 1.53 | 2.08 |
| Không tập thể dục | 0.96 | 1.41 |
| Không ăn trái cây mỗi ngày | 0.99 | 1.07 |
| Không ăn rau mỗi ngày | 0.97 | 1.12 |

## 8. Mô hình cho app

- `models/lifestyle_v1.json`: hệ số chặn, hệ số từng đặc trưng và ngưỡng; app tính bằng `heartrisk.risk`.
- Kiểm tra trên 2,000 người: công thức của app lệch Spark tối đa 3.3e-16.

## 9. Giới hạn

- Dữ liệu cắt ngang: ước tính khả năng đang/đã mắc, không phải nguy cơ mắc trong tương lai.
- Hệ số phản ánh tương quan, không phải nhân quả.
- Huấn luyện trên dân số Mỹ; cần thận trọng khi áp dụng cho người Việt Nam.
- Không chứa huyết áp, mỡ máu, tiểu đường (biến trung gian) và các biến là hậu quả của bệnh, nên odds ratio của thói quen là tổng tác động đi qua cả các bệnh nền đó.
- Không chứa rượu bia: người mắc bệnh tim thường bỏ rượu nên hệ số bị ngược chiều; lời khuyên về rượu bia theo khuyến cáo y khoa, không theo mô hình.
