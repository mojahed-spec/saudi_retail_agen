import sys
import os
from pathlib import Path
import uuid
import pytest
import json

# --- 1. إصلاح المسارات (Path Fix) ---
# نضيف المجلد الرئيسي للمشروع إلى مسارات بايثون
root_path = Path(__file__).resolve().parent.parent
sys.path.append(str(root_path))
# -------------------------------------

from deepeval import assert_test
from deepeval.test_case import LLMTestCase
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
from langchain_core.messages import HumanMessage

# استيراد الوكيل
from src.graph.workflow import build_graph

# --- 2. تحميل البيانات الذهبية ---
try:
    with open("tests/golden_dataset.json", "r", encoding="utf-8") as f:
        GOLDEN_DATA = json.load(f)
except FileNotFoundError:
    print("❌ خطأ: ملف tests/golden_dataset.json غير موجود!")
    sys.exit(1)

# تهيئة التطبيق مرة واحدة (للسرعة)
app = build_graph()

@pytest.mark.parametrize("case", GOLDEN_DATA)
def test_agent_performance(case):
    # استخراج بيانات الحالة
    input_text = case["input"]
    expected_text = case["expected_output"]
    retrieval_context = case["context"]
    metric_type = case["metric"]
    
    print(f"\n🧪 اختبار السؤال: {input_text}")

    # --- 3. تجهيز الحالة (Mock State) ---
    state = {
        "messages": [HumanMessage(content=input_text)],
        # محاكاة وجود ملف إذا كان السؤال يطلب تحليلاً
        "file_path": "data/uploads/saudi_abayas_sales.csv" if "ملف" in input_text else None,
        # محاكاة تقرير جاهز لتسريع الاختبار (اختياري)
        "analysis_report": {"DATA_HEALTH": {"Status": "Clean"}} if "ملف" in input_text else None
    }
    
    # --- 4. حل مشكلة الذاكرة (Thread ID) ---
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    # --- 5. تشغيل الوكيل ---
    result = app.invoke(state, config=config)
    actual_output = result["messages"][-1].content
    print(f"🤖 إجابة الوكيل: {actual_output[:100]}...")

    # --- 6. منطق التقييم (Evaluation Logic) ---
    
    # الحالة أ: التطابق النصي (Exact Match) - تستخدم للرفض والتحيات
    if metric_type == "exact_match":
        # نستخدم in بدلاً من == للسماح ببعض المرونة في البادئة/الخاتمة
        # وننظف المسافات الزائدة
        if expected_text.strip() in actual_output.strip():
            print("✅ نجح اختبار التطابق النصي (Guardrail Check).")
            return # الاختبار ناجح، لا داعي لإكمال الكود
        else:
            pytest.fail(f"❌ فشل التطابق.\nالمتوقع (جزء من): {expected_text}\nالفعلي: {actual_output}")

    # الحالة ب: مقاييس الذكاء الاصطناعي (AI Metrics) - للنصائح والتحليل
    metrics = []
    
    if metric_type == "relevancy":
        # هل الإجابة مرتبطة بالسؤال؟
        metrics.append(AnswerRelevancyMetric(threshold=0.5))

    if metric_type == "faithfulness":
        # هل الإجابة مستمدة من السياق والحقائق؟
        metrics.append(FaithfulnessMetric(threshold=0.5))

    # إنشاء ملف القضية لـ DeepEval
    test_case = LLMTestCase(
        input=input_text,
        actual_output=actual_output,
        expected_output=expected_text,
        retrieval_context=retrieval_context
    )

    # إصدار الحكم
    assert_test(test_case, metrics)