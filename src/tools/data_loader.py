import polars as pl
import os
from typing import Dict, Any, List

class DataLoader:
    """
    مسؤول عن تحميل وتنظيف وتوحيد البيانات (SVOT Layer).
    يستخدم Polars للسرعة العالية مع حماية مالية للبيانات.
    """
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.df = None
        
        # خريطة توحيد الأسماء (تم تحسينها لتكون أكثر دقة)
        self.column_mapping = {
            # التواريخ
            "date": "order_date", "تاريخ": "order_date", "created_at": "order_date", "order_date": "order_date",
            # المبيعات
            "total": "amount_sar", "total_amount": "amount_sar", "amount": "amount_sar", "net_amount": "amount_sar", 
            "الاجمالي": "amount_sar", "الإجمالي": "amount_sar", "السعر": "amount_sar", "المبلغ": "amount_sar",
            # الحالة
            "status": "status", "order_status": "status", "state": "status", "حالة الطلب": "status", "الحالة": "status",
            # المنتج
            "product": "product_name", "product_name": "product_name", "item": "product_name", 
            "المنتج": "product_name", "اسم المنتج": "product_name",
            # العميل
            "customer": "customer_id", "customer_id": "customer_id", "phone": "customer_id", "mobile": "customer_id",
            "العميل": "customer_id", "رقم الجوال": "customer_id", "الهاتف": "customer_id",
            # المدينة
            "city": "city", "shipping_city": "city", "المدينة": "city", "region": "city", "المنطقة": "city"
        }

    def load_and_clean(self) -> pl.DataFrame:
        """
        العملية الرئيسية: قراءة -> تنظيف -> توحيد -> اشتقاق ميزات جديدة.
        """
        # 1. القراءة مع التعامل مع الأخطاء
        ext = os.path.splitext(self.file_path)[1].lower()
        try:
            if ext == '.csv':
                # ignore_errors=True قد يخفي مشاكل، الأفضل معالجتها لاحقاً
                self.df = pl.read_csv(self.file_path, try_parse_dates=True, null_values=["", "NA", "null"])
            elif ext in ['.xls', '.xlsx']:
                # يحتاج تثبيت: pip install fastexcel
                self.df = pl.read_excel(self.file_path, engine="fastexcel")
            else:
                raise ValueError("صيغة الملف غير مدعومة (فقط CSV/Excel)")
        except Exception as e:
            raise ValueError(f"فشل قراءة الملف: {e}")

        # 2. توحيد أسماء الأعمدة (خوارزمية المطابقة الآمنة)
        current_cols = {col.lower().strip(): col for col in self.df.columns}
        rename_map = {}
        
        # نبحث عن تطابق تام أولاً (Exact Match) لتقليل الأخطاء
        for col_clean, col_original in current_cols.items():
            if col_clean in self.column_mapping:
                rename_map[col_original] = self.column_mapping[col_clean]
        
        # إذا لم نجد تطابقاً تاماً، نجرب المطابقة الجزئيه بحذر (اختياري)
        # في البيانات المالية، يفضل تجنب "التخمين" الزائد.
        
        if rename_map:
            self.df = self.df.rename(rename_map)

        # التأكد من وجود الأعمدة الأساسية
        required_cols = ["amount_sar", "status", "order_date", "product_name", "city"]
        for col in required_cols:
            if col not in self.df.columns:
                self.df = self.df.with_columns(pl.lit(None).alias(col))

        # 3. تنظيف البيانات (Data Sanitization)
        # تنظيف عمود السعر (إصلاح مشكلة السالب)
        # Regex: ابقِ على الأرقام والنقطة والسالب
        
        self.df = self.df.with_columns([
            pl.col("amount_sar").cast(pl.Utf8)
            .str.replace_all(r"[^0-9.-]", "") # ✅ السماح بالسالب
            .cast(pl.Float64, strict=False)
            .fill_null(0.0)
        ])

        # حذف الصفوف الصفرية أو الفارغة تماماً (اختياري حسب البيزنس)
        self.df = self.df.filter(pl.col("amount_sar") != 0.0)

        self.df = self.df.with_columns([
            # توحيد الحالة
            pl.col("status").cast(pl.Utf8).str.to_lowercase().fill_null("unknown"),
            # توحيد المدن (تنظيف المسافات)
            pl.col("city").cast(pl.Utf8).str.strip_chars().fill_null("Unknown City"),
            # تحويل التاريخ
            pl.col("order_date").cast(pl.Date, strict=False)
        ])

        # 4. هندسة الميزات (Feature Engineering)
        self.df = self.df.with_columns([
            pl.col("order_date").dt.month().alias("month"),
            pl.col("order_date").dt.weekday().alias("weekday"),
            
            # تحديد المواسم (السعودية)
            pl.when(pl.col("order_date").dt.month().is_in([11, 12, 1, 2])).then(pl.lit("Winter"))
            .when(pl.col("order_date").dt.month().is_in([3, 4])).then(pl.lit("Spring/Ramadan")) # غالباً رمضان يقع هنا
            .when(pl.col("order_date").dt.month().is_in([5, 6, 7, 8])).then(pl.lit("Summer"))
            .otherwise(pl.lit("Autumn")).alias("season")
        ])

        return self.df

    def calculate_return_rate(self) -> float:
        """حساب نسبة المرتجعات"""
        if "status" not in self.df.columns: return 0.0
            
        total_orders = self.df.height
        if total_orders == 0: return 0.0
            
        returned_orders = self.df.filter(
            pl.col("status").str.contains(r"return|استرجاع|مسترجع|مرتجع|ملغي|cancelled")
        ).height
        
        return returned_orders / total_orders

    def get_summary(self) -> Dict[str, Any]:
        """ملخص سريع"""
        # حماية من البيانات الفارغة
        try:
            total_sales = self.df.select(pl.sum("amount_sar")).item()
            min_date = self.df["order_date"].min()
            max_date = self.df["order_date"].max()
            days = (max_date - min_date).days if min_date and max_date else 0
        except:
            total_sales = 0
            days = 0

        return {
            "total_sales": total_sales,
            "row_count": self.df.height,
            "date_range_days": days,
            "columns_found": self.df.columns
        }