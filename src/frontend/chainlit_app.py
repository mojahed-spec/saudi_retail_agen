import sys
import os
from pathlib import Path

# --- الحل السحري للمسارات ---
# نضيف المجلد الرئيسي للمشروع إلى قائمة مسارات بايثون
root_path = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(root_path))
# ---------------------------

import chainlit as cl
import httpx
import uuid
from config.settings import settings 
# نأخذ العنوان من متغيرات البيئة، وإذا لم نجدها نستخدم العنوان المحلي
# داخل دوكر، المتغير BACKEND_HOST سيكون قيمته "backend"
backend_host = os.getenv("BACKEND_HOST", "127.0.0.1")
API_URL = f"http://{backend_host}:8000/analyze"

@cl.on_chat_start
async def start():
    """إعداد الجلسة والترحيب"""
    # 1. إعداد الجلسة
    if not cl.user_session.get("session_id"):
        cl.user_session.set("session_id", str(uuid.uuid4()))
    
    # 2. رسالة ترحيبية
    await cl.Message(
        content="👋 **أهلاً بك في المستشار الذكي!**\n\nأنا جاهز لتحليل بيانات متجرك 📊.\nيمكنك رفع ملف (CSV/Excel) أو سؤالي مباشرة عن استراتيجيات النمو.",
        author="المستشار"
    ).send()

    # 3. زر الإجراءات السريعة
    actions = [
        cl.Action(
            name="upload_file", 
            value="upload", 
            label="📂 رفع ملف مبيعات للتحليل",
            payload={"action": "upload"}
        )
    ]
    await cl.Message(content="للبدء، يمكنك استخدام الخيارات أدناه:", actions=actions).send()

@cl.action_callback("upload_file")
async def on_action(action):
    """التعامل مع زر الرفع"""
    files = await cl.AskFileMessage(
        content="الرجاء رفع ملف المبيعات (CSV أو Excel)",
        accept=["text/csv", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"],
        max_size_mb=20,
        timeout=180
    ).send()

    if files:
        file = files[0]
        # استدعاء دالة المعالجة المركزية
        await process_message_or_file(message_text="تم رفع الملف، ابدأ التحليل.", file_element=file)
        
    await action.remove()

@cl.on_message
async def main(message: cl.Message):
    """التعامل مع الرسائل النصية أو الملفات المرفقة يدوياً"""
    file_element = None
    
    # التحقق من وجود ملفات مرفقة مع الرسالة
    if message.elements:
        for element in message.elements:
            if element.path:
                file_element = element
                break # نأخذ أول ملف فقط
    
    await process_message_or_file(message_text=message.content, file_element=file_element)

# --- دالة المعالجة المركزية (Final Fixed Version) ---
async def process_message_or_file(message_text: str, file_element=None):
    session_id = cl.user_session.get("session_id")
    
    # تحسين UX: استخدام Step لإظهار "جاري التفكير"
    async with cl.Step(name="المستشار", type="run") as step:
        step.input = message_text
        
        data_payload = {"user_id": session_id, "message": message_text}
        files_payload = None

        if file_element:
            # قراءة محتوى الملف
            with open(file_element.path, "rb") as f:
                file_content = f.read()
                
                # 🛑 هذا هو الحل الصحيح: استخدام getattr لتجنب الخطأ
                content_type = getattr(file_element, "mime", None) or getattr(file_element, "type", "text/csv")
                
                # تجهيز الملف للإرسال
                files_payload = {"file": (file_element.name, file_content, content_type)}

        try:
            # الاتصال غير المتزامن بـ FastAPI
            async with httpx.AsyncClient(timeout=60.0) as client:
                if files_payload:
                    response = await client.post(API_URL, data=data_payload, files=files_payload)
                else:
                    response = await client.post(API_URL, data=data_payload)

            if response.status_code == 200:
                result = response.json()
                ai_reply = result.get("message", "لا يوجد رد.")
                step.output = "تم التحليل بنجاح ✅"
            else:
                ai_reply = f"❌ خطأ من السيرفر: {response.text}"
                step.output = "حدث خطأ ❌"

        except httpx.RequestError as e:
            ai_reply = f"⚠️ فشل الاتصال بالسيرفر. هل الـ Backend يعمل؟\nError: {e}"
            step.output = "فشل الاتصال ⚠️"

    # إرسال الرد النهائي مرة واحدة فقط
    await cl.Message(content=ai_reply, author="المستشار").send()