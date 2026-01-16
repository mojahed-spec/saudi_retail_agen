import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

# إعداد المسارات (Pathlib - الطريقة الحديثة)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
INPUT_TXT_DIR = BASE_DIR / "knowledge_base" / "processed_text"
VECTOR_DB_DIR = BASE_DIR / "data" / "vector_store"

def build_vector_db():
    load_dotenv()
    
    # 1. التحقق من المفتاح
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("❌ خطأ: مفتاح OPENAI_API_KEY مفقود!")

    print(f"🔄 جاري فحص المجلد: {INPUT_TXT_DIR}")
    
    # التأكد من وجود المجلد
    if not INPUT_TXT_DIR.exists():
        INPUT_TXT_DIR.mkdir(parents=True, exist_ok=True)
        print(f"⚠️ المجلد كان مفقوداً وتم إنشاؤه. ضع ملفات .txt فيه وأعد المحاولة.")
        return

    # 2. تحميل الملفات (مع دعم العربية UTF-8)
    # نمرر arguments خاصة لـ TextLoader ليقرأ العربية بشكل صحيح
    loader_kwargs = {'autodetect_encoding': True} 
    
    loader = DirectoryLoader(
        str(INPUT_TXT_DIR), 
        glob="**/*.txt", 
        loader_cls=TextLoader,
        loader_kwargs=loader_kwargs, # 👈 هذا هو الحل السحري للعربية
        show_progress=True
    )
    
    try:
        documents = loader.load()
    except Exception as e:
        print(f"❌ خطأ أثناء قراءة الملفات (تأكد أنها UTF-8): {e}")
        return
    
    if not documents:
        print("⚠️ لم يتم العثور على أي ملفات نصية (.txt).")
        return

    print(f"✅ تم تحميل {len(documents)} مستند.")

    # 3. التقسيم (Chunking)
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", " ", ""]
    )
    chunks = text_splitter.split_documents(documents)
    print(f"✂️ تم تقسيم المحتوى إلى {len(chunks)} قطعة.")

    # 4. التضمين والحفظ (Embeddings & FAISS)
    print("🧠 جاري بناء الدماغ الرقمي (Embeddings)...")
    
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    
    # بناء الفهرس
    vector_store = FAISS.from_documents(chunks, embeddings)
    
    # حفظ الفهرس
    vector_store.save_local(str(VECTOR_DB_DIR))
    
    print(f"🎉 تم الحفظ بنجاح في: {VECTOR_DB_DIR}")

if __name__ == "__main__":
    build_vector_db()