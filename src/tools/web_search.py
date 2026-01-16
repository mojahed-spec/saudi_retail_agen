import os
import json
import logging
from datetime import datetime
from pathlib import Path
from tavily import TavilyClient
from dotenv import load_dotenv

# إعداد السجلات
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# تحديد المسارات بدقة (Best Practice)
BASE_DIR = Path(__file__).resolve().parent.parent.parent # العودة للجذر
OUTPUT_FILE = BASE_DIR / "config" / "saudi_market_updates.json"

class MarketResearcher:
    def __init__(self):
        load_dotenv()
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key:
            raise ValueError("❌ TAVILY_API_KEY is missing!")
        self.client = TavilyClient(api_key=api_key)

    def _get_current_season_query(self) -> str:
        """
        دالة ذكية تحدد الفصل والسنة الحالية ديناميكياً.
        """
        now = datetime.now()
        year = now.year
        month = now.month
        
        # تحديد الموسم في السعودية
        if month in [11, 12, 1, 2]:
            season = "شتاء"
            # إذا كنا في شهر 11 أو 12، فنحن نبحث عن شتاء السنة القادمة/الحالية
            search_year = year + 1 if month > 10 else year 
        elif month in [3, 4]:
            season = "رمضان وعيد الفطر" # موسم تجاري ضخم جداً
            search_year = year
        elif month in [5, 6, 7, 8]:
            season = "صيف"
            search_year = year
        else:
            season = "خريف/دخول المدارس"
            search_year = year
            
        return f"أحدث تريندات وموضة العبايات في السعودية {season} {search_year}"

    def deep_dive_saudi_market(self):
        # 1. الموضوع الديناميكي
        trend_topic = self._get_current_season_query()
        
        topics = [
            trend_topic, # ✅ الآن العنوان متغير وتلقائي
            "مشاكل شركات الشحن مع المتاجر الإلكترونية السعودية هذا الشهر",
            "أكثر شكاوى العملاء على العبايات في تويتر وتيك توك السعودية مؤخراً"
        ]
        
        market_insights = {
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "season_detected": trend_topic,
            "topics": {}
        }
        
        logger.info(f"🕵️‍♂️ بدء البحث الموسمي: {trend_topic}")
        
        for topic in topics:
            try:
                logger.info(f"   -> جاري البحث عن: {topic}...")
                response = self.client.search(
                    query=topic,
                    search_depth="advanced",
                    max_results=5,
                    include_answer=True
                )
                
                market_insights["topics"][topic] = {
                    "summary": response.get("answer", "لا يوجد ملخص."),
                    "sources": [res['url'] for res in response.get('results', [])]
                }
            except Exception as e:
                logger.error(f"⚠️ فشل البحث في موضوع '{topic}': {e}")
                market_insights["topics"][topic] = {
                    "summary": "فشل التحديث لهذا الموضوع.",
                    "error": str(e)
                }
            
        return market_insights

    def update_knowledge_base(self):
        """تشغيل وحفظ"""
        data = self.deep_dive_saudi_market()
        
        # التأكد من وجود المجلد
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
            
        logger.info(f"✅ تم تحديث المعرفة بنجاح في: {OUTPUT_FILE}")

if __name__ == "__main__":
    researcher = MarketResearcher()
    researcher.update_knowledge_base()