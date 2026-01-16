# src/core/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import Column, String, Text, DateTime, JSON
from datetime import datetime
import os

# 1. إعداد الرابط (Connection String)
# للبداية نستخدم SQLite (ملف على القرص لا يستهلك الرام)
# مستقبلاً للـ Production غير هذا السطر ليكون: postgresql+asyncpg://user:pass@localhost/db
DATABASE_URL = "sqlite+aiosqlite:///./data/retail_agent.db"

# 2. المحرك (Engine)
engine = create_async_engine(DATABASE_URL, echo=False)

# 3. مصنع الجلسات (Session Factory)
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

# 4. جدول الجلسات (الموديل)
class ChatSession(Base):
    __tablename__ = "chat_sessions"

    session_id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True) # لربط عدة جلسات بعميل واحد
    history = Column(JSON, default=list) # هنا نحفظ رسائل LangChain
    summary = Column(Text, nullable=True) # الذاكرة المضغوطة (AI Agents Book)
    user_segment = Column(String, default="NEWBIE")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# دالة لإنشاء الجداول عند البدء
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)