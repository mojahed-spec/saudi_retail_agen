import os
import polars as pl
from langchain_core.messages import HumanMessage
from src.graph.workflow import build_graph
from dotenv import load_dotenv

# تحميل البيئة
load_dotenv()

# إعداد ملف بيانات وهمي للاختبار
TEST_FILE_PATH = "data/raw_uploads/test_data.csv"

def create_dummy_data():
    print("🏭 جاري إنشاء ملف بيانات وهمي (CSV)...")
    os.makedirs("data/raw_uploads", exist_ok=True)
    
    # بيانات تحاكي مشكلة في الكتان
    data = {
        "order_date": ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"] * 20,
        "product_name": ["عباية كتان بيج", "عباية كريب أسود", "عباية كتان", "فروة شتوية", "عباية حرير"] * 20,
        "amount_sar": [250.0, 300.0, 250.0, 500.0, 600.0] * 20,
        "status": ["Returned", "Completed", "Returned", "Completed", "Completed"] * 20, # نسبة إرجاع عالية للكتان
        "city": ["Riyadh", "Jeddah", "Dammam", "Abha", "Jizan"] * 20,
        "customer_id": [f"CUST_{i}" for i in range(100)]
    }
    
    df = pl.DataFrame(data)
    df.write_csv(TEST_FILE_PATH)
    print(f"✅ تم إنشاء الملف: {TEST_FILE_PATH}")

def run_test():
    # 1. بناء الدماغ
    print("\n🧠 جاري بناء النظام (Graph Compilation)...")
    app = build_graph()
    
    # 2. تجهيز الحالة المبدئية (Simulate User Input)
    initial_state = {
        "messages": [HumanMessage(content="مرحبا، عندي مشكلة في المرتجعات، شوف الملف وعطني الحل.")],
        "user_segment": "GROWTH",
        "file_path": TEST_FILE_PATH, # نمرر مسار الملف
        "data_analyzed": False,
        "analysis_report": {}
    }

    print("\n🚀 بدء تشغيل الوكيل (Simulation)...")
    print("-" * 50)

    # 3. التشغيل (Invoke)
    # stream=False لأننا نريد النتيجة النهائية، لكن يمكننا استخدام stream لمراقبة الخطوات
    final_output = app.invoke(initial_state)

    print("-" * 50)
    print("🏁 انتهت المعالجة. إليك رد المستشار النهائي:\n")
    
    # استخراج آخر رسالة من الرد
    last_message = final_output["messages"][-1].content
    print(last_message)

if __name__ == "__main__":
    create_dummy_data()
    run_test()