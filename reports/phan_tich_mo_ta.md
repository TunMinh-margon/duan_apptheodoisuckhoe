# Phân tích mô tả: bệnh tim mạch theo lối sống và chỉ số sức khỏe (BRFSS 2015)

File này do `scripts/analyze_descriptive.py` sinh ra, không sửa tay.

## 1. Tỷ lệ chung

- 437,514 người có nhãn; 8.8% từng được chẩn đoán bệnh mạch vành hoặc nhồi máu cơ tim.
- Sau khi nhân trọng số khảo sát: **6.4%** người trưởng thành ở Mỹ.
- Chênh lệch vì BRFSS phỏng vấn nhiều người lớn tuổi hơn tỷ lệ thật trong dân số.

## 2. Theo nhóm tuổi

![Tỷ lệ theo tuổi](figures/01_ty_le_theo_tuoi.png)

| Nhóm tuổi | Số người | Tỷ lệ trên mẫu | Tỷ lệ có trọng số |
|---|---:|---:|---:|
| 18-19 | 6,532 | 0.4% | 0.4% |
| 20-24 | 17,556 | 0.5% | 0.5% |
| 25-29 | 19,673 | 0.9% | 0.9% |
| 30-34 | 22,868 | 1.1% | 1.0% |
| 35-39 | 24,537 | 1.5% | 1.6% |
| 40-44 | 26,037 | 2.3% | 2.5% |
| 45-49 | 31,198 | 3.7% | 4.0% |
| 50-54 | 40,273 | 5.5% | 6.0% |
| 55-59 | 46,281 | 7.4% | 8.0% |
| 60-64 | 51,531 | 9.8% | 10.8% |
| 65-69 | 49,390 | 12.4% | 13.4% |
| 70-74 | 37,909 | 16.0% | 17.1% |
| 75-79 | 27,801 | 18.6% | 19.5% |
| 80+ | 35,928 | 22.2% | 22.6% |

## 3. Có và không có từng yếu tố

![Tỷ lệ theo yếu tố](figures/02_ty_le_theo_yeu_to.png)

| Yếu tố | Có yếu tố | Không có | Gấp | Số người có / không |
|---|---:|---:|---:|---:|
| Từng đột quỵ | 36.6% | 5.5% | 6.7 lần | 17,812 / 418,713 |
| Huyết áp cao | 14.7% | 2.5% | 5.8 lần | 175,742 / 260,540 |
| Khó đi lại | 20.5% | 4.2% | 4.8 lần | 73,168 / 350,037 |
| Bệnh thận | 26.4% | 5.8% | 4.5 lần | 15,368 / 420,847 |
| Mỡ máu cao | 14.5% | 3.2% | 4.5 lần | 158,053 / 266,805 |
| Tiểu đường | 20.3% | 4.8% | 4.2 lần | 56,378 / 380,503 |
| Không tập thể dục | 9.6% | 5.4% | 1.8 lần | 106,055 / 293,959 |
| Nam giới | 7.8% | 5.1% | 1.5 lần | 185,184 / 252,330 |
| Không ăn rau mỗi ngày | 7.6% | 6.1% | 1.3 lần | 79,932 / 307,290 |
| Đang hút thuốc | 7.6% | 6.3% | 1.2 lần | 60,970 / 358,859 |
| Không ăn trái cây mỗi ngày | 6.8% | 6.2% | 1.1 lần | 148,572 / 245,924 |
| Uống nhiều rượu bia | 4.6% | 6.6% | 0.7 lần | 21,924 / 390,250 |

## 4. Các biến nhiều mức

![Tỷ lệ theo nhóm](figures/03_ty_le_theo_nhom.png)

### Hút thuốc

| Mức | Số người | Tỷ lệ trên mẫu | Tỷ lệ có trọng số |
|---|---:|---:|---:|
| Chưa từng | 237,813 | 6.2% | 4.2% |
| Đã bỏ | 121,046 | 13.6% | 11.2% |
| Đang hút | 60,970 | 10.1% | 7.6% |

### BMI (ngưỡng WHO)

| Mức | Số người | Tỷ lệ trên mẫu | Tỷ lệ có trọng số |
|---|---:|---:|---:|
| Thiếu cân | 6,636 | 8.9% | 5.8% |
| Bình thường | 130,478 | 6.7% | 4.5% |
| Thừa cân | 145,771 | 9.3% | 6.9% |
| Béo phì | 118,700 | 11.4% | 8.9% |

### Tự đánh giá sức khỏe

| Mức | Số người | Tỷ lệ trên mẫu | Tỷ lệ có trọng số |
|---|---:|---:|---:|
| Rất tốt | 75,812 | 2.1% | 1.5% |
| Tốt | 144,403 | 4.2% | 2.9% |
| Khá | 135,648 | 9.2% | 6.3% |
| Trung bình | 57,896 | 19.2% | 14.6% |
| Kém | 22,565 | 32.1% | 28.8% |

### Tiểu đường

| Mức | Số người | Tỷ lệ trên mẫu | Tỷ lệ có trọng số |
|---|---:|---:|---:|
| Không | 372,949 | 6.7% | 4.7% |
| Tiền TĐ | 7,554 | 14.4% | 12.4% |
| Tiểu đường | 57,011 | 22.1% | 20.2% |

## 5. Số yếu tố nguy cơ cùng lúc

![Tỷ lệ theo số yếu tố](figures/04_ty_le_theo_so_yeu_to.png)

| Số yếu tố | Số người | Tỷ lệ trên mẫu | Tỷ lệ có trọng số |
|---|---:|---:|---:|
| 0 | 86,552 | 1.8% | 1.1% |
| 1 | 99,724 | 4.7% | 3.4% |
| 2 | 85,341 | 10.6% | 8.2% |
| 3 | 53,613 | 16.7% | 14.4% |
| 4 | 26,842 | 22.9% | 21.6% |
| 5 | 8,823 | 27.8% | 25.9% |
| 6 | 946 | 34.6% | 33.3% |

