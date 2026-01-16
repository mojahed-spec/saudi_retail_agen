import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

# 1. تحديد الجذر بدقة (باستخدام Pathlib الحديثة)
# هذا يضمن أن المسار يشير للمجلد الرئيسي للمشروع saudi_retail_agent
BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    """
    الإعدادات المركزية للنظام.
    تدعم القراءة من .env ومن متغيرات النظام (Environment Variables) مباشرة.
    """

    # --- معلومات التطبيق ---
    APP_NAME: str = "Saudi Retail Agent"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"  # development, staging, production
    DEBUG: bool = True

    # --- المفاتيح السرية (API Keys) ---
    OPENAI_API_KEY: str
    TAVILY_API_KEY: Optional[str] = None # اختياري، لكي لا ينهار النظام إذا لم نستخدم البحث

    # --- إعدادات قاعدة البيانات (الذاكرة طويلة المدى) ---
    # القيمة الافتراضية: SQLite (ملف محلي)
    # في الإنتاج: نغيرها في .env إلى postgresql+asyncpg://user:pass@host/db
    DATABASE_URL: str = f"sqlite+aiosqlite:///{BASE_DIR}/data/retail_agent.db"

    # --- إعدادات الحماية والملفات ---
    MAX_UPLOAD_SIZE_MB: int = 20
    ALLOWED_EXTENSIONS: set = {".csv", ".xlsx", ".xls"}
    
    # --- المسارات (Paths) ---
    # نستخدم Path object لسهولة التعامل لاحقاً
    DATA_DIR: Path = BASE_DIR / "data"
    UPLOAD_DIR: Path = DATA_DIR / "uploads"
    LOGS_DIR: Path = DATA_DIR / "logs"
    VECTOR_DB_DIR: Path = DATA_DIR / "vector_store"
    
    # مسارات ملفات الإعدادات الثابتة
    PROMPTS_PATH: Path = BASE_DIR / "config" / "prompts.yaml"
    MARKET_DATA_PATH: Path = BASE_DIR / "config" / "saudi_market_updates.json"
    LOG_CONFIG_PATH: Path = BASE_DIR / "config" / "logging.yaml"

    # --- إعدادات التحميل (Config) ---
    model_config = SettingsConfigDict(
        env_file=os.path.join(BASE_DIR, ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore" # تجاهل أي متغيرات غريبة في .env
    )

    def create_dirs_if_not_exist(self):
        """
        دالة ذكية: تتأكد من وجود المجلدات الضرورية عند تشغيل النظام.
        تمنع أخطاء 'FileNotFoundError' الشائعة.
        """
        dirs = [
            self.DATA_DIR, 
            self.UPLOAD_DIR, 
            self.LOGS_DIR, 
            self.VECTOR_DB_DIR
        ]
        for directory in dirs:
            directory.mkdir(parents=True, exist_ok=True)

# تهيئة الإعدادات
try:
    settings = Settings()
    # تشغيل الفحص الذكي للمجلدات فوراً
    settings.create_dirs_if_not_exist()
except Exception as e:
    print(f"❌ CRITICAL ERROR: Failed to load settings. Check .env file.\nDetail: {e}")
    raise e