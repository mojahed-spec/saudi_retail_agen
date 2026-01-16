# src/services/session_manager.py
from typing import Dict, Any

class SessionManager:
    """
    مسؤول فقط عن تذكر من هو المستخدم وماذا يملك.
    لاحقاً، سنغير محتوى هذا الكلاس ليتصل بـ Redis بدلاً من Dictionary.
    """
    _storage: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def get_session(cls, user_id: str) -> Dict[str, Any]:
        if user_id not in cls._storage:
            cls._storage[user_id] = {
                "file_path": None,
                "analysis_report": None,
                "data_analyzed": False,
                # يمكننا إضافة history هنا لو أردنا حفظه يدوياً
            }
        return cls._storage[user_id]

    @classmethod
    def update_session(cls, user_id: str, updates: Dict[str, Any]):
        session = cls.get_session(user_id)
        session.update(updates)