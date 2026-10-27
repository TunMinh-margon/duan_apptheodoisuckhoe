# Mô hình sàng lọc: hồi quy logistic dự đoán bệnh tim (BRFSS 2015)

File này do `scripts/train_logistic.py screening` sinh ra, không sửa tay.

**Mục đích:** Ước tính khả năng từng được chẩn đoán bệnh mạch vành hoặc nhồi máu cơ tim, dùng để sàng lọc.

## 1. Dữ liệu

- 328,542 trên 437,514 người (75.1%) trả lời đủ 19 đặc trưng.
- Chia ngẫu nhiên (seed 42): 263,168 người để huấn luyện, 65,374 người để kiểm tra.
- Tỷ lệ bệnh ở tập kiểm tra: 8.6%. Huấn luyện không dùng trọng số lớp, để xác suất giữ đúng nghĩa.

## 2. Kiểm định chéo 3 lần trên tập huấn luyện

| regParam | elasticNetParam | ROC-AUC trung bình |
|---:|---:|---:|
| 0.0 | 0.0 | 0.8538 |
| 0.0 | 1.0 | 0.8537 |
| 0.001 | 0.0 | 0.8538 |
| 0.001 | 1.0 | 0.8538 |
| 0.01 | 0.0 | 0.8535 |
| 0.01 | 1.0 | 0.8513 |

Chọn regParam = 0.001, elasticNetParam = 0.0.

## 3. Kết quả trên tập kiểm tra

![ROC và PR](figures/06_roc_pr.png)

| Mô hình | ROC-AUC | PR-AUC |
|---|---:|---:|
| Đoán theo tỷ lệ chung | 0.500 | 0.086 |
| Chỉ tuổi và giới tính | 0.755 | 0.211 |
| Mô hình sàng lọc | 0.853 | 0.360 |

## 4. Chọn ngưỡng cảnh báo

Ngưỡng sàng lọc là ngưỡng cao nhất vẫn phát hiện được ít nhất 80% người bệnh: **0.088**.

| Ngưỡng | Bị cảnh báo | Recall | Precision | Specificity |
|---:|---:|---:|---:|---:|
| 0.050 | 43.0% | 91.3% | 18.2% | 61.5% |
| 0.088 | 29.7% | 80.1% | 23.1% | 75.0% |
| 0.100 | 26.8% | 76.4% | 24.5% | 77.9% |
| 0.200 | 12.8% | 50.9% | 34.2% | 90.8% |
| 0.300 | 6.6% | 32.2% | 41.6% | 95.8% |
| 0.500 | 2.0% | 12.2% | 53.2% | 99.0% |

Ma trận nhầm lẫn ở ngưỡng 0.088: TP = 4,487, FP = 14,923, FN = 1,116, TN = 44,848.

## 5. Độ hiệu chuẩn

![Hiệu chuẩn](figures/07_hieu_chuan.png)

| Nhóm (theo nguy cơ dự đoán) | Số người | Dự đoán trung bình | Tỷ lệ thực tế |
|---:|---:|---:|---:|
| 1 | 6,538 | 0.3% | 0.3% |
| 2 | 6,537 | 0.7% | 0.3% |
| 3 | 6,537 | 1.2% | 0.8% |
| 4 | 6,538 | 2.0% | 1.3% |
| 5 | 6,537 | 3.0% | 2.3% |
| 6 | 6,537 | 4.6% | 4.1% |
| 7 | 6,538 | 7.1% | 7.4% |
| 8 | 6,537 | 10.9% | 12.1% |
| 9 | 6,537 | 18.0% | 19.4% |
| 10 | 6,538 | 39.1% | 37.6% |

## 6. Odds ratio (giữ nguyên các yếu tố khác)

![Odds ratio](figures/05_odds_ratio.png)

Tính bằng `GeneralizedLinearRegression` (binomial, logit) trên tập huấn luyện; hệ số lệch mô hình MLlib tối đa 0.0199.

| Yếu tố | Hệ số | Odds ratio | 95% CI | p-value |
|---|---:|---:|---:|---:|
| Từng đột quỵ | 0.995 | 2.70 | 2.58–2.84 | < 0.001 |
| Nam giới (so với nữ) | 0.729 | 2.07 | 2.01–2.14 | < 0.001 |
| Mỡ máu cao | 0.634 | 1.88 | 1.82–1.95 | < 0.001 |
| Huyết áp cao | 0.540 | 1.72 | 1.66–1.78 | < 0.001 |
| Tuổi, mỗi 10 năm | 0.522 | 1.69 | 1.66–1.71 | < 0.001 |
| Sức khỏe tự đánh giá, mỗi mức kém hơn | 0.488 | 1.63 | 1.60–1.66 | < 0.001 |
| Bệnh thận | 0.459 | 1.58 | 1.50–1.67 | < 0.001 |
| Đang hút thuốc (so với chưa từng hút) | 0.441 | 1.55 | 1.48–1.63 | < 0.001 |
| Khó đi lại | 0.328 | 1.39 | 1.34–1.44 | < 0.001 |
| Đã bỏ thuốc (so với chưa từng hút) | 0.324 | 1.38 | 1.34–1.43 | < 0.001 |
| Tiểu đường (so với không) | 0.304 | 1.36 | 1.31–1.41 | < 0.001 |
| Tiền tiểu đường (so với không) | 0.077 | 1.08 | 0.98–1.19 | 0.108 |
| Ngày tinh thần không khỏe, mỗi 10 ngày | 0.039 | 1.04 | 1.02–1.06 | < 0.001 |
| Ngày thể chất không khỏe, mỗi 10 ngày | 0.018 | 1.02 | 1.00–1.04 | 0.048 |
| BMI, mỗi 5 kg/m² | 0.005 | 1.01 | 0.99–1.02 | 0.396 |
| Không ăn trái cây mỗi ngày | -0.014 | 0.99 | 0.95–1.02 | 0.417 |
| Không ăn rau mỗi ngày | -0.032 | 0.97 | 0.93–1.01 | 0.093 |
| Không tập thể dục | -0.045 | 0.96 | 0.92–0.99 | 0.010 |
| Uống nhiều rượu bia | -0.281 | 0.75 | 0.70–0.82 | < 0.001 |

## 7. Mô hình cho app

- `models/logistic_v1.json`: hệ số chặn, hệ số từng đặc trưng và ngưỡng; app tính bằng `heartrisk.risk`.
- Kiểm tra trên 2,000 người: công thức của app lệch Spark tối đa 5.0e-16.

## 8. Giới hạn

- Dữ liệu cắt ngang: ước tính khả năng đang/đã mắc, không phải nguy cơ mắc trong tương lai.
- Hệ số phản ánh tương quan, không phải nhân quả.
- Huấn luyện trên dân số Mỹ; cần thận trọng khi áp dụng cho người Việt Nam.
- Một số đặc trưng có thể là *hậu quả* của bệnh tim (sức khỏe tự đánh giá kém, khó đi lại, đã bỏ thuốc), nên odds ratio của chúng không phải tác động của lối sống lên tim.
