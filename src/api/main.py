import shutil
import os
import logging
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from langchain_core.messages import HumanMessage

# Imports
from config.settings import settings
from src.graph.workflow import build_graph
from src.core.security import SecurityManager
from src.services.session_manager import SessionManager # استدعينا المدير الجديد
# src/api/main.py (تحديث)
from contextlib import asynccontextmanager
from src.core.database import init_db

# هذه الدالة تعمل مرة واحدة عند تشغيل السيرفر
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. عند التشغيل: أنشئ قاعدة البيانات والجداول
    await init_db()
    yield
    # 2. عند الإغلاق: (لا يوجد شيء حالياً)

app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)
# ... باقي الكود كما هو ...
# Setup Logging
logger = logging.getLogger("src.api.main")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title=settings.APP_NAME)

# نقوم ببناء الدماغ مرة واحدة عند التشغيل (مع الذاكرة التي أضفناها سابقاً)
# تأكد أن build_graph في ملف workflow.py يستخدم checkpointer=MemorySaver()
app.state.workflow = build_graph()

@app.post("/analyze")
async def analyze_endpoint(
    user_id: str = Form(...),
    message: str = Form(...),
    file: UploadFile = File(None)
):
    logger.info(f"📩 Request from: {user_id}")
    
    # 1. إدارة الجلسة (مسؤولية SessionManager)
    session = SessionManager.get_session(user_id)
    current_file_path = session["file_path"]

    # 2. معالجة الملف (إذا وجد)
    if file:
        SecurityManager.check_upload_limit(user_id) # سيتوقف هنا لو تجاوز الحد
        SecurityManager.increment_usage(user_id)
        # حفظ الملف (يفضل نقل هذا الجزء أيضاً لخدمة منفصلة مستقبلاً)
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        saved_path = os.path.join(settings.UPLOAD_DIR, file.filename)
        with open(saved_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # تحديث الجلسة ببيانات نظيفة
        SessionManager.update_session(user_id, {
            "file_path": saved_path,
            "data_analyzed": False, # تصفير الحالة ليتم التحليل من جديد
            "analysis_report": None
        })
        current_file_path = saved_path
        logger.info(f"📂 New file uploaded: {saved_path}")

    # 3. تجهيز الحالة للـ LangGraph
    # ملاحظة: أزلنا "حقن البرومبت اليدوي". هذا ليس عمل الـ API.
    # سنرسل التقرير السابق كجزء من الـ State، وعقدة المستشار هي من ستقرأه.
    
    initial_state = {
        "messages": [HumanMessage(content=message)],
        "file_path": current_file_path,
        "user_id": user_id,
        "data_analyzed": session["data_analyzed"],
        "analysis_report": session["analysis_report"] or {},
        # نضيف thread_id للذاكرة الخاصة بـ LangGraph
        "configurable": {"thread_id": user_id} 
    }

    try:
        # 4. تشغيل الدماغ
        # نستخدم config لتفعيل ذاكرة LangGraph لكل مستخدم
        config = {"configurable": {"thread_id": user_id}}
        
        # نستخدم invoke لاستخراج النتيجة النهائية مباشرة
        result = app.state.workflow.invoke(initial_state, config=config)
        
        # 5. تحديث الجلسة بالنتائج الجديدة
        if result.get("data_analyzed") and result.get("analysis_report"):
             SessionManager.update_session(user_id, {
                "data_analyzed": True,
                "analysis_report": result.get("analysis_report")
            })
            
        # استخراج آخر رسالة (رد البوت)
        bot_response = result["messages"][-1].content
        
        return {
            "status": "success",
            "message": bot_response,
            "file_active": bool(current_file_path)
        }

    except Exception as e:
        logger.error(f"❌ System Error: {e}", exc_info=True)
        # في الـ SaaS، لا ترسل تفاصيل الخطأ للمستخدم أبداً (Security Risk)
        return {"status": "error", "message": "نعتذر، حدث خطأ أثناء معالجة طلبك."}