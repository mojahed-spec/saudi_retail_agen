"""
ملف القواعد الاستدلالية الصارمة (Inference Rules Engine).
هذا الملف يحتوي على المنطق الرياضي الذي لا يقبل الجدل.
"""

def calculate_confidence_score(data_quality: float, sample_size: int) -> float:
    """
    القاعدة رقم 1: الثقة توازي الدقة.
    لا نعطي ثقة عالية إذا كانت البيانات قليلة.
    """
    if sample_size < 50:
        return 0.3  # ثقة منخفضة جداً (بيانات غير كافية)
    elif sample_size < 200:
        return 0.6  # ثقة متوسطة
    elif data_quality < 0.8: # لو البيانات فيها خانات فارغة كثيرة
        return 0.5
    else:
        return 0.95 # ثقة عالية

def analyze_return_severity(product_return_rate: float, market_average: float = 0.20) -> str:
    """
    قاعدة تقييم خطر المرتجعات.
    """
    if product_return_rate <= market_average:
        return "NORMAL"
    elif product_return_rate < (market_average * 1.5):
        return "WARNING" # انتبه، بدأت ترتفع
    else:
        return "CRITICAL" # كارثة، أوقف المنتج فوراً

def segment_customer_rfm(recency_days: int, frequency: int, monetary: float) -> str:
    """
    قاعدة تصنيف العملاء (Rule-Based Segmentation)
    تستخدم إذا لم نستخدم K-Means، أو لتفسير النتائج.
    """
    if recency_days > 90:
        if monetary > 1000:
            return "Lost Whale" # عميل هام ضاع
        else:
            return "Churned" # عميل غادر
    
    if frequency > 3 and recency_days < 30:
        return "Champion" # عميل بطل
    
    if frequency == 1 and recency_days < 7:
        return "New" # عميل جديد
        
    return "Regular"

def detect_seasonality_impact(current_date_month: int, product_type: str) -> bool:
    """
    قاعدة الاستدلال السببي للمواسم.
    هل انخفاض المبيعات سببه انتهاء الموسم؟
    """
    winter_months = [11, 12, 1, 2]
    winter_products = ["farwa", "felt", "velvet", "فروة", "جوخ", "مخمل"]
    
    if product_type.lower() in winter_products:
        # إذا كنا خارج الشتاء ونبيع فروات، الانخفاض طبيعي (سببي)
        if current_date_month not in winter_months:
            return True 
            
    return False