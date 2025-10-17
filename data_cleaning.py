import pandas as pd
import numpy as np
from fuzzywuzzy import fuzz
import re
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_cleaning.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DataCleaner:
    def __init__(self, input_file, keep_non_users=False):
        """Khởi tạo bộ làm sạch dữ liệu.
        
        Args:
            input_file (str): Đường dẫn đến file dữ liệu gốc
            keep_non_users (bool): Nếu True, giữ lại cả người chưa từng sử dụng
                                Nếu False, chỉ giữ lại người đã từng sử dụng
        """
        self.input_file = input_file
        self.df = None
        self.cleaned_df = None
        self.mappings = {}
        self.keep_non_users = keep_non_users
        
    def load_data(self):
        """Load and validate the raw data."""
        try:
            logger.info(f"Loading data from {self.input_file}")
            self.df = pd.read_excel(self.input_file)
            
            # Initial data check
            logger.info("\n=== Initial Data Overview ===")
            logger.info(f"Shape: {self.df.shape}")
            logger.info("\nData Types:")
            logger.info(self.df.dtypes)
            logger.info("\nMissing Values:")
            logger.info(self.df.isna().sum())
            
            # Make a copy for cleaning
            self.cleaned_df = self.df.copy()
            return True
            
        except Exception as e:
            logger.error(f"Error loading data: {str(e)}")
            return False
    
    def clean_column_names(self):
        """Keep original column names as they are."""
        logger.info("\n=== Keeping Original Column Names ===")
        # No changes made to column names
        pass
    
    def clean_categorical_data(self, column):
        """Clean and standardize categorical data in the specified column."""
        if column not in self.cleaned_df.columns:
            logger.warning(f"Column {column} not found in dataframe.")
            return
            
        # Convert to string and strip whitespace
        self.cleaned_df[column] = self.cleaned_df[column].astype(str).str.strip()
        
        # Standardize capitalization
        self.cleaned_df[column] = self.cleaned_df[column].str.capitalize()
        
        # Handle common variations
        if 'giới tính' in column.lower() or 'gender' in column.lower():
            gender_map = {
                'Nam': 'Nam',
                'Nữ': 'Nữ',
                'Male': 'Nam',
                'Female': 'Nữ',
                'Khác': 'Khác',
                'Other': 'Khác'
            }
            self.cleaned_df[column] = self.cleaned_df[column].map(gender_map).fillna('Khác')
    
    def clean_numerical_data(self, column, min_val=1, max_val=5):
        """Làm sạch và kiểm tra dữ liệu số, đặc biệt là thang đo Likert."""
        if column not in self.cleaned_df.columns:
            logger.warning(f"Không tìm thấy cột {column} trong dữ liệu")
            return
            
        try:
            # Đảm bảo cột là kiểu chuỗi trước khi xử lý
            if not pd.api.types.is_string_dtype(self.cleaned_df[column]):
                self.cleaned_df[column] = self.cleaned_df[column].astype(str)
                
            # Loại bỏ khoảng trắng thừa
            self.cleaned_df[column] = self.cleaned_df[column].str.strip()
            
            # Chuyển đổi sang số, bỏ qua lỗi
            self.cleaned_df[column] = pd.to_numeric(self.cleaned_df[column], errors='coerce')
            
            # Thay thế giá trị thiếu bằng giá trị trung lập (3)
            self.cleaned_df[column] = self.cleaned_df[column].fillna(3)
            
            # Giới hạn giá trị trong khoảng min_val - max_val
            self.cleaned_df[column] = self.cleaned_df[column].clip(lower=min_val, upper=max_val)
            
            # Chuyển về kiểu số nguyên
            self.cleaned_df[column] = self.cleaned_df[column].astype(int)
            
        except Exception as e:
            logger.error(f"Lỗi khi xử lý cột {column}: {str(e)}")
            # Nếu có lỗi, thử chuyển đổi đơn giản
            try:
                self.cleaned_df[column] = pd.to_numeric(self.cleaned_df[column], errors='coerce')
                self.cleaned_df[column] = self.cleaned_df[column].fillna(3).clip(1, 5).astype(int)
                logger.info(f"Đã áp dụng chuyển đổi số đơn giản cho cột {column}")
            except Exception as e2:
                logger.error(f"Không thể chuyển đổi cột {column} sang số: {str(e2)}")
    
    def process_tickbox_questions(self, column, max_selections=None):
        """Process tickbox/multiple choice questions."""
        if column not in self.cleaned_df.columns:
            logger.warning(f"Column {column} not found in dataframe.")
            return
            
        # Create dummy variables for each option
        dummies = self.cleaned_df[column].str.get_dummies(sep=',')
        
        # Clean column names
        dummies.columns = [f"{column}_{x.strip()}" for x in dummies.columns]
        
        # Check number of selections if max_selections is specified
        if max_selections is not None:
            num_selections = dummies.sum(axis=1)
            invalid_mask = num_selections > max_selections
            if invalid_mask.any():
                logger.warning(f"Found {invalid_mask.sum()} responses with more than {max_selections} selections in {column}")
                # Optionally handle invalid responses (e.g., set to NaN or keep first N selections)
                
        # Add the dummy variables to the dataframe
        self.cleaned_df = pd.concat([self.cleaned_df, dummies], axis=1)
        
        # Optionally drop the original column
        # self.cleaned_df = self.cleaned_df.drop(columns=[column])
    
    def validate_age_year_study(self):
        """Kiểm tra tính hợp lệ giữa tuổi và năm học.
        Nếu tuổi dưới 18 thì năm học phải là năm 1.
        """
        # In ra tất cả các cột để kiểm tra
        logger.info("Tất cả các cột trong dữ liệu:")
        for i, col in enumerate(self.cleaned_df.columns):
            logger.info(f"{i}: {col}")
            
        # Tìm cột tuổi và năm học
        age_col = next((col for col in self.cleaned_df.columns 
                       if 'tuổi' in str(col).lower() or 'age' in str(col).lower()), None)
        
        year_col = next((col for col in self.cleaned_df.columns 
                        if 'năm' in str(col).lower() or 'year' in str(col).lower() or 'khóa' in str(col).lower()), None)
        
        if age_col is None or year_col is None:
            logger.warning("Không tìm thấy cột tuổi hoặc năm học để kiểm tra")
            return
            
        logger.info(f"Cột tuổi: {age_col}")
        logger.info(f"Cột năm học: {year_col}")
        
        # Lưu số lượng hàng ban đầu
        original_count = len(self.cleaned_df)
        
        try:
            # Chuyển đổi cột tuổi về số
            self.cleaned_df['age_num'] = pd.to_numeric(
                self.cleaned_df[age_col].astype(str).str.extract('(\d+)')[0], 
                errors='coerce'
            )
            
            # Kiểm tra các giá trị độc đáo trong cột năm học
            unique_years = self.cleaned_df[year_col].astype(str).str.lower().unique()
            logger.info(f"Các giá trị duy nhất trong cột năm học: {unique_years}")
            
            # Tạo mask cho các hàng không hợp lệ
            invalid_mask = (
                (self.cleaned_df['age_num'] < 18) &  # Tuổi dưới 18
                (~self.cleaned_df[year_col].astype(str).str.lower().str.contains(
                    '1|nhất|first|năm 1|năm1|1st|khóa 1|k1', 
                    case=False, 
                    na=False
                ))
            )
            
            # Xóa các hàng không hợp lệ
            if invalid_mask.any():
                invalid_count = invalid_mask.sum()
                logger.warning(f"Phát hiện {invalid_count} hàng có tuổi dưới 18 nhưng không phải năm 1")
                logger.info("Mẫu các hàng không hợp lệ:")
                logger.info(self.cleaned_df[invalid_mask][[age_col, year_col, 'age_num']].head().to_string())
                
                # Xóa các hàng không hợp lệ
                self.cleaned_df = self.cleaned_df[~invalid_mask]
                logger.info(f"Đã xóa {invalid_count} hàng không hợp lệ")
            
            # Xóa cột tạm
            self.cleaned_df = self.cleaned_df.drop(columns=['age_num'])
            
            logger.info(f"Còn lại {len(self.cleaned_df)}/{original_count} hàng sau khi kiểm tra tuổi và năm học")
            
        except Exception as e:
            logger.error(f"Lỗi khi kiểm tra tuổi và năm học: {str(e)}")
            if 'age_num' in self.cleaned_df.columns:
                self.cleaned_df = self.cleaned_df.drop(columns=['age_num'])
    
    def clean_data(self):
        if self.df is None:
            if not self.load_data():
                return False
                
        try:
            # 1. Xóa cột 'Dấu thời gian' nếu có
            time_cols = [col for col in self.cleaned_df.columns if 'thời gian' in str(col).lower() or 'timestamp' in str(col).lower()]
            for col in time_cols:
                logger.info(f"Removing timestamp column: {col}")
                self.cleaned_df = self.cleaned_df.drop(columns=[col], errors='ignore')
            
            # 2. Tìm cột chứa thông tin đã từng sử dụng AI
            used_col = None
            for col in self.cleaned_df.columns:
                col_str = str(col).lower()
                # Tìm cột chứa câu hỏi về việc đã từng sử dụng AI
                if 'từng sử dụng' in col_str or 'đã dùng' in col_str or 'used ai' in col_str:
                    used_col = col
                    logger.info(f"Found AI usage column: {used_col}")
                    
                    # In ra các giá trị duy nhất để kiểm tra
                    unique_vals = self.cleaned_df[col].astype(str).str.strip().str.lower().unique()
                    logger.info(f"Unique values in {col}: {', '.join(map(str, unique_vals[:20]))}")
                    
                    # Chuyển đổi giá trị về dạng chuẩn
                    self.cleaned_df[col] = self.cleaned_df[col].astype(str).str.strip()
                    
                    # Xác định giá trị nào tương ứng với 'đã từng sử dụng' và 'chưa từng sử dụng'
                    for val in unique_vals:
                        val_lower = val.lower()
                        if any(x in val_lower for x in ['có', 'rồi', 'yes', '1', 'đã từng', 'đã sử dụng']):
                            self.cleaned_df[col] = self.cleaned_df[col].str.replace(val, 'Đã từng sử dụng', case=False, regex=False)
                        elif any(x in val_lower for x in ['chưa', 'không', 'no', '0', 'chưa từng', 'chưa sử dụng']):
                            self.cleaned_df[col] = self.cleaned_df[col].str.replace(val, 'Chưa từng sử dụng', case=False, regex=False)
                    
                    # Cập nhật lại unique values sau khi đã chuẩn hóa
                    unique_vals_after = self.cleaned_df[col].astype(str).str.strip().str.lower().unique()
                    logger.info(f"Values after standardization: {', '.join(map(str, unique_vals_after))}")
                    break
            
            # 3. Xử lý dựa trên tùy chọn keep_non_users
            if used_col is not None:
                if not self.keep_non_users:
                    # Chỉ giữ lại người đã từng sử dụng
                    original_count = len(self.cleaned_df)
                    self.cleaned_df = self.cleaned_df[
                        self.cleaned_df[used_col].str.contains('Đã từng', case=False, na=False)
                    ]
                    removed_count = original_count - len(self.cleaned_df)
                    logger.info(f"Removed {removed_count} non-users, keeping only those who have used the service")
                    
                    # Xóa cột 'đã từng sử dụng' sau khi đã lọc
                    self.cleaned_df = self.cleaned_df.drop(columns=[used_col], errors='ignore')
                    logger.info(f"Removed the '{used_col}' column after filtering")
                else:
                    # Giữ lại tất cả nhưng đánh dấu rõ ràng
                    self.cleaned_df[used_col] = self.cleaned_df[used_col].fillna("Chưa từng sử dụng")
                    logger.info("Keeping all users, including non-users")
            
            # 4. Kiểm tra tính hợp lệ giữa tuổi và năm học
            self.validate_age_year_study()
            
            # 5. Xóa cột cuối cùng (nguồn khảo sát)
            last_col = self.cleaned_df.columns[-1]
            logger.info(f"Removing last column: {last_col}")
            self.cleaned_df = self.cleaned_df.iloc[:, :-1]
            
            # 6. Làm sạch tên cột
            self.clean_column_names()
            
            # 7. Xử lý các cột số (Likert scale)
            likert_cols = [col for col in self.cleaned_df.columns 
                          if any(prefix in str(col).lower() 
                                for prefix in ['pu', 'peou', 'ssa', 'ac', 'si'])]
            
            for col in likert_cols:
                self.clean_numerical_data(col, min_val=1, max_val=5)
            
            # 6. Xử lý câu hỏi dạng tích chọn (ví dụ câu 29-30)
            tickbox_cols = [col for col in self.cleaned_df.columns 
                           if any(x in str(col).lower() 
                                 for x in ['câu 29', 'câu 30', 'q29', 'q30'])]
            for col in tickbox_cols:
                self.process_tickbox_questions(col, max_selections=4)
            
            # 7. Xóa các cột có đuôi _cleaned
            cleaned_cols = [col for col in self.cleaned_df.columns 
                           if str(col).endswith('_cleaned')]
            if cleaned_cols:
                logger.info(f"Removed {len(cleaned_cols)} columns with '_cleaned' suffix")
                self.cleaned_df = self.cleaned_df.drop(columns=cleaned_cols)
            
            # 8. Xóa các hàng hoàn toàn trống (nếu có)
            original_count = len(self.cleaned_df)
            self.cleaned_df = self.cleaned_df.dropna(how='all')
            removed_count = original_count - len(self.cleaned_df)
            if removed_count > 0:
                logger.info(f"Removed {removed_count} completely empty rows")
            
            logger.info("\n=== Data Cleaning Completed Successfully ===")
            logger.info(f"Final shape: {self.cleaned_df.shape}")
            logger.info("\nMissing Values After Cleaning:")
            logger.info(self.cleaned_df.isna().sum())
            
            return True
            
        except Exception as e:
            logger.error(f"Error during data cleaning: {str(e)}")
            return False
            
    def save_cleaned_data(self, output_file='cleaned_data.xlsx'):
        """Save the cleaned data to an Excel file."""
        if self.cleaned_df is not None:
            try:
                self.cleaned_df.to_excel(output_file, index=False)
                logger.info(f"Cleaned data saved to {output_file}")
                return True
            except Exception as e:
                logger.error(f"Error saving cleaned data: {str(e)}")
                return False
        else:
            logger.warning("No cleaned data available to save.")
            return False

if __name__ == "__main__":
    # Khởi tạo bộ làm sạch dữ liệu
    # Đặt keep_non_users=False để chỉ giữ lại người đã từng sử dụng
    # Đặt keep_non_users=True để giữ lại tất cả người dùng
    cleaner = DataCleaner('rawdata.xlsx', keep_non_users=False)
    
    # Thực hiện làm sạch dữ liệu
    if cleaner.clean_data():
        # Lưu dữ liệu đã làm sạch
        output_file = f"cleaned_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        cleaner.save_cleaned_data(output_file)
        logger.info(f"Đã hoàn thành làm sạch dữ liệu. Kết quả đã lưu vào {output_file}")
    else:
        logger.error("Làm sạch dữ liệu thất bại. Vui lòng kiểm tra file log để biết chi tiết.")
