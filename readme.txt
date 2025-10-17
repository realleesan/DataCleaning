## **I. Tiền xử lý (Data Preprocessing)**
### 1. Đọc và kiểm tra cấu trúc
**Mục tiêu:** Xác định tính toàn vẹn của dữ liệu.
* `df = pd.read_excel('rawdata.xlsx')`
* Kiểm tra tổng quan: `df.info()`, `df.shape`, `df.head()`
* Kiểm tra giá trị trống: `df.isna().sum()`
* Kiểm tra kiểu dữ liệu (object, int, float).
---
### 2. Chuẩn hóa tên biến
**Kỹ thuật:**
* Loại bỏ ký tự đặc biệt, dấu xuống dòng, khoảng trắng thừa.
  → Dùng `df.columns = df.columns.str.strip().str.replace(...)`
* Rút gọn hoặc đặt tên mã hoá:
  * VD: `1. TÍNH HỮU ÍCH CẢM NHẬN (PU)` → `PU1`, `PU2`, `PU3`, `PU4`.
  * Giúp phân tích nhân tố và hồi quy dễ hơn.
---
## **II. Làm sạch dữ liệu (Data Cleaning)**
### 1. Loại bỏ mẫu không hợp lệ
**Kỹ thuật:**
* **Câu gạn lọc:**
  * `df = df[df['Bạn đã từng sử dụng...'] == 'Đã từng']`
* **Dòng trống:**
  * `df = df.dropna(how='all')`
* **Trùng lặp:**
  * `df = df.drop_duplicates(subset=['Dấu thời gian'])`
* **Lỗi logic:**
  * Tạo rule kiểm tra:
    ```python
    mask = (df['Độ tuổi'] == 'Dưới 18') & (df['Năm học'] != 'Năm 1')
    df = df[~mask]
    ```
---
### 2. Chuẩn hóa giá trị định tính
**Kỹ thuật:**
* Chuẩn hóa chữ hoa/thường:
  `df['Giới tính'] = df['Giới tính'].str.strip().str.capitalize()`
* Thay thế giá trị rác:
  * `"ANY TEXT!!"` → `np.nan`
  * `"Khác"` + giá trị nhập tay → giữ nội dung nhập tay ở cột riêng.
---
### 3. Chuẩn hóa dữ liệu định lượng
**Kỹ thuật:**
* Cột Likert (1–5):
  * Chuyển kiểu `object` → `int`:
    `df[col] = df[col].astype(int)`
  * Kiểm tra phạm vi hợp lệ:
    `(df[col].between(1,5)).all()`
* Kiểm tra phân bố (phát hiện outlier):
  * Dùng `df[col].describe()` hoặc boxplot.
---
### 4. Xử lý tick-box (câu 29–30)
**Kỹ thuật:**
* Các cột tick-box thường được lưu thành chuỗi: `"A, B, C"`.
* Dùng `pd.Series.str.get_dummies(sep=',')` để tách thành biến nhị phân.
* Gộp lại với dữ liệu chính:
  ```python
  tickbox = df['Câu 29'].str.get_dummies(sep=',')
  df = pd.concat([df, tickbox], axis=1)
  ```
* Kiểm tra số lựa chọn:
  `(df[tickbox_cols].sum(axis=1) >= 1) & (<= 4)` → nếu vi phạm → loại bỏ.
---
### 5. Xử lý trường “Khác / any text”
**Kỹ thuật:**
* Tạo cột riêng: `Other_text_1`, `Other_text_2` để chứa nội dung người nhập.
* Chuẩn hóa văn bản:
  * Lowercase → xóa khoảng trắng → loại bỏ ký tự đặc biệt.
* Có thể nhóm tương tự bằng fuzzy matching (ví dụ: `fuzzywuzzy`).
---
### 6. Kiểm tra logic nội bộ
**Ví dụ cần kiểm tra:**
* “Độ tuổi” ↔ “Năm học” → phải tương thích.
* “Ngành học” ↔ “Lý do không hiệu quả” → có thể phân tích loại bỏ nếu mâu thuẫn.
* Các cột Likert (PU, PEOU, SSA, AC, SI) → không được trống hoặc ngoài 1–5.
---
## **III. Chuẩn hóa và mã hóa dữ liệu (Data Transformation)**
### 1. Mã hóa dữ liệu định tính
* **Label Encoding:** cho biến nhị phân (Giới tính: Nam=0, Nữ=1).
* **One-Hot Encoding:** cho biến có nhiều nhóm (Ngành học, Năm học...).
* Lưu mapping để dùng lại khi phân tích.
---
### 2. Chuẩn hóa phạm vi và kiểu dữ liệu
* Đảm bảo tất cả giá trị số ở dạng `int` hoặc `float`.
* Loại bỏ các cột không phục vụ phân tích (ví dụ “Bạn nhận phiếu khảo sát này từ ai”).
---
## **IV. Xuất dữ liệu sạch**
* `df.to_excel('cleaned_data.xlsx', index=False)`
* Ghi lại log các thao tác làm sạch (log file hoặc DataFrame lưu rule vi phạm).
---
## **V. Kiểm tra sau làm sạch**
* Không còn giá trị NaN không hợp lệ.
* Không còn dòng logic sai.
* Các nhóm thang đo (PU, PEOU, SSA, AC, SI) có thể kiểm định Cronbach’s Alpha hoặc EFA.
---