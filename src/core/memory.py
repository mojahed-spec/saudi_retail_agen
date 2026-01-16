# src/core/memory.py
from typing import List, Dict, Any
from langchain_core.messages import BaseMessage, messages_from_dict, messages_to_dict
from sqlalchemy.future import select
from src.core.database import AsyncSessionLocal, ChatSession

class MemoryManager:
    """
    مدير ذاكرة يعتمد على SQL (Disk-Based).
    مثالي لسيرفر 12GB RAM لأنه لا يحمل كل التاريخ في الذاكرة.
    """
    
    def __init__(self, session_id: str, user_id: str = "anonymous"):
        self.session_id = session_id
        self.user_id = user_id

    async def load_memory(self) -> Dict[str, Any]:
        """استرجاع الجلسة من قاعدة البيانات"""
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(ChatSession).where(ChatSession.session_id == self.session_id)
            )
            session_record = result.scalars().first()

            if not session_record:
                return self._get_empty_state()

            # تحويل JSON المخزن إلى كائنات رسائل
            restored_messages = messages_from_dict(session_record.history)
            
            return {
                "messages": restored_messages,
                "user_segment": session_record.user_segment,
                "summary": session_record.summary or ""
            }

    async def save_memory(self, messages: List[BaseMessage], user_segment: str = "NEWBIE", summary: str = ""):
        """حفظ أو تحديث الجلسة"""
        serialized_messages = messages_to_dict(messages)
        
        async with AsyncSessionLocal() as db:
            # نحاول جلب الجلسة أولاً
            result = await db.execute(
                select(ChatSession).where(ChatSession.session_id == self.session_id)
            )
            session_record = result.scalars().first()

            if session_record:
                # تحديث موجود
                session_record.history = serialized_messages
                session_record.user_segment = user_segment
                session_record.summary = summary
            else:
                # إنشاء جديد
                new_session = ChatSession(
                    session_id=self.session_id,
                    user_id=self.user_id,
                    history=serialized_messages,
                    user_segment=user_segment,
                    summary=summary
                )
                db.add(new_session)
            
            await db.commit()

    def _get_empty_state(self) -> Dict[str, Any]:
        return {"messages": [], "user_segment": "NEWBIE", "summary": ""}