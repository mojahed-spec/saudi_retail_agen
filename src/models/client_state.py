from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional

class ClientSegment(str, Enum):
    """
    تصنيفات العملاء الرسمية في النظام (The 3 Segments).
    يستخدمها الموجه (Router) لتحديد المسار.
    """
    NEWBIE = "NEWBIE"   # مبتدئ: (صفر بيانات) أو بيانات أقل من 30 يوماً. يحتاج تأسيس.
    GROWTH = "GROWTH"   # صاعد: (1 - 12 شهر). يعاني من مشاكل تشغيلية ويريد النمو.
    VETERAN = "VETERAN" # مخضرم: (+1 سنة). لديه بيانات موسمية كاملة، يريد استراتيجية توسع.

class ClientProfile(BaseModel):
    """
    نموذج بيانات العميل (يتم تعبئته بعد فحص الملف).
    """
    
    # التصنيف (إجباري)
    segment: ClientSegment = Field(
        ..., 
        description="شريحة العميل بناءً على تاريخ البيانات"
    )
    
    # مؤشرات مساعدة
    data_duration_days: int = Field(
        default=0, 
        description="الفرق بالأيام بين أول وآخر طلب في الملف"
    )
    
    has_valid_file: bool = Field(
        default=False, 
        description="هل الملف المرفوع سليم وقابل للقراءة؟"
    )
    
    total_orders_count: Optional[int] = Field(
        default=0,
        description="عدد الطلبات المكتشفة (يساعد في تحديد هل العميل نشط أم لا)"
    )