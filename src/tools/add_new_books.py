import os
import fitz  # PyMuPDF
from dotenv import load_dotenv
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

# تحميل المفاتيح
load_dotenv()

# --- إعدادات المسارات ---
PDF_DIR = "knowledge_base/raw_pdfs"
TXT_DIR = "knowledge_base/processed_text"
VECTOR_DB_DIR = "data/vector_store"

# --- 🟢 قائمة الكتب الجديدة التي تريد إضافتها فقط ---
# (اكتب أسماء الملفات هنا كما هي في مجلد raw_pdfs)
NEW_BOOKS_LIST = [
    "9_business_model_generation (Copy).pdf",  # تأكد من الاسم كما هو عندك
    "The E-Myth Revisited - Michael E. Gerber (Copy).pdf"
]

def convert_specific_pdf_to_txt(pdf_filename):
    """تحويل ملف PDF محدد إلى TXT"""
    pdf_path = os.path.join(PDF_DIR, pdf_filename)
    txt_filename = os.path.splitext(pdf_filename)[0] + ".txt"
    output_path = os.path.join(TXT_DIR, txt_filename)

    if not os.path.exists(pdf_path):
        print(f"❌ خطأ: الملف {pdf_filename} غير موجود في {PDF_DIR}")
        return None

    try:
        doc = fitz.open(pdf_path)
        text_content = []
        for page in doc:
            text_content.append(page.get_text())
        
        full_text = "\n".join(text_content)
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(full_text)
            
        print(f"✅ تم تحويل {pdf_filename} إلى نص.")
        return output_path
    except Exception as e:
        print(f"❌ فشل تحويل {pdf_filename}: {e}")
        return None

def add_books_to_memory():
    # 1. التحقق من وجود قاعدة البيانات الحالية
    if not os.path.exists(VECTOR_DB_DIR):
        print("⚠️ قاعدة المعرفة غير موجودة أصلاً! يرجى تشغيل build_vector_store.py لأول مرة.")
        return

    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    
    # 2. تحميل "الدماغ" الحالي (Vector Store)
    print("🧠 جاري تحميل الذاكرة الحالية...")
    vector_store = FAISS.load_local(
        VECTOR_DB_DIR, 
        embeddings, 
        allow_dangerous_deserialization=True
    )

    new_documents = []

    # 3. تحويل وتجهيز الكتب الجديدة
    for book_name in NEW_BOOKS_LIST:
        txt_path = convert_specific_pdf_to_txt(book_name)
        
        if txt_path:
            # تحميل النص
            loader = TextLoader(txt_path, encoding="utf-8")
            docs = loader.load()
            
            # تقسيم النص (Chunking)
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                separators=["\n\n", "\n", " ", ""]
            )
            chunks = text_splitter.split_documents(docs)
            new_documents.extend(chunks)
            print(f"➕ تم تجهيز {len(chunks)} فقرة من كتاب: {book_name}")

    if not new_documents:
        print("⚠️ لا توجد بيانات جديدة لإضافتها.")
        return

    # 4. الحقن (Embedding & Adding)
    print(f"💉 جاري حقن {len(new_documents)} فقرة جديدة في الذاكرة (هذا سيكلف رصيد API)...")
    vector_store.add_documents(new_documents)

    # 5. الحفظ النهائي
    vector_store.save_local(VECTOR_DB_DIR)
    print("🎉 تم تحديث قاعدة المعرفة بنجاح! الوكيل الآن يعرف الكتب الجديدة.")

if __name__ == "__main__":
    add_books_to_memory()