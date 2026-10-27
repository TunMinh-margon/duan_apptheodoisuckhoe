# Từ điển dữ liệu: BRFSS 2015 đã làm sạch

File này do `scripts/build_brfss_clean.py` sinh ra, không sửa tay.

- **Nguồn:** BRFSS 2015 của CDC, 441,456 người trả lời.
- **Bảng sạch:** `data/processed/brfss_2015_clean.parquet`, 437,514 người có nhãn bệnh tim.
- **Ý nghĩa mã gốc:** `docs/brfss/codebook15_llcp.pdf` và `docs/brfss/2015_calculated_variables_version4.pdf`.
- **Vai trò:** target = nhãn; feature = có thể đưa vào mô hình và hỏi được trong app; descriptive = chỉ dùng để phân tích mô tả; design = phục vụ thiết kế khảo sát.
- Tỷ lệ và trung bình dưới đây là **chưa có trọng số**, tức là tính trên mẫu khảo sát, chưa ước tính cho toàn dân số Mỹ.

| Cột | Biến gốc | Ý nghĩa | Kiểu | Vai trò | Mã hóa | Thiếu | Giá trị tiêu biểu |
|---|---|---|---|---|---|---|---|
| `heart_disease` | `_MICHD` | Từng được chẩn đoán bệnh mạch vành hoặc nhồi máu cơ tim | binary | target | 1 = có, 0 = không | 0.0% | tỷ lệ 1: 8.8% |
| `age` | `_AGE80` | Tuổi (từ 80 trở lên gộp thành 80) | numeric | feature | 18–80 | 0.0% | trung bình 55.34 |
| `sex_male` | `SEX` | Giới tính | binary | feature | 1 = nam, 0 = nữ | 0.0% | tỷ lệ 1: 42.3% |
| `bmi` | `_BMI5` | Chỉ số khối cơ thể (kg/m²) | numeric | feature | số thực, 2 chữ số thập phân | 8.2% | trung bình 28.03 |
| `smoking_status` | `_SMOKER3` | Tình trạng hút thuốc | category | feature | current = đang hút, former = đã bỏ, never = chưa từng hút | 4.0% | never 56.6%, former 28.8%, current 14.5% |
| `heavy_drinker` | `_RFDRHV5` | Uống nhiều rượu bia (nam > 14 ly/tuần, nữ > 7 ly/tuần) | binary | feature | 1 = có, 0 = không | 5.8% | tỷ lệ 1: 5.3% |
| `physically_active` | `_TOTINDA` | Có tập thể dục trong 30 ngày qua (ngoài công việc) | binary | feature | 1 = có, 0 = không | 8.6% | tỷ lệ 1: 73.5% |
| `fruit_daily` | `_FRTLT1` | Ăn trái cây ít nhất 1 lần/ngày | binary | feature | 1 = có, 0 = không | 9.8% | tỷ lệ 1: 62.3% |
| `veg_daily` | `_VEGLT1` | Ăn rau ít nhất 1 lần/ngày | binary | feature | 1 = có, 0 = không | 11.5% | tỷ lệ 1: 79.4% |
| `high_bp` | `_RFHYPE5` | Từng được bác sĩ nói bị huyết áp cao | binary | feature | 1 = có, 0 = không | 0.3% | tỷ lệ 1: 40.3% |
| `high_chol` | `TOLDHI2, _CHOLCHK` | Từng được bác sĩ nói bị mỡ máu cao | binary | feature | 1 = có, 0 = không (gồm cả người chưa từng xét nghiệm) | 2.9% | tỷ lệ 1: 37.2% |
| `stroke` | `CVDSTRK3` | Từng bị đột quỵ | binary | feature | 1 = có, 0 = không | 0.2% | tỷ lệ 1: 4.1% |
| `diabetes` | `DIABETE3` | Tiểu đường | ordinal | feature | 0 = không (kể cả chỉ khi mang thai), 1 = tiền tiểu đường, 2 = tiểu đường | 0.1% | trung bình 0.28 |
| `kidney_disease` | `CHCKIDNY` | Từng được chẩn đoán bệnh thận | binary | feature | 1 = có, 0 = không | 0.3% | tỷ lệ 1: 3.5% |
| `general_health` | `GENHLTH` | Tự đánh giá sức khỏe chung | ordinal | feature | 1 = rất tốt … 5 = kém | 0.3% | trung bình 2.56 |
| `phys_unhealthy_days` | `PHYSHLTH` | Số ngày sức khỏe thể chất không tốt trong 30 ngày qua | numeric | feature | 0–30 | 2.2% | trung bình 4.26 |
| `ment_unhealthy_days` | `MENTHLTH` | Số ngày sức khỏe tinh thần không tốt trong 30 ngày qua | numeric | feature | 0–30 | 1.6% | trung bình 3.30 |
| `diff_walk` | `DIFFWALK` | Khó khăn khi đi bộ hoặc leo cầu thang | binary | feature | 1 = có, 0 = không | 3.3% | tỷ lệ 1: 17.3% |
| `chol_checked_5y` | `_CHOLCHK` | Đã xét nghiệm mỡ máu trong 5 năm qua | binary | descriptive | 1 = có, 0 = không | 3.4% | tỷ lệ 1: 85.1% |
| `education` | `EDUCA` | Trình độ học vấn | ordinal | descriptive | 1 = chưa đi học … 6 = tốt nghiệp đại học | 0.4% | trung bình 4.91 |
| `income` | `INCOME2` | Thu nhập hộ gia đình mỗi năm | ordinal | descriptive | 1 = dưới 10.000 USD … 8 = từ 75.000 USD | 17.9% | trung bình 5.83 |
| `survey_weight` | `_LLCPWT` | Trọng số khảo sát (để ước tính cho toàn dân số Mỹ) | numeric | design | số thực dương | 0.0% | trung bình 570.01 |
| `state_fips` | `_STATE` | Mã bang (FIPS) | category | design | mã số bang của Mỹ | 0.0% | 53 bang/vùng lãnh thổ |
