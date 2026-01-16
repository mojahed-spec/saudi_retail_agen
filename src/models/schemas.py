from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

# --- 1. نماذج الردود الخاصة بالـ API (Response Models) ---
# هذا ما تستقبله واجهة Streamlit من السيرفر

class AnalysisResponse(BaseModel):
    """
    النموذج القياسي لأي رد يخرج من النظام للعميل.
    """
    status: str = Field(
        ..., 
        description="حالة العملية: 'success' أو 'error'"
    )
    
    message: str = Field(
        ..., 
        description="رد المستشار الذكي (النص الذي يظهر في الشات)"
    )
    
    file_received: bool = Field(
        default=False, 
        description="مؤشر: هل قام النظام بتحليل ملف في هذه الجولة؟"
    )
    
    # حقل اختياري: لو أردنا إرسال أرقام خام للواجهة لترسم هي الشارتات
    raw_data: Optional[Dict[str, Any]] = Field(
        default=None, 
        description="بيانات JSON خام للرسوم البيانية (اختياري)"
    )

# --- 2. نماذج التقرير الداخلي (Internal Report Models) ---
# هذه النماذج تضمن أن "المحلل" يرسل للمستشار تقريراً بهيكلية ثابتة لا تتغير

class SVOTMetrics(BaseModel):
    """الأرقام المالية الصلبة (الحقيقة الواحدة)"""
    total_sales_sar: float = Field(..., description="إجمالي المبيعات بالريال")
    total_orders_count: int = Field(..., description="عدد الطلبات الكلي")
    return_rate_percentage: float = Field(..., description="نسبة المرتجعات المئوية")
    average_order_value: float = Field(default=0.0, description="متوسط قيمة السلة")

class MLInsights(BaseModel):
    """الاستنتاجات الذكية من الخوارزميات"""
    customer_segments: Dict[str, Any] = Field(..., description="ملخص تجميع العملاء (K-Means)")
    top_return_causes: List[str] = Field(..., description="أهم أسباب المرتجعات (Random Forest)")
    sales_forecast_next_month: Optional[float] = Field(None, description="توقع مبيعات الشهر القادم")

class TechnicalReport(BaseModel):
    """
    التقرير الكامل الذي يسلمه المحلل للمستشار (سري ولا يظهر للعميل مباشرة)
    """
    financials: SVOTMetrics
    insights: MLInsights
    generated_at: str