from typing import TypedDict, Annotated, List, Union, Dict, Any
from langchain_core.messages import BaseMessage
import operator

class AgentState(TypedDict):
    """
    تعريف حالة النظام (The State Schema).
    """
    
    # 1. سجل المحادثة (Append-Only)
    # ينمو مع كل رسالة جديدة
    messages: Annotated[List[BaseMessage], operator.add]

    # 2. سياق العميل
    user_segment: str  # (NEWBIE, GROWTH, VETERAN)

    # 3. الملفات والتحليل
    file_path: Union[str, None]
    data_analyzed: bool
    
    # التقرير الفني (يتم تحديثه بالكتابة فوق القديم - Overwrite)
    analysis_report: Dict[str, Any]

    # --- 🆕 الإضافات الجديدة لدعم الذكاء والمرونة ---

    # 4. التحكم في الحلقات (Loop Control)
    # ضروري جداً لمنع الدوران اللانهائي عند حدوث خطأ
    retry_count: int 

    # 5. قناة الأخطاء (Error Channel)
    # لنقل سبب المشكلة من المحلل إلى الراوتر/المستشار
    error: Union[str, None]

    # 6. الذاكرة طويلة المدى (AI Agents Book Concept)
    # ملخص للمحادثات القديمة لتقليل التوكنز
    summary: str

    user_id: str # 🆕 إضافة معرف العميل