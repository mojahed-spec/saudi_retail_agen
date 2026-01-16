import yaml
import json
import logging
from pathlib import Path
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage
from src.tools.rag_tool import query_knowledge_base
from src.graph.state import AgentState
from config.settings import settings
from src.core.security import SecurityManager
# إعداد السجلات
logger = logging.getLogger(__name__)

# مسار ملف التريندات الذي ينشئه الباحث (Web Search Tool)
MARKET_TRENDS_PATH = Path("config/saudi_market_updates.json")

def get_system_prompt():
    try:
        with open("config/prompts.yaml", "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            return data.get("consultant_system_prompt", "أنت مستشار خبير.")
    except Exception:
        logger.warning("⚠️ Prompts file not found, using default.")
        return "أنت مستشار أعمال خبير ومحترف."

def load_market_trends():
    """
    تحميل آخر تحديثات السوق (من ملف JSON الذي أنشأه Tavily)
    """
    if MARKET_TRENDS_PATH.exists():
        try:
            with open(MARKET_TRENDS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return json.dumps(data.get("topics", {}), ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to load market trends: {e}")
    return "لا توجد تحديثات حالية للسوق."

def consultant_node(state: AgentState):
    logger.info("🧠 Consultant Node Started")

    # 1. إعداد النموذج
    llm = ChatOpenAI(api_key=settings.OPENAI_API_KEY, model="gpt-4o", temperature=0.6)
    base_prompt = get_system_prompt()
    
    # 2. استخراج السياق من الحالة (State)
    messages = state.get("messages", [])
    analysis_report = state.get("analysis_report")
    summary = state.get("summary", "") # 🆕 الذاكرة طويلة المدى
    last_user_msg = messages[-1].content if messages else ""

    # 3. بناء "سياق الحقن" (Context Injection)
    context_parts = []

    # أ) ملخص المحادثة السابقة (للعملاء القدامى)
    if summary:
        context_parts.append(f"### ⏳ ملخص ما سبق (Context Summary):\n{summary}")

    # ب) تقرير المحلل (الأرقام)
    if analysis_report:
        # استخراج الحالة الصحية للبيانات
        health_status = analysis_report.get("DATA_HEALTH", {}).get("Status", "Unknown")
        
        report_str = json.dumps(analysis_report, ensure_ascii=False)
        
        # 🚨 منطق الطوارئ (Emergency Logic)
        if "Suspicious" in health_status or "Noisy" in health_status:
            context_parts.append(f"""
            ### 🚨 تحذير خطير جداً من المحلل (RED FLAG):
            البيانات التي رفعها العميل تبدو "غير طبيعية" أو "مزيفة" (Suspicious).
            تقرير المحلل: {report_str}
            
            ⚠️ تعليمات صارمة للمستشار:
            1. توقف فوراً عن تقديم نصائح النمو أو التسويق.
            2. نبه العميل بوجود تلاعب أو أخطاء في البيانات (مثلاً: فواتير ضخمة غير منطقية، أو تكرار مريب).
            3. اسأله: "هل هذه أرقام حقيقية أم تجربة؟"
            4. لا تعتمد على قسم "VIP" لأنه غالباً ناتج عن هذه الأخطاء.
            """)
        else:
            # الوضع الطبيعي (Green Flag)
            context_parts.append(f"""
            ### 📊 تقرير تحليل بيانات العميل (Live Data):
            {report_str}
            ⚠️ تعليمات: ابني نصائحك على هذه الأرقام.
            """)
    
    # ج) حالة السوق الحالية (من Tavily) - 🆕 إضافة جديدة
    current_user_id = state.get("user_id", "guest") # سنضيف هذا للحالة
    
    # ج) حالة السوق الحالية (Web Search) - فقط للبرو
    if SecurityManager.can_access_web_search(current_user_id):
        market_data = load_market_trends()
        if len(market_data) > 50:
            context_parts.append(f"""
            ### 🌍 حالة سوق العبايات اليوم (ميزة PRO):
            {market_data}
            ⚠️ تعليمات: استخدم هذه المعلومات لتقديم نصائح حصرية.
            """)

    # د) مراجع الكتب (RAG)
    # لا نبحث إذا كانت الرسالة قصيرة جداً (مجرد ترحيب)
    if len(last_user_msg) > 8: 
        logger.info(f"📚 RAG Searching for: {last_user_msg[:30]}...")
        raw_knowledge = query_knowledge_base(last_user_msg, k=3)
        if raw_knowledge:
            context_parts.append(f"""
            ### 📖 مراجع أكاديمية (Knowledge Base):
            {raw_knowledge}
            ⚠️ تعليمات: بسّط هذه المفاهيم لتناسب تاجر تجزئة بسيط.
            """)

    # 4. تجميع البرومبت النهائي
    injected_context = "\n---\n".join(context_parts)
    
    final_system_message = f"""
    {base_prompt}
    
    =============================
    🛑 سياق المعلومات المحدث (Context):
    {injected_context}
    =============================
    
    تذكير: ردك يجب أن يكون باللهجة السعودية البيضاء، عملياً، وموجهاً للنمو.
    """

    # 5. الاستدعاء
    # نضع السيستم المعدل + الرسائل (دون تدمير التاريخ الأصلي في قاعدة البيانات)
    prompt_messages = [SystemMessage(content=final_system_message)] + messages
    
    response = llm.invoke(prompt_messages)
    
    return {"messages": [response]}