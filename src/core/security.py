import os
import json
from pathlib import Path
from datetime import datetime
from fastapi import UploadFile, HTTPException
from config.settings import settings

# ملف لتخزين عدد التحميلات (قاعدة بيانات مصغرة)
USAGE_FILE = settings.DATA_DIR / "usage_tracker.json"
EXCEL_MAGIC_NUMBERS = [b'\x50\x4B\x03\x04'] 

class SecurityManager:
    """
    حارس البوابة: يفحص الملفات ويطبق حدود الباقة (Limits).
    """

    @staticmethod
    def _load_usage():
        if USAGE_FILE.exists():
            try:
                with open(USAGE_FILE, "r") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    @staticmethod
    def _save_usage(data):
        with open(USAGE_FILE, "w") as f:
            json.dump(data, f, indent=4)

    @staticmethod
    def check_upload_limit(user_id: str):
        """
        تطبيق الباقات الثلاث:
        - Basic ($50): ينتهي بـ '_basic' -> ملف واحد.
        - Elite ($175): ينتهي بـ '_pro' -> 12 ملفاً.
        - Growth ($100): أي اسم آخر -> 4 ملفات (الباقة الافتراضية).
        """
        # 1. تحديد الحد الأقصى بناءً على الباقة
        if user_id.endswith("_pro"):
            limit = 12
        elif user_id.endswith("_basic"):
            limit = 1
        else:
            limit = 4  # الباقة القياسية

        # 2. تحميل الاستهلاك الحالي
        usage_data = SecurityManager._load_usage()
        current_month = datetime.now().strftime("%Y-%m")
        
        user_usage = usage_data.get(user_id, {"month": current_month, "count": 0})
        
        # تصفير العداد إذا دخل شهر جديد
        if user_usage["month"] != current_month:
            user_usage = {"month": current_month, "count": 0}
            
        # 3. لحظة الحقيقة: هل تجاوز الحد؟
        if user_usage["count"] >= limit:
            raise HTTPException(
                status_code=429, 
                detail=f"✋ عذراً، لقد استهلكت رصيد باقتك لهذا الشهر ({limit} ملفات). يرجى الانتظار للشهر القادم أو الترقية."
            )
            
        return user_usage

    @staticmethod
    def increment_usage(user_id: str):
        """زيادة العداد بعد نجاح التحليل"""
        usage_data = SecurityManager._load_usage()
        current_month = datetime.now().strftime("%Y-%m")
        
        if user_id not in usage_data or usage_data[user_id]["month"] != current_month:
            usage_data[user_id] = {"month": current_month, "count": 1}
        else:
            usage_data[user_id]["count"] += 1
            
        SecurityManager._save_usage(usage_data)

    @staticmethod
    async def validate_file(file: UploadFile) -> bool:
        # 1. فحص الحجم
        file.file.seek(0, os.SEEK_END)
        file_size = file.file.tell()
        file.file.seek(0)

        limit_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if file_size > limit_bytes:
            raise HTTPException(status_code=413, detail="❌ الملف كبير جداً.")

        # 2. فحص الامتداد والتوقيع
        filename = file.filename.lower()
        if filename.endswith(".csv"): return True

        if not any(filename.endswith(ext) for ext in [".xlsx", ".xls"]):
            raise HTTPException(status_code=400, detail="❌ صيغة الملف غير مدعومة.")

        header = file.file.read(4)
        file.file.seek(0)
        
        if not any(header.startswith(magic) for magic in EXCEL_MAGIC_NUMBERS):
            if filename.endswith(".xlsx"):
                 raise HTTPException(status_code=400, detail="❌ الملف تالف أو مزيف.")

        return True

    @staticmethod
    def can_access_web_search(user_id: str) -> bool:
        """
        ميزة البحث في النت متاحة فقط لعملاء البرو (599 ريال)
        """
        return user_id.endswith("_pro")