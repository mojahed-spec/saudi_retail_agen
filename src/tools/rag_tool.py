import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

# إعداد المسارات
BASE_DIR = Path(__file__).resolve().parent.parent.parent
VECTOR_DB_DIR = BASE_DIR / "data" / "vector_store"

# متغير عام لحفظ "المكتبة" في الرام (Singleton)
_VECTOR_STORE: Optional[FAISS] = None

def _get_vector_store():
    """
    دالة داخلية لتحميل قاعدة البيانات مرة واحدة فقط.
    """
    global _VECTOR_STORE
    
    # 1. إذا كانت محملة سابقاً، أرجعها فوراً (Fast Path)
    if _VECTOR_STORE is not None:
        return _VECTOR_STORE

    # 2. التحقق من وجود الملفات على القرص
    if not VECTOR_DB_DIR.exists() or not (VECTOR_DB_DIR / "index.faiss").exists():
        print("⚠️ تنبيه: قاعدة البيانات المتجهة غير موجودة. (هل شغلت vector_db_builder؟)")
        return None

    # 3. التحميل لأول مرة (Slow Path)
    print("🧠 جاري تحميل الذاكرة طويلة المدى (Vector DB) إلى الرام...")
    load_dotenv()
    
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    
    # allow_dangerous_deserialization مطلوب في الإصدارات الجديدة إذا كنت تثق في المصدر
    _VECTOR_STORE = FAISS.load_local(
        str(VECTOR_DB_DIR), 
        embeddings, 
        allow_dangerous_deserialization=True
    )
    return _VECTOR_STORE

def query_knowledge_base(query: str, k: int = 4) -> str:
    """
    البحث الدلالي (Semantic Search).
    الإدخال: سؤال العميل (مثلاً: "كيف أسعر العباية؟")
    الإخراج: نصوص من الكتب تشرح التسعير.
    """
    vector_db = _get_vector_store()
    
    # إذا لم توجد قاعدة بيانات، نرجع نصاً فارغاً بأمان
    if not vector_db:
        return ""

    try:
        # البحث عن أقرب k نصوص مشابهة للمعنى
        docs = vector_db.similarity_search(query, k=k)
        
        # تجميع النصوص في فقرة واحدة
        # نفصل بين كل مقتطف بـ --- ليفهم المستشار أنها من أماكن مختلفة
        context_text = "\n---\n".join([doc.page_content for doc in docs])
        
        return context_text
        
    except Exception as e:
        print(f"❌ خطأ أثناء البحث في RAG: {e}")
        return ""

# للتجربة المباشرة
if __name__ == "__main__":
    # تأكد أنك بنيت القاعدة أولاً بملف builder
    print("Testing RAG Tool...")
    result = query_knowledge_base("كيف أزيد المبيعات في رمضان؟", k=2)
    print(f"\nالنتيجة:\n{result[:500]}...") # طباعة أول 500 حرف