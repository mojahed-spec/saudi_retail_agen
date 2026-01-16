from typing import Literal
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver 
from src.graph.state import AgentState
from src.graph.nodes.consultant import consultant_node
from src.graph.nodes.analyst import analyst_node
from src.graph.nodes.router import router_node, refusal_node

# --- المنطق الجديد: هل نعيد المحاولة أم نتقدم؟ ---
def decide_after_analysis(state: AgentState) -> Literal["consultant", "analyst", "end"]:
    """
    هنا يكمن الذكاء: 
    - إذا نجح التحليل -> اذهب للمستشار.
    - إذا فشل وكان الخطأ بسيطاً ولم نجرب من قبل -> عد للمحلل (دائرة تصحيح).
    - إذا فشل مرتين -> توقف واعتذر.
    """
    error = state.get("error")
    retry_count = state.get("retry_count", 0)

    if not error:
        # 1. نجاح باهر: اذهب للمستشار ليصيغ التقرير
        return "consultant"
    
    if retry_count < 1: # نسمح بمحاولة واحدة فقط للتصحيح
        # 2. فشل قابل للإصلاح: نعود للمحلل
        print("🔄 المحلل واجه مشكلة، سيحاول مرة أخرى بطريقة مختلفة...")
        return "analyst"
    
    # 3. فشل نهائي: لا تزعج المستشار، أنهِ العملية
    return "end"

def build_graph():
    memory = MemorySaver()
    workflow = StateGraph(AgentState)

    # العقد
    workflow.add_node("consultant", consultant_node)
    workflow.add_node("analyst", analyst_node) # يجب تعديل هذه العقدة لتزيد العداد retry_count
    workflow.add_node("refusal", refusal_node)
    
    # البداية
    workflow.set_conditional_entry_point(
        router_node,
        {"analyst": "analyst", "consultant": "consultant", "refusal": "refusal"}
    )

    # --- التغيير الجوهري هنا ---
    # بدلاً من خط مستقيم، أصبح هناك احتمال للعودة للخلف (دائرة مشروطة)
    workflow.add_conditional_edges(
        "analyst",
        decide_after_analysis,
        {
            "consultant": "consultant", # تقدم
            "analyst": "analyst",       # تراجع (تصحيح ذاتي)
            "end": END                  # استسلام
        }
    )

    workflow.add_edge("consultant", END)
    workflow.add_edge("refusal", END) 

    return workflow.compile(checkpointer=memory)