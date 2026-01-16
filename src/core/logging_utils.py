import logging
import json
from datetime import datetime

class JsonFormatter(logging.Formatter):
    """
    محول السجلات إلى صيغة JSON لسهولة المراقبة في الـ Dashboard.
    """
    def format(self, record):
        log_record = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "func": record.funcName,
            "line": record.lineno
        }
        
        # إذا كان هناك خطأ (Exception)، أضف تفاصيله
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
            
        # إضافة أي بيانات إضافية (مثل user_id) إذا تم تمريرها
        if hasattr(record, "user_id"):
            log_record["user_id"] = record.user_id
            
        return json.dumps(log_record, ensure_ascii=False)