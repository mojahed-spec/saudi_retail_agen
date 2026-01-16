import sys
import os
import json
import logging
from pathlib import Path

# إعداد السجلات لنرى الأخطاء بوضوح
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("TEST_SUITE")

# إضافة المجلد الحالي للمسار لضمان استيراد المديولات
sys.path.append(os.getcwd())

# استيراد أدواتنا
from src.tools.data_loader import DataLoader
from src.tools.forensics import StatisticalForensics
from src.tools.ml_engine import MLEngine
from src.graph.nodes.analyst import analyst_node
from config.settings import settings

# ملف البيانات الذي ولدته أنت للتو
TEST_FILE_PATH = "data/uploads/saudi_abayas_sales.csv"

def print_separator(title):
    print("\n" + "="*50)
    print(f"🧪 اختبار: {title}")
    print("="*50)

def test_full_pipeline():
    print(f"🚀 بدء اختبار النظام الشامل...")
    print(f"📂 الملف المستهدف: {TEST_FILE_PATH}")

    if not os.path.exists(TEST_FILE_PATH):
        logger.error("❌ ملف البيانات غير موجود! هل شغلت generate_dummy_data.py؟")
        return

    # ---------------------------------------------------------
    # 1. اختبار تحميل البيانات (Data Loader)
    # ---------------------------------------------------------
    print_separator("Data Loader (Polars)")
    try:
        loader = DataLoader(TEST_FILE_PATH)
        df = loader.load_and_clean()
        
        print(f"✅ تم تحميل البيانات بنجاح.")
        print(f"📊 الأبعاد: {df.height} صفوف | {len(df.columns)} أعمدة")
        print(f"📋 الأعمدة المكتشفة: {df.columns}")
        
        # التحقق من هندسة الميزات (Season)
        season_counts = df["season"].value_counts()
        print(f"🍂 توزيع المواسم:\n{season_counts}")
        
    except Exception as e:
        logger.error(f"❌ فشل تحميل البيانات: {e}")
        return # توقف إذا فشل التحميل

    # ---------------------------------------------------------
    # 2. اختبار التحقيق الجنائي (Forensics)
    # ---------------------------------------------------------
    print_separator("Statistical Forensics")
    try:
        forensics = StatisticalForensics(df)
        
        # أ) اختبار بنفورد
        benford = forensics.check_benfords_law("amount_sar")
        print(f"🕵️‍♂️ قانون بنفورد: {benford['status']}")
        print(f"   تفاصيل: {benford['details']}")
        
        # ب) اختبار القيم الشاذة (IQR)
        # نتوقع أن يجد 10 شواذ (لأننا حقنا 10 في المولد)
        outliers = forensics.detect_outliers_iqr("amount_sar")
        print(f"📈 القيم الشاذة (IQR): تم رصد {outliers['outliers_count']} فاتورة.")
        print(f"   عتبة الشذوذ: أكبر من {outliers['threshold']:.2f} ريال")
        
        if outliers['outliers_count'] >= 10:
            print("✅ اختبار الشواذ نجح (اكتشف القيم المحقونة).")
        else:
            print("⚠️ تحذير: لم يكتشف كل القيم الشاذة المحقونة.")

    except Exception as e:
        logger.error(f"❌ فشل التحليل الجنائي: {e}")

    # ---------------------------------------------------------
    # 3. اختبار ذكاء الآلة (ML Engine)
    # ---------------------------------------------------------
    print_separator("AI Engine (ML)")
    try:
        ml = MLEngine(df)
        
        # أ) تقسيم العملاء
        segments = ml.segment_customers()
        if segments["status"] == "success":
            print("👥 تقسيم العملاء (K-Means):")
            print(json.dumps(segments["clusters"], indent=2, ensure_ascii=False))
        else:
            print(f"⚠️ فشل التقسيم: {segments.get('reason')}")

        # ب) أسباب المرتجعات
        print("\n🔄 تحليل أسباب المرتجعات (Random Forest):")
        drivers = ml.analyze_return_drivers()
        for driver in drivers:
            print(f"   - {driver}")
            
        # ج) التنبؤ
        print("\n🔮 التنبؤ بالمبيعات (Linear Regression):")
        forecast = ml.forecast_next_month()
        print(f"   -> {forecast}")

    except Exception as e:
        logger.error(f"❌ فشل ذكاء الآلة: {e}")

    # ---------------------------------------------------------
    # 4. اختبار عقدة المحلل (Analyst Node - Integration)
    # ---------------------------------------------------------
    print_separator("Analyst Node (Orchestrator)")
    try:
        # محاكاة حالة الـ Graph
        mock_state = {
            "file_path": TEST_FILE_PATH,
            "messages": []
        }
        
        print("⚙️ جاري تشغيل العقدة الكاملة...")
        result = analyst_node(mock_state)
        
        if result.get("data_analyzed"):
            print("✅ العقدة انتهت بنجاح!")
            report = result["analysis_report"]
            
            # طباعة التقرير النهائي المختصر
            print("\n📄 ملخص التقرير النهائي (JSON):")
            print(f"   - حالة البيانات: {report['DATA_HEALTH']['Status']}")
            print(f"   - إجمالي المبيعات: {report['FINANCIALS']['Total_Sales']:,.2f} ريال")
            print(f"   - المرتجعات: {report['OPERATIONS']['Return_Drivers'][0]}")
            
            # التحقق من الرسالة الموجهة للمستشار
            print("\n💌 الرسالة الموجهة للمستشار:")
            print(result["messages"][0].content[:200] + "...") # أول 200 حرف
        else:
            print("❌ العقدة لم ترجع data_analyzed=True")

    except Exception as e:
        logger.error(f"❌ فشل عقدة المحلل: {e}")

if __name__ == "__main__":
    test_full_pipeline()