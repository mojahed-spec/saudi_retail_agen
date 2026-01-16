import logging
from typing import Literal, List
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

from src.graph.state import AgentState
from config.settings import settings

# 1. إعداد السجلات (بدلاً من print)
logger = logging.getLogger(__name__)

# --- Helper Functions ---
def get_llm():
    return ChatOpenAI(
        api_key=settings.OPENAI_API_KEY,
        model="gpt-4o-mini", # نموذج اقتصادي وسريع للراوتر
        temperature=0
    )

def format_history(messages: List[BaseMessage], k: int = 3) -> str:
    """
    (AI Agents in Action Concept)
    يأخذ آخر k رسائل ليعطي الراوتر سياقاً، بدلاً من النظر لآخر رسالة فقط.
    """
    recent = messages[-k:]
    history_str = ""
    for msg in recent:
        role = "User" if isinstance(msg, HumanMessage) else "Assistant"
        history_str += f"{role}: {msg.content}\n"
    return history_str

# --- Structures ---
class RouteDecision(BaseModel):
    intent: Literal["analyst", "consultant", "refusal"] = Field(
        ..., description="The calculated route based on user intent."
    )
    reasoning: str = Field(..., description="Why this route was chosen.")

# --- Nodes ---
def router_node(state: AgentState) -> Literal["analyst", "consultant", "refusal"]:
    """
    Controller Node: يقرر الخطوة التالية بناءً على النية والسياق.
    """
    llm = get_llm()
    structured_llm = llm.with_structured_output(RouteDecision)
    
    # 1. تجميع السياق (Context Assembly)
    messages = state.get("messages", [])
    file_path = state.get("file_path")
    
    # تحويل التاريخ لنص يمكن للراوتر قراءته
    conversation_context = format_history(messages, k=3)
    
    has_file_str = "Status: User HAS uploaded a file." if file_path else "Status: NO file uploaded yet."

    # 2. البرومبت (يفضل سحبه من YAML، لكن سأكتبه هنا للتوضيح مع التحسين)
    system_template = """
    You are the Router (Controller) for a Saudi Retail Analytics SaaS.
    
    Current Context:
    {file_status}
    
    Recent Conversation History:
    {history}
    
    Routing Rules:
    1. 'analyst': If the user explicitly asks to analyze/process the uploaded file OR implies it based on history (e.g., "Do it").
    2. 'consultant': General business advice, explanation requests, or if file is missing but analysis is requested (Consultant will ask for it).
    3. 'refusal': Irrelevant topics (Politics, Religion, Sports, Jokes).
    
    Output the JSON decision.
    """
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_template),
        ("human", "User Input: {last_message}"),
    ])

    chain = prompt | structured_llm

    try:
        # 3. اتخاذ القرار
        last_msg_content = messages[-1].content if messages else ""
        
        decision = chain.invoke({
            "history": conversation_context, # نمرر التاريخ
            "file_status": has_file_str,
            "last_message": last_msg_content
        })
        
        # Log decision for observability (SaaS Best Practice)
        logger.info(f"🧭 Router Decision: {decision.intent} | Reason: {decision.reasoning}")
        
        return decision.intent

    except Exception as e:
        logger.error(f"⚠️ Router Logic Failed: {e}", exc_info=True)
        # Fail-safe logic:
        # إذا كان هناك ملف -> محلل، غير ذلك -> مستشار
        return "analyst" if file_path else "consultant"

def refusal_node(state: AgentState):
    """
    Static Refusal Node (Cost efficient).
    """
    msg = "عذراً، أنا متخصص فقط في تحليل بيانات متاجر العبايات والتجزئة. هل لديك سؤال تجاري؟"
    return {"messages": [AIMessage(content=msg)]}