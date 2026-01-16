import os
import fitz  # PyMuPDF
from pathlib import Path

def convert_pdfs_to_txt(source_folder: str, output_folder: str):
    """
    يقوم بتحويل جميع ملفات PDF في المجلد المصدري إلى ملفات TXT في المجلد الهدف.
    """
    # التأكد من وجود المجلدات
    os.makedirs(output_folder, exist_ok=True)
    
    # البحث عن كل ملفات PDF
    pdf_files = list(Path(source_folder).glob("*.pdf"))
    
    print(f"📄 وجدنا {len(pdf_files)} ملف PDF. جاري التحويل...")
    
    for pdf_path in pdf_files:
        try:
            # 1. فتح ملف الـ PDF
            doc = fitz.open(pdf_path)
            text_content = []
            
            # 2. استخراج النص صفحة بصفحة
            for page in doc:
                text_content.append(page.get_text())
            
            # 3. حفظ النص في ملف TXT
            full_text = "\n".join(text_content)
            
            # تنظيف بسيط (إزالة الفراغات الزائدة)
            # يمكن تطويره لاحقاً لإزالة الهوامش وأرقام الصفحات
            full_text = full_text.strip()
            
            # اسم الملف الجديد
            txt_filename = pdf_path.stem + ".txt"
            output_path = os.path.join(output_folder, txt_filename)
            
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(full_text)
                
            print(f"✅ تم التحويل: {txt_filename}")
            
        except Exception as e:
            print(f"❌ خطأ في الملف {pdf_path.name}: {e}")

# --- طريقة الاستخدام (للتجربة المباشرة) ---
if __name__ == "__main__":
    # مسار المجلد الذي وضعت فيه كتب PDF
    PDF_DIR = "knowledge_base/raw_pdfs" 
    
    # مسار المجلد الذي ستذهب إليه النصوص (ليقرأها الوكيل)
    TXT_DIR = "knowledge_base/processed_text"
    
    # أنشئ مجلد raw_pdfs وضع فيه كتابك للتجربة
    os.makedirs(PDF_DIR, exist_ok=True)
    
    convert_pdfs_to_txt(PDF_DIR, TXT_DIR)