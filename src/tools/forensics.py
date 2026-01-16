import logging
import polars as pl

# إعداد السجل
logger = logging.getLogger(__name__)

class StatisticalForensics:
    """
    هذا الملف هو "الأداة" (Tool). 
    وظيفته: حساب الرياضيات فقط (بنفورد، IQR).
    لا يعرف شيئاً عن الذكاء الاصطناعي أو LangChain.
    """
    def __init__(self, df: pl.DataFrame):
        self.df = df
        
    def check_benfords_law(self, column="amount_sar") -> dict:
        try:
            # استخراج الرقم الأول
            first_digits = (
                self.df.select(pl.col(column).cast(pl.Utf8).str.slice(0, 1).cast(pl.Int8))
                .filter(pl.col(column) > 0)
                .to_series()
            )
            
            # حماية من البيانات القليلة
            if first_digits.len() < 50:
                 return {"test": "Benford", "status": "Skipped", "details": "Not enough data"}

            # حساب التوزيع
            ones_count = first_digits.filter(first_digits == 1).len()
            actual_prob_1 = ones_count / first_digits.len()
            
            # قاعدة بنفورد: الرقم 1 يجب أن يظهر بنسبة 30%
            is_suspicious = abs(actual_prob_1 - 0.301) > 0.10
            
            return {
                "test": "Benford's Law",
                "status": "Suspicious" if is_suspicious else "Natural",
                "details": f"First Digit '1' Ratio: {actual_prob_1:.2f} (Expected ~0.30)"
            }
        except Exception as e:
            logger.warning(f"Benford failed: {e}")
            return {"test": "Benford", "status": "Error", "details": str(e)}

    def detect_outliers_iqr(self, column="amount_sar") -> dict:
        try:
            q1 = self.df[column].quantile(0.25)
            q3 = self.df[column].quantile(0.75)
            
            if q1 is None or q3 is None:
                return {"outliers_count": 0, "threshold": 0}

            iqr = q3 - q1
            upper_bound = q3 + (1.5 * iqr)
            
            outliers_count = self.df.filter(pl.col(column) > upper_bound).height
            
            return {
                "method": "IQR",
                "outliers_count": outliers_count,
                "threshold": upper_bound
            }
        except Exception as e:
            logger.error(f"IQR failed: {e}")
            return {"outliers_count": 0, "threshold": 0}