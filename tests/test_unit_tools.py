import sys
import os
from pathlib import Path
import pytest
import polars as pl
import numpy as np

# --- إصلاح المسارات ---
root_path = Path(__file__).resolve().parent.parent
sys.path.append(str(root_path))
# ---------------------

from src.tools.data_loader import DataLoader
from src.tools.ml_engine import MLEngine

# ==========================================
# 1. اختبارات DataLoader (تنظيف البيانات)
# ==========================================

class TestDataLoader:
    
    def test_clean_currency_string(self):
        """
        اختبار أخطر دالة: هل تنظيف العملة يحافظ على السالب؟
        """
        # ننشئ داتا فريم وهمية صغيرة
        raw_df = pl.DataFrame({
            "amount_sar": ["1,000", "-50.00", "200 ريال", None, "invalid"],
            "status": ["ok", "return", "ok", "ok", "ok"],
            "order_date": ["2024-01-01"] * 5,
            "product_name": ["A"] * 5,
            "city": ["Riyadh"] * 5
        })
        
        # نحفظها مؤقتاً
        raw_df.write_csv("temp_test.csv")
        
        try:
            loader = DataLoader("temp_test.csv")
            df = loader.load_and_clean()
            
            amounts = df["amount_sar"].to_list()
            
            # التحقق
            assert 1000.0 in amounts
            assert -50.0 in amounts  # ✅ أهم اختبار: السالب موجود
            assert 200.0 in amounts
            assert df.filter(pl.col("amount_sar") == 0).height == 0 # القيم الفاسدة يجب أن تحذف أو تعالج
            
        finally:
            if os.path.exists("temp_test.csv"):
                os.remove("temp_test.csv")

    def test_return_rate_calculation(self):
        """
        هل حساب نسبة المرتجعات دقيق؟
        """
        # 10 طلبات: 2 منها مرتجع
        df = pl.DataFrame({
            "status": ["مكتمل", "مكتمل", "مسترجع", "Return", "مكتمل", "مكتمل", "مكتمل", "مكتمل", "مكتمل", "مكتمل"],
            "amount_sar": [100.0] * 10,
            "order_date": ["2024-01-01"] * 10,
            "product_name": ["A"] * 10,
            "city": ["Riyadh"] * 10
        })
        df.write_csv("temp_returns.csv")
        
        try:
            loader = DataLoader("temp_returns.csv")
            loader.load_and_clean()
            rate = loader.calculate_return_rate()
            
            # المتوقع: 2 / 10 = 0.2
            assert rate == 0.2
        finally:
            os.remove("temp_returns.csv")

# ==========================================
# 2. اختبارات MLEngine (الذكاء الاصطناعي)
# ==========================================

class TestMLEngine:
    
    @pytest.fixture
    def sample_data(self):
        """
        بيانات وهمية جاهزة لكل الاختبارات
        """
        return pl.DataFrame({
            "order_date": [f"2024-01-{i:02d}" for i in range(1, 31)],
            "amount_sar": [100.0 + i*10 for i in range(30)],
            
            # 🛑 التعديل هنا:
            # بدلاً من i%5 (التي تعطي 5 عملاء)، نجعلها i%20 أو مجرد i
            # هذا سيعطينا 30 عميلاً فريداً، وهو أكثر من الحد الأدنى (15)
            "customer_id": [f"C{i}" for i in range(30)], 
            
            "status": ["completed"] * 25 + ["returned"] * 5,
            "product_name": ["Abaya"] * 30,
            "city": ["Riyadh"] * 30
        }).with_columns(
            pl.col("order_date").str.strptime(pl.Date, "%Y-%m-%d")
        )

    def test_insufficient_data(self):
        """
        هل يرفض النظام العمل إذا البيانات قليلة؟
        """
        tiny_df = pl.DataFrame({"amount_sar": [100]})
        ml = MLEngine(tiny_df)
        assert ml.is_sufficient == False
        
        res = ml.forecast_next_month()
        assert "البيانات غير كافية" in res

    def test_segmentation_logic(self, sample_data):
        """
        هل K-Means يعمل ويرجع الهيكل الصحيح؟
        """
        ml = MLEngine(sample_data)
        result = ml.segment_customers()
        
        assert result["status"] == "success"
        assert "clusters" in result
        # يجب أن يكون هناك على الأقل مجموعتين
        assert len(result["clusters"]) >= 2 
        # التحقق من وجود مفاتيح الإحصائيات
        first_cluster = list(result["clusters"].values())[0]
        assert "avg_spend" in first_cluster

    def test_forecast_output(self, sample_data):
        """
        هل التنبؤ يرجع نصاً وهل الأرقام منطقية؟
        """
        ml = MLEngine(sample_data)
        forecast = ml.forecast_next_month()
        
        assert isinstance(forecast, str)
        assert "ريال" in forecast
        # بما أن البيانات في تصاعد (100, 110, 120...) يجب أن يكون الاتجاه صاعداً
        assert "📈" in forecast or "صاعد" in forecast

    def test_return_drivers(self, sample_data):
        """
        هل تحليل المرتجعات يعمل؟
        """
        ml = MLEngine(sample_data)
        drivers = ml.analyze_return_drivers()
        
        assert isinstance(drivers, list)
        assert len(drivers) > 0
        # بما أننا وضعنا مرتجعات، يجب ألا تكون القائمة فارغة